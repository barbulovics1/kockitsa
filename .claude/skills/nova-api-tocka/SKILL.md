---
name: nova-api-tocka
description: Uporabi, ko dodajaš ali spreminjaš končno točko REST API v backend/main.py – nov prehod statusa oglasa (npr. umik, odobritev), nov seznam ali novo dejanje uporabnika. Pokrije model Pydantic, preverjanje vloge, SQL brez ORM, statusne kode, gumb na frontendu in teste.
---

# Nova končna točka API

Ves backend je v `backend/main.py`. Sledi korakom po vrsti.

## 1. Preberi pravila

- Sprejemne kriterije iz `docs/specs/<NNN>/spec.md` ali `docs/05-uporabniske-zgodbe.md`.
- `docs/adr/0009-pravila-delovnega-procesa-v-backendu.md` – pravila preverja backend.
- Pri statusih oglasa preglej `CHECK` za `status` v `db/schema.sql`.

## 2. Pot in metoda

| Vrsta | Vzorec | Primer |
|---|---|---|
| Dejanje nad oglasom | `POST /listings/{listing_id}/<glagol>` | `/listings/{id}/reserve` |
| Seznam prijavljenega uporabnika | `GET /my/<vir>` | `/my/listings` |
| Seznam za administratorja | `GET /admin/<vir>` | `/admin/listings` |
| Nov zapis | `POST /<vir>` + `status_code=201` | `POST /searches` |

Ime funkcije je angleški glagol (`reserve`, `release`). Novo točko postavi ob sorodne točke,
vedno **pred** `app.mount(...)`, ki mora ostati zadnji.

## 3. Telo zahtevka

Če točka sprejme podatke, dodaj model Pydantic na vrh datoteke ob ostale (`…In`). Omejitve zapiši
v modelu (`Field(min_length=1)`, `Literal[...]`, `Decimal` z `gt=0`), ne ročno v funkciji – napačni podatki
tako vrnejo 422 samodejno.

## 4. Prijava in vloga

Prva vrstica funkcije: `seller_id = user(request, "seller")` (ali `"buyer"`, `"admin"`, več vlog).
Brez prijave vrne 401, z napačno vlogo 403.

## 5. Prehod statusa – en atomaren UPDATE

Vse pogoje (id, lastništvo, dovoljeni izvorni statusi) zapiši v `WHERE` enega stavka `UPDATE`
in uporabi `change()`, ki ob 0 spremenjenih vrsticah vrne 409:

```python
@app.post("/listings/{listing_id}/<glagol>")
def <glagol>(listing_id: int, request: Request):
    seller_id = user(request, "seller")
    change(
        "UPDATE listings "
        "SET status = '<nov_status>' "
        "WHERE id = %s AND seller_id = %s AND status IN ('<izvorni_1>', '<izvorni_2>')",
        (listing_id, seller_id),
    )
```

Ne beri statusa s `SELECT` in nato posebej `UPDATE` – med njima ga lahko spremeni drug zahtevek.
Če potrebuješ drugačno sporočilo (npr. 403 za lasten oglas), sledi vzorcu `reserve()`: `UPDATE … RETURNING`,
nato ob praznem rezultatu dodatna poizvedba za razlog.

## 6. SQL in napake

- Samo parametri `%s`, nikoli f-string z vrednostjo uporabnika.
- Stavek razdeli po vrsticah: `"SELECT … "`, `"FROM … "`, `"WHERE … "`.
- `HTTPException(koda, "Slovensko sporočilo")` – besedilo vidi uporabnik v `toast()`.
- Kode: 401, 403, 404 (ne obstaja), 409 (prehod ni dovoljen), 422 (Pydantic).

## 7. Nov status oglasa

Nov status zahteva spremembo `CHECK` v `db/schema.sql`. To je **zaščitena datoteka**: ustavi se,
uporabniku pokaži točno spremembo in počakaj na potrditev. Nato še:

- `STATUSES` v `frontend/app.js` (slovenski prevod) in barva `.badge.<status>` v `frontend/style.css`,
- opis statusov v `docs/03-podatkovni-model.md`,
- preveri, ali nov status vpliva na obstoječe poizvedbe (`/listings`, `MATCHES`, `/admin/listings`).

## 8. Frontend

Gumb dodaj na stran, ki ji dejanje pripada (npr. `moji-oglasi.html`), z obstoječo funkcijo `act(url, sporočilo)`
ali `api()`. Gumb pokaži samo, kadar backend dejanje dovoli (enaki statusi kot v `WHERE`).

## 9. Testi in preverjanje

Uporabi skill `pisanje-testov`. Za vsako točko vsaj: uspeh, napačna vloga (403), tuj oglas,
nedovoljen izvorni status (409). Na koncu:

```
ruff check . && npm run lint && pytest && npm test
```