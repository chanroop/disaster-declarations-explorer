"""Tests use a few hand-made rows (not real FEMA records) so they run offline."""
from datetime import date
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import Declaration, LoadRun
from .openfema import to_model_fields


def make(n, state, itype, d, area="County A"):
    return Declaration.objects.create(
        record_id=f"{n}-{area}", disaster_number=n, state=state, declaration_type="DR",
        declaration_date=d, fiscal_year=d.year, incident_type=itype,
        title=f"Test {itype}", designated_area=area)


class ApiTests(TestCase):
    def setUp(self):
        self.c = APIClient()
        make(1, "CA", "Fire", date(2020, 8, 1), "County A")
        make(1, "CA", "Fire", date(2020, 8, 1), "County B")  # same disaster, 2nd county
        make(2, "CA", "Flood", date(2021, 1, 5))
        make(3, "TX", "Hurricane", date(2021, 9, 1))
        make(4, "CA", "Fire", date(2014, 7, 1))

    def test_list_filters(self):
        r = self.c.get("/api/declarations/", {"state": "ca", "incident_type": "Fire", "year_from": 2015})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["count"], 2)

    def test_by_year_counts_distinct_disasters(self):
        r = self.c.get("/api/summary/by-year/", {"state": "CA"})
        self.assertEqual(list(r.data), [
            {"year": 2014, "disasters": 1}, {"year": 2020, "disasters": 1}, {"year": 2021, "disasters": 1}])

    def test_by_state_sorted(self):
        r = self.c.get("/api/summary/by-state/")
        self.assertEqual(r.data[0], {"state": "CA", "disasters": 3})

    def test_bad_year_is_400(self):
        self.assertEqual(self.c.get("/api/declarations/", {"year_from": "abc"}).status_code, 400)

    def test_dashboard_renders(self):
        self.assertContains(self.client.get("/"), "Disaster Declarations Explorer")


SAMPLE = {
    "id": "abc", "disasterNumber": 5000, "state": "CA", "declarationType": "DR",
    "declarationDate": "2024-01-15T00:00:00.000Z", "fyDeclared": 2024,
    "incidentType": "Flood", "declarationTitle": "Severe Storms", "designatedArea": "X County",
    "incidentBeginDate": "2024-01-10T00:00:00.000Z",
}


class LoaderTests(TestCase):
    def test_mapping(self):
        f = to_model_fields(SAMPLE)
        self.assertEqual(f["declaration_date"], date(2024, 1, 15))
        self.assertEqual(f["disaster_number"], 5000)

    @mock.patch("declarations.management.commands.load_openfema.fetch_declarations")
    def test_load_replaces_data_and_logs_run(self, fetch):
        make(9, "TX", "Fire", date(2010, 1, 1))
        fetch.return_value = iter([SAMPLE])
        call_command("load_openfema", "--since", "2024")
        self.assertEqual(list(Declaration.objects.values_list("disaster_number", flat=True)), [5000])
        self.assertTrue(LoadRun.objects.first().succeeded)

    @mock.patch("declarations.management.commands.load_openfema.fetch_declarations",
                side_effect=RuntimeError("network down"))
    def test_failed_load_keeps_old_data(self, _):
        make(9, "TX", "Fire", date(2010, 1, 1))
        with self.assertRaises(Exception):
            call_command("load_openfema")
        self.assertEqual(Declaration.objects.count(), 1)
        self.assertFalse(LoadRun.objects.first().succeeded)
