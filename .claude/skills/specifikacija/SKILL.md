---
name: specifikacija
description: Uporabi, ko uporabnik prosi za razvoj nove funkcionalnosti po specifikacijskem toku ali omeni docs/specs, spec.md, plan.md ali tasks.md. Iz spec.md pripravi tehnični načrt (plan.md), ga razdeli na naloge (tasks.md) in nato implementira nalogo za nalogo.
---

# Specifikacijski tok: spec → plan → tasks → implementacija

Vsaka funkcionalnost ima mapo `docs/specs/<NNN>-<ime>/` (npr. `001-umik-oglasa`).
`spec.md` napiše uporabnik in ga **ne spreminjaj**. Če je nejasen ali si nasprotuje, vprašaj.

## Faza 1 – plan.md

1. Preberi `spec.md`, `AGENTS.md` in dokumentacijo, ki jo AGENTS.md našteje za to vrsto spremembe.
2. Preglej kodo, ki se je sprememba dotakne (`backend/main.py`, strani v `frontend/`, `tests/`).
3. Napiši `plan.md` po predlogi `predloge/plan.md` (v tej mapi skilla). Vsak sprejemni kriterij iz spec.md
   mora biti pokrit v razdelku »Sledljivost«.
4. **Ustavi se.** Uporabniku povzemi načrt in počakaj, da ga pregleda in potrdi. Ne piši kode pred potrditvijo.

## Faza 2 – tasks.md

1. Po potrjenem načrtu napiši `tasks.md` po predlogi `predloge/tasks.md`.
2. Naloge so majhne (ena datoteka ali en vidik), v vrstnem redu izvedbe, vsaka s kriterijem »končano, ko«.
3. Naloge, ki zahtevajo spremembo zaščitene datoteke (AGENTS.md), označi z **[potrditev]**.

## Faza 3 – implementacija

Za vsako nalogo po vrsti:

1. Implementiraj (za končne točke uporabi skill `nova-api-tocka`, za teste `pisanje-testov`).
2. Pri nalogi **[potrditev]** pokaži spremembo in počakaj na potrditev.
3. Poženi teste, ki se nanašajo na nalogo; ko so zeleni, nalogo v `tasks.md` označi z `[x]`.
4. Po vsaki zaključeni nalogi kratek commit (`feat: …`, `test: …`). Če sta dve nalogi v isti datoteki narejeni
   skupaj, ju commitaj skupaj z enim commitom in obe označi z `[x]`. Sprememb ene datoteke ne deli umetno na več
   commitov z ukazoma `git hash-object` in `git update-index`.

Na koncu poženi celoten nabor (`ruff check . && npm run lint && pytest && npm test`) in uporabniku povzemi,
kaj je narejeno in kaj mora preveriti ročno.

## Faza 4 – pull request

PR odpri prek GitHub MCP v `barbulovics1/kockitsa` (osnova `main`) samo, če uporabnik to izrecno zahteva.
V opis vključi povezavo na spec.md in seznam pokritih sprejemnih kriterijev.