# Disaster Declarations Explorer

A read-only Django REST API and dashboard built on FEMA's public
[OpenFEMA Disaster Declarations Summaries](https://www.fema.gov/openfema-data-page/disaster-declarations-summaries-v2)
dataset. A loader command pulls declarations into a database, the API filters
and summarizes them, and a dashboard charts the results.

## Run it locally (about 10 minutes)

Requires Python 3.10+.

```bash
git clone https://github.com/chanroop/disaster-declarations-explorer.git
cd disaster-declarations-explorer
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py load_openfema --since 2000   # downloads from FEMA, ~1–2 min
python manage.py runserver
```

Open http://127.0.0.1:8000/ for the dashboard.

## API

All list and summary endpoints accept the same filters:
`state` (e.g. `CA`), `incident_type` (e.g. `Fire`), `declaration_type` (`DR`, `EM`, `FM`),
`year_from`, `year_to`.

| Endpoint | Returns |
|---|---|
| `GET /api/declarations/` | Declarations, newest first, 25 per page (`?page=2`, `?page_size=100`) |
| `GET /api/summary/by-year/` | Distinct disasters per year |
| `GET /api/summary/by-state/` | Distinct disasters per state, most first |
| `GET /api/summary/by-type/` | Distinct disasters per incident type, most first |
| `GET /api/options/` | States and incident types in the data |
| `GET /api/health/` | Row count and result of the last load |

Example: http://127.0.0.1:8000/api/summary/by-year/?state=CA&incident_type=Fire&year_from=2015

FEMA publishes one row per designated area (usually a county), so one disaster
can have many rows. Summary endpoints count **distinct disaster numbers**.

## Tests

```bash
python manage.py test
```

Tests use a few hand-made rows and a mocked FEMA response, so they run offline.
They cover filtering, distinct-disaster counting, bad input (400), the loader's
field mapping, a full refresh, and keeping old data when a load fails.

## Design notes

- **Full refresh in one transaction:** the loader fetches everything first, then
  swaps old rows for new ones atomically, so a failed download never leaves the
  database half-empty.
- **Load history:** every run is recorded (`LoadRun`) and exposed at
  `/api/health/`, which is what a CloudWatch alarm would check after deployment.
- **Database:** SQLite for local development; the planned AWS deployment uses
  PostgreSQL on RDS.

## Roadmap

- Deploy to AWS: container on App Runner/ECS, PostgreSQL on RDS, nightly load
  via an EventBridge-scheduled task, CloudWatch alarm on failed loads.
- GitHub Actions CI running the tests on every push.
- Deploy the same container to Google Cloud Run with Cloud SQL.
- Optional: an Amazon Bedrock endpoint that summarizes recent declarations.

## Data source

FEMA OpenFEMA, Disaster Declarations Summaries v2. This product uses the FEMA
OpenFEMA API but is not endorsed by FEMA or the Federal Government.
Chart.js (MIT license) is bundled in `declarations/static/declarations/`.
