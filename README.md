# KockiTsa
[![CI/CD](https://github.com/barbulovics1/kockitsa/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/barbulovics1/kockitsa/actions/workflows/ci-cd.yml)

**Nameščena aplikacija:** https://kockitsa.onrender.com (na brezplačnem načrtu se po neaktivnosti zbuja do ene minute)

KockiTsa je spletna tržnica, na kateri posamezniki prodajajo in kupujejo nove in rabljene LEGO komplete. Vsak oglas je vezan na komplet iz kataloga in ga pred objavo pregleda administrator. Kupec objavljen oglas rezervira, prodajalec po prevzemu potrdi prodajo. Kupec lahko shrani iskanje kompleta z najvišjo ceno in sprejemljivimi stanji, rešitev pa mu pokaže oglase, ki iskanju ustrezajo.

Vloge: kupec, prodajalec, administrator.

## Tehnologije

| Del | Tehnologije |
|---|---|
| Frontend | HTML, CSS, JavaScript (brez ogrodja) |
| Backend | Python, FastAPI, Uvicorn, psycopg3 |
| Podatkovna baza | PostgreSQL (Docker, Docker Compose) |
| Avtentikacija | e-pošta in geslo, bcrypt, seja v podpisanem piškotku |

## Struktura repozitorija

- `frontend/` – strani HTML in JavaScript
- `backend/` – aplikacija FastAPI
- `db/` – shema podatkovne baze
- `seed/` – skripta za začetne podatke (katalog kompletov iz Brickset API, administratorski račun)
- `docs/` – projektna dokumentacija

## Lokalni zagon

Potrebni so Docker Desktop, Python 3.13 in brezplačen ključ za [Brickset API](https://brickset.com/tools/webservices/requestkey). Ukazi so za PowerShell in se izvedejo v korenu repozitorija.

1. Kopirajte `.env.example` v `.env` in izpolnite vrednosti:
   ```
   copy .env.example .env
   ```
   - `POSTGRES_PASSWORD` – poljubno geslo podatkovne baze; isto geslo vpišite namesto `<geslo>` v `DATABASE_URL`.
   - `BRICKSET_API_KEY` – ključ za Brickset API.
   - `ADMIN_EMAIL`, `ADMIN_PASSWORD` – administratorski račun, ki ga ustvari skripta za začetne podatke.
   - `SECRET_KEY` – poljuben dolg naključen niz, s katerim backend podpisuje piškotek seje.
2. Zaženite podatkovno bazo. Ob prvem zagonu se izvede `db/schema.sql`, ki ustvari tabele:
   ```
   docker compose up -d
   ```
3. Ustvarite virtualno okolje in namestite knjižnice:
   ```
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
4. Napolnite katalog kompletov in ustvarite administratorski račun (če se baza še zaganja, ukaz po nekaj sekundah ponovite):
   ```
   python seed/seed.py
   ```
5. Zaženite backend, ki streže tudi frontend:
   ```
   uvicorn backend.main:app --reload
   ```
6. Odprite `http://127.0.0.1:8000`.

Ob spremembi `db/schema.sql` bazo izbrišite in ustvarite na novo: `docker compose down -v`, nato koraka 2 in 4.

## Cevovod CI/CD

Cevovod (`.github/workflows/ci-cd.yml`) se zažene ob vsakem pull requestu v `main` in ob vsakem pushu na `main`.

1. **lint** – Ruff preveri kodo backenda, ESLint pa JavaScript frontenda (`pyproject.toml`, `eslint.config.js`).
2. **build** – namesti odvisnosti (s predpomnjenjem pip), prevede kodo, preveri, da se aplikacija naloži, ter pripravi paket aplikacije in Docker sliko kot artefakta.
3. **test** – pytest zažene teste backenda na testni bazi PostgreSQL, Vitest pa teste frontenda; poročilo o pokritosti kode se shrani kot artefakt.
4. **deploy** – samo ob pushu na `main` in samo, če so prejšnji trije jobi uspešni. Prenese Docker sliko iz joba build, jo objavi v GitHub Container Registry in prek deploy hooka (skrivnost v okolju `production`) sproži namestitev na Render.

Backend streže tudi frontend, zato sta na istem naslovu in frontend kliče API z relativnimi potmi. Naslov podatkovne baze (Neon PostgreSQL) in ključ seje sta na Renderu nastavljena kot okoljski spremenljivki `DATABASE_URL` in `SECRET_KEY`.

### Lokalni zagon testov

V `.env` nastavite `TEST_DATABASE_URL` (glej `.env.example`) in ustvarite testno bazo: `docker compose exec db createdb -U kockitsa kockitsa_test`. Nato:

    pip install -r requirements-dev.txt
    pytest
    npm ci
    npm test

## Agentno programiranje

Projekt je pripravljen za delo s kodirnim agentom **Claude Code** (model Claude Opus 5.5).

### Zagon

1. Namestite Claude Code: `curl -fsSL https://claude.ai/install.sh | bash` in se ob prvem zagonu prijavite z računom Claude.
2. Ustvarite fine-grained GitHub token z dostopom samo do tega repozitorija (Contents, Pull requests, Issues: read/write; Actions: read) in ga nastavite kot okoljsko spremenljivko, na primer v `~/.zshrc`:
   ```
   export GITHUB_PERSONAL_ACCESS_TOKEN="<žeton>"
   ```
3. V korenu repozitorija aktivirajte okolje in zaženite agenta:
   ```
   source .venv/bin/activate
   claude
   ```
   Ob prvem zagonu potrdite zaupanje mapi in strežnik MCP `github`. Ukaz `/mcp` pokaže stanje povezave.

### Datoteke za agenta

| Datoteka | Namen |
|---|---|
| `AGENTS.md` | glavna navodila: ukazi, struktura, konvencije, pravila, omejitve |
| `CLAUDE.md` | za Claude Code samo uvozi `AGENTS.md` (`@AGENTS.md`) |
| `.claude/settings.json` | dovoljenja (allow/ask/deny), privzeti način »manual« in hook |
| `.claude/hooks/lint_po_urejanju.py` | po vsakem urejanju `.py` ali `.js` zažene Ruff oziroma ESLint |
| `.claude/skills/nova-api-tocka/` | postopek za dodajanje končne točke API |
| `.claude/skills/pisanje-testov/` | konvencije za teste pytest in Vitest |
| `.claude/skills/specifikacija/` | tok spec → plan → tasks s predlogama |
| `.mcp.json` | strežnika MCP: GitHub (repozitorij, PR, issues, Actions) in lasten `kockitsa`; poverilnice iz okoljskih spremenljivk |
| `mcp-server/` | lasten strežnik MCP za uporabo aplikacije (orodja, viri, zagon: [mcp-server/README.md](mcp-server/README.md)) |
| `docs/specs/NNN-ime/` | specifikacije funkcionalnosti (`spec.md`, `plan.md`, `tasks.md`) |

Lokalne nastavitve posameznika (`.claude/settings.local.json`) niso v repozitoriju.

## Dokumentacija

1. [Zasnova rešitve](docs/01-zasnova-resitve.md)
2. [Funkcionalnosti in obseg](docs/02-funkcionalnosti-in-obseg.md)
3. [Podatkovni model](docs/03-podatkovni-model.md)
4. [Arhitektura in tehnološki sklad](docs/04-arhitektura-in-tehnoloski-sklad.md)
5. [Uporabniške zgodbe](docs/05-uporabniske-zgodbe.md)
6. [Wireframes](docs/06-wireframes.md)
7. [Pregled projekta](docs/07-pregled-projekta.md)
8. [Arhitekturne odločitve (ADR)](docs/adr/)