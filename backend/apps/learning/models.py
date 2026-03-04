from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.text import slugify


class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Course(TimestampedModel):
    title = models.CharField(max_length=140)
    slug = models.SlugField(max_length=150, unique=True, blank=True)
    language = models.CharField(max_length=40, default="Korean")
    description = models.TextField(blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="owned_courses",
    )
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["title"]

    def __str__(self) -> str:
        return self.title

    def save(self, *args: object, **kwargs: object) -> None:
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)


class Cohort(TimestampedModel):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="cohorts")
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=1)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["course_id", "order", "name"]
        unique_together = ("course", "slug")

    def __str__(self) -> str:
        return f"{self.course.title} - {self.name}"

    def save(self, *args: object, **kwargs: object) -> None:
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Stage(TimestampedModel):
    class StageType(models.TextChoices):
        INTRO = "intro", "개요"
        LESSON = "lesson", "강의"
        PRACTICE = "practice", "실습"
        QUIZ = "quiz", "퀴즈"
        PROJECT = "project", "프로젝트"
        COMMUNITY = "community", "운영자 소통"

    cohort = models.ForeignKey(Cohort, on_delete=models.CASCADE, related_name="stages")
    number = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=120)
    slug = models.SlugField(max_length=150, blank=True)
    stage_type = models.CharField(max_length=20, choices=StageType.choices, default=StageType.LESSON)
    learning_objective = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=1)
    is_free = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["cohort_id", "order", "number"]
        unique_together = ("cohort", "number")

    def __str__(self) -> str:
        return f"{self.cohort.name} - Step {self.number}: {self.title}"

    def save(self, *args: object, **kwargs: object) -> None:
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)


class StageUnlockRequirement(TimestampedModel):
    stage = models.ForeignKey(Stage, on_delete=models.CASCADE, related_name="requirements")
    prerequisite_stage = models.ForeignKey(Stage, on_delete=models.CASCADE, related_name="unlocks")
    required_score = models.PositiveSmallIntegerField(default=80)

    class Meta:
        unique_together = ("stage", "prerequisite_stage")

    def __str__(self) -> str:
        return f"{self.stage} requires {self.prerequisite_stage} >= {self.required_score}"


class StageElement(TimestampedModel):
    class ElementType(models.TextChoices):
        LECTURE_PAGE = "lecture", "강의 페이지"
        PRACTICE_PAGE = "practice", "실습 페이지"
        QUIZ_PAGE = "quiz", "퀴즈"
        PROJECT_PAGE = "project", "프로젝트"
        LIVE_SESS = "live", "실시간 커뮤니케이션"
        ASSET = "asset", "첨부 자료"

    stage = models.ForeignKey(Stage, on_delete=models.CASCADE, related_name="elements")
    element_type = models.CharField(max_length=20, choices=ElementType.choices)
    title = models.CharField(max_length=120)
    order = models.PositiveSmallIntegerField(default=1)
    body = models.JSONField(default=dict, blank=True)
    is_required = models.BooleanField(default=True)

    class Meta:
        ordering = ["stage_id", "order"]

    def __str__(self) -> str:
        return f"{self.stage.title} / {self.element_type} - {self.title}"


class CohortEnrollment(TimestampedModel):
    class EnrollmentStatus(models.TextChoices):
        ACTIVE = "active", "활성"
        EXPIRED = "expired", "만료"
        CANCELLED = "cancelled", "취소"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cohort_enrollments")
    cohort = models.ForeignKey(Cohort, on_delete=models.CASCADE, related_name="enrollments")
    status = models.CharField(max_length=20, choices=EnrollmentStatus.choices, default=EnrollmentStatus.ACTIVE)
    started_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("user", "cohort")

    def __str__(self) -> str:
        return f"{self.user} - {self.cohort}"


class StageProgress(TimestampedModel):
    class ProgressStatus(models.TextChoices):
        NOT_STARTED = "not_started", "미시작"
        IN_PROGRESS = "in_progress", "진행중"
        COMPLETED = "completed", "완료"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="stage_progresses")
    stage = models.ForeignKey(Stage, on_delete=models.CASCADE, related_name="progresses")
    status = models.CharField(max_length=20, choices=ProgressStatus.choices, default=ProgressStatus.NOT_STARTED)
    score = models.PositiveSmallIntegerField(default=0)
    xp_earned = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("user", "stage")

    def __str__(self) -> str:
        return f"{self.user} - {self.stage} ({self.status})"


class Achievement(TimestampedModel):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=150, unique=True, blank=True)
    description = models.TextField(blank=True)
    criteria = models.JSONField(default=dict, blank=True)
    xp_reward = models.PositiveIntegerField(default=0)

    def __str__(self) -> str:
        return self.name

    def save(self, *args: object, **kwargs: object) -> None:
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class UserAchievement(TimestampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="achievements")
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE, related_name="winners")
    reason = models.CharField(max_length=180)

    class Meta:
        unique_together = ("user", "achievement")


class PointLedger(TimestampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="point_history")
    amount = models.IntegerField()
    reason = models.CharField(max_length=180)
    related_stage = models.ForeignKey(Stage, on_delete=models.SET_NULL, null=True, blank=True, related_name="point_records")
    is_reversed = models.BooleanField(default=False)


class CohortChatRoom(TimestampedModel):
    cohort = models.OneToOneField(Cohort, on_delete=models.CASCADE, related_name="chat_room")


class CohortMessage(TimestampedModel):
    room = models.ForeignKey(CohortChatRoom, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chat_messages")
    text = models.TextField()
    is_operator_only = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at"]
