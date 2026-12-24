# Katalog prodajnih pokazatelja

Izvještaji prikazuju [dnevnu prodaju](#dnevna-prodaja), [mjesečni trend](#mjesečni-trend-prihoda),
[prodaju po proizvodu i kategoriji](#prodaja-po-proizvodu-i-kategoriji) i
[prodaju po kupcu](#prodaja-po-kupcu). [Pregled dbt modela](dbt-models.md)
opisuje kako podaci dolaze do svakog izvještaja.

## Zajednička pravila

- Prodaja se pripisuje datumu kreiranja narudžbe (`order_date`). Svi novčani
  iznosi su u BAM, količine u jedinicama proizvoda, a promjena prihoda u procentima.
- U prodaju ulaze stavke sa `order_status = 'completed'`. Stavke narudžbi
  `cancelled` i `pending` ostaju u `fct_sales` s realizovanim prihodom nula.
- Broj narudžbi je `COUNT(DISTINCT order_id)` u posmatranoj grupi završenih
  stavki. Jedna narudžba s više stavki broji se jednom unutar te grupe.
- Neto iznos uključuje popust na stavku. [Izvori](samples-data.md) ne sadrže
  povrate, porez ni dostavu, pa za njih nema dodatnih korekcija prihoda ili količine.

## Iznosi po stavci

[`int_sales_order_items`](../models/intermediate/int_sales_order_items.sql)
koristi prodajnu cijenu iz `order_items.unit_price`. [`fct_sales`](../models/marts/fct_sales.sql)
prenosi iznose za sve statuse pod sljedećim nazivima.

| Iznos | Kolona u `fct_sales` | Formula za jednu stavku |
| --- | --- | --- |
| Bruto iznos | `gross_revenue_amount` | `quantity * unit_price` |
| Popust | `discount_amount` | `COALESCE(items.discount_amount, 0.00)` za cijelu stavku |
| Neto iznos | `net_revenue_amount` | `gross_revenue_amount - discount_amount` |
| Realizovani prihod | `realized_revenue_amount` | `CASE WHEN order_status = 'completed' THEN net_revenue_amount ELSE 0 END` |
| Trošak nabavke | `cost_amount` | `NULL` za svaku stavku jer nedostaje nabavna cijena |

**Primjer iz uzorka.** Stavka `11` narudžbe `1007` ima dvije jedinice po
1.450,00 BAM i ukupni popust od 100,00 BAM. Njen realizovani prihod je
`2 × 1.450,00 − 100,00 = 2.800,00` BAM. Druga stavka dodaje 480,00 BAM, pa
narudžba donosi 3.280,00 BAM prihoda i povećava broj narudžbi za jedan.

## Dnevna prodaja

[`daily_sales_kpis`](../models/marts/daily_sales_kpis.sql) daje jedan red
po `date_key` iz `dim_date`. Formule se primjenjuju na stavke završenih
narudžbi za taj dan.

| Pokazatelj | Kolona | Formula |
| --- | --- | --- |
| Dnevni prihod | `daily_revenue_amount` | `SUM(realized_revenue_amount)` |
| Broj narudžbi | `completed_order_count` | `COUNT(DISTINCT order_id)` |
| Prosječna vrijednost narudžbe | `average_order_value_amount` | `ROUND(daily_revenue_amount / NULLIF(completed_order_count, 0), 2)` |
| Dnevna dobit | `daily_profit_amount` | `SUM(realized_revenue_amount - cost_amount)` ako su poznati troškovi svih završenih stavki |

Ako nedostaje trošak makar jedne završene stavke, dobit je `NULL`. To vrijedi
za svaki dan s prodajom u testnom skupu. Za dan bez prodaje rezultat zavisi
od toga postoji li uopće stavka u `fct_sales`.

| Datum iz uzorka | Sadržaj dana | Prihod (BAM) | Broj narudžbi | Prosjek (BAM) | Dobit (BAM) |
| --- | --- | ---: | ---: | ---: | ---: |
| 15. 1. 2025. | Dvije stavke iste završene narudžbe | 1.470,00 | 1 | 1.470,00 | `NULL` |
| 16. 1. 2025. | Bez stavki | 0,00 | 0 | `NULL` | `NULL` |
| 10. 4. 2025. | Samo otkazana narudžba | 0,00 | 0 | `NULL` | 0,00 |

Za dan bez stavki `LEFT JOIN` s kalendarom ostavlja dobit `NULL`.
[Jedinični test](../models/marts/_marts.yml) za taj slučaj očekuje `0.00`.

Za prosječnu vrijednost narudžbe kroz više dana podijelite ukupan prihod
perioda ukupnim brojem završenih narudžbi. Tako svaki dan doprinosi prosjeku
srazmjerno broju narudžbi.

## Mjesečni trend prihoda

[`monthly_revenue_trend`](../models/marts/monthly_revenue_trend.sql) grupiše
završene stavke po prvom danu kalendarskog mjeseca
(`month_start = DATE_TRUNC('month', full_date)::date`). Prije poređenja
popunjava mjesece bez prodaje nulama za prihod i broj narudžbi.

| Pokazatelj | Kolona | Formula |
| --- | --- | --- |
| Mjesečni prihod | `monthly_revenue_amount` | `SUM(realized_revenue_amount)` |
| Broj narudžbi | `completed_order_count` | `COUNT(DISTINCT order_id)` |
| Prihod prethodnog mjeseca | `previous_month_revenue_amount` | `LAG(monthly_revenue_amount) OVER (ORDER BY month_start)` |
| Promjena prihoda (%) | `revenue_change_percentage` | `ROUND((monthly_revenue_amount - previous_month_revenue_amount) / NULLIF(previous_month_revenue_amount, 0) * 100, 2)` |

Poređenje se odnosi na neposredno prethodni kalendarski mjesec. Prvi mjesec
ima `NULL` za prethodni prihod i promjenu. U martu 2025. prihod je 950,00 BAM,
a u aprilu 0,00 BAM, pa je promjena u aprilu −100,00 %. U maju je prihod
225,00 BAM, ali je promjena `NULL` jer je aprilska osnovica nula.

## Prodaja po proizvodu i kategoriji

[`product_performance_kpis`](../models/marts/product_performance_kpis.sql)
prikazuje po jedan red za svaki `product_key` iz `dim_products` kroz cijeli
period. Prikazuje i naziv, kategoriju, katalošku cijenu i oznaku aktivnosti.
Svi proizvodi ulaze u rangiranje, uključujući neaktivne i one bez prodaje.
Proizvod bez završene prodaje ima količinu, prihod i broj narudžbi nula.

| Pokazatelj | Kolona | Formula |
| --- | --- | --- |
| Prodana količina | `total_sold_quantity` | `SUM(CASE WHEN order_status = 'completed' THEN quantity ELSE 0 END)` |
| Prihod proizvoda | `total_revenue_amount` | `SUM(realized_revenue_amount)` |
| Broj narudžbi s proizvodom | `completed_order_count` | `COUNT(DISTINCT CASE WHEN order_status = 'completed' THEN order_id END)` |
| Prodana količina kategorije | `category_total_sold_quantity` | `SUM(total_sold_quantity) OVER (PARTITION BY category)` |
| Prihod kategorije | `category_total_revenue_amount` | `SUM(total_revenue_amount) OVER (PARTITION BY category)` |
| Rang po količini | `product_quantity_rank` | `RANK() OVER (ORDER BY total_sold_quantity DESC)` |
| Rang po prihodu | `product_revenue_rank` | `RANK() OVER (ORDER BY total_revenue_amount DESC)` |
| Rang po količini u kategoriji | `category_quantity_rank` | `RANK() OVER (PARTITION BY category ORDER BY total_sold_quantity DESC)` |

**Zbir kategorije se ponavlja na svakom njenom proizvodu.** Na primjer,
oba proizvoda u kategoriji `Electronics` prikazuju prihod kategorije od
6.030,00 BAM. Za izvještaj po kategoriji koristi `SUM(total_revenue_amount)`
ili `MAX(category_total_revenue_amount)` unutar svake kategorije. Isto pravilo
vrijedi za količine.

Narudžba s više proizvoda ulazi u broj narudžbi svakog od tih proizvoda.
Za broj narudžbi kategorije treba brojati različite `order_id` završenih
narudžbi nakon povezivanja `fct_sales` s `dim_products` po `product_key`.

## Prodaja po kupcu

[`customer_sales_kpis`](../models/marts/customer_sales_kpis.sql) prikazuje
po jedan red za svaki `customer_key` iz `dim_customers` kroz cijeli period.
U obračun ulaze samo završene narudžbe. Kupac bez takvih narudžbi ima
potrošnju i broj narudžbi nula i učestvuje u rangiranju.

| Pokazatelj | Kolona | Formula |
| --- | --- | --- |
| Ukupna potrošnja | `total_spent_amount` | `COALESCE(SUM(realized_revenue_amount), 0)` |
| Broj narudžbi | `completed_order_count` | `COUNT(DISTINCT order_id)` |
| Rang po potrošnji | `customer_spending_rank` | `RANK() OVER (ORDER BY total_spent_amount DESC)` |
| Rang po broju narudžbi | `customer_order_count_rank` | `RANK() OVER (ORDER BY completed_order_count DESC)` |

Svaki rang kupca i proizvoda računa se zasebno. Funkcija `RANK()` dodjeljuje
isti rang jednakim vrijednostima i preskače zauzeta mjesta. Kupci `2` i `5`
imaju po dvije završene narudžbe i dijele prvo mjesto po broju narudžbi.
Kupci s jednom narudžbom imaju rang 3. Po potrošnji je prvi kupac `2`
s 3.435,00 BAM.

## Provjera na testnim podacima

Nakon izgradnje modela nad [testnim CSV datotekama](samples-data.md) pokrenuti
upit u PostgreSQL-u. Ako je `DBT_SCHEMA` promijenjena, zamijeniti `dbt_dev`
imenom odgovarajuće sheme.

```sql
select
    count(*) as completed_item_count,
    count(distinct order_id) as completed_order_count,
    sum(quantity) as total_sold_quantity,
    sum(gross_revenue_amount) as gross_amount,
    sum(discount_amount) as discount_amount,
    sum(realized_revenue_amount) as revenue_amount,
    round(sum(realized_revenue_amount) / nullif(count(distinct order_id), 0), 2) as average_order_value
from dbt_dev.fct_sales
where order_status = 'completed';
```

Očekivani rezultat je **23 stavke, 11 narudžbi i 44 prodane jedinice**.
Bruto iznos od 8.905,00 BAM umanjen za 315,00 BAM popusta daje **8.590,00 BAM**
realizovanog prihoda. Prosječna vrijednost narudžbe je **780,91 BAM**.

Svaki red u sljedećoj tabeli predstavlja zasebnu provjeru istog prihoda.

| Model | Broj redova | Izraz koji treba dati 8.590,00 BAM |
| --- | ---: | --- |
| `daily_sales_kpis` | 730 | `SUM(daily_revenue_amount)` |
| `monthly_revenue_trend` | 24 | `SUM(monthly_revenue_amount)` |
| `product_performance_kpis` | 8 | `SUM(total_revenue_amount)` |
| `customer_sales_kpis` | 10 | `SUM(total_spent_amount)` |
