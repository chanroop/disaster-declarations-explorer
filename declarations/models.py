from django.db import models


class Declaration(models.Model):
    """One row of FEMA's Disaster Declarations Summaries dataset.

    FEMA publishes one row per designated area (usually a county), so a single
    disaster (disaster_number) can have many rows. Summary endpoints count
    distinct disaster numbers, not rows.
    """

    record_id = models.CharField(max_length=64, unique=True)  # OpenFEMA "id"
    disaster_number = models.IntegerField(db_index=True)
    state = models.CharField(max_length=2, db_index=True)
    declaration_type = models.CharField(max_length=2)  # DR, EM, FM
    declaration_date = models.DateField(db_index=True)
    fiscal_year = models.IntegerField(db_index=True)
    incident_type = models.CharField(max_length=64, db_index=True)
    title = models.CharField(max_length=255)
    designated_area = models.CharField(max_length=255, blank=True)
    incident_begin_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-declaration_date", "state"]

    def __str__(self):
        return f"{self.disaster_number} {self.state} {self.incident_type}: {self.title}"


class LoadRun(models.Model):
    """Records each nightly load so failures and freshness are visible."""

    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    rows_loaded = models.IntegerField(default=0)
    succeeded = models.BooleanField(default=False)
    error = models.TextField(blank=True)

    class Meta:
        ordering = ["-started_at"]
