"""Root Cause Explorer: evidence-backed hypothesis generator with explicit uncertainty."""

from typing import Dict, List, Tuple

from app.schemas import ClusterOut, RootCauseHypothesisOut


# Transparent rule library mapping textual/operational signals to service-delivery root-cause hypotheses.
_ROOT_CAUSE_RULES: List[Dict] = [
    {
        "id": "water_pressure_valve",
        "department": "Water Supply",
        "keywords": {"pressure", "valve", "booster", "tank", "morning", "दबाव", "टंकी", "नल"},
        "category": "Distribution Network Pressure & Valve Scheduling",
        "hypothesis": (
            "Possible tail-end distribution pressure imbalance, booster pump timing mismatch, "
            "or post-repair air-lock/contamination in the feeder pipeline causing repeat closures without pressure restoration."
        ),
        "limitations": [
            "Text similarity cannot directly measure pipeline hydraulic pressure (PSI) or valve positions.",
            "Requires PHE / municipal water-works field pressure logging to confirm exact junction fault.",
        ],
    },
    {
        "id": "water_sewer_contamination",
        "department": "Water Supply",
        "keywords": {"sewer", "dirty", "contaminated", "foul", "turbid", "मटमैला", "गंदा", "बदबूदार", "सीवर", "leak"},
        "category": "Cross-Contamination & Leaking Valve Chambers",
        "hypothesis": (
            "Possible cross-contamination from leaking distribution valve chambers or adjacent sewer lines "
            "during low-pressure suction cycles."
        ),
        "limitations": [
            "Symptom reports alone cannot pinpoint the exact breach point along the main line.",
            "Requires residual chlorine and turbidity lab testing at consumer taps.",
        ],
    },
    {
        "id": "electricity_dtr_overload",
        "department": "Electricity",
        "keywords": {"transformer", "voltage", "tripping", "feeder", "fuse", "overload", "वोल्टेज", "ट्रांसफार्मर", "ट्रिपिंग"},
        "category": "Peak-Load Distribution Transformer (DTR) Overload",
        "hypothesis": (
            "Possible peak-hour DTR phase imbalance or overloaded 11kV feeder; field teams appear to replace blown fuses "
            "reactively without load balancing or capacity augmentation, leading to repeat night-time trips."
        ),
        "limitations": [
            "Complaint narratives lack SCADA/feeder load amperes and phase-wise kVA readings.",
            "Substation load logs must be inspected before capital transformer upgrade decisions.",
        ],
    },
    {
        "id": "electricity_billing_meter",
        "department": "Electricity",
        "keywords": {"bill", "billing", "meter", "estimated", "average", "multiplying", "बिल", "मीटर", "औसत"},
        "category": "Meter-Reading Sync & Billing Master Configuration Error",
        "hypothesis": (
            "Possible meter-replacement multiplying-factor mismatch or AMR/reading sync failure causing recurring "
            "provisional/average billing cycles even after ticket closure."
        ),
        "limitations": [
            "Billing ledger master data is not integrated in this prototype dataset.",
            "Requires consumer billing audit and physical meter inspection.",
        ],
    },
    {
        "id": "road_drainage_washout",
        "department": "Road Maintenance",
        "keywords": {"pothole", "potholes", "drain", "drainage", "waterlogging", "patch", "wash", "नाली", "जलभराव", "गड्ढे"},
        "category": "Drainage Failure Causing Premature Road Patch Washout",
        "hypothesis": (
            "Possible recurring pavement failure driven by clogged stormwater drains overflowing onto asphalt "
            "combined with temporary cold-mix patching that washes out within weeks."
        ),
        "limitations": [
            "Cannot distinguish sub-base soil failure from surface drainage overflow without civil inspection.",
            "Weather/rainfall volume is not included in the complaint table.",
        ],
    },
    {
        "id": "road_utility_trench",
        "department": "Road Maintenance",
        "keywords": {"trench", "cable", "digging", "subsidence", "culvert", "खुदाई", "धंस", "गड्ढों"},
        "category": "Uncompacted Utility Trench Restoration",
        "hypothesis": (
            "Possible lack of post-trenching compaction standards and cross-department utility-cut coordination, "
            "causing newly patched road strips to sink repeatedly."
        ),
        "limitations": [
            "Utility excavation permits are external to the grievance dataset.",
            "Field core-compaction check required to verify contractor workmanship.",
        ],
    },
    {
        "id": "cert_portal_workflow",
        "department": "Public Service Certificates",
        "keywords": {"certificate", "otp", "portal", "e-sign", "patwari", "tehsil", "rejected", "प्रमाणपत्र", "पोर्टल", "ओटीपी"},
        "category": "Digital Workflow Bottleneck & Opaque Rejection Codes",
        "hypothesis": (
            "Possible e-District/Lok Seva portal OTP timeout, missing SMS notification trigger, or unstandardized "
            "Tehsil verifier queue causing citizens to submit repeated duplicate applications."
        ),
        "limitations": [
            "Server latency logs and NIC/MPOnline transaction traces are not available here.",
            "Requires IT portal telemetry to separate user upload errors from gateway timeouts.",
        ],
    },
    {
        "id": "municipal_waste_routing",
        "department": "Municipal Services",
        "keywords": {"garbage", "waste", "vehicle", "tipper", "collection", "bin", "कचरा", "वाहन", "सफाई", "गाड़ी"},
        "category": "Route Schedule Irregularity & Superficial Ticket Closure",
        "hypothesis": (
            "Possible broken door-to-door tipper route adherence or vehicle downtime in inner lanes, paired with "
            "ticket closures based on main-road inspection photos rather than ward-lane clearance."
        ),
        "limitations": [
            "Vehicle GPS/AVL route logs are outside the current CSV schema.",
            "Requires ward-level sanitation supervisor verification and fleet availability audit.",
        ],
    },
    {
        "id": "municipal_streetlight_timer",
        "department": "Municipal Services",
        "keywords": {"streetlight", "light", "timer", "feeder", "relay", "बंद", "स्ट्रीट", "लाइट", "टाइमर"},
        "category": "Feeder Timer Panel Fault Masquerading as Bulb Failures",
        "hypothesis": (
            "Possible faulty central feeder timer/relay tripping entire streetlight stretches during damp conditions, "
            "while crews only inspect individual LED fixtures."
        ),
        "limitations": [
            "Electrical feeder panel logs are not captured in complaint descriptions.",
            "Requires electrical maintenance crew testing at the feeder pillar box.",
        ],
    },
]


