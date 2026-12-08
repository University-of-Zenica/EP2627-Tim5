# Katalog prodajnih pokazatelja

## Implementirani dnevni KPI model

Model `daily_sales_kpis` sadrži jedan red za svaki datum iz dimenzije datuma,
uključujući dane bez prodaje. Prihod i prosječna vrijednost izračunavaju se
samo za završene (`completed`) narudžbe. Narudžbe se broje različitim ID-jevima,
tako da više stavki iste narudžbe ne uvećava broj.

| Pokazatelj | Definicija |
| --- | --- |
| Dnevni prihod | Zbir realizovanog neto prihoda završenih narudžbi |
| Broj narudžbi | Broj različitih završenih narudžbi |
| Prosječna vrijednost narudžbe | Dnevni prihod / broj završenih narudžbi; `NULL` ako ih nema |
| Dnevna dobit | Dnevni prihod umanjen za trošak; `NULL` dok trošak nabavke nije dostupan |

Otkazane narudžbe ne ulaze u KPI prihod niti broj. Dani bez završenih narudžbi
imaju prihod i dobit nula, broj narudžbi nula i prosječnu vrijednost `NULL`.
Izvorni podaci ne sadrže nabavnu cijenu, pa dobit ostaje `NULL` za dan s
prodajom dok trošak ne bude dostupan.

## Planirani pokazatelji

Ostali pokazatelji su prijedlog za dogovor tima; nazivi i pravila zavise o
odabranom izvoru podataka.

## Predložene definicije

| Pokazatelj | Početna definicija |
| --- | --- |
| Neto prihod od prodaje | Zbroj iznosa prodajnih stavki nakon popusta i povrata, bez poreza i dostave |
| Broj realiziranih narudžbi | Broj različitih identifikatora realiziranih narudžbi; otkazane se isključuju |
| Neto prodana količina | Prodana količina umanjena za vraćenu količinu |
| Prosječna vrijednost narudžbe | Neto prihod pripisan uključenim narudžbama / broj tih narudžbi |
| Promjena prihoda (%) | `(prihod tekućeg perioda - prihod prethodnog perioda) / prihod prethodnog perioda * 100` |

Kod dijeljenja nulom ili nedostajućeg usporednog perioda prikazati `NULL`
odnosno „nije primjenjivo”. Narudžbe brojati zasebno od njihovih stavki kako
spajanje tablica ne bi višestruko uvećalo broj narudžbi.

## Odluke prije implementacije

- Potvrditi granularnost izvora: narudžba, stavka narudžbe ili transakcija.
- Odrediti statuse koji znače realiziranu prodaju.
- Dogovoriti datum pripisivanja prihoda i povrata te tretman djelomičnih povrata.
- Za prosječnu vrijednost narudžbe uskladiti skup narudžbi u brojniku i nazivniku;
  odrediti uključuju li se potpuno vraćene narudžbe.
- Potvrditi jesu li iznosi već umanjeni za popuste, povrate ili poreze.
- Odrediti valutu izvještavanja i konverziju ako postoji više valuta.
- Dogovoriti vremensku zonu i usporedbu potpunih ili djelomičnih perioda.
- Potvrditi dostupne dimenzije: datum, proizvod, kategorija, kupac i regija.

## Planirane provjere podataka

- Jedinstvenost ključa prodajne stavke i obavezne vrijednosti ključeva.
- Veze prodaje s dimenzijama proizvoda, kupca i datuma.
- Dopušteni statusi narudžbi i ispravno evidentirani povrati.
- Usklađenost agregiranih iznosa s izvornim podacima.
