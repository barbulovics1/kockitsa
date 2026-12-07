"""Strežnik MCP za KockiTso: kodirnemu agentu omogoči uporabo aplikacije prek obstoječega REST API backenda.

Strežnik ne dostopa do baze, ampak kliče iste končne točke kot frontend. Za dejanja prodajalca se prijavi
z ločenim računom agenta (prek POST /login); poverilnice prebere iz okoljskih spremenljivk.
"""

import os
from pathlib import Path
from typing import Annotated, Literal

import httpx
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

KOREN = Path(__file__).resolve().parent.parent

Stanje = Literal["sealed", "new", "used"]
Cena = Annotated[float, Field(gt=0, le=1_000_000, description="Cena v evrih, večja od 0, največ dve decimalki.")]


class Backend:
    """Odjemalec HTTP za backend KockiTse s sejo računa agenta."""

    def __init__(self, client: httpx.Client | None = None):
        self.client = client or httpx.Client(
            base_url=os.environ.get("KOCKITSA_URL", "http://127.0.0.1:8000"), timeout=60
        )
        self.prijavljen = False

    def prijava(self):
        email = os.environ.get("KOCKITSA_AGENT_EMAIL")
        geslo = os.environ.get("KOCKITSA_AGENT_PASSWORD")
        if not email or not geslo:
            raise ToolError("Manjkata okoljski spremenljivki KOCKITSA_AGENT_EMAIL in KOCKITSA_AGENT_PASSWORD.")
        odgovor = self.poslji("POST", "/login", json={"email": email, "password": geslo})
        if odgovor.status_code != 200:
            raise ToolError("Prijava računa agenta ni uspela. Preverite e-pošto in geslo agenta.")
        if odgovor.json()["role"] != "seller":
            raise ToolError("Račun agenta mora imeti vlogo prodajalca.")
        self.prijavljen = True

    def poslji(self, metoda: str, pot: str, **kwargs) -> httpx.Response:
        try:
            return self.client.request(metoda, pot, **kwargs)
        except httpx.HTTPError as napaka:
            raise ToolError(f"Backend na {self.client.base_url} ni dosegljiv: {napaka}") from napaka

    def zahtevek(self, metoda: str, pot: str, prijava: bool = False, **kwargs):
        """Pošlje zahtevek; po potrebi se prijavi in ob poteku seje (401) prijavo ponovi enkrat."""
        if prijava and not self.prijavljen:
            self.prijava()
        odgovor = self.poslji(metoda, pot, **kwargs)
        if prijava and odgovor.status_code == 401:
            self.prijava()
            odgovor = self.poslji(metoda, pot, **kwargs)
        if odgovor.status_code >= 400:
            raise ToolError(f"Backend je zahtevek zavrnil ({odgovor.status_code}): {napaka(odgovor)}")
        return odgovor.json() if odgovor.content else None


def napaka(odgovor: httpx.Response) -> str:
    """Iz odgovora FastAPI izlušči berljivo sporočilo o napaki."""
    try:
        detail = odgovor.json().get("detail")
    except ValueError:
        return odgovor.text
    if isinstance(detail, list):
        return "; ".join(f"{'.'.join(map(str, d.get('loc', [])))}: {d.get('msg')}" for d in detail)
    return str(detail)


backend = Backend()

mcp = MCPServer(
    "kockitsa",
    instructions=(
        "Orodja za tržnico LEGO kompletov KockiTsa. Iskanje objavljenih oglasov in kataloga je javno; "
        "oddaja in umik oglasa se izvedeta v imenu računa agenta z vlogo prodajalca. Pred oddajo oglasa "
        "poišči id kompleta s search_sets. Pravila statusov so v viru kockitsa://pravila-oglasov."
    ),
)


@mcp.tool()
def search_listings(
    theme: Annotated[str | None, Field(description="Ime teme, npr. 'Icons'; seznam vrne list_themes.")] = None,
    condition: Annotated[Stanje | None, Field(description="Stanje kompleta: sealed, new ali used.")] = None,
    min_price: Annotated[Cena | None, Field(description="Najnižja cena v evrih (vključno).")] = None,
    max_price: Annotated[Cena | None, Field(description="Najvišja cena v evrih (vključno).")] = None,
) -> list[dict]:
    """Poišče objavljene oglase (status »objavljen«), po želji filtrirane po temi, stanju in ceni.

    Vrne seznam oglasov z id, številko in imenom kompleta, temo, stanjem, ceno in imenom prodajalca.
    Prijava ni potrebna.
    """
    if min_price is not None and max_price is not None and min_price > max_price:
        raise ToolError("Najnižja cena ne sme biti višja od najvišje.")
    parametri = {"theme": theme, "condition": condition, "min_price": min_price, "max_price": max_price}
    return backend.zahtevek("GET", "/listings", params={k: v for k, v in parametri.items() if v is not None})


