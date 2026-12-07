# Strežnik MCP za KockiTso

Strežnik MCP (Model Context Protocol), prek katerega kodirni agent uporablja aplikacijo KockiTsa. Zgrajen je z uradnim
[Python SDK](https://github.com/modelcontextprotocol/python-sdk) (`mcp` 2.x, razred `MCPServer`) in ne dostopa do baze:
kliče obstoječi REST API backenda, enako kot frontend.

## Zagon

1. Namestite odvisnosti (v okolje `.venv` projekta):
   ```
   pip install -r mcp-server/requirements.txt
   ```
2. V aplikaciji ustvarite ločen račun za agenta z vlogo **prodajalec** (npr. `agent@kockitsa.si`) – lokalno in po potrebi
   še na produkciji.
3. Nastavite okoljske spremenljivke (npr. v `~/.zshrc`, nikoli v repozitorij):
   ```
   export KOCKITSA_AGENT_EMAIL="agent@kockitsa.si"
   export KOCKITSA_AGENT_PASSWORD='<geslo agenta>'
   export KOCKITSA_URL="http://127.0.0.1:8000"   # neobvezno; za produkcijo https://kockitsa.onrender.com
   ```
4. Zaženite backend (`uvicorn backend.main:app --reload`) in nato Claude Code v korenu repozitorija (`claude`).
   Strežnik je vpisan v `.mcp.json` kot `kockitsa` (prenos stdio); Claude Code ga zažene sam. Ukaz `/mcp` mora pokazati
   `kockitsa · 6 tools`.

Ročni zagon (za preizkus): `.venv/bin/python mcp-server/server.py`.

## Orodja

| Orodje | Vrsta | Opis | Klic backenda |
|---|---|---|---|
| `search_listings` | branje | objavljeni oglasi, neobvezni filtri `theme`, `condition`, `min_price`, `max_price` | `GET /listings` |
| `list_themes` | branje | teme z vsaj enim objavljenim oglasom | `GET /listings/themes` |
| `search_sets` | branje | iskanje kompletov v katalogu po številki ali imenu (`query`, 2–100 znakov) | `GET /sets` |
| `my_listings` | branje | oglasi računa agenta s statusi | `GET /my/listings` |
| `create_listing` | pisanje | oddaja oglasa (`set_id`, `condition`, `price`, `description`) | `POST /listings` |
| `withdraw_listing` | pisanje | umik oglasa agenta v pregledu ali objavljenega (`listing_id`) | `POST /listings/{id}/withdraw` |

Validacija vhodov: stanje je `sealed`, `new` ali `used`; cene so večje od 0 z največ dvema decimalkama; najnižja cena ne
sme biti višja od najvišje; id-ji so pozitivni. Neveljaven vhod ali zavrnitev backenda (npr. 409) agent dobi kot napako
orodja s slovenskim sporočilom.

## Viri

| URI | Vsebina |
|---|---|
| `kockitsa://podatkovni-model` | tabele, stolpci in statusi (vsebina `docs/03-podatkovni-model.md`) |
| `kockitsa://pravila-oglasov` | življenjski cikel oglasa: statusi, dovoljeni prehodi in kdo jih izvede |

## Poverilnice in varnost

- Strežnik se prijavi prek obstoječe končne točke `POST /login` z ločenim računom agenta; seja ostane v piškotku
  odjemalca HTTP, ob poteku (401) se prijava ponovi.
- E-pošta in geslo agenta se bereta iz okoljskih spremenljivk; v `.mcp.json` sta samo sklicevanji `${…}`.
- Račun agenta ima vlogo prodajalca, zato agent ne more odobriti oglasov (administrator) ali jih rezervirati (kupec).
- Vsak klic orodja v Claude Code (način »manual«) zahteva potrditev uporabnika.

## Primer uporabe z agentom

Poziv v Claude Code:

> Z MCP strežnikom kockitsa naredi naslednje: preberi vir kockitsa://pravila-oglasov, s search_sets poišči komplet
> »Corvette«, v imenu agenta oddaj oglas zanj (stanje new, cena 49.99, opis »Testni oglas agenta«), z my_listings
> preveri, da je oglas v pregledu, in ga nato umakni z withdraw_listing. Na koncu naštej vsa klicana orodja.

Agent je poklical:

1. vir `kockitsa://pravila-oglasov` – prebral pravila umika,
2. `search_sets(query="Corvette")` – komplet id 36,
3. `create_listing(set_id=36, condition="new", price=49.99, description="Testni oglas agenta")` – oglas 7, status `pending`,
4. `my_listings()` – oglas 7 je v pregledu,
5. `withdraw_listing(listing_id=7)` – »Oglas 7 je umaknjen.«