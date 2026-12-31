# Konfiguracija Superset datasetova i metrika

## 1. Svrha

Apache Superset koristi pripremljene dbt SQL modele iz PostgreSQL sheme `dbt_dev` za analizu prodajnih pokazatelja.

Konfiguracija datasetova i metrika automatizovana je pomoću Superset REST API-ja i Python skripte `superset/configure_sales_datasets.py`.

## 2. Konfigurisani datasetovi

| Dataset | Namjena |
|---|---|
| `daily_sales_kpis` | Analiza dnevne prodaje |
| `monthly_revenue_trend` | Analiza mjesečnog trenda prihoda |
| `product_performance_kpis` | Analiza prodaje proizvoda |
| `customer_sales_kpis` | Analiza prodaje po kupcima |
| `sales_dashboard` | Detaljne stavke prodaje za vremenski trend i filter kategorije |

Svi datasetovi koriste PostgreSQL konekciju `Sales Reporting PostgreSQL`.

## 3. Konfigurisane metrike

### 3.1. Dnevna prodaja

| Metrika | SQL izraz |
|---|---|
| `daily_revenue` | `SUM(daily_revenue_amount)` |
| `completed_orders` | `SUM(completed_order_count)` |
| `average_order_value` | `SUM(daily_revenue_amount) / NULLIF(SUM(completed_order_count), 0)` |
| `daily_profit` | `CASE WHEN COUNT(daily_profit_amount) = COUNT(*) THEN SUM(daily_profit_amount) ELSE NULL END` |

### 3.2. Mjesečni trend prihoda

| Metrika | SQL izraz |
|---|---|
| `monthly_revenue` | `SUM(monthly_revenue_amount)` |
| `completed_orders` | `SUM(completed_order_count)` |
| `average_monthly_revenue` | `AVG(monthly_revenue_amount)` |

Vremenska kolona datasetova je `month_start`.

### 3.3. Prodaja proizvoda

| Metrika | SQL izraz |
|---|---|
| `product_revenue` | `SUM(total_revenue_amount)` |
| `sold_quantity` | `SUM(total_sold_quantity)` |
| `product_orders` | `SUM(completed_order_count)` |

### 3.4. Prodaja kupaca

| Metrika | SQL izraz |
|---|---|
| `customer_revenue` | `SUM(total_spent_amount)` |
| `customer_orders` | `SUM(completed_order_count)` |
| `average_customer_spending` | `AVG(total_spent_amount)` |

### 3.5. Interaktivni dashboard

Dashboard **Sales Overview** koristi dataset `sales_dashboard`. Svaki red
predstavlja jednu stavku narudžbe. Filteri **Date range** i **Product category**
ograničavaju stavke po datumu `full_date` i kategoriji `category` prije obračuna
svih pokazatelja. Mogu se koristiti zasebno ili zajedno.

| KPI kartica | Metrika | Obračun za odabrane stavke |
| --- | --- | --- |
| Total Revenue | `dashboard_revenue` | Zbir realizovanog prihoda nakon popusta u BAM |
| Completed Orders | `dashboard_completed_orders` | Broj različitih `order_id` sa statusom `completed` |
| Average Order Value | `dashboard_average_order_value` | Realizovani prihod podijeljen brojem završenih narudžbi |
| Units Sold | `dashboard_sold_quantity` | Zbir količina iz završenih narudžbi |

Prosjek se računa za cijeli odabrani period. Narudžba s više odabranih stavki
broji se jednom. Ako je odabrana samo jedna kategorija, u prihod ulaze samo
stavke iz te kategorije. Bez završenih narudžbi prosjek je `NULL`.

**Monthly Revenue**, **Monthly Completed Orders** i **Monthly Average Order Value**
grupišu iste metrike po kalendarskim mjesecima. **Sales Revenue** prikazuje
dnevni prihod. Između prvog i posljednjeg datuma sa stavkama, prazni periodi
imaju nulu za prihod i broj narudžbi, a linija prosjeka se prekida.
**Revenue by Category** i **Top Products by Revenue** prikazuju prihod
po kategoriji i do deset proizvoda s najvećim prihodom.

![Sales Overview s testnim podacima bez filtera](sales-overview.png)

## 4. Automatska konfiguracija

Docker servis `superset-configure` izvršava tri skripte redom.

1. `configure_reporting_database.py` — konfiguracija konekcije prema PostgreSQL bazi.
2. `configure_sales_datasets.py` — kreiranje i konfiguracija prodajnih datasetova i metrika.
3. `configure_sales_dashboard.py` — kreiranje i ažuriranje grafikona, filtera i dashboarda.

Pri ponovnom pokretanju servis ažurira postojeće grafikone prema nazivu i
datasetu te ponovo postavlja raspored i filtere dashboarda.

Prije pokretanja treba izgraditi dbt modele u `DBT_SCHEMA`, uključujući
`sales_dashboard`. Dashboard se otvara u Supersetu pod **Dashboards → Sales Overview**.

## 5. Testiranje

Lokalne provjere izračuna, rasporeda i filtera koriste standardnu Python biblioteku.

```sh
python -m unittest discover -s tests -v
```

Za provjeru u Supersetu učitati [testne podatke](samples-data.md), izgraditi
modele i pokrenuti konfiguracijski servis iz korijena projekta.

```bash
dbt run --profiles-dir .
docker compose up --build superset-configure
```

Otvoriti [Sales Overview](http://localhost:8088/superset/dashboard/sales-overview/).
Nakon svake promjene odabrati **Apply filters** i provjeriti kartice i grafikone.

| Period | Kategorija | Prihod (BAM) | Narudžbe | Prosjek (BAM) | Jedinice |
| --- | --- | ---: | ---: | ---: | ---: |
| Svi datumi | Sve | 8.590,00 | 11 | 780,91 | 44 |
| Svi datumi | Electronics | 6.030,00 | 4 | 1.507,50 | 7 |
| 2025. | Electronics | 1.850,00 | 2 | 925,00 | 2 |

Za posljednji red početak je 1. 1. 2025. uključivo, a kraj 1. 1. 2026.
isključivo. U aprilu 2025. postoji samo otkazana narudžba. Prihod i broj
narudžbi za taj mjesec iznose nula, a prosjek nema vrijednost.

## 6. Ograničenja

- Dnevni dataset sadrži cjelobrojni `date_key`; interaktivni dashboard zato koristi `sales_dashboard` i njegov datum `full_date`.
- Metrike proizvoda i kupaca predstavljaju rezultate za cijeli posmatrani period.
- `product_orders` ne mora predstavljati broj jedinstvenih narudžbi kada se agregira više proizvoda.
- Mjesečne metrike prosjeka predstavljaju prosjek redova SQL modela unutar odabranog skupa podataka.
