from rest_framework import serializers
from .models import User, DataSource, Control, ControlAssessment


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "full_name", "email_id", "business_unit"]


class DataSourceSerializer(serializers.ModelSerializer):
    owner = UserSerializer(read_only=True)

    class Meta:
        model = DataSource
        fields = ["id", "type", "owner"]


class ControlSerializer(serializers.ModelSerializer):
    data_source = DataSourceSerializer(read_only=True)
    owner = UserSerializer(read_only=True)
    assessor = UserSerializer(read_only=True)

    class Meta:
        model = Control
        fields = [
            "id",
            "control_name",
            "data_source",
            "frequency",
            "owner",
            "assessor",
            "created_at",
            "updated_at"
        ]


class ControlAssessmentSerializer(serializers.ModelSerializer):
    control = ControlSerializer(read_only=True)

    class Meta:
        model = ControlAssessment
        fields = [
            "id",
            "control",
            "status",
            "created_at",
            "updated_at"
        ]
