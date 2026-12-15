from rest_framework import serializers

from .models import Declaration


class DeclarationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Declaration
        fields = [
            "disaster_number", "state", "declaration_type", "declaration_date",
            "fiscal_year", "incident_type", "title", "designated_area",
            "incident_begin_date",
        ]
