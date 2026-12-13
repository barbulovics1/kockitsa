import os
from decimal import Decimal
from pathlib import Path
from typing import Literal

import bcrypt
import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from pydantic import BaseModel, Field
from starlette.middleware.sessions import SessionMiddleware

load_dotenv()

app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key=os.environ["SECRET_KEY"])


class RegisterIn(BaseModel):
    name: str = Field(min_length=1)
    email: str = Field(min_length=1)
    password: str = Field(min_length=1)
    role: Literal["buyer", "seller"]


class LoginIn(BaseModel):
    email: str
    password: str


class ListingIn(BaseModel):
    set_id: int
    condition: Literal["sealed", "new", "used"]
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    description: str | None = None


class RejectIn(BaseModel):
    reason: str = Field(min_length=1)


class RoleIn(BaseModel):
    role: Literal["buyer", "seller"]


class SearchIn(BaseModel):
    set_id: int
    max_price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    conditions: list[Literal["sealed", "new", "used"]] = Field(min_length=1)


MATCHES = (
    "FROM listings l "
    "JOIN users u ON u.id = l.seller_id "
    "WHERE se.status = 'active' AND l.set_id = se.set_id AND l.status = 'approved' AND l.price <= se.max_price "
    "AND l.condition = ANY (se.conditions) AND l.seller_id <> se.buyer_id"
)


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


def user(request: Request, *roles):
    if "user_id" not in request.session:
        raise HTTPException(401, "Niste prijavljeni")
    if roles and request.session["role"] not in roles:
        raise HTTPException(403, "Dejanje ni dovoljeno za vašo vlogo")
    return request.session["user_id"]


def change(sql, params):
    with connect() as conn:
        if conn.execute(sql, params).rowcount == 0:
            raise HTTPException(409, "Oglas ne obstaja ali dejanje ni dovoljeno")


@app.post("/register", status_code=201)
def register(data: RegisterIn):
    password_hash = bcrypt.hashpw(data.password.encode(), bcrypt.gensalt()).decode()
    try:
        with connect() as conn:
            conn.execute(
                "INSERT INTO users (name, email, password_hash, role) "
                "VALUES (%s, %s, %s, %s)",
                (data.name, data.email, password_hash, data.role),
            )
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "Račun s tem e-poštnim naslovom že obstaja") from None


@app.post("/login")
def login(data: LoginIn, request: Request):
    with connect() as conn:
        row = conn.execute(
            "SELECT id, name, role, password_hash "
            "FROM users "
            "WHERE email = %s",
            (data.email,),
        ).fetchone()
    if not row or not bcrypt.checkpw(data.password.encode(), row["password_hash"].encode()):
        raise HTTPException(401, "Napačna e-pošta ali geslo")
    request.session.update(user_id=row["id"], name=row["name"], role=row["role"])
    return {"name": row["name"], "role": row["role"]}


@app.post("/logout")
def logout(request: Request):
    request.session.clear()


@app.get("/me")
def me(request: Request):
    if "user_id" not in request.session:
        return None
    return {"name": request.session["name"], "role": request.session["role"]}


@app.put("/me/role")
def switch_role(data: RoleIn, request: Request):
    user_id = user(request, "buyer", "seller")
    with connect() as conn:
        conn.execute(
            "UPDATE users "
            "SET role = %s "
            "WHERE id = %s",
            (data.role, user_id),
        )
    request.session["role"] = data.role
    return {"name": request.session["name"], "role": data.role}


@app.get("/sets")
def search_sets(q: str = ""):
    with connect() as conn:
        return conn.execute(
            "SELECT id, set_number, name, theme, piece_count, release_year "
            "FROM sets "
            "WHERE set_number ILIKE %s OR name ILIKE %s "
            "ORDER BY name "
            "LIMIT 20",
            (f"%{q}%", f"%{q}%"),
        ).fetchall()


