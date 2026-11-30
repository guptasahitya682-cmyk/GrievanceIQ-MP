"""Geographic Intelligence engine: privacy-safe district & zone aggregation."""

from collections import Counter, defaultdict
from typing import Dict, List, Optional

from app.models import Grievance
from app.schemas import ClusterOut, DistrictSummary


def build_geographic_summary(
    grievances: List[Grievance],
    clusters: List[ClusterOut],
    *,
    department: Optional[str] = None,
    district: Optional[str] = None,
) -> List[DistrictSummary]:
    """Aggregate grievance metrics by district and aggregated zone (never personal locations)."""
    filtered = [
        g for g in grievances
        if (not department or g.department == department)
        and (not district or g.district == district)
    ]
    by_district: Dict[str, List[Grievance]] = defaultdict(list)
    for g in filtered:
        by_district[g.district].append(g)

    cluster_counts_by_dist: Counter = Counter()
    for c in clusters:
        for d in c.districts:
            if not district or d == district:
                cluster_counts_by_dist[d] += 1

    summaries: List[DistrictSummary] = []
    for dist_name, items in by_district.items():
        total = len(items)
        repeat_cnt = sum(1 for g in items if g.repeat_indicator)
        reopened_cnt = sum(1 for g in items if g.reopened)
        unresolved_cnt = sum(1 for g in items if g.status in ("Open", "In Progress", "Reopened"))
        repeat_rate = round((repeat_cnt / total) * 100.0, 1) if total else 0.0

        dept_top = Counter(g.department for g in items).most_common(1)[0][0]
        svc_top = Counter(g.service_category for g in items).most_common(1)[0][0]

        # Hotspot score blends volume, repeat rate, and unresolved pressure (0-100 scale)
        hotspot_score = round(
            min(100.0, (total * 1.4) + (repeat_rate * 0.45) + (reopened_cnt * 1.2)),
            1,
        )

        # Aggregated zone breakdown (strictly aggregated wards/zones, zero personal addresses)
        zone_map: Dict[str, List[Grievance]] = defaultdict(list)
        for g in items:
            zone_map[g.aggregated_location].append(g)

        zone_breakdown = []
        for zone_name, z_items in sorted(zone_map.items(), key=lambda kv: len(kv[1]), reverse=True):
            zone_breakdown.append(
                {
                    "zone": zone_name,
                    "count": len(z_items),
                    "repeat_count": sum(1 for z in z_items if z.repeat_indicator),
                    "unresolved_count": sum(1 for z in z_items if z.status in ("Open", "In Progress", "Reopened")),
                    "top_service": Counter(z.service_category for z in z_items).most_common(1)[0][0],
                }
            )

        summaries.append(
            DistrictSummary(
                district=dist_name,
                total_complaints=total,
                repeat_complaints=repeat_cnt,
                repeat_rate_pct=repeat_rate,
                reopened_complaints=reopened_cnt,
                unresolved_complaints=unresolved_cnt,
                hotspot_score=hotspot_score,
                top_department=dept_top,
                top_service=svc_top,
                recurring_clusters=cluster_counts_by_dist.get(dist_name, 0),
                zone_breakdown=zone_breakdown,
            )
        )

    summaries.sort(key=lambda s: s.hotspot_score, reverse=True)
    return summaries
