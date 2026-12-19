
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

## Implementirani mjesečni trend prihoda

Model `monthly_revenue_trend` daje jedan red po kalendarskom mjesecu iz
dimenzije datuma, uključujući mjesece bez završenih narudžbi. Prihod i broj
narudžbi računaju se samo za završene (`completed`) narudžbe. Broj narudžbi
broji različite ID-jeve, ne stavke.

| Pokazatelj | Definicija |
| --- | --- |
| Mjesečni prihod | Zbir realizovanog neto prihoda završenih narudžbi u BAM |
| Broj narudžbi | Broj različitih završenih narudžbi u mjesecu |
| Prihod prethodnog mjeseca | Prihod neposredno prethodnog kalendarskog mjeseca |
| Promjena prihoda (%) | `(prihod tekućeg mjeseca - prihod prethodnog mjeseca) / prihod prethodnog mjeseca * 100` |

Promjena prihoda je `NULL` za prvi mjesec perioda i kada je prihod prethodnog
mjeseca nula, jer u tim slučajevima procentualna promjena nije definisana.
Mjeseci bez prodaje ostaju u rezultatu s prihodom i brojem narudžbi nula.

## Implementirani KPI model performansi proizvoda

Model `product_performance_kpis` sadrži jedan red po proizvodu i omogućava
analizu prodaje po proizvodima i kategorijama, kao i rangiranje najprodavanijih
artikala. Pokazatelji prodaje računaju se na osnovu završenih (`completed`)
narudžbi i realizovanog prihoda.

| Pokazatelj | Definicija |
| --- | --- |
| Ukupna prodana količina | Zbir prodanih količina proizvoda iz završenih narudžbi |
| Ukupan prihod proizvoda | Zbir realizovanog prihoda proizvoda u BAM |
| Broj završenih narudžbi | Broj različitih završenih narudžbi koje sadrže proizvod |
| Ukupna prodana količina kategorije | Zbir prodanih količina svih proizvoda unutar kategorije |
| Ukupan prihod kategorije | Zbir realizovanog prihoda svih proizvoda unutar kategorije |
| Rang proizvoda po količini | Rang proizvoda prema ukupnoj prodanoj količini |
| Rang proizvoda po prihodu | Rang proizvoda prema ostvarenom prihodu |
| Rang proizvoda unutar kategorije | Rang proizvoda prema prodanoj količini unutar njegove kategorije |

Rangiranje se vrši pomoću SQL funkcije `RANK()`. Proizvodi s jednakim
vrijednostima dobijaju isti rang. Proizvodi bez prodaje ostaju u rezultatu
sa nulom za prodanu količinu, prihod i broj završenih narudžbi.

## Prodaja po kupcu

Model `customer_sales_kpis` prikazuje svakog kupca iz `dim_customers` jednom.
U obračun ulaze samo završene (`completed`) narudžbe. Kupci bez završenih
narudžbi imaju potrošnju i broj narudžbi jednake nuli.

| Pokazatelj | Definicija |
| --- | --- |
| `total_spent_amount` | Zbir iznosa svih stavki nakon popusta u BAM |
| `completed_order_count` | Broj različitih narudžbi, bez obzira na broj stavki |
| `customer_spending_rank` | Rang po ukupnoj potrošnji, od najveće prema najmanjoj |
| `customer_order_count_rank` | Rang po broju narudžbi, od najvećeg prema najmanjem |

Rangovi se računaju nezavisno. Funkcija `RANK()` dodjeljuje isti rang kupcima
s jednakom vrijednošću. Ako dva kupca dijele prvo mjesto, sljedeći je treći.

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
