# dbt modeli prodaje

Projekt `sales_reporting` čita četiri [izvorne tabele](samples-data.md) u shemi
`public` i gradi SQL poglede u shemi iz `DBT_SCHEMA` (zadano `dbt_dev`).
Za analizu pojedinačne stavke koristi se `fct_sales`, a za gotove pokazatelje
jedan od [četiri izvještajna modela](#izvještaji).

## Priprema podataka

Svaki `stg_` model čita jednu tabelu preko `source('raw', ...)` i zadržava
po jedan red za svaki izvorni zapis. Modeli uklanjaju rubne razmake, pretvaraju
prazne vrijednosti u `NULL` i identifikatore u `integer`. Opisi svih kolona
nalaze se u [definicijama izvora](../models/staging/_sources.yml) i
[staging modela](../models/staging/_staging.yml).

| SQL model | Ulaz | Ključ reda | Ostale transformacije |
| --- | --- | --- | --- |
| [`stg_customers`](../models/staging/stg_customers.sql) | `raw.customers` | `customer_id` | Čisti ime, prezime, grad i državu. Pretvara `email` u mala slova i `created_at` u `date`. |
| [`stg_products`](../models/staging/stg_products.sql) | `raw.products` | `product_id` | Čisti naziv i kategoriju. Pretvara katalošku cijenu u `numeric(12, 2)` i `is_active` u `boolean`. |
| [`stg_orders`](../models/staging/stg_orders.sql) | `raw.orders` | `order_id` | Pretvara `order_date` u `date` i `status` u mala slova. Zadržava sve statuse. |
| [`stg_order_items`](../models/staging/stg_order_items.sql) | `raw.order_items` | `order_item_id` | Pretvara `quantity` u `integer`, a prodajnu cijenu i popust u `numeric(12, 2)`. |

## Povezivanje stavki

[`int_sales_order_items`](../models/intermediate/int_sales_order_items.sql)
polazi od `stg_order_items`. Tri spajanja tipa `LEFT JOIN` zadržavaju stavku
i kada povezani zapis nedostaje.

| Veza | Podaci koje model preuzima |
| --- | --- |
| `stg_order_items.order_id = stg_orders.order_id` | Datum, status narudžbe i identifikator kupca |
| `stg_orders.customer_id = stg_customers.customer_id` | Grad i država kupca |
| `stg_order_items.product_id = stg_products.product_id` | Naziv i kategorija proizvoda |

Model računa [iznose po stavci](kpis.md#iznosi-po-stavci) za svaki
`order_item_id`. Narudžba bez stavki nema red u ovom modelu i ne ulazi u
broj završenih narudžbi. Njen datum ipak može utjecati na raspon kalendara.

## Činjenice i dimenzije

[`fct_sales`](../models/marts/fct_sales.sql) čita `int_sales_order_items` i
zadržava jedan red po `order_item_id`. `order_id` povezuje stavke iste narudžbe.
Model prenosi status, količinu, prodajnu cijenu, popust i realizovani prihod.
Preimenuje `gross_amount` u `gross_revenue_amount` i `net_amount` u
`net_revenue_amount`. Trošak `cost_amount` je `NULL` jer izvor nema nabavnu cijenu.

Ključevi u `fct_sales` nastaju direktno iz podataka o stavci i narudžbi.
Za opisne podatke stavka se povezuje s odgovarajućom dimenzijom po istoimenom ključu.

| SQL model | Ulaz | Ključ u dimenziji i `fct_sales` | Šta predstavlja jedan red |
| --- | --- | --- | --- |
| [`dim_date`](../models/marts/dim_date.sql) | `stg_orders` | `date_key` iz datuma u formatu `YYYYMMDD` | Kalendarski dan s datumom `full_date`, danom u mjesecu, mjesecom, kvartalom i godinom. |
| [`dim_customers`](../models/marts/dim_customers.sql) | `stg_customers` | `customer_key = customer_id` | Kupac s imenom, prezimenom, adresom e-pošte, gradom, državom i datumom registracije. |
| [`dim_products`](../models/marts/dim_products.sql) | `stg_products` | `product_key = product_id` | Proizvod s nazivom, kategorijom, kataloškom cijenom i oznakom aktivnosti. |

`dim_date` koristi `generate_series` od 1. januara godine prve narudžbe do
31. decembra godine posljednje narudžbe, bez obzira na status. Za testni skup
to je 730 dana u 2025. i 2026. godini. Bez ijednog datuma narudžbe kalendar
je prazan.

[`sales_dashboard`](../models/marts/sales_dashboard.sql) spaja svaku stavku iz
`fct_sales` s datumom iz `dim_date` i kategorijom/nazivom proizvoda iz
`dim_products`. Za razliku od agregiranih KPI modela, zadržava detalj stavke i
omogućava zajedničko filtriranje grafikona po `full_date` i `category`.

## Izvještaji

Sva četiri modela čitaju `fct_sales`. Dimenzija određuje koji se redovi
pojavljuju u rezultatu čak i kada nema završene prodaje. Naziv modela vodi
na SQL, a posljednja kolona na definicije i formule pokazatelja.

| SQL model | Dimenzija | Jedan red po | Pokazatelji |
| --- | --- | --- | --- |
| [`daily_sales_kpis`](../models/marts/daily_sales_kpis.sql) | `dim_date` | Danu (`date_key`) | [Prihod, broj narudžbi, prosječna vrijednost i dobit](kpis.md#dnevna-prodaja) |
| [`monthly_revenue_trend`](../models/marts/monthly_revenue_trend.sql) | `dim_date` | Mjesecu (`month_start`) | [Prihod, broj narudžbi i promjena prema prethodnom mjesecu](kpis.md#mjesečni-trend-prihoda) |
| [`product_performance_kpis`](../models/marts/product_performance_kpis.sql) | `dim_products` | Proizvodu (`product_key`) | [Količine, prihodi, narudžbe, zbir po kategoriji i rangovi](kpis.md#prodaja-po-proizvodu-i-kategoriji) |
| [`customer_sales_kpis`](../models/marts/customer_sales_kpis.sql) | `dim_customers` | Kupcu (`customer_key`) | [Potrošnja, broj narudžbi i rangovi](kpis.md#prodaja-po-kupcu) |

Izvještaji po kupcu i proizvodu obuhvataju cijeli skup podataka. Za analizu
po periodu treba povezati `fct_sales` i `dim_date` po `date_key`, ograničiti
`full_date` na željeni period pa izračunati zbirove i rangove.

## Provjere podataka

- [Staging testovi](../models/staging/_staging.yml) provjeravaju jedinstvenost
  ključeva, obavezne vrijednosti i veze između narudžbi, kupaca, stavki i proizvoda.
  Za `discount_amount` postoji `not_null` test iako sljedeći sloj zamjenjuje `NULL` nulom.
- [Provjere iznosa](../models/intermediate/_intermediate.yml) obuhvataju veze
  stavki s izvornim modelima, obračun popusta i utjecaj statusa na prihod.
- [Provjere izvještajnih modela](../models/marts/_marts.yml) uključuju veze
  činjenica s dimenzijama, ključeve i obavezna polja. Jedinični testovi pokrivaju
  `fct_sales`, dnevni i mjesečni izvještaj te rangiranje kupaca.

Trenutni testovi ne provjeravaju skup dozvoljenih statusa, predznak cijene,
popusta i količine ni usklađenost ukupnog prihoda između sva četiri izvještaja.
Za ručnu provjeru dostupni su [kontrolni upit i očekivani rezultati](kpis.md#provjera-na-testnim-podacima).

Na PostgreSQL-u su poznata dva problema s jediničnim testovima. Dnevni test
očekuje nultu [dobit za dan bez stavki](kpis.md#dnevna-prodaja), a model
vraća `NULL`. Naziv mjesečnog testa premašuje ograničenje od 63 znaka za
naziv relacije. Samo provjere podataka mogu se pokrenuti naredbom
`dbt test --profiles-dir . --select test_type:data`.

## Generisanje dbt dokumentacije

Nakon [podešavanja dbt profila](../README.md#lokalni-dbt-core) i učitavanja
izvornih tabela pokrenuti naredbe iz korijena projekta u aktivnom virtualnom
okruženju.

```sh
dbt run --profiles-dir .
dbt docs generate --profiles-dir . --static
dbt docs serve --profiles-dir .
```

Prva naredba gradi poglede. Druga generiše katalog s opisima i vezama modela,
a treća pokreće lokalni pregled. Opcija `--static` dodatno kreira samostalnu
datoteku `target/static_index.html` koja se otvara u pregledniku bez servera.

Za provjeru YAML definicija bez veze s bazom koristi se `dbt parse --profiles-dir .`,
a za sve testove izgrađenih modela `dbt test --profiles-dir .`.
