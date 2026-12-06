# 001 – Umik oglasa

## Uporabniška zgodba

> **Kot** prodajalec **želim** umakniti svoj oglas, ki še čaka na pregled ali je že objavljen, **da** ga ne ponujam več, kadar sem komplet prodal drugje ali si premislil.

- **Uporabniška vloga:** prodajalec
- **Povezana funkcionalnost:** 2 – Oddaja oglasa v pregled

## Sprejemni kriteriji

1. **SK-1** Na seznamu »Moji oglasi« je gumb »Umakni oglas« prikazan samo pri oglasih s statusom »v pregledu« ali »objavljen«.
2. **SK-2** Pred umikom se prikaže potrditveno okno »Ali res želite umakniti oglas?«; če prodajalec ne potrdi, se nič ne spremeni.
3. **SK-3** Po umiku dobi oglas nov status »umaknjen« in prikaže se sporočilo »Oglas je umaknjen.«
4. **SK-4** Umaknjen oglas ni prikazan na seznamu objavljenih oglasov, med oglasi v pregledu pri administratorju in med ujemajočimi oglasi kupčevih iskanj.
5. **SK-5** Prodajalec umaknjen oglas še vedno vidi na seznamu »Moji oglasi« s statusom »umaknjen«, brez gumbov za dejanja.
6. **SK-6** Umika ni mogoče razveljaviti; umaknjenega oglasa ni mogoče odobriti, rezervirati ali znova umakniti – tak zahtevek backend zavrne.
7. **SK-7** Oglasa s statusom »rezerviran«, »prodan« ali »zavrnjen« ni mogoče umakniti; backend zahtevek zavrne s sporočilom »Oglas ne obstaja ali dejanje ni dovoljeno«. Rezerviran oglas mora prodajalec najprej sprostiti.
8. **SK-8** Oglas lahko umakne samo prodajalec, ki ga je oddal; zahtevek drugega prodajalca, kupca ali administratorja backend zavrne.

## Izven obsega

- Ponovna objava umaknjenega oglasa (prodajalec odda nov oglas).
- Brisanje oglasa iz podatkovne baze.
- Obvestilo kupcem ali administratorju o umiku.

## Opombe

- Nov status zahteva spremembo omejitve `CHECK` v `db/schema.sql` (zaščitena datoteka) in po združitvi ročno spremembo produkcijske baze na Neonu.