from __future__ import annotations

from django.urls import include, path
from rest_framework import routers

from . import views

router = routers.DefaultRouter()
router.register("courses", views.CourseViewSet, basename="course")
router.register("cohorts", views.CohortViewSet, basename="cohort")
router.register("stages", views.StageViewSet, basename="stage")
router.register("enrollments", views.CohortEnrollmentViewSet, basename="enrollment")
router.register("stage-progresses", views.StageProgressViewSet, basename="stage-progress")
router.register("messages", views.CohortMessageViewSet, basename="message")
router.register("points", views.PointLedgerViewSet, basename="point")
router.register("achievements", views.AchievementReadOnlyViewSet, basename="achievement")

urlpatterns = [
    path("", include(router.urls)),
]
