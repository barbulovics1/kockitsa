---
name: pisanje-testov
description: Uporabi, ko pišeš ali popravljaš teste – pytest za backend (tests/test_*.py) ali Vitest za frontend (tests/frontend/*.test.js). Opisuje fiksture, poimenovanje, kaj mora test pokriti in kako ga zagnati.
---

# Pisanje testov

## Backend (pytest)

**Kje:** po področjih – `tests/test_oglasi.py` (oglasi in statusi), `tests/test_uporabniki.py`
(registracija, prijava, vloge), `tests/test_iskanja.py` (iskanja). Novo datoteko ustvari samo za novo področje.

**Baza:** fikstura `baza` v `conftest.py` (autouse) pred vsakim testom pobriše tabele, ustvari shemo iz
`db/schema.sql` in vstavi komplet `id=1` (`10497-1 Galaxy Explorer`) in `id=2`. Testi so zato neodvisni;
ne zanašaj se na vrstni red.

**Fiksture** (vsaka je `TestClient` s prijavljenim uporabnikom):

| Fikstura | Kaj vrne |
|---|---|
| `prodajalec` | prijavljen prodajalec `prodajalec@test.si` |
| `kupec` | prijavljen kupec `kupec@test.si` |
| `admin` | prijavljen administrator |
| `objavljen_oglas` | `id` oglasa prodajalca za komplet 1 po 50 €, že odobren |
| `nov_uporabnik(ime, vloga)` | funkcija za dodatnega uporabnika (npr. drugi prodajalec) |

Oglas v pregledu: `prodajalec.post("/listings", json={"set_id": 1, "condition": "new", "price": "50"}).json()["id"]`.

**Poimenovanje:** `test_<kaj_se_zgodi>` v slovenščini, brez šumnikov v imenu funkcije, npr.
`test_zavrnjenega_oglasa_ni_mogoce_odobriti`. Spremenljivke v testih so slovenske (`odgovor`, `oglas`, `moji`).

**Kaj pokriti** za vsako končno točko oziroma pravilo:

1. uspeh – statusna koda in učinek, viden prek drugega klica API (npr. `GET /my/listings`, `GET /listings`),
2. napačna vloga → 403,
3. tuj vir (oglas drugega prodajalca) → 409 ali 403, kot zahteva spec,
4. vsak nedovoljen izvorni status → 409,
5. neveljavni podatki → 422 (če točka sprejme telo).

En test preverja eno pravilo. Učinek preverjaj prek API, ne z neposrednim branjem baze.

```python
def test_<pravilo>(prodajalec, objavljen_oglas):
    odgovor = prodajalec.post(f"/listings/{objavljen_oglas}/<dejanje>")
    assert odgovor.status_code == 200
    assert prodajalec.get("/my/listings").json()[0]["status"] == "<nov_status>"
```

**Uvozi:** dodatnega uporabnika ustvari s `from conftest import nov_uporabnik`, neprijavljenega odjemalca s
`TestClient(app)` (`from fastapi.testclient import TestClient`, `from backend.main import app`). Uvoze dodaj v istem
urejanju kot kodo, ki jih uporablja – hook z `ruff --fix` sicer neuporabljene uvoze takoj odstrani.

**Zagon:** `pytest` ali en test `pytest tests/test_oglasi.py -k umik`. Potrebna je testna baza
(glej AGENTS.md). Če `pytest` javi napako povezave, baza ne teče – reci uporabniku, naj zažene `docker compose up -d`.

## Frontend (Vitest)

**Kje:** `tests/frontend/*.test.js`, okolje jsdom. Testi za `frontend/app.js` (glava, meni, prevodi) so v `app.test.js`,
testi posamezne strani pa v `tests/frontend/<stran>.test.js` (npr. `moji-oglasi.test.js`).

Pomožna funkcija `naloziStran(odgovori, { stran, vloge, prijava })` v `app.test.js` uvozi samo `app.js` in naloži
glavo strani z lažnimi odgovori backenda: `{ "/me": [200, { name: "Miha", role: "seller" }] }`. Neznan URL vrne 404.

**Koda strani** (`<script>` na dnu datoteke HTML) se testira s splošno funkcijo `naloziStran(stran, odgovori)` iz
`tests/frontend/stran.js`. Ta naloži `frontend/<stran>`, zamenja `fetch` z `vi.fn()` in vse skripte strani
(`app.js` in vgrajeni skript) izvede skupaj prek `new Function`, tako da vidijo iste funkcije kot v brskalniku.
Ključ odgovora je `"METODA url"` ali samo `url`, npr. `"POST /listings/7/withdraw": [200, null]`. Funkcija vrne lažni
`fetch` za preverjanje poslanih zahtevkov. Počakaj na izris z `vi.waitFor(…)`, `confirm` in podobne globale nadomesti
z `vi.stubGlobal(…)` in jih po testu povrni z `vi.unstubAllGlobals()`.

```js
import { naloziStran } from "./stran.js";

const fetch = naloziStran("moji-oglasi.html", { "/me": [200, { name: "Miha", role: "seller" }], "/my/listings": [200, []] });
await vi.waitFor(() => expect(document.querySelector("#mine tr")).not.toBeNull());
```

Imena testov so slovenski stavki: `test("prodajalec vidi svoj meni ter ime in vlogo", …)`.
Teste združuj z `describe("<področje>", …)`.

**Zagon:** `npm test`. Pred commitom še `npm run lint`.