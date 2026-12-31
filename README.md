# EP2627-Tim5 — Izvještajni model prodaje

Timski projekt za akademsku 2026/2027. godinu: izrada izvještajnog modela
s ključnim pokazateljima prodaje (KPI) korištenjem SQL-a i open-source alata.

## Cilj projekta

Pripremiti pouzdane podatke o prodaji i prikazati ih kroz interaktivne izvještaje.
Model omogućava praćenje prihoda, narudžbi i prodanih količina te analizu
prodaje po danu, mjesecu, proizvodu, kategoriji i kupcu.

## Dokumentacija prodaje

| Dokument | Sadržaj |
| --- | --- |
| [Testni podaci](docs/samples-data.md) | Četiri CSV datoteke, odgovarajuće PostgreSQL tabele, značenje kolona i veze između zapisa |
| [dbt modeli](docs/dbt-models.md) | Ulazi, ključevi, transformacije i provjere svih 14 SQL modela |
| [Katalog KPI-jeva](docs/kpis.md) | Formule, primjeri obračuna, tumačenje nule i `NULL` vrijednosti te kontrolni upit |
| [Superset dashboard](docs/superset-datasets.md) | [Pregled grafikona](docs/sales-overview.png), KPI kartice, filteri i automatska konfiguracija |

## Tehnologije

| Namjena | Alat | Status |
| --- | --- | --- |
| Transformacije i provjere podataka | dbt Core + dbt-postgres | Projekt i profil su konfigurirani |
| Vizualizacija i izvještaji | Apache Superset | Konfigurisan u Docker Compose okruženju |
| Izvještajna baza | PostgreSQL 16 | Konfigurirano Docker Compose okruženje |
| Verzije koda i suradnja | Git i GitHub | Repozitorij je postavljen |

Detalji o odabiru i verzijama alata nalaze se u
[tehnološkim smjernicama](docs/technology.md).

## Tok podataka

```text
CSV → PostgreSQL (public) → staging ┬→ intermediate → fct_sales ─┬→ KPI izvještaji
                                   └→ dimenzije ────────────────┴→ dashboard podaci → Apache Superset
```

Modeli u `staging` sloju čiste ulazne podatke. Sloj `intermediate` povezuje
stavke s narudžbama, kupcima i proizvodima te računa iznose nakon popusta.
Sloj `marts` sadrži tri dimenzije, činjenice prodaje i četiri KPI izvještaja.
U realizovanu prodaju ulaze samo završene narudžbe (`completed`).

## Struktura repozitorija

```text
EP2627-Tim5/
├── data/
│   ├── raw/                 # Lokalni izvorni podaci; sadržaj se ne verzionira
│   ├── processed/           # Lokalni rezultati obrade; sadržaj se ne verzionira
│   └── samples/             # Mali sintetički ili anonimizirani primjeri
├── docs/
│   ├── dbt-models.md        # SQL modeli, zavisnosti i provjere
│   ├── kpis.md              # Formule pokazatelja i provjera rezultata
│   ├── samples-data.md      # Opis testnih podataka o prodaji
│   ├── superset-datasets.md # Metrike i grafikoni dashboarda Sales Overview
│   └── technology.md        # Odabir alata i upravljanje verzijama
├── .env.example             # Primjer konfiguracije bez stvarnih lozinki
├── dbt_project.yml          # Konfiguracija dbt Core projekta
├── docker-compose.yml       # PostgreSQL i Apache Superset servisi
├── models/
│   ├── staging/
│   ├── intermediate/
│   └── marts/
├── profiles.yml.example     # Predložak PostgreSQL profila za dbt
├── requirements.txt         # Verzije dbt Core-a i PostgreSQL adaptera
├── scripts/
│   └── provision-superset-postgres.sh # Superset baze i read-only PostgreSQL korisnik
├── superset/
│   ├── Dockerfile           # Superset slika sa PostgreSQL driverom
│   ├── configure_reporting_database.py # Registracija PostgreSQL konekcije
│   ├── configure_sales_datasets.py # Registracija datasetova i KPI metrika
│   ├── configure_sales_dashboard.py # Dashboard, grafikoni i interaktivni filteri
│   ├── docker_config.py     # Postavke Superseta iz varijabli okruženja
│   ├── superset_api.py      # Zajednički REST klijent za konfiguraciju
│   ├── superset-init.sh     # Inicijalizacija Superseta
│   ├── dashboards/          # Budući izvozi dashboarda
│   └── datasets/            # Buduće definicije skupova za izvještavanje
├── tests/                   # Buduće provjere modela i kvalitete podataka
├── .editorconfig
├── .gitattributes
├── .gitignore
└── README.md
```

Datoteke `.gitkeep` čuvaju prazne direktorije u Gitu.

