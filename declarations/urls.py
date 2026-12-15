from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("api/declarations/", views.DeclarationList.as_view(), name="declaration-list"),
    path("api/summary/by-year/", views.summary_by_year, name="summary-by-year"),
    path("api/summary/by-state/", views.summary_by_state, name="summary-by-state"),
    path("api/summary/by-type/", views.summary_by_type, name="summary-by-type"),
    path("api/options/", views.options, name="options"),
    path("api/health/", views.health, name="health"),
]
