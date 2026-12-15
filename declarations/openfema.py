"""Small client for the public OpenFEMA Disaster Declarations Summaries API."""
from datetime import date

import requests
from django.conf import settings

FIELDS = [
    "id", "disasterNumber", "state", "declarationType", "declarationDate",
    "fyDeclared", "incidentType", "declarationTitle", "designatedArea",
    "incidentBeginDate",
]
PAGE_SIZE = 10000  # OpenFEMA maximum per request


def fetch_declarations(since_year, session=None, page_size=PAGE_SIZE):
    """Yield raw records declared on or after Jan 1 of since_year, page by page."""
    http = session or requests.Session()
    skip = 0
    while True:
        params = {
            "$filter": f"declarationDate ge '{since_year}-01-01T00:00:00.000Z'",
            "$select": ",".join(FIELDS),
            "$orderby": "id", #unique, so pages never overlap
            "$top": page_size,
            "$skip": skip,
        }
        resp = http.get(settings.OPENFEMA_URL, params=params, timeout=60)
        resp.raise_for_status()
        rows = resp.json().get("DisasterDeclarationsSummaries", [])
        if not rows:
            return
        yield from rows
        if len(rows) < page_size:
            return
        skip += page_size


def _to_date(value):
    return date.fromisoformat(value[:10]) if value else None


def to_model_fields(row):
    """Map an OpenFEMA record to Declaration model fields."""
    return {
        "record_id": row["id"],
        "disaster_number": int(row["disasterNumber"]),
        "state": row["state"],
        "declaration_type": row["declarationType"],
        "declaration_date": _to_date(row["declarationDate"]),
        "fiscal_year": int(row["fyDeclared"]),
        "incident_type": row["incidentType"],
        "title": row.get("declarationTitle") or "",
        "designated_area": row.get("designatedArea") or "",
        "incident_begin_date": _to_date(row.get("incidentBeginDate")),
    }
