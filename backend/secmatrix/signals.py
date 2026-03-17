from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

from secmatrix.dbmodels.activity import Activity
from secmatrix.dbmodels.activity_evidence import ActivityEvidence
from secmatrix.dbmodels.detection_log import DetectionLog
from secmatrix.dbmodels.response_log import ResponseLog
from secmatrix.dbmodels.detection_evidence import DetectionEvidence
from secmatrix.dbmodels.retest import Retest, RetestActivity
from secmatrix.dbmodels.retest_evidence import RetestEvidence
from secmatrix.dbmodels.pentest_requirement import PentestRequirement
from secmatrix.dbmodels.pentest_member import PentestMember


def _invalidate_pentest_stats(pentest_id):
    """Set stats_updated=False on the given pentest."""
    if not pentest_id:
        return
    from secmatrix.dbmodels.pentest import Pentest
    Pentest.objects.filter(id=pentest_id).update(stats_updated=False)


def _get_pentest_id(instance):
    """Extract pentest_id from various model instances."""
    # Direct FK to pentest
    if hasattr(instance, 'pentest_id') and instance.pentest_id:
        return instance.pentest_id

    # Evidence linked to activity
    if hasattr(instance, 'activity_id') and instance.activity_id:
        try:
            return Activity.objects.filter(
                id=instance.activity_id
            ).values_list('pentest_id', flat=True).first()
        except Exception:
            return None

    # Detection evidence -> detection -> pentest
    if hasattr(instance, 'detection_id') and instance.detection_id:
        try:
            return DetectionLog.objects.filter(
                id=instance.detection_id
            ).values_list('pentest_id', flat=True).first()
        except Exception:
            return None

    # Response evidence -> response -> detection -> pentest
    if hasattr(instance, 'response_id') and instance.response_id:
        try:
            return ResponseLog.objects.filter(
                id=instance.response_id
            ).values_list('detection__pentest_id', flat=True).first()
        except Exception:
            return None

    # RetestActivity -> retest -> pentest
    if isinstance(instance, RetestActivity):
        try:
            return Retest.objects.filter(
                id=instance.retest_id
            ).values_list('pentest_id', flat=True).first()
        except Exception:
            return None

    # RetestEvidence -> retest_activity -> retest -> pentest
    if isinstance(instance, RetestEvidence):
        try:
            return RetestActivity.objects.filter(
                id=instance.retest_activity_id
            ).values_list('retest__pentest_id', flat=True).first()
        except Exception:
            return None

    return None


# Models that directly have pentest_id
DIRECT_PENTEST_MODELS = [
    Activity, DetectionLog, Retest, PentestRequirement, PentestMember,
]

# Models that need traversal to find pentest_id
INDIRECT_PENTEST_MODELS = [
    ActivityEvidence, ResponseLog, DetectionEvidence,
    RetestActivity, RetestEvidence,
]

ALL_TRACKED_MODELS = DIRECT_PENTEST_MODELS + INDIRECT_PENTEST_MODELS


def _on_change(sender, instance, **kwargs):
    pentest_id = _get_pentest_id(instance)
    _invalidate_pentest_stats(pentest_id)


def register_signals():
    """Register post_save and post_delete signals for all tracked models."""
    for model in ALL_TRACKED_MODELS:
        post_save.connect(
            _on_change,
            sender=model,
            dispatch_uid=f'invalidate_stats_{model.__name__}_save',
        )
        post_delete.connect(
            _on_change,
            sender=model,
            dispatch_uid=f'invalidate_stats_{model.__name__}_delete',
        )