## Preuzimanje projekta

Potreban je Git, Docker s dodatkom Compose i Python 3.10 ili noviji.

```sh
git clone https://github.com/University-of-Zenica/EP2627-Tim5.git
cd EP2627-Tim5
git status
```

## Lokalna PostgreSQL baza

Ako `.env` još ne postoji, kopirati `.env.example` u `.env`.

```powershell
# PowerShell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

```sh
# Bash
if [ ! -f .env ]; then cp .env.example .env; fi
```

Postaviti lokalnu lozinku u `.env` prije prvog pokretanja baze. Iz korijena
repozitorija pokrenuti PostgreSQL i pričekati da servis bude spreman.

```sh
docker compose up -d --wait postgres
```

Compose koristi PostgreSQL 16.6 na baznom sučelju i čuva podatke u imenovanom
Docker volumenu `ep2627_sales_postgres_data`. Zdravstveni status provjerava se
automatski naredbom `docker compose ps`.

Primjer konekcije iz `.env.example`:

```text
postgresql://sales_app:change-me@localhost:5432/sales_reporting
```

Za pregled logova i završetak rada koristiti:

```sh
docker compose logs -f postgres
docker compose down
```

Naredba `docker compose down -v` briše podatke iz baze i mora se koristiti
samo kada se sigurno želi ponovo izgraditi lokalna baza od nule.

## Apache Superset

Superset se pokreće zajedno s PostgreSQL bazom i automatski dobija konekciju
`Sales Reporting PostgreSQL`. Konekcija koristi zasebnog PostgreSQL korisnika
koji ima samo `SELECT` pristup dbt šemi (`dbt_dev` po zadanim postavkama).
Superset metapodaci čuvaju se u zasebnoj bazi `superset_metadata`.

U lokalnom `.env` zamijeniti sve Superset vrijednosti iz `.env.example`.
Za `SUPERSET_SECRET_KEY` generisati jedinstvenu vrijednost, npr.:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(42))"
```

Zatim pokrenuti sve servise:

```sh
docker compose up -d --build
docker compose ps
```

Superset je dostupan na `http://localhost:8088`. Za prijavu koristiti
`SUPERSET_ADMIN_USERNAME` i `SUPERSET_ADMIN_PASSWORD` iz `.env`. PostgreSQL
konekcija se registruje automatski; dbt tabele će biti dostupne nakon što se
izgrade u šemi navedenoj u `DBT_SCHEMA`.

