from __future__ import annotations

from rest_framework import serializers

from . import models


class StageElementSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.StageElement
        fields = ["id", "element_type", "title", "order", "body", "is_required"]


class StageUnlockRequirementSerializer(serializers.ModelSerializer):
    prerequisite_stage = serializers.SerializerMethodField()

    class Meta:
        model = models.StageUnlockRequirement
        fields = ["id", "prerequisite_stage", "required_score"]

    def get_prerequisite_stage(self, obj: models.StageUnlockRequirement) -> dict[str, object]:
        return {"id": obj.prerequisite_stage_id, "title": obj.prerequisite_stage.title}


class StageSerializer(serializers.ModelSerializer):
    elements = StageElementSerializer(many=True, read_only=True)
    requirements = StageUnlockRequirementSerializer(many=True, read_only=True)
    can_access = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = models.Stage
        fields = [
            "id",
            "cohort",
            "number",
            "title",
            "slug",
            "stage_type",
            "learning_objective",
            "order",
            "is_free",
            "is_published",
            "elements",
            "requirements",
            "can_access",
        ]

    def get_can_access(self, obj: models.Stage) -> bool:
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return obj.is_free
        if getattr(request.user, "is_staff", False):
            return True
        if obj.is_free:
            return True
        return models.CohortEnrollment.objects.filter(
            user=request.user,
            cohort=obj.cohort,
            status=models.CohortEnrollment.EnrollmentStatus.ACTIVE,
        ).exists()


class CohortSerializer(serializers.ModelSerializer):
    stages = StageSerializer(many=True, read_only=True)

    class Meta:
        model = models.Cohort
        fields = [
            "id",
            "course",
            "name",
            "slug",
            "description",
            "order",
            "is_published",
            "stages",
        ]


class CourseSerializer(serializers.ModelSerializer):
    cohorts = CohortSerializer(many=True, read_only=True)

    class Meta:
        model = models.Course
        fields = ["id", "title", "slug", "language", "description", "is_published", "cohorts", "owner"]
        read_only_fields = ["slug", "cohorts"]


class CourseWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Course
        fields = ["id", "title", "slug", "language", "description", "is_published"]


class CohortEnrollmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.CohortEnrollment
        fields = ["id", "user", "cohort", "status", "started_at", "created_at"]
        read_only_fields = ["user", "status"]


class StageProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.StageProgress
        fields = ["id", "user", "stage", "status", "score", "xp_earned", "started_at", "completed_at", "created_at"]
        read_only_fields = ["user", "xp_earned"]


class CohortMessageSerializer(serializers.ModelSerializer):
    sender = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = models.CohortMessage
        fields = ["id", "room", "sender", "text", "is_operator_only", "created_at"]


class PointLedgerSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.PointLedger
        fields = ["id", "user", "amount", "reason", "related_stage", "is_reversed", "created_at", "updated_at"]
        read_only_fields = ["user"]


class AchievementSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Achievement
        fields = ["id", "name", "slug", "description", "criteria", "xp_reward"]
