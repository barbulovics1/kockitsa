# Naloge: Umik oglasa

Načrt: [plan.md](plan.md)

- [x] **T1** – Status `withdrawn` v omejitvi `CHECK` stolpca `listings.status`
  - Datoteke: `db/schema.sql` (potrjeno v »Odločitve po pregledu«, točka 1)
  - Končano, ko: `schema.sql` vsebuje `'withdrawn'` in obstoječi `pytest` je zelen.
- [x] **T2** – Posodobitev lokalne razvojne baze z `ALTER TABLE` iz plan.md
  - Datoteke: brez (ukaz `docker compose exec db psql -U kockitsa -d kockitsa -c "…"`; zahteva dovoljenje za `docker compose`)
  - Končano, ko: `\d listings` v razvojni bazi pokaže omejitev z `'withdrawn'`; obstoječi podatki ostanejo.
- [x] **T3** – Končna točka `POST /listings/{listing_id}/withdraw`
  - Datoteke: `backend/main.py` (skill `nova-api-tocka`)
  - Končano, ko: točka obstaja po vzoru `release` (vloga `seller`, `seller_id = %s`, `status IN ('pending', 'approved')`, `change()`) in `ruff check .` je uspešen.
- [ ] **T4** – Testi pytest za umik
  - Datoteke: `tests/test_oglasi.py`, `tests/test_iskanja.py` (skill `pisanje-testov`)
  - Končano, ko: sedem testov iz plan.md (SK-3, SK-4, SK-6, SK-7, SK-8) obstaja in `pytest` je zelen.
- [ ] **T5** – Status »umaknjen« na frontendu
  - Datoteke: `frontend/app.js` (`STATUSES`), `frontend/style.css` (`.withdrawn`)
  - Končano, ko: `badge("withdrawn")` prikaže »umaknjen« s sivo značko; `npm run lint` je uspešen.
- [ ] **T6** – Gumb »Umakni oglas« s potrditvenim oknom
  - Datoteke: `frontend/moji-oglasi.html`
  - Končano, ko: gumb je prikazan samo pri `pending` in `approved`, `confirm("Ali res želite umakniti oglas?")` pred zahtevkom, po uspehu toast »Oglas je umaknjen.« in ponovno nalaganje seznama.
- [ ] **T7** – Splošna pomožna funkcija za nalaganje strani v testih Vitest
  - Datoteke: nova datoteka v `tests/frontend/` (npr. `stran.js`)
  - Končano, ko: funkcija naloži poljubno `frontend/<stran>.html`, nadomesti `fetch` in izvede `app.js` ter vgrajeni skript strani prek `new Function`; obstoječi `npm test` ostane zelen.
- [ ] **T8** – Testi Vitest za stran »Moji oglasi«
  - Datoteke: `tests/frontend/moji-oglasi.test.js`
  - Končano, ko: štirje testi iz plan.md (SK-1, SK-2, SK-3, SK-5) uporabljajo pomožno funkcijo iz T7 in `npm test` je zelen.
- [ ] **T9** – Opis testiranja strani v skillu
  - Datoteke: `.claude/skills/pisanje-testov/SKILL.md`
  - Končano, ko: skill kratko opiše, kdaj in kako uporabiti pomožno funkcijo iz T7.
- [ ] **T10** – Posodobitev dokumentacije
  - Datoteke: `docs/02-funkcionalnosti-in-obseg.md`, `docs/03-podatkovni-model.md`, `docs/05-uporabniske-zgodbe.md` (US-16), `docs/adr/0009-pravila-delovnega-procesa-v-backendu.md`
  - Končano, ko: umik je povsod opisan kot status »umaknjen« iz »v pregledu« ali »objavljen«; diagram življenjskega cikla vsebuje nove prehode.
- [ ] **T11** – Pojasnilo statusnih kod v AGENTS.md **[potrditev]**
  - Datoteke: `AGENTS.md` (razdelek »Konvencije«, alineja »Statusne kode«)
  - Končano, ko: uporabnik potrdi prikazano besedilo (403 = napačna vloga ali lasten oglas pri rezervaciji; tuj ali neobstoječ oglas = 409, da odgovor ne razkrije obstoja oglasa) in je zapisano.

Po vsaki zaključeni nalogi kratek commit (`feat: …`, `test: …`, `docs: …`, `chore: …`).

## Končno preverjanje

- [ ] `ruff check . && npm run lint && pytest && npm test` je uspešen
- [ ] Vsi sprejemni kriteriji iz spec.md so v plan.md pokriti s testom ali ročnim preverjanjem
- [ ] Ročno preverjanje v brskalniku: umik oglasa v pregledu in objavljenega oglasa, preklic potrditvenega okna
