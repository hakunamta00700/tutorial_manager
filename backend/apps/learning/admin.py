from __future__ import annotations

from django.contrib import admin

from . import models


admin.site.register(models.Course)
admin.site.register(models.Cohort)
admin.site.register(models.Stage)
admin.site.register(models.StageElement)
admin.site.register(models.StageUnlockRequirement)
admin.site.register(models.CohortEnrollment)
admin.site.register(models.StageProgress)
admin.site.register(models.Achievement)
admin.site.register(models.UserAchievement)
admin.site.register(models.PointLedger)
admin.site.register(models.CohortChatRoom)
admin.site.register(models.CohortMessage)
