"""
Service to compute and cache pentest dashboard stats into PentestStats table.
"""
from django.db.models import Count, Q, Min, Case, When, F
from django.utils import timezone


def compute_pentest_stats(pentest):
    """
    Compute all dashboard stats for a given pentest and store in PentestStats.
    Only runs if pentest.stats_updated is False.
    Returns the full stats dict.
    """
    from secmatrix.models import (
        Activity, DetectionLog, ResponseLog, Retest, RetestActivity,
        PentestMember, PentestRequirement, PentestStats, ActivityEvidence,
    )

    # ── activities_summary ──
    activities_qs = Activity.objects.filter(pentest=pentest, enabled=True)
    activities_by_status = dict(
        activities_qs.values_list('status').annotate(c=Count('id')).values_list('status', 'c')
    )
    activities_by_risk = dict(
        activities_qs.values_list('risk').annotate(c=Count('id')).values_list('risk', 'c')
    )

    total_activities = activities_qs.count()
    # Materialise the list so it can be iterated multiple times safely
    activities = list(activities_qs)
    finished_activities = activities_qs.exclude(status='running')
    finished_count = finished_activities.count()

    _upsert(pentest, 'activities_summary', {
        'total': total_activities,
        'by_status': activities_by_status,
        'by_risk': activities_by_risk,
        'total_evidences': ActivityEvidence.objects.filter(
            activity__pentest=pentest, activity__enabled=True, enabled=True,
        ).count(),
    })

    # ── detection_summary ──
    all_detections = DetectionLog.objects.filter(
        pentest=pentest, enabled=True, refuted=False,
    )
    total_detections = all_detections.count()
    tp_detections = all_detections.filter(is_true_positive=True, activity__isnull=False)
    fp_detections = all_detections.filter(is_true_positive=False)

    detected_activity_ids = tp_detections.values_list(
        'activity_id', flat=True
    ).distinct()
    detected_count = finished_activities.filter(id__in=detected_activity_ids).count()
    undetected_count = finished_count - detected_count

    # Per-activity breakdown — activities without detection log = not_detected
    # This ensures totals always equal total_activities for all breakdowns
    det_by_activity = {}
    for det in all_detections.filter(activity__isnull=False).values(
        'activity_id', 'status', 'status_tool', 'status_siem',
        'detection_method', 'confidence',
    ):
        det_by_activity[det['activity_id']] = det

    detection_by_status = {}
    detection_by_status_tool = {}
    detection_by_status_siem = {}
    detection_by_method = {}
    detection_by_confidence = {}
    for act in activities:
        d = det_by_activity.get(act.id)
        s = d['status'] if d else 'not_detected'
        st = d['status_tool'] if d else 'not_detected'
        ss = d['status_siem'] if d else 'not_detected'
        method = d['detection_method'] if d else 'sem_apontamento'
        conf = d['confidence'] if d else 'sem_apontamento'
        detection_by_status[s] = detection_by_status.get(s, 0) + 1
        detection_by_status_tool[st] = detection_by_status_tool.get(st, 0) + 1
        detection_by_status_siem[ss] = detection_by_status_siem.get(ss, 0) + 1
        detection_by_method[method] = detection_by_method.get(method, 0) + 1
        detection_by_confidence[conf] = detection_by_confidence.get(conf, 0) + 1

    # ── Per-tool heatmap: tool × status matrix with risk-weighted score ──
    from secmatrix.models import DetectionTool
    risk_weights = {'critical': 5, 'high': 4, 'medium': 3, 'low': 2, 'info': 1}
    status_weights = {
        'blocked': 1.0, 'partial_block': 0.7, 'detected': 0.5,
        'partial_detect': 0.3, 'not_detected': 0.0,
        'not_applicable': 0.0, 'not_integrated': 0.0,
    }

    # Build per-tool data: for each detection with tools, count status per tool
    tool_heatmap = {}  # tool_name -> {status -> count}
    tool_scores_data = {}  # tool_name -> [(status_weight, risk_weight), ...]

    dets_with_tools = all_detections.filter(
        activity__isnull=False,
    ).prefetch_related('tools').select_related('activity')

    # Blocking implies detection: also count as detected
    block_implies_detect = {
        'blocked': 'detected',
        'partial_block': 'partial_detect',
    }

    for det in dets_with_tools:
        act_risk = det.activity.risk or 'info'
        rw = risk_weights.get(act_risk, 1)
        st = det.status_tool
        sw = status_weights.get(st, 0)
        for tool in det.tools.all():
            tn = tool.name
            if tn not in tool_heatmap:
                tool_heatmap[tn] = {}
                tool_scores_data[tn] = []
            tool_heatmap[tn][st] = tool_heatmap[tn].get(st, 0) + 1
            if st in block_implies_detect:
                implied = block_implies_detect[st]
                tool_heatmap[tn][implied] = tool_heatmap[tn].get(implied, 0) + 1
            tool_scores_data[tn].append((sw, rw))

    # SIEM row: use status_siem for all detections with activity
    siem_heatmap = {}
    siem_scores = []
    for det in dets_with_tools:
        act_risk = det.activity.risk or 'info'
        rw = risk_weights.get(act_risk, 1)
        ss = det.status_siem
        sw = status_weights.get(ss, 0)
        siem_heatmap[ss] = siem_heatmap.get(ss, 0) + 1
        if ss in block_implies_detect:
            implied = block_implies_detect[ss]
            siem_heatmap[implied] = siem_heatmap.get(implied, 0) + 1
        siem_scores.append((sw, rw))

    # Compute scores: weighted sum / max possible across ALL activities
    # Activities not handled by the tool count as not_detected (sw=0)
    all_risk_weights = [risk_weights.get(a.risk or 'info', 1) for a in activities]
    total_max = sum(all_risk_weights)  # max if every activity were blocked (sw=1.0)

    def _calc_score(scores_list):
        if not scores_list or total_max == 0:
            return 0
        total = sum(sw * rw for sw, rw in scores_list)
        return round((total / total_max) * 5, 1)

    def _score_color(s):
        if s >= 4: return '#10b981'   # emerald
        if s >= 3: return '#eab308'   # yellow
        if s >= 2: return '#f97316'   # orange
        return '#ef4444'              # red

    tool_heatmap_rows = []
    for tn in tool_heatmap.keys():
        sc = _calc_score(tool_scores_data[tn])
        tool_heatmap_rows.append({
            'tool': tn,
            'by_status': tool_heatmap[tn],
            'score': sc,
            'score_color': _score_color(sc),
        })
    if siem_heatmap:
        sc = _calc_score(siem_scores)
        tool_heatmap_rows.append({
            'tool': 'SIEM',
            'by_status': siem_heatmap,
            'score': sc,
            'score_color': _score_color(sc),
        })

    # Sort by score descending, then by name ascending
    tool_heatmap_rows.sort(key=lambda r: (-r['score'], r['tool']))

    _upsert(pentest, 'tool_heatmap', {
        'rows': tool_heatmap_rows,
    })

    # ── Tactical Position × Severity heatmap ──
    from secmatrix.models import TacticalPosition
    position_data = {}  # position_name -> {risk -> count}
    position_detection = {}  # position_name -> {status -> count}
    position_scores_data = {}  # position_name -> [(status_weight, risk_weight), ...]

    position_names = dict(
        TacticalPosition.objects.filter(
            id__in=[a.tactical_position_id for a in activities if a.tactical_position_id],
            enabled=True,
        ).values_list('id', 'name')
    )

    for act in activities:
        if not act.tactical_position_id:
            continue
        pos_name = position_names.get(act.tactical_position_id)
        if not pos_name:
            continue
        act_risk = act.risk or 'info'
        if pos_name not in position_data:
            position_data[pos_name] = {}
            position_detection[pos_name] = {}
            position_scores_data[pos_name] = []
        position_data[pos_name][act_risk] = position_data[pos_name].get(act_risk, 0) + 1

        # Get best detection status for this activity (tool channel)
        det = all_detections.filter(activity=act).first()
        if det:
            st = det.status_tool
            sw = status_weights.get(st, 0)
            rw = risk_weights.get(act_risk, 1)
            position_detection[pos_name][st] = position_detection[pos_name].get(st, 0) + 1
            position_scores_data[pos_name].append((sw, rw))
        else:
            rw = risk_weights.get(act_risk, 1)
            position_scores_data[pos_name].append((0, rw))

    position_heatmap_rows = []
    for pos_name in position_data.keys():
        sc = _calc_score(position_scores_data[pos_name])
        total_acts = sum(position_data[pos_name].values())
        position_heatmap_rows.append({
            'position': pos_name,
            'by_risk': position_data[pos_name],
            'by_status': position_detection.get(pos_name, {}),
            'total': total_acts,
            'score': sc,
            'score_color': _score_color(sc),
        })

    position_heatmap_rows.sort(key=lambda r: (-r['score'], r['position']))

    _upsert(pentest, 'position_heatmap', {
        'rows': position_heatmap_rows,
    })

    # MTTD per channel (tool vs SIEM) — only true positives
    mttd_tool = _compute_channel_mttd(tp_detections, finished_activities, 'tool_detected_at')
    mttd_siem = _compute_channel_mttd(tp_detections, finished_activities, 'siem_detected_at')

    # MTTC per channel (tool vs SIEM)
    mttc_tool = _compute_channel_mttc(all_detections, 'tool_detected_at', 'tool_contained_at')
    mttc_siem = _compute_channel_mttc(all_detections, 'siem_detected_at', 'siem_contained_at')

    _upsert(pentest, 'detection_summary', {
        'total_detections': total_detections,
        'true_positives': tp_detections.count(),
        'false_positives': fp_detections.count(),
        'refuted': DetectionLog.objects.filter(
            pentest=pentest, enabled=True, refuted=True,
        ).count(),
        'detected_activities': detected_count,
        'undetected_activities': undetected_count,
        'by_method': detection_by_method,
        'by_status': detection_by_status,
        'by_status_tool': detection_by_status_tool,
        'by_status_siem': detection_by_status_siem,
        'by_confidence': detection_by_confidence,
        'mttd_tool_seconds': mttd_tool,
        'mttd_tool_formatted': _format_duration(mttd_tool),
        'mttd_siem_seconds': mttd_siem,
        'mttd_siem_formatted': _format_duration(mttd_siem),
        'mttc_tool_seconds': mttc_tool,
        'mttc_tool_formatted': _format_duration(mttc_tool),
        'mttc_siem_seconds': mttc_siem,
        'mttc_siem_formatted': _format_duration(mttc_siem),
    })

    # ── metrics (MTTD, MTTR, rates) ──
    mttd_seconds = _compute_mttd(tp_detections, finished_activities)
    mttr_seconds = _compute_mttr(pentest)

    # Coverage based on detection status (same logic as donut charts)
    _detected_statuses = ('blocked', 'partial_block', 'detected', 'partial_detect')
    tool_detected = sum(detection_by_status_tool.get(s, 0) for s in _detected_statuses)
    siem_detected = sum(detection_by_status_siem.get(s, 0) for s in _detected_statuses)
    # Overall coverage: activity detected by at least one channel
    overall_detected = sum(detection_by_status.get(s, 0) for s in _detected_statuses)

    detection_coverage = 0
    detection_coverage_tool = 0
    detection_coverage_siem = 0
    if total_activities > 0:
        detection_coverage = round((overall_detected / total_activities) * 100, 2)
        detection_coverage_tool = round((tool_detected / total_activities) * 100, 2)
        detection_coverage_siem = round((siem_detected / total_activities) * 100, 2)

    false_positive_rate = 0
    if total_detections > 0:
        false_positive_rate = round((fp_detections.count() / total_detections) * 100, 2)

    # Simulation efficiency
    activities_with_response = ResponseLog.objects.filter(
        detection__pentest=pentest,
        detection__enabled=True,
        detection__refuted=False,
        detection__is_true_positive=True,
        detection__activity__isnull=False,
        enabled=True,
        response_completed_at__isnull=False,
    ).values_list('detection__activity_id', flat=True).distinct()

    fully_handled = finished_activities.filter(id__in=activities_with_response).count()

    simulation_efficiency = 0
    if total_activities > 0:
        simulation_efficiency = round((fully_handled / total_activities) * 100, 2)

    _upsert(pentest, 'metrics', {
        'mttd_seconds': mttd_seconds,
        'mttd_formatted': _format_duration(mttd_seconds),
        'mttr_seconds': mttr_seconds,
        'mttr_formatted': _format_duration(mttr_seconds),
        'detection_coverage': detection_coverage,
        'detection_coverage_tool': detection_coverage_tool,
        'detection_coverage_siem': detection_coverage_siem,
        'false_positive_rate': false_positive_rate,
        'simulation_efficiency': simulation_efficiency,
        'fully_handled_activities': fully_handled,
    })

    # ── response_summary ──
    all_responses = ResponseLog.objects.filter(
        detection__pentest=pentest,
        detection__enabled=True,
        enabled=True,
    )
    response_by_status = dict(
        all_responses.values_list('status')
        .annotate(c=Count('id'))
        .values_list('status', 'c')
    )

    _upsert(pentest, 'response_summary', {
        'total': all_responses.count(),
        'by_status': response_by_status,
    })

    # ── retest_summary ──
    retests = Retest.objects.filter(pentest=pentest, enabled=True)
    retest_activities = RetestActivity.objects.filter(
        retest__pentest=pentest, retest__enabled=True, enabled=True,
    )
    retest_by_status = dict(
        retest_activities.values_list('status')
        .annotate(c=Count('id'))
        .values_list('status', 'c')
    )

    _upsert(pentest, 'retest_summary', {
        'total_retests': retests.count(),
        'total_retest_activities': retest_activities.count(),
        'by_status': retest_by_status,
    })

    # ── team_summary ──
    members = PentestMember.objects.filter(pentest=pentest, enabled=True)
    team_counts = dict(
        members.values_list('team').annotate(c=Count('id')).values_list('team', 'c')
    )

    _upsert(pentest, 'team_summary', {
        'total_members': members.count(),
        'by_team': team_counts,
    })

    # ── requirements_summary ──
    requirements = PentestRequirement.objects.filter(pentest=pentest, enabled=True)
    req_by_type = dict(
        requirements.values_list('requirement_type')
        .annotate(c=Count('id'))
        .values_list('requirement_type', 'c')
    )
    fulfilled_count = requirements.filter(fulfilled=True).count()

    _upsert(pentest, 'requirements_summary', {
        'total': requirements.count(),
        'fulfilled': fulfilled_count,
        'pending': requirements.count() - fulfilled_count,
        'by_type': req_by_type,
    })

    # ── risk_timeline (activities by risk over time) ──
    activity_timeline = list(
        activities_qs.filter(start_datetime__isnull=False)
        .values('risk', 'start_datetime', 'status')
        .order_by('start_datetime')[:500]
    )
    # Serialize datetimes
    for item in activity_timeline:
        if item.get('start_datetime'):
            item['start_datetime'] = item['start_datetime'].isoformat()

    _upsert(pentest, 'risk_timeline', {
        'items': activity_timeline,
    })

    # Mark stats as updated
    from secmatrix.dbmodels.pentest import Pentest
    Pentest.objects.filter(id=pentest.id).update(stats_updated=True)

    # Return all stats
    return get_pentest_stats(pentest)


