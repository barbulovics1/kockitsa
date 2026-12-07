# AGENTS.md – navodila za kodirnega agenta

KockiTsa je spletna tržnica za LEGO komplete. Prodajalec odda oglas, administrator ga pregleda, kupec ga rezervira,
prodajalec potrdi prodajo. Kupec lahko shrani iskanje kompleta. Vse besedilo za uporabnika je v slovenščini.

## Ukazi

Ukazi so za macOS/Linux (zsh/bash) in se izvedejo v korenu repozitorija z aktivnim okoljem `.venv`.
Claude Code teče v že aktivnem okolju `.venv`, zato ukazov ne začenjaj s `source .venv/bin/activate`; ukazi s
seznama `allow` se tako izvedejo brez vprašanja.

| Namen | Ukaz |
|---|---|
| Namestitev (backend) | `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements-dev.txt` |
| Namestitev (frontend orodja) | `npm ci` |
| Zagon baze | `docker compose up -d` |
| Začetni podatki | `python seed/seed.py` (kliče Brickset API, poženi samo na izrecno zahtevo) |
| Zagon aplikacije | `uvicorn backend.main:app --reload` → http://127.0.0.1:8000 (backend streže tudi frontend) |
| Lint backend | `ruff check .` |
| Lint frontend | `npm run lint` |
| Testi backend | `pytest` (potrebuje `TEST_DATABASE_URL` v `.env` in bazo `kockitsa_test`) |
| Testi frontend | `npm test` |

Testna baza (enkrat): `docker compose exec db createdb -U kockitsa kockitsa_test`. Testi bazo pred vsakim testom
pobrišejo in ustvarijo iz `db/schema.sql`, zato nikoli ne uporabljaj razvojne baze za teste.

## Pravilo pred oddajo spremembe

Preden rečeš, da je naloga končana, ali narediš commit, **vedno** poženi vse štiri ukaze in poskrbi, da so uspešni:

```
ruff check . && npm run lint && pytest && npm test
```

Če kateri pade, popravi kodo (ne testa, razen če je test napačen in to razložiš). Cevovod v `.github/workflows/ci-cd.yml`
požene iste ukaze in mora ostati zelen.

## Struktura

- `backend/main.py` – celotna aplikacija FastAPI: modeli Pydantic, pomožni funkciji `user()` in `change()`, vse končne točke.
- `db/schema.sql` – shema PostgreSQL (tabele `users`, `sets`, `listings`, `searches`); ni migracij, shema je ena datoteka.
- `frontend/` – strani HTML brez ogrodja; skupna koda (meni, `api()`, `el()`, `toast()`, prevodi statusov) je v `app.js`,
  koda posamezne strani je v `<script>` na dnu njene datoteke HTML.
- `tests/` – testi pytest (`conftest.py` s fiksturami), `tests/frontend/` – testi Vitest (jsdom).
- `seed/seed.py` – katalog kompletov iz Brickset API in administratorski račun.
- `mcp-server/` – lasten strežnik MCP (`server.py`), ki kliče REST API backenda; opis v `mcp-server/README.md`.
- `docs/` – projektna dokumentacija, `docs/adr/` – arhitekturne odločitve, `docs/specs/` – specifikacije novih funkcionalnosti.
- `.claude/` – nastavitve, hooki in skilli za agenta; `.mcp.json` – strežniki MCP.

## Dokumentacija – kdaj jo prebrati

- **Pred novo funkcionalnostjo:** `docs/05-uporabniske-zgodbe.md` (obstoječe zgodbe in sprejemni kriteriji) in
  `docs/02-funkcionalnosti-in-obseg.md` (kaj je izven obsega).
- **Pred spremembo statusov oglasa ali pravil dostopa:** `docs/adr/0009-pravila-delovnega-procesa-v-backendu.md`
  in `docs/adr/0008-ena-aktivna-vloga-na-racun.md`.
- **Pred spremembo baze ali poizvedb:** `docs/03-podatkovni-model.md`, `docs/adr/0004-poizvedbe-sql-brez-orm.md`.
- **Pred spremembo strani:** `docs/06-wireframes.md` in slike v `docs/wireframes/`.
- **Pri delu na specifikaciji:** mapa `docs/specs/<NNN-ime>/` (spec.md, plan.md, tasks.md); spec.md napiše uporabnik.

## Konvencije

- **Jezik:** imena v kodi backenda in frontenda (funkcije, spremenljivke, končne točke, stolpci) so v angleščini,
  kot v obstoječi kodi. Sporočila za uporabnika, komentarji, imena testov, commit sporočila in dokumentacija so v slovenščini.
- **Backend:** brez ORM, samo SQL s parametri `%s` (nikoli f-string z vnosom uporabnika). SQL razdeli na vrstice po
  stavkih (`SELECT … `, `FROM … `, `WHERE … `). Vlogo in prijavo preveri z `user(request, "seller")`, prehod statusa z
  enim `UPDATE … WHERE id = %s AND status = …` (prek `change()`), da je prehod atomaren.
