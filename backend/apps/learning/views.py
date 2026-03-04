from __future__ import annotations

from django.contrib.auth import get_user_model
from django.db.models import Sum
from django.utils import timezone
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from . import models
from .permissions import IsAdminOrReadOnly
from .serializers import (
    AchievementSerializer,
    CohortEnrollmentSerializer,
    CohortMessageSerializer,
    CohortSerializer,
    CourseSerializer,
    CourseWriteSerializer,
    PointLedgerSerializer,
    StageProgressSerializer,
    StageSerializer,
)
from .tasks import award_stage_completion_points


User = get_user_model()


def _ensure_stage_access(user: User, stage: models.Stage) -> bool:
    if user.is_staff:
        return True

    if not user.is_authenticated:
        return stage.is_free

    if stage.is_free:
        return True

    enrollment = models.CohortEnrollment.objects.filter(
        user=user,
        cohort=stage.cohort,
        status=models.CohortEnrollment.EnrollmentStatus.ACTIVE,
    ).first()
    if not enrollment:
        return False

    return True


def _check_requirements(user: User, stage: models.Stage) -> bool:
    if not user.is_authenticated:
        return False

    requirement_ids = [req.prerequisite_stage_id for req in stage.requirements.all()]
    if not requirement_ids:
        return True

    progresses = models.StageProgress.objects.filter(
        user=user,
        stage_id__in=requirement_ids,
    ).select_related("stage")
    progress_map = {progress.stage_id: progress for progress in progresses}

    for req in stage.requirements.all():
        progress = progress_map.get(req.prerequisite_stage_id)
        if (
            not progress
            or progress.status != models.StageProgress.ProgressStatus.COMPLETED
            or progress.score < req.required_score
        ):
            return False
    return True


class CourseViewSet(viewsets.ModelViewSet):
    queryset = models.Course.objects.prefetch_related("cohorts", "cohorts__stages").all()
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        queryset = self.queryset
        slug = self.request.query_params.get("slug")
        if slug:
            queryset = queryset.filter(slug=slug)
        return queryset

    def get_serializer_class(self):
        if self.action in {"create", "update", "partial_update"}:
            return CourseWriteSerializer
        return CourseSerializer

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @action(detail=True, methods=["post"], url_path="bulk-import")
    def bulk_import(self, request, pk=None):
        payload = request.data
        if not isinstance(payload, dict):
            return Response({"detail": "request body must be an object"}, status=status.HTTP_400_BAD_REQUEST)
        cohorts_data = payload.get("cohorts", [])
        if not isinstance(cohorts_data, list):
            return Response({"detail": "cohorts must be a list"}, status=status.HTTP_400_BAD_REQUEST)

        course = self.get_object()
        for cohort_data in cohorts_data:
            if not isinstance(cohort_data, dict):
                return Response({"detail": "each cohort must be an object"}, status=status.HTTP_400_BAD_REQUEST)

            stages_data = cohort_data.pop("stages", [])
            if not isinstance(stages_data, list):
                stages_data = []

            cohort = models.Cohort.objects.create(
                course=course,
                name=cohort_data.get("name", ""),
                slug=cohort_data.get("slug", ""),
                description=cohort_data.get("description", ""),
                order=cohort_data.get("order", 1),
                is_published=cohort_data.get("is_published", True),
            )

            staged: dict[int, models.Stage] = {}
            for stage_data in stages_data:
                if not isinstance(stage_data, dict):
                    continue
                elements_data = stage_data.pop("elements", [])
                requirements_data = stage_data.pop("requirements", [])
                stage = models.Stage.objects.create(
                    cohort=cohort,
                    number=stage_data.get("number", 1),
                    title=stage_data.get("title", ""),
                    slug=stage_data.get("slug", ""),
                    stage_type=stage_data.get("stage_type", models.Stage.StageType.LESSON),
                    learning_objective=stage_data.get("learning_objective", ""),
                    order=stage_data.get("order", 1),
                    is_free=stage_data.get("is_free", False),
                    is_published=stage_data.get("is_published", True),
                )
                staged[stage.number] = stage

                for element_data in elements_data:
                    if not isinstance(element_data, dict):
                        continue
                    models.StageElement.objects.create(
                        stage=stage,
                        element_type=element_data.get("element_type", models.StageElement.ElementType.LECTURE_PAGE),
                        title=element_data.get("title", ""),
                        order=element_data.get("order", 1),
                        body=element_data.get("body", {}),
                        is_required=element_data.get("is_required", True),
                    )

                for req in requirements_data:
                    if not isinstance(req, dict):
                        continue
                    prereq_key = req.get("prerequisite_stage_number") or req.get("prerequisite_stage_id")
                    prerequisite = None
                    if isinstance(prereq_key, int):
                        prerequisite = staged.get(prereq_key)
                    elif isinstance(prereq_key, str) and prereq_key.isdigit():
                        prerequisite = staged.get(int(prereq_key))
                    if not prerequisite and stage.cohort_id and prereq_key:
                        prerequisite = models.Stage.objects.filter(
                            cohort_id=stage.cohort_id,
                            slug=prereq_key,
                        ).first()
                    if prerequisite:
                        models.StageUnlockRequirement.objects.create(
                            stage=stage,
                            prerequisite_stage=prerequisite,
                            required_score=req.get("required_score", 80),
                        )

            models.CohortChatRoom.objects.get_or_create(cohort=cohort)

        serializer = CourseSerializer(self.get_queryset().get(id=course.id), context={"request": request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CohortViewSet(viewsets.ModelViewSet):
    queryset = models.Cohort.objects.select_related("course").prefetch_related("stages").all()
    serializer_class = CohortSerializer
    permission_classes = [IsAdminOrReadOnly]

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated], url_path="enroll")
    def enroll(self, request, pk=None):
        cohort = self.get_object()
        if models.CohortEnrollment.objects.filter(user=request.user, cohort=cohort).exists():
            return Response({"detail": "already enrolled"}, status=status.HTTP_409_CONFLICT)

        serializer = CohortEnrollmentSerializer(
            data={
                "cohort": cohort.id,
            }
        )
        serializer.is_valid(raise_exception=True)
        enrollment = serializer.save(user=request.user)

        return Response(CohortEnrollmentSerializer(enrollment).data, status=status.HTTP_201_CREATED)