@app.get("/listings")
def approved_listings(
    theme: str | None = None,
    condition: Literal["sealed", "new", "used"] | None = None,
    min_price: Decimal | None = Query(None, gt=0, max_digits=10, decimal_places=2),
    max_price: Decimal | None = Query(None, gt=0, max_digits=10, decimal_places=2),
):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(422, "Najnižja cena ne sme biti višja od najvišje.")
    theme = theme or None
    # neizpolnjen filter (None) izklopi svoj pogoj, zato je poizvedba ena sama in brez sestavljanja niza
    with connect() as conn:
        return conn.execute(
            "SELECT l.id, s.set_number, s.name AS set_name, s.theme, l.condition, l.price, u.name AS seller_name "
            "FROM listings l "
            "JOIN sets s ON s.id = l.set_id "
            "JOIN users u ON u.id = l.seller_id "
            "WHERE l.status = 'approved' "
            "AND (%s::text IS NULL OR s.theme = %s) "
            "AND (%s::text IS NULL OR l.condition = %s) "
            "AND (%s::numeric IS NULL OR l.price >= %s) "
            "AND (%s::numeric IS NULL OR l.price <= %s) "
            "ORDER BY l.created_at DESC",
            (theme, theme, condition, condition, min_price, min_price, max_price, max_price),
        ).fetchall()


@app.get("/listings/themes")
def listing_themes():
    with connect() as conn:
        rows = conn.execute(
            "SELECT DISTINCT s.theme "
            "FROM listings l "
            "JOIN sets s ON s.id = l.set_id "
            "WHERE l.status = 'approved' "
            "ORDER BY s.theme"
        ).fetchall()
    return [row["theme"] for row in rows]


@app.post("/listings", status_code=201)
def create_listing(listing: ListingIn, request: Request):
    seller_id = user(request, "seller")
    try:
        with connect() as conn:
            return conn.execute(
                "INSERT INTO listings (set_id, seller_id, condition, price, description) "
                "VALUES (%s, %s, %s, %s, %s) "
                "RETURNING id, status",
                (listing.set_id, seller_id, listing.condition, listing.price, listing.description or None),
            ).fetchone()
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(404, "Komplet ni v katalogu") from None


@app.get("/my/listings")
def my_listings(request: Request):
    seller_id = user(request, "seller")
    with connect() as conn:
        return conn.execute(
            "SELECT l.id, s.set_number, s.name AS set_name, l.condition, l.price, l.status, "
            "l.rejection_reason, l.created_at, b.name AS buyer_name, b.email AS buyer_email "
            "FROM listings l "
            "JOIN sets s ON s.id = l.set_id "
            "LEFT JOIN users b ON b.id = l.buyer_id "
            "WHERE l.seller_id = %s "
            "ORDER BY l.created_at DESC",
            (seller_id,),
        ).fetchall()


@app.get("/admin/listings")
def pending_listings(request: Request):
    user(request, "admin")
    with connect() as conn:
        return conn.execute(
            "SELECT l.id, s.set_number, s.name AS set_name, s.theme, s.piece_count, s.release_year, "
            "l.condition, l.price, l.description, u.name AS seller_name, l.created_at "
            "FROM listings l "
            "JOIN sets s ON s.id = l.set_id "
            "JOIN users u ON u.id = l.seller_id "
            "WHERE l.status = 'pending' "
            "ORDER BY l.created_at"
        ).fetchall()


@app.post("/listings/{listing_id}/approve")
def approve(listing_id: int, request: Request):
    user(request, "admin")
    change(
        "UPDATE listings "
        "SET status = 'approved' "
        "WHERE id = %s AND status = 'pending'",
        (listing_id,),
    )


@app.post("/listings/{listing_id}/reject")
def reject(listing_id: int, data: RejectIn, request: Request):
    user(request, "admin")
    change(
        "UPDATE listings "
        "SET status = 'rejected', rejection_reason = %s "
        "WHERE id = %s AND status = 'pending'",
        (data.reason, listing_id),
    )


@app.post("/listings/{listing_id}/reserve")
def reserve(listing_id: int, request: Request):
    buyer_id = user(request, "buyer")
    with connect() as conn:
        listing = conn.execute(
            "UPDATE listings l "
            "SET status = 'reserved', buyer_id = %s "
            "FROM sets s, users u "
            "WHERE l.id = %s AND l.status = 'approved' AND l.seller_id <> %s "
            "AND s.id = l.set_id AND u.id = l.seller_id "
            "RETURNING s.set_number, s.name AS set_name, l.condition, l.price, "
            "u.name AS seller_name, u.email AS seller_email",
            (buyer_id, listing_id, buyer_id),
        ).fetchone()
        if not listing and conn.execute(
            "SELECT 1 FROM listings WHERE id = %s AND seller_id = %s",
            (listing_id, buyer_id),
        ).fetchone():
            raise HTTPException(403, "Lastnega oglasa ne morete rezervirati")
    if not listing:
        raise HTTPException(409, "Oglas ni več na voljo")
    return listing


