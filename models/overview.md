{% docs __overview__ %}

# Izvještajni model prodaje

Za dnevne i mjesečne izvještaje prodaja se pripisuje datumu kreiranja
narudžbe. Iznosi su u BAM. U prodaju ulaze samo završene narudžbe
(`completed`), a svaka se broji jednom unutar posmatrane grupe.

## Izbor izvještaja

| Pitanje | Model | Jedan red predstavlja |
| --- | --- | --- |
| Koliki su prihod, broj narudžbi, prosječna vrijednost i dobit? | [Dnevna prodaja](#!/model/model.sales_reporting.daily_sales_kpis) | Kalendarski dan |
| Kako se prihod promijenio u odnosu na prethodni mjesec? | [Mjesečni trend](#!/model/model.sales_reporting.monthly_revenue_trend) | Kalendarski mjesec |
| Koji proizvodi prednjače po količini i prihodu? | [Proizvodi i kategorije](#!/model/model.sales_reporting.product_performance_kpis) | Proizvod |
| Ko najviše troši i ko najčešće naručuje? | [Prodaja po kupcu](#!/model/model.sales_reporting.customer_sales_kpis) | Kupca |

Izvještaji po kupcu i proizvodu obuhvataju cijeli period. Za uži period
povežite [stavke prodaje](#!/model/model.sales_reporting.fct_sales) s
[kalendarom](#!/model/model.sales_reporting.dim_date) po `date_key`
i ograničite datume prije grupisanja.

## Kako provjeriti iznos

[Izvorna stavka](#!/source/source.sales_reporting.raw.order_items) sadrži
količinu, cijenu u trenutku kupovine i popust na cijelu stavku.
[Obračun iznosa](#!/model/model.sales_reporting.int_sales_order_items)
koristi formulu `quantity * unit_price - discount_amount`. Za realizovani
prihod koristite `realized_revenue_amount` jer `net_revenue_amount` uključuje
i otkazane narudžbe i narudžbe na čekanju.

{% enddocs %}
