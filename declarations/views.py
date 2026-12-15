from django.db.models import Count
from django.db.models.functions import ExtractYear
from django.shortcuts import render
from rest_framework import generics
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import Declaration, LoadRun
from .serializers import DeclarationSerializer


def _int_param(request, name):
    value = request.query_params.get(name)
    if value in (None, ""):
        return None
    try:
        return int(value)
    except ValueError:
        raise ValidationError({name: "must be a whole number, e.g. 2015"})


def filtered_queryset(request):
    """Apply ?state=, ?incident_type=, ?declaration_type=, ?year_from=, ?year_to=."""
    qs = Declaration.objects.all()
    state = request.query_params.get("state")
    incident = request.query_params.get("incident_type")
    dec_type = request.query_params.get("declaration_type")
    year_from = _int_param(request, "year_from")
    year_to = _int_param(request, "year_to")
    if state:
        qs = qs.filter(state__iexact=state)
    if incident:
        qs = qs.filter(incident_type__iexact=incident)
    if dec_type:
        qs = qs.filter(declaration_type__iexact=dec_type)
    if year_from is not None:
        qs = qs.filter(declaration_date__year__gte=year_from)
    if year_to is not None:
        qs = qs.filter(declaration_date__year__lte=year_to)
    return qs


class DeclarationList(generics.ListAPIView):
    """GET /api/declarations/ - one row per designated area, newest first."""

    serializer_class = DeclarationSerializer

    def get_queryset(self):
        return filtered_queryset(self.request)


def _summary(request, group_field):
    rows = (
        filtered_queryset(request)
        .values(group_field)
        .annotate(disasters=Count("disaster_number", distinct=True))
        .order_by(group_field)
    )
    return [{"key": r[group_field], "disasters": r["disasters"]} for r in rows]


@api_view(["GET"])
def summary_by_year(request):
    """GET /api/summary/by-year/ - distinct disasters per calendar year."""
    rows = (
        filtered_queryset(request)
        .annotate(year=ExtractYear("declaration_date"))
        .values("year")
        .annotate(disasters=Count("disaster_number", distinct=True))
        .order_by("year")
    )
    return Response([{"year": r["year"], "disasters": r["disasters"]} for r in rows])


@api_view(["GET"])
def summary_by_state(request):
    """GET /api/summary/by-state/ - distinct disasters per state, most first."""
    data = sorted(_summary(request, "state"), key=lambda r: -r["disasters"])
    return Response([{"state": r["key"], "disasters": r["disasters"]} for r in data])


@api_view(["GET"])
def summary_by_type(request):
    """GET /api/summary/by-type/ - distinct disasters per incident type, most first."""
    data = sorted(_summary(request, "incident_type"), key=lambda r: -r["disasters"])
    return Response([{"incident_type": r["key"], "disasters": r["disasters"]} for r in data])


@api_view(["GET"])
def options(request):
    """GET /api/options/ - values for the dashboard dropdowns."""
    qs = Declaration.objects.all()
    return Response({
        "states": list(qs.values_list("state", flat=True).distinct().order_by("state")),
        "incident_types": list(qs.values_list("incident_type", flat=True).distinct().order_by("incident_type")),
    })


@api_view(["GET"])
def health(request):
    """GET /api/health/ - data freshness and the result of the last load."""
    last = LoadRun.objects.first()
    return Response({
        "rows": Declaration.objects.count(),
        "last_load": None if last is None else {
            "started_at": last.started_at,
            "finished_at": last.finished_at,
            "succeeded": last.succeeded,
            "rows_loaded": last.rows_loaded,
            "error": last.error or None,
        },
    })


def dashboard(request):
    return render(request, "declarations/dashboard.html")