@mcp.tool()
def list_themes() -> list[str]:
    """Vrne abecedni seznam tem, za katere obstaja vsaj en objavljen oglas. Prijava ni potrebna."""
    return backend.zahtevek("GET", "/listings/themes")


@mcp.tool()
def search_sets(
    query: Annotated[
        str, Field(min_length=2, max_length=100, description="Del številke ali imena kompleta, npr. 'Galaxy'.")
    ],
) -> list[dict]:
    """Poišče komplete v katalogu po številki ali imenu (največ 20 zadetkov).

    Vrne id kompleta, ki ga potrebuje create_listing, ter številko, ime, temo, število kock in leto izida.
    """
    return backend.zahtevek("GET", "/sets", params={"q": query})


@mcp.tool()
def my_listings() -> list[dict]:
    """Vrne vse oglase računa agenta (prodajalca) z njihovim statusom, najnovejši prvi.

    Statusi: pending (v pregledu), approved (objavljen), rejected (zavrnjen), reserved (rezerviran),
    sold (prodan), withdrawn (umaknjen).
    """
    return backend.zahtevek("GET", "/my/listings", prijava=True)


@mcp.tool()
def create_listing(
    set_id: Annotated[int, Field(gt=0, description="Id kompleta iz kataloga (iz search_sets).")],
    condition: Annotated[Stanje, Field(description="Stanje kompleta: sealed, new ali used.")],
    price: Cena,
    description: Annotated[str | None, Field(max_length=1000, description="Neobvezen opis oglasa.")] = None,
) -> dict:
    """Odda nov oglas v imenu računa agenta. Oglas dobi status »v pregledu« in ga mora odobriti administrator.

    Vrne id in status novega oglasa.
    """
    if round(price, 2) != price:
        raise ToolError("Cena ima lahko največ dve decimalki.")
    podatki = {"set_id": set_id, "condition": condition, "price": f"{price:.2f}", "description": description}
    return backend.zahtevek("POST", "/listings", prijava=True, json=podatki)


@mcp.tool()
def withdraw_listing(
    listing_id: Annotated[int, Field(gt=0, description="Id oglasa računa agenta (iz my_listings).")],
) -> str:
    """Umakne oglas računa agenta, ki je v pregledu ali objavljen. Umika ni mogoče razveljaviti.

    Rezerviranega, prodanega, zavrnjenega ali tujega oglasa ni mogoče umakniti.
    """
    backend.zahtevek("POST", f"/listings/{listing_id}/withdraw", prijava=True)
    return f"Oglas {listing_id} je umaknjen."


@mcp.resource(
    "kockitsa://podatkovni-model",
    name="Podatkovni model",
    description="Tabele, stolpci in vrednosti statusov v bazi KockiTse (docs/03-podatkovni-model.md).",
    mime_type="text/markdown",
)
def podatkovni_model() -> str:
    return (KOREN / "docs" / "03-podatkovni-model.md").read_text(encoding="utf-8")


@mcp.resource(
    "kockitsa://pravila-oglasov",
    name="Pravila oglasov",
    description="Življenjski cikel oglasa: statusi, dovoljeni prehodi in vloge, ki jih izvedejo.",
    mime_type="text/markdown",
)
def pravila_oglasov() -> str:
    return """# Pravila oglasov KockiTsa

| Status | Pomen |
|---|---|
| pending | v pregledu – čaka na administratorja |
| approved | objavljen – viden vsem, kupec ga lahko rezervira |
| rejected | zavrnjen – administrator je vpisal razlog |
| reserved | rezerviran – kupec je dobil e-pošto prodajalca |
| sold | prodan – končno stanje |
| withdrawn | umaknjen – prodajalec ga je umaknil, končno stanje |

| Prehod | Kdo |
|---|---|
| pending → approved / rejected | administrator |
| pending, approved → withdrawn | prodajalec, ki je oglas oddal |
| approved → reserved | kupec (ne svojega oglasa) |
| reserved → sold / approved | prodajalec, ki je oglas oddal |

Pravila preverja backend. Napačen prehod vrne 409, napačna vloga 403, neprijavljen uporabnik 401.
Račun agenta ima vlogo prodajalca, zato prek MCP ne more odobriti ali rezervirati oglasa.
"""


if __name__ == "__main__":
    mcp.run()