Nakon izgradnje dbt modela pokrenuti `docker compose up --build superset-configure`.
Na dashboardu [Sales Overview](http://localhost:8088/superset/dashboard/sales-overview/)
filteri datuma i kategorije ažuriraju četiri KPI kartice i šest grafikona.
[Upute za provjeru](docs/superset-datasets.md#5-testiranje) sadrže očekivane
vrijednosti za testni skup.

Za logove Superseta koristiti `docker compose logs -f superset`. Naredba
`docker compose down -v` briše i PostgreSQL podatke i Superset metapodatke.

## Lokalni dbt Core

Iz korijena repozitorija instalirati ovisnosti u virtualno okruženje i kopirati
predložak profila ako `profiles.yml` još ne postoji.

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path profiles.yml)) { Copy-Item profiles.yml.example profiles.yml }
.\.venv\Scripts\dbt.exe parse --profiles-dir .
.\.venv\Scripts\dbt.exe debug --profiles-dir .
```

**Linux/macOS (Bash)**

```sh
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
if [ ! -f profiles.yml ]; then cp profiles.yml.example profiles.yml; fi
./.venv/bin/dbt parse --profiles-dir .
./.venv/bin/dbt debug --profiles-dir .
```

dbt koristi `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` i `POSTGRES_PORT`
iz istog `.env` fajla koji koristi Compose. Zadana shema za razvoj je `dbt_dev`,
a može se promijeniti preko `DBT_SCHEMA`. Git ignorira lokalne `.env` i `profiles.yml`.

`dbt parse` provjerava konfiguraciju projekta bez spajanja na bazu. `dbt debug`
provjerava stvarnu vezu s pokrenutim PostgreSQL servisom. Ako se koristi već
inicijaliziran Docker volumen, pristupni podaci u `.env` moraju odgovarati
postojećoj bazi i ulozi.

## Pregled modela i pokazatelja

Nakon učitavanja [testnih podataka](docs/samples-data.md) u shemu `public`
pokrenuti `dbt run --profiles-dir .` iz aktivnog virtualnog okruženja.
[Lokalni dbt katalog](docs/dbt-models.md#generisanje-dbt-dokumentacije)
prikazuje opise kolona i veze modela. [Kontrolni upit](docs/kpis.md#provjera-na-testnim-podacima)
na testnom skupu daje 11 završenih narudžbi, 44 prodane jedinice i 8.590,00 BAM prihoda.

## Iznosi po stavci narudžbe

Model `int_sales_order_items` povezuje stavke narudžbi s narudžbama, kupcima i
proizvodima. Zadržava stavke svih statusa i računa iznose u BAM po cijeni
zabilježenoj u trenutku kupovine.

- `gross_amount` je količina pomnožena s jediničnom cijenom stavke.
- `net_amount` je bruto iznos umanjen za popust na cijelu stavku. Model zamjenjuje `NULL` nulom, ali staging test zahtijeva upisan popust.
- `realized_revenue_amount` je neto iznos za narudžbe sa statusom `completed` i nula za ostale statuse.

Za provjeru [iznosa po stavci](docs/kpis.md#iznosi-po-stavci) i pripadajućih
staging modela pokrenuti sljedeću naredbu.

```sh
dbt build --profiles-dir . --select +int_sales_order_items
```

## Datumska dimenzija

Model `dim_date` sadrži po jedan red za svaki kalendarski dan od 1. januara
godine prve narudžbe do 31. decembra godine posljednje narudžbe, uključujući
dane bez narudžbi. Izlaže `full_date`, dan u mjesecu (`day`), mjesec (`month`),
kvartal (`quarter`) i godinu (`year`). Cjelobrojni `date_key` u formatu
`YYYYMMDD` povezuje dimenziju s modelom `fct_sales`.

```sh
dbt build --profiles-dir . --select +dim_date
```

## Činjenični model prodaje

Model `fct_sales` sadrži jedan red po stavci narudžbe. Izlaže datumski ključ
u formatu `YYYYMMDD`, ključeve kupca i proizvoda izvedene iz izvornih ID-jeva,
bruto i neto prihod te realizovani prihod samo za završene narudžbe.
Izvorni podaci ne sadrže nabavnu cijenu, zato je `cost_amount` `NULL` dok se
ne obezbijedi odgovarajući troškovni podatak.

Model i provjere, uključujući veze prema dimenzijama, pokreću se ovom naredbom.

```sh
dbt build --profiles-dir . --select +fct_sales +dim_date +dim_customers +dim_products
```

## Dnevni KPI model prodaje

Model `daily_sales_kpis` daje [dnevni prihod, broj završenih narudžbi,
prosječnu vrijednost i dobit](docs/kpis.md#dnevna-prodaja). Prosjek je `NULL`
kada nema završenih narudžbi. Bez nabavne cijene dobit za dane s prodajom
ostaje `NULL`.

```sh
dbt build --profiles-dir . --select +daily_sales_kpis
```

## Mjesečni trend prihoda

Model `monthly_revenue_trend` grupiše prihod i broj narudžbi po kalendarskom
mjesecu. [Promjena prihoda](docs/kpis.md#mjesečni-trend-prihoda) je `NULL`
za prvi mjesec i kada je prihod prethodnog mjeseca nula.

```sh
dbt build --profiles-dir . --select +monthly_revenue_trend
```

## Prodaja po proizvodu i kategoriji

Model `product_performance_kpis` prikazuje [količine, prihode i rangove](docs/kpis.md#prodaja-po-proizvodu-i-kategoriji)
po proizvodu, broj završenih narudžbi te ukupnu prodaju pripadajuće kategorije.

```sh
dbt build --profiles-dir . --select +product_performance_kpis
```

## Prodaja po kupcu

Model `customer_sales_kpis` prikazuje ukupnu potrošnju u BAM i broj završenih
narudžbi po kupcu te zaseban rang za svaki [pokazatelj](docs/kpis.md#prodaja-po-kupcu).

```sh
dbt build --profiles-dir . --select +customer_sales_kpis
```

## Timski rad

1. Za svaki zadatak otvoriti zasebnu granu, npr. `feat/sales-staging`.
2. Koristiti kratke commit poruke s prefiksima `chore:`, `feat:`, `fix:`,
   `docs:` ili `test:`.
3. Promjene slati kroz pull request uz kratak opis i način provjere.
4. Prije spajanja u `main` zatražiti pregled drugog člana tima.
5. Uz promjenu poslovnih pravila ažurirati dokumentaciju i odgovarajuće provjere.

Lozinke, lokalne konfiguracije i stvarni prodajni podaci ne dodaju se u Git.
Za primjere koristiti `data/samples/`; za lokalne ulazne podatke `data/raw/`.
Superset izvoze pregledati prije commita i ukloniti pristupne podatke i osjetljive vrijednosti.

## Sljedeći koraci

- Učitati testne CSV podatke u javnu PostgreSQL shemu i pokrenuti dbt modele.
- Definirati pravila za povrate i osigurati podatke o nabavnoj cijeni za obračun dobiti.