@app.post("/listings/{listing_id}/sell")
def sell(listing_id: int, request: Request):
    seller_id = user(request, "seller")
    with connect() as conn:
        listing = conn.execute(
            "UPDATE listings "
            "SET status = 'sold' "
            "WHERE id = %s AND seller_id = %s AND status = 'reserved' "
            "RETURNING buyer_id, set_id",
            (listing_id, seller_id),
        ).fetchone()
        if not listing:
            raise HTTPException(409, "Oglas ne obstaja ali dejanje ni dovoljeno")
        conn.execute(
            "UPDATE searches "
            "SET status = 'fulfilled' "
            "WHERE buyer_id = %s AND set_id = %s AND status = 'active'",
            (listing["buyer_id"], listing["set_id"]),
        )


@app.post("/listings/{listing_id}/release")
def release(listing_id: int, request: Request):
    seller_id = user(request, "seller")
    change(
        "UPDATE listings "
        "SET status = 'approved', buyer_id = NULL "
        "WHERE id = %s AND seller_id = %s AND status = 'reserved'",
        (listing_id, seller_id),
    )


@app.post("/listings/{listing_id}/withdraw")
def withdraw(listing_id: int, request: Request):
    seller_id = user(request, "seller")
    change(
        "UPDATE listings "
        "SET status = 'withdrawn' "
        "WHERE id = %s AND seller_id = %s AND status IN ('pending', 'approved')",
        (listing_id, seller_id),
    )


@app.post("/searches", status_code=201)
def create_search(search: SearchIn, request: Request):
    buyer_id = user(request, "buyer")
    try:
        with connect() as conn:
            return conn.execute(
                "INSERT INTO searches (buyer_id, set_id, max_price, conditions) "
                "VALUES (%s, %s, %s, %s) "
                "RETURNING id, status",
                (buyer_id, search.set_id, search.max_price, search.conditions),
            ).fetchone()
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "Za ta komplet že imate aktivno iskanje") from None
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(404, "Komplet ni v katalogu") from None


@app.get("/my/searches")
def my_searches(request: Request):
    buyer_id = user(request, "buyer")
    with connect() as conn:
        return conn.execute(
            "SELECT se.id, s.set_number, s.name AS set_name, se.max_price, se.conditions, se.status, "
            "COALESCE((SELECT json_agg(json_build_object("
            "'id', l.id, 'condition', l.condition, 'price', l.price, 'seller_name', u.name"
            ") ORDER BY l.price) " + MATCHES + "), '[]') AS matches "
            "FROM searches se "
            "JOIN sets s ON s.id = se.set_id "
            "WHERE se.buyer_id = %s "
            "ORDER BY se.created_at DESC",
            (buyer_id,),
        ).fetchall()


@app.delete("/searches/{search_id}")
def delete_search(search_id: int, request: Request):
    buyer_id = user(request, "buyer")
    with connect() as conn:
        if conn.execute(
            "DELETE FROM searches "
            "WHERE id = %s AND buyer_id = %s AND status = 'active'",
            (search_id, buyer_id),
        ).rowcount == 0:
            raise HTTPException(404, "Aktivno iskanje ne obstaja")


@app.get("/my/searches/count")
def matched_searches(request: Request):
    buyer_id = user(request, "buyer")
    with connect() as conn:
        return conn.execute(
            "SELECT count(*) "
            "FROM searches se "
            "WHERE se.buyer_id = %s AND se.status = 'active' AND EXISTS (SELECT 1 " + MATCHES + ")",
            (buyer_id,),
        ).fetchone()


# keep mount last
app.mount("/", StaticFiles(directory=Path(__file__).parent.parent / "frontend", html=True), name="frontend")