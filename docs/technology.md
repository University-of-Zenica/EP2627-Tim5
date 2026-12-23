# Tehnološke smjernice

Službena dokumentacija provjerena 28. 11. 2026.

## Izbor alata

Za SQL transformacije i provjere podataka odabran je dbt Core s PostgreSQL
adapterom. Projekt koristi direktorije `models/` i `tests/` te profil `sales_reporting`.

Apache Superset je open-source platforma za istraživanje i vizualizaciju
podataka koja se povezuje na SQL baze. U projektu se pokreće kroz Docker Compose,
a izvještajnu PostgreSQL šemu čita zasebnim korisnikom s read-only pravima.
Izvor: [Apache Superset](https://superset.apache.org/).

PostgreSQL se koristi kao lokalna izvještajna baza. Konfiguracija je u
`docker-compose.yml`, a primjer varijabli okruženja u `.env.example`.
Compose servis koristi pinovanu sliku `postgres:16.6-alpine3.20`, port definiran
kroz `POSTGRES_PORT`, i imenovani Docker volumen za trajno spremanje podataka.

## dbt Core i PostgreSQL adapter

`requirements.txt` navodi [dbt Core 1.12.7](https://pypi.org/project/dbt-core/1.12.7/)
i [dbt-postgres 1.11.0](https://pypi.org/project/dbt-postgres/1.11.0/) za Python 3.10
ili noviji. dbt Core od verzije 1.12 automatski učitava `.env` iz radnog direktorija.
Detalji su opisani u [dbt dokumentaciji za `env_var`](https://docs.getdbt.com/reference/dbt-jinja-functions/env_var).

## Pravilo verzioniranja okruženja

- Pri postavljanju odabrati najnovija stabilna, međusobno kompatibilna izdanja.
- Provjeriti podržanu verziju Pythona za svaki alat i adapter; sama dostupnost
  najnovijeg Pythona ne znači da ga svi alati podržavaju.
- Zabilježiti točne verzije ovisnosti u konfiguraciji i pripadajućoj lock datoteci.
- Ako se koriste kontejneri, navesti točan tag verzije ili digest slike.
- Nadogradnje provoditi kroz zaseban pull request uz provjeru modela i dashboarda.

Naredbe za instalaciju i provjeru veze s lokalnom bazom nalaze se u
[README-u](../README.md#lokalni-dbt-core).
