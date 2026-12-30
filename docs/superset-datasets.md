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

Servis `superset-configure` automatski kreira i ažurira objavljeni dashboard
**Sales Overview** sa tri KPI kartice, dnevnim trendom prihoda, prihodom po
kategoriji i deset proizvoda s najvećim prihodom. Filteri **Date range** i
**Product category** primjenjuju se na sve grafikone.

Dataset `sales_dashboard` sadrži jedan red po stavci prodaje, datum narudžbe
kao `full_date` i kategoriju/naziv proizvoda iz dimenzije proizvoda. Prihod i
količine uključuju samo završene narudžbe; KPI broja narudžbi broji jedinstvene
završene narudžbe.

## 4. Automatska konfiguracija

Docker servis `superset-configure` izvršava dvije skripte:

1. `configure_reporting_database.py` — konfiguracija konekcije prema PostgreSQL bazi.
2. `configure_sales_datasets.py` — kreiranje i konfiguracija prodajnih datasetova i metrika.
3. `configure_sales_dashboard.py` — kreiranje i ažuriranje grafikona, filtera i dashboarda.

Skripta provjerava postojeće datasetove prema nazivu baze, shemi i nazivu SQL modela. Podržano je ponovno izvršavanje bez namjernog kreiranja duplikata.

Prije pokretanja treba izgraditi dbt modele u `DBT_SCHEMA`, uključujući
`sales_dashboard`. Dashboard se otvara u Supersetu pod **Dashboards → Sales Overview**.

## 5. Testiranje

Pokrenuti konfiguracijski servis:

```bash
docker compose up --build superset-configure
```

Nakon uspješnog izvršavanja otvoriti Apache Superset i provjeriti datasetove u meniju **Data → Datasets** te dashboard **Sales Overview**.

Provjeriti metrike kroz opciju **Edit dataset → Metrics**.

## 6. Ograničenja

- Dnevni dataset sadrži cjelobrojni `date_key`; interaktivni dashboard zato koristi `sales_dashboard` i njegov datum `full_date`.
- Metrike proizvoda i kupaca predstavljaju rezultate za cijeli posmatrani period.
- `product_orders` ne mora predstavljati broj jedinstvenih narudžbi kada se agregira više proizvoda.
- Mjesečne metrike prosjeka predstavljaju prosjek redova SQL modela unutar odabranog skupa podataka.
