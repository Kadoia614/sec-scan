"""
Cron jobs for SecMatrix.
Run via django_crontab (configured in settings.CRONJOBS).
"""


def update_pentest_stats():
    """
    Recompute stats for all pentests that have stats_updated=False.
    Scheduled to run every 5 minutes.
    """
    from secmatrix.models import Pentest
    from secmatrix.stats_service import compute_pentest_stats

    outdated = Pentest.objects.filter(stats_updated=False, enabled=True)
    for pentest in outdated:
        try:
            compute_pentest_stats(pentest)
        except Exception as e:
            import logging
            logging.getLogger(__name__).error(
                f'Failed to compute stats for pentest {pentest.id}: {e}'
            )