def get_pentest_stats(pentest):
    """Return all cached stats for a pentest as a single dict."""
    from secmatrix.models import PentestStats

    stats = PentestStats.objects.filter(
        pentest=pentest, enabled=True,
    ).values_list('stats_key', 'stats_data')

    return {key: data for key, data in stats}


def get_or_compute_stats(pentest):
    """Return cached stats if up-to-date, otherwise recompute."""
    pentest.refresh_from_db(fields=['stats_updated'])
    if not pentest.stats_updated:
        return compute_pentest_stats(pentest)
    return get_pentest_stats(pentest)


def _upsert(pentest, key, data):
    """Insert or update a stats entry."""
    from secmatrix.models import PentestStats
    PentestStats.objects.update_or_create(
        pentest=pentest,
        stats_key=key,
        defaults={'stats_data': data, 'enabled': True},
    )


def _compute_mttd(tp_detections, finished_activities):
    """Compute Mean Time To Detect in seconds.

    Uses the earliest real detection timestamp across channels
    (tool_detected_at / siem_detected_at) instead of detected_at,
    which is just the form-submission timestamp.
    """
    earliest = tp_detections.filter(
        activity__start_datetime__isnull=False,
    ).filter(
        Q(tool_detected_at__isnull=False) | Q(siem_detected_at__isnull=False),
    ).annotate(
        real_detected_at=Case(
            When(
                tool_detected_at__isnull=False,
                siem_detected_at__isnull=False,
                then=Case(
                    When(tool_detected_at__lte=F('siem_detected_at'), then=F('tool_detected_at')),
                    default=F('siem_detected_at'),
                ),
            ),
            When(tool_detected_at__isnull=False, then=F('tool_detected_at')),
            default=F('siem_detected_at'),
        ),
    ).values('activity_id').annotate(first_detected=Min('real_detected_at'))

    total_time = 0
    count = 0
    for entry in earliest:
        activity = finished_activities.filter(id=entry['activity_id']).first()
        if activity and activity.start_datetime:
            delta = (entry['first_detected'] - activity.start_datetime).total_seconds()
            if delta >= 0:
                total_time += delta
                count += 1

    return round(total_time / count, 2) if count > 0 else None


