# Testni skup podataka o prodaji

U direktoriju [data/samples](../data/samples/) nalaze se četiri sintetičke CSV
datoteke. Kupci, proizvodi i narudžbe su izmišljeni. Uzorak služi za razvoj
[dbt modela](dbt-models.md) i [provjeru izračuna KPI-jeva](kpis.md#provjera-na-testnim-podacima).

## Od datoteke do izvora

Prije pokretanja modela podatke treba učitati u postojeću PostgreSQL bazu.
dbt čita tabele u shemi `public` preko [izvora `raw`](../models/staging/_sources.yml).
Imena kolona u tabelama odgovaraju zaglavljima CSV datoteka.

| Datoteka | Tabela | Šta predstavlja jedan red | Ključ | Broj redova |
| --- | --- | --- | --- | ---: |
| [customers.csv](../data/samples/customers.csv) | `public.customers` | Kupac | `customer_id` | 10 |
| [products.csv](../data/samples/products.csv) | `public.products` | Proizvod u katalogu | `product_id` | 8 |
| [orders.csv](../data/samples/orders.csv) | `public.orders` | Narudžba jednog kupca | `order_id` | 15 |
| [order-items.csv](../data/samples/order-items.csv) | `public.order_items` | Stavka narudžbe za jedan proizvod | `order_item_id` | 30 |

Datoteke koriste UTF-8, zarez kao separator polja, tačku kao decimalni
separator i datume u formatu `YYYY-MM-DD`. Svi iznosi su u konvertibilnim
markama (BAM). Narudžbe u uzorku obuhvataju period od 15. 1. 2025. do 11. 9. 2026.

## Kolone i veze

### Kupci

`customer_id` identificira kupca. `first_name` i `last_name` su ime i prezime,
`email` je adresa e-pošte, a `city` i `country` su grad i država kupca.
`created_at` je datum registracije. Jedan kupac može imati više narudžbi.

### Proizvodi

`product_id` identificira proizvod. `product_name` je naziv, `category` je
kategorija, a `is_active` označava aktivnost proizvoda u katalogu.
`unit_price` je kataloška cijena. Za obračun prodaje koristi se cijena
zabilježena na stavci narudžbe, pa promjena kataloške cijene ne mijenja prihod.

### Narudžbe

`order_id` identificira narudžbu. `customer_id` je veza s `customers.customer_id`.
Datum kreiranja `order_date` određuje dan i mjesec prodaje. Status `status`
vrijedi za sve stavke iste narudžbe.

| Status | Značenje | Narudžbe | Stavke | Ulazi u ostvarenu prodaju |
| --- | --- | ---: | ---: | --- |
| `completed` | Završena | 11 | 23 | Da |
| `cancelled` | Otkazana | 2 | 3 | Ne |
| `pending` | Na čekanju | 2 | 4 | Ne |

### Stavke narudžbi

`order_item_id` identificira stavku. `order_id` je veza s `orders.order_id`,
a `product_id` s `products.product_id`. Narudžba može imati više stavki,
a isti proizvod se može pojaviti u više narudžbi.

- `quantity` je broj naručenih jedinica.
- `unit_price` je cijena jedne jedinice u trenutku kupovine, prije popusta.
- `discount_amount` je novčani popust na cijelu stavku. Oduzima se jednom,
  bez obzira na količinu. Za stavku bez popusta upisuje se `0.00`.

Tako narudžba `1001` ima dvije stavke i tri jedinice proizvoda. U dnevnom
izvještaju računa se kao jedna narudžba.

## Kvalitet i ograničenja

Ključevi moraju biti jedinstveni i popunjeni, a reference na kupca, proizvod i
narudžbu moraju postojati. Očekuju se pozitivne količine i nenegativne cijene
i popusti. [Pregled dbt provjera](dbt-models.md#provjere-podataka) navodi
koja pravila projekt automatski provjerava.

Uzorak nema podatke o nabavnoj cijeni, povratima, porezu ili dostavi.
Zato se iz njega može izračunati prihod nakon popusta, dok dobit za dane
s prodajom ostaje nepoznata.