def _score_confidence(cluster: ClusterOut, keyword_hits: int) -> Tuple[str, float]:
    size_factor = min(1.0, cluster.complaint_count / 18.0) * 0.35
    sim_factor = min(1.0, cluster.avg_similarity_score / 0.65) * 0.30
    repeat_ratio = cluster.repeat_count / max(1, cluster.complaint_count)
    reopen_ratio = cluster.reopened_count / max(1, cluster.complaint_count)
    recurrence_factor = min(1.0, (repeat_ratio * 0.6 + reopen_ratio * 0.4)) * 0.25
    rule_factor = min(1.0, keyword_hits / 3.0) * 0.10

    score = round(min(0.92, max(0.32, size_factor + sim_factor + recurrence_factor + rule_factor)), 2)
    if score >= 0.72:
        return "High", score
    if score >= 0.52:
        return "Moderate", score
    return "Low", score


def generate_root_cause_hypotheses(clusters: List[ClusterOut]) -> List[RootCauseHypothesisOut]:
    """Generate explainable, non-factual root-cause hypotheses for every recurring cluster."""
    hypotheses: List[RootCauseHypothesisOut] = []

    for cluster in clusters:
        combined_text = " ".join(
            [cluster.service_category.lower(), *cluster.top_terms, *(ex.complaint_text.lower() for ex in cluster.examples)]
        )

        best_rule = None
        matched_terms: List[str] = []
        for rule in _ROOT_CAUSE_RULES:
            if rule["department"] != cluster.department:
                continue
            hits_list = sorted(kw for kw in rule["keywords"] if kw in combined_text)
            if len(hits_list) > len(matched_terms):
                matched_terms = hits_list
                best_rule = rule

        best_hits = len(matched_terms)
        if best_rule is None:
            category = f"Recurring {cluster.service_category} Delivery Gap"
            summary = (
                f"Possible recurring operational or SLA resolution gap in {cluster.department} ({cluster.service_category}); "
                "repeated similar complaints suggest initial ticket closures are not addressing the underlying defect."
            )
            limitations = [
                "No specific infrastructure fault rule matched strongly; hypothesis is inferred from repeat/reopen rates and text clustering.",
                "Field audit by the concerned department officer is required before systemic action.",
            ]
        else:
            category = best_rule["category"]
            summary = best_rule["hypothesis"]
            limitations = list(best_rule["limitations"])

        if cluster.complaint_count < 6:
            limitations.append(f"Small cluster sample (n={cluster.complaint_count}); interpret trends cautiously.")

        conf_level, conf_score = _score_confidence(cluster, best_hits)
        repeat_pct = round(100.0 * cluster.repeat_count / max(1, cluster.complaint_count), 1)
        reopen_pct = round(100.0 * cluster.reopened_count / max(1, cluster.complaint_count), 1)
        unresolved_pct = round(100.0 * cluster.unresolved_count / max(1, cluster.complaint_count), 1)
        span_days = max(1, (cluster.time_period_end - cluster.time_period_start).days)

        why_suggested = [
            f"{cluster.complaint_count} semantically similar complaints grouped across {', '.join(cluster.aggregated_locations[:3])} "
            f"over {span_days} days (avg TF-IDF cosine similarity: {cluster.avg_similarity_score:.2f}).",
            f"{repeat_pct}% marked repeat, {reopen_pct}% reopened, and {unresolved_pct}% ({cluster.unresolved_count}) remain unresolved.",
            (
                f"Matched service-delivery signal keywords ({', '.join(matched_terms[:5])}) alongside top TF-IDF terms: "
                f"{', '.join(cluster.top_terms[:5]) or cluster.service_category}."
                if matched_terms
                else f"Recurring bilingual/domain keywords detected: {', '.join(cluster.top_terms[:5]) or cluster.service_category}."
            ),
        ]

        hypotheses.append(
            RootCauseHypothesisOut(
                hypothesis_id=f"HYP-{cluster.cluster_key}",
                cluster_key=cluster.cluster_key,
                cluster_title=cluster.title,
                department=cluster.department,
                service_category=cluster.service_category,
                affected_districts=cluster.districts,
                related_complaint_count=cluster.complaint_count,
                time_period_start=cluster.time_period_start,
                time_period_end=cluster.time_period_end,
                hypothesis_summary=summary,
                root_cause_category=category,
                why_suggested=why_suggested,
                supporting_evidence=cluster.examples[:4],
                confidence_level=conf_level,
                confidence_score=conf_score,
                limitations=limitations,
            )
        )

    return hypotheses
