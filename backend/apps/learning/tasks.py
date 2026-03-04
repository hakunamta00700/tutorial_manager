from __future__ import annotations

from django.db import transaction

from . import models
from tutorial_manager.celery import app


@app.task
def award_stage_completion_points(progress_id: int) -> None:
    with transaction.atomic():
        progress = models.StageProgress.objects.select_related("user", "stage").get(id=progress_id)
        if models.PointLedger.objects.filter(user=progress.user, related_stage=progress.stage, reason="stage_completed").exists():
            return
        xp = 100
        models.PointLedger.objects.create(
            user=progress.user,
            amount=xp,
            reason="stage_completed",
            related_stage=progress.stage,
            is_reversed=False,
        )