def _compute_mttr(pentest):
    """Compute Mean Time To Respond in seconds."""
    completed_responses = ResponseLog.objects.filter(
        detection__pentest=pentest,
        detection__enabled=True,
        detection__refuted=False,
        enabled=True,
        response_completed_at__isnull=False,
    ).select_related('detection')

    total_time = 0
    count = 0
    for resp in completed_responses:
        delta = (resp.response_completed_at - resp.detection.detected_at).total_seconds()
        if delta >= 0:
            total_time += delta
            count += 1

    return round(total_time / count, 2) if count > 0 else None


def _compute_channel_mttd(detections, finished_activities, timestamp_field):
    """Compute Mean Time To Detect for a specific channel (tool or siem)."""
    earliest = detections.filter(
        **{f'{timestamp_field}__isnull': False},
        activity__isnull=False,
        activity__start_datetime__isnull=False,
    ).values('activity_id').annotate(first_detected=Min(timestamp_field))

    total_time = 0
    count = 0
    for entry in earliest:
        activity = finished_activities.filter(id=entry['activity_id']).first()
        if activity and activity.start_datetime:
            delta = (entry['first_detected'] - activity.start_datetime).total_seconds()
            if delta >= 0:
                total_time += delta
                count += 1

    return round(total_time / count, 2) if count > 0 else None


def _compute_channel_mttc(detections, detected_field, contained_field):
    """Compute Mean Time To Contain for a specific channel (tool or siem)."""
    qs = detections.filter(
        **{
            f'{detected_field}__isnull': False,
            f'{contained_field}__isnull': False,
        },
    ).values(detected_field, contained_field)

    total_time = 0
    count = 0
    for entry in qs:
        delta = (entry[contained_field] - entry[detected_field]).total_seconds()
        if delta >= 0:
            total_time += delta
            count += 1

    return round(total_time / count, 2) if count > 0 else None


# Import at module level for _compute_mttr
from secmatrix.dbmodels.response_log import ResponseLog


def _format_duration(seconds):
    """Format seconds into a human-readable duration string."""
    if seconds is None:
        return None
    seconds = int(seconds)
    if seconds < 60:
        return f'{seconds}s'
    minutes = seconds // 60
    secs = seconds % 60
    if minutes < 60:
        return f'{minutes}m {secs}s'
    hours = minutes // 60
    mins = minutes % 60
    if hours < 24:
        return f'{hours}h {mins}m'
    days = hours // 24
    hrs = hours % 24
    return f'{days}d {hrs}h {mins}m'
