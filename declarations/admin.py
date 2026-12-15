from django.contrib import admin

from .models import Declaration, LoadRun


@admin.register(Declaration)
class DeclarationAdmin(admin.ModelAdmin):
    list_display = ("disaster_number", "state", "incident_type", "declaration_date", "title")
    list_filter = ("incident_type", "declaration_type", "state")
    search_fields = ("title", "designated_area")


@admin.register(LoadRun)
class LoadRunAdmin(admin.ModelAdmin):
    list_display = ("started_at", "finished_at", "rows_loaded", "succeeded")
