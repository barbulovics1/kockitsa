## Pregled skladnosti PR #10: Filtriranje oglasov (spec 002)

**Specifikacija:** docs/specs/002-filtriranje-oglasov/ | **Pregledani ADR-ji:** 0001–0010 (relevantni: 0001, 0002, 0003, 0004, 0005, 0009)

### Povzetek

PR je združen (7. 12. 2026, `7b0a76f` → `main`) in je skladen s specifikacijo. Vseh 8 sprejemnih kriterijev je izpolnjenih, vsak ima vsaj en avtomatski test. Vseh 8 nalog v `tasks.md` je odkljukanih, končno preverjanje tudi. Odstopanj od ADR-jev nisem našel. Pri dveh točkah je ocena »Ni mogoče presoditi«, ker ju je mogoče preveriti samo ročno.

### Zahteve iz specifikacije

| Oznaka | Zahteva | Ocena | Dokaz |
|---|---|---|---|
| Z1 (SK-1) | Obrazec nad seznamom: tema, stanje (vsa/zapečaten/nov/rabljen), najnižja in najvišja cena, gumba »Filtriraj« in »Počisti filtre« | Skladno | `frontend/index.html:15-35`; Vitest `obrazec s filtri je nad seznamom` |
| Z2 (SK-2) | V izbiri tem so samo teme objavljenih oglasov, po abecedi, in »Vse teme« | Skladno | `backend/main.py:175-185` (`DISTINCT … WHERE l.status = 'approved' ORDER BY s.theme`), `frontend/index.html:69-79`; pytest `test_teme_samo_objavljenih_oglasov_po_abecedi`, Vitest `izbira teme ponuja …` |
| Z3 (SK-3) | Upoštevajo se vsi izpolnjeni filtri hkrati, prazni filtri seznama ne omejujejo, meji cene sta vključni | Skladno | `backend/main.py:157`, `:166-169` (`>=`, `<=`), `frontend/index.html:104` (prazna polja se izločijo); pytest `test_filter_po_temi`, `…_po_stanju`, `test_meji_cene_sta_vkljucni`, `test_vsi_filtri_hkrati`, `test_prazen_filter_ne_omejuje_seznama`; Vitest `filtriraj pošlje samo izpolnjene filtre` |
| Z4 (SK-4) | Če noben oglas ne ustreza, se prikaže »Noben oglas ne ustreza izbranim filtrom.« | Skladno | `frontend/index.html:132`; Vitest `prazen rezultat prikaže sporočilo`, pytest `test_noben_oglas_ne_ustreza_filtrom` |
| Z5 (SK-5) | »Počisti filtre« izprazni polja in znova prikaže vse oglase | Skladno | `frontend/index.html:108-112`; Vitest `počisti filtre izprazni polja …` |
| Z6 (SK-6) | Cena mora biti > 0. Če je najnižja višja od najvišje, se seznam ne filtrira in prikaže se sporočilo | Skladno | `frontend/index.html:85-106` (`filterError`, brez klica API); Vitest `najnižja cena višja od najvišje …`, `cena nič ni dovoljena` |
| Z7 (SK-7) | Filtrira backend prek obstoječe končne točke in zavrne neveljavne vrednosti | Skladno | `backend/main.py:148-172` (`Literal`, `Query(gt=0)`, ročni 422 v vrstici 156); pytest `test_neveljavni_filtri_so_zavrnjeni` (5 primerov), `test_najnizja_cena_visja_od_najvisje_je_zavrnjena`. Filtre uporablja tudi MCP (`mcp-server/server.py:87`, `:104-106`). |
| Z8 (SK-8) | Filtrirani seznam vsebuje samo objavljene oglase, »Rezerviraj« deluje enako | Skladno | `backend/main.py:165`, `frontend/index.html:59-65` (`reserve()` → `load()` z enakimi `filters`); pytest `test_filtrirani_seznam_vsebuje_samo_objavljene_oglase`, `test_rezervacija_filtriranega_oglasa`; Vitest `rezervacija ohrani filtre` |

Izven obsega: PR ne dodaja razvrščanja, iskanja po imenu, ohranjanja filtrov v URL-ju ali izbire več tem hkrati. S specifikacijo je to skladno.

### Skladnost z ADR-ji

| ADR | Ocena | Dokaz |
|---|---|---|
| 0001 Ločen frontend/backend z REST | Skladno | Frontend kliče samo `GET /listings?…` in `GET /listings/themes` prek `api()` |
| 0002 Frontend brez ogrodja | Skladno | Čisti DOM z `el()`, `toast()`, `URLSearchParams`, brez knjižnic; slog `.filters` je v `style.css:47-49` |
| 0003 FastAPI | Skladno | Validacijo opravita FastAPI in Pydantic (`Literal`, `Query(gt=0, max_digits, decimal_places)`), `backend/main.py:149-154` |
| 0004 SQL brez ORM | Skladno | En statičen SQL s parametri `%s` in vzorcem `(%s::text IS NULL OR …)`, brez f-stringov, razdeljen po vrsticah, `backend/main.py:159-171` |
| 0005/0006 PostgreSQL, shema v `db/` | Skladno (ni sprememb) | `db/schema.sql` ni spremenjen. Stolpci `theme`, `condition`, `price` že obstajajo (`schema.sql:13,23,24`). |
| 0007/0008 Seja, ena vloga | Ne velja | Točki sta javni kot doslej. Gumb »Rezerviraj« se še vedno prikaže samo kupcu (`index.html:130`). |
| 0009 Pravila v backendu | Skladno | Backend preveri vse vrednosti in razmerje cen tudi sam, frontend validacijo samo ponovi |
| 0010 Brickset | Ne velja | — |

### Odstopanja

Ni odstopanj.

Ena manjša opomba, ki ni odstopanje: če uporabnik vpiše ceno z več kot dvema decimalkama (npr. `12.345`), je frontend ne zavrne. Backend vrne 422 s seznamom napak Pydantic, zato uporabnik vidi samo splošno sporočilo »Filtri niso veljavni.« (`index.html:121`). Specifikacija decimalk ne omenja. Za natančnejše sporočilo lahko `filterError` preveri še `/^\d+(\.\d{1,2})?$/`.

### Ni mogoče presoditi

- **Videz in prelom obrazca na ozkem zaslonu (SK-1, T4).** Gre za vizualno lastnost CSS (`flex-wrap`), ki jo je treba preveriti ročno. Avtor v PR navaja, da je delovanje ročno preveril v brskalniku.
- **Abecedni vrstni red tem s šumniki ali z različno velikimi začetnicami (SK-2).** `ORDER BY s.theme` je odvisen od kolacije baze. Test pokriva samo `Creator` in `Icons`, zato se primer, kot je »Šport« proti »Star Wars«, ne da presoditi brez podatkov iz produkcijske baze (Neon).

Opomba: slika `docs/wireframes/WF-01-objavljeni-oglasi.png` filtrov ne prikazuje. To je bila potrjena odločitev avtorja pri pregledu načrta (odločitev 4), zato tega ne štejem za odstopanje.