- **Statusne kode:** 401 neprijavljen, 403 napačna vloga ali lasten oglas pri rezervaciji, 404 ne obstaja,
  409 prehod ni dovoljen, 422 neveljavni podatki (Pydantic). Dejanje nad tujim ali neobstoječim oglasom vrne 409
  (ne 403 ali 404), da odgovor ne razkrije, ali oglas obstaja – pogoj za lastnika je v `WHERE` istega `UPDATE`
  (`sell`, `release`, `withdraw`). Besedilo napake v `HTTPException` je slovensko in prikazljivo uporabniku.
- **Pravila preverja backend** (ADR-0009). Frontend gumb samo skrije, kadar dejanje ni dovoljeno.
- **Frontend:** brez knjižnic in ogrodij (ADR-0002). Elemente ustvarjaj z `el()`, klice API z `api()`, sporočila s `toast()`.
  Nov status dodaj v `STATUSES` v `app.js` in barvo značke v `style.css`.
- **Testi:** vsaka nova končna točka ali pravilo dobi teste v `tests/test_<področje>.py`; imena `test_<kaj_se_zgodi>`
  v slovenščini, fiksture `prodajalec`, `kupec`, `admin`, `objavljen_oglas` iz `conftest.py`.
- **Git:** delo v ločeni veji (`feature/…`, `docs/…`, `ci/…`, `agent/…`), v `main` samo prek pull requesta.
  Commit sporočila: `feat: …`, `fix: …`, `test: …`, `docs: …`, `chore: …`.
- **Urejanje datotek:** datoteke spreminjaj samo z orodjema Edit in Write, ne z bashem (`cat >>`, `sed -i`, `echo >`),
  ker se hook za lint zažene samo po Edit/Write.

## Skilli

V `.claude/skills/` so ponovljivi postopki. Uporabi jih, ko naloga ustreza opisu:

- `nova-api-tocka` – dodajanje ali sprememba končne točke v `backend/main.py`.
- `pisanje-testov` – pisanje testov pytest in Vitest po konvencijah projekta.
- `specifikacija` – priprava `plan.md` in `tasks.md` iz `spec.md` ter delo po nalogah.

## Česa ne spreminjaj brez izrecne potrditve uporabnika

Pred spremembo teh datotek se ustavi, razloži, kaj bi spremenil in zakaj, in počakaj na potrditev:

- `db/schema.sql` – sprememba sheme pomeni ročno spremembo produkcijske baze (Neon) in `docker compose down -v` lokalno.
- `.github/workflows/` – cevovod CI/CD in namestitev na Render.
- `Dockerfile`, `docker-compose.yml`, `.env.example`, `requirements*.txt`, `package.json`, `package-lock.json`.
- `.claude/settings.json`, `.mcp.json`, `AGENTS.md` – nastavitve agenta.
- `docs/specs/*/spec.md` – zahteve postavi uporabnik.

## Varnostne omejitve

Omejitve so nastavljene v `.claude/settings.json` (Claude Code jih uveljavi samodejno):

- **Prepovedano branje:** `.env`, `.env.*` (razen `.env.example`), `*.pem`, `*.key`, `~/.ssh/`. Skrivnosti
  (gesla, `SECRET_KEY`, ključ Brickset, žetoni) nikoli ne izpisuj in ne zapisuj v kodo ali dokumentacijo.
- **Prepovedani ukazi:** `rm -rf`, `git push --force` / `-f`, `git reset --hard`, `git clean`, `docker compose down -v`, `sudo`.
- **Z vprašanjem:** urejanje datotek iz razdelka zgoraj, `git push`, `docker compose …`, `curl`/`wget`.
- **Hook:** po vsakem urejanju datoteke `.py` ali `.js` se samodejno zažene `ruff check --fix` oziroma `eslint --fix`
  na tej datoteki; preostale napake dobiš nazaj kot povratno informacijo in jih popravi.
- **Način dovoljenj:** `defaultMode: default` (v Claude Code prikazan kot »manual mode«) – agent za vse, kar ni na
  seznamu `allow`, vpraša uporabnika; samodejni način je izklopljen.

## MCP

`.mcp.json` vsebuje dva strežnika; žetona in gesla v datoteki ni, prebereta se iz okoljskih spremenljivk:

- **github** – oddaljeni strežnik GitHub MCP (`GITHUB_PERSONAL_ACCESS_TOKEN`). Uporabljaj ga za issueje, pull requeste
  in stanje cevovoda. Repozitorij je `barbulovics1/kockitsa`, osnovna veja za PR je vedno `main` v tem repozitoriju
  (ne `MikiTsa/kockitsa`).
- **kockitsa** – lasten strežnik iz `mcp-server/` (`KOCKITSA_URL`, `KOCKITSA_AGENT_EMAIL`, `KOCKITSA_AGENT_PASSWORD`).
  Z njim uporabljaš aplikacijo kot prodajalec »Agent«: iskanje oglasov in kompletov, oddaja in umik oglasa. Pred uporabo
  mora teči backend. Za preverjanje delovanja aplikacije uporabi ta strežnik, ne neposrednih poizvedb v bazo.