class StageViewSet(viewsets.ModelViewSet):
    queryset = models.Stage.objects.select_related("cohort", "cohort__course").prefetch_related("elements", "requirements").all()
    serializer_class = StageSerializer
    permission_classes = [IsAdminOrReadOnly]

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticatedOrReadOnly], url_path="access")
    def access(self, request, pk=None):
        stage = self.get_object()
        return Response(
            {
                "stage_id": stage.id,
                "can_access": _ensure_stage_access(request.user, stage) and _check_requirements(request.user, stage),
                "requirements_ok": _check_requirements(request.user, stage),
            }
        )

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated], url_path="start")
    def start(self, request, pk=None):
        stage = self.get_object()
        if not (_ensure_stage_access(request.user, stage) and _check_requirements(request.user, stage)):
            return Response({"detail": "이 단계에 접근할 수 없습니다."}, status=status.HTTP_403_FORBIDDEN)

        progress, created = models.StageProgress.objects.get_or_create(
            user=request.user,
            stage=stage,
            defaults={
                "status": models.StageProgress.ProgressStatus.IN_PROGRESS,
                "started_at": timezone.now(),
            },
        )
        if created:
            return Response(StageProgressSerializer(progress).data, status=status.HTTP_201_CREATED)
        if progress.status == models.StageProgress.ProgressStatus.NOT_STARTED:
            progress.status = models.StageProgress.ProgressStatus.IN_PROGRESS
            progress.started_at = progress.started_at or timezone.now()
            progress.save(update_fields=["status", "started_at"])
        return Response(StageProgressSerializer(progress).data)

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated], url_path="complete")
    def complete(self, request, pk=None):
        stage = self.get_object()
        if not (_ensure_stage_access(request.user, stage) and _check_requirements(request.user, stage)):
            return Response({"detail": "선행 조건을 먼저 완료해야 합니다."}, status=status.HTTP_400_BAD_REQUEST)

        score = request.data.get("score", 0)
        if not isinstance(score, int):
            return Response({"detail": "score must be integer"}, status=status.HTTP_400_BAD_REQUEST)

        progress, _ = models.StageProgress.objects.get_or_create(
            user=request.user,
            stage=stage,
            defaults={"status": models.StageProgress.ProgressStatus.IN_PROGRESS},
        )
        progress.status = models.StageProgress.ProgressStatus.COMPLETED
        progress.score = score
        progress.completed_at = timezone.now()
        progress.xp_earned = 100
        progress.save()
        award_stage_completion_points.delay(progress.id)
        return Response(StageProgressSerializer(progress).data)


class StageProgressViewSet(viewsets.ModelViewSet):
    queryset = models.StageProgress.objects.select_related("user", "stage").all()
    serializer_class = StageProgressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return models.StageProgress.objects.filter(user=self.request.user).select_related("stage")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class CohortEnrollmentViewSet(viewsets.ModelViewSet):
    queryset = models.CohortEnrollment.objects.select_related("user", "cohort").all()
    serializer_class = CohortEnrollmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return self.queryset
        return self.queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class CohortMessageViewSet(viewsets.ModelViewSet):
    queryset = models.CohortMessage.objects.select_related("sender", "room").all()
    serializer_class = CohortMessageSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        room = self.request.query_params.get("room")
        queryset = super().get_queryset()
        if room:
            return queryset.filter(room_id=room)
        return queryset

    def perform_create(self, serializer):
        room_id = self.request.data.get("room")
        if not room_id:
            raise serializers.ValidationError("room is required")
        serializer.save(sender=self.request.user, room_id=room_id)


class PointLedgerViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = models.PointLedger.objects.select_related("user").all()
    serializer_class = PointLedgerSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return self.queryset
        return self.queryset.filter(user=self.request.user)

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated], url_path="leaderboard")
    def leaderboard(self, request):
        rows = (
            models.PointLedger.objects.filter(is_reversed=False)
            .values("user__id", "user__username")
            .annotate(total=Sum("amount"))
            .order_by("-total")[:20]
        )
        return Response([{"user": row["user__username"], "total_points": row["total"] or 0} for row in rows])


class AchievementReadOnlyViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = models.Achievement.objects.all()
    serializer_class = AchievementSerializer
    permission_classes = [IsAdminOrReadOnly]
