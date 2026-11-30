"""Deterministic synthetic demo dataset generator for GrievanceIQ MP.

Generates >= 150 realistic, anonymized bilingual grievances across 5 Madhya Pradesh districts
and 5 public service departments with embedded recurring root-cause patterns, reopened tickets,
and pre/post intervention time windows.

DISCLAIMER: Strictly SYNTHETIC DEMO DATA for prototype testing. Not actual CM Helpline 181 data.
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, List

from sqlalchemy.orm import Session

from app.models import Dataset, Grievance, Intervention
from app.services.audit_service import record_audit_log
from app.services.text_normalizer import redact_pii


# Anchor dates relative to fixed deterministic timeline (Oct 2026 - Nov 2026)
_BASE_START = datetime(2026, 9, 15, 8, 30, tzinfo=timezone.utc)


def _pattern_specs() -> List[Dict]:
    """Define recurring service-delivery issue families across MP districts."""
    return [
        # 1. Bhopal Water Supply - Pipeline pressure drop & contamination in Zone-3 / Kolar Sector
        {
            "department": "Water Supply",
            "service_category": "Piped Water Supply & Pressure",
            "district": "Bhopal",
            "zones": ["Kolar Zone-3 (Aggregated)", "Arera Sector-B (Aggregated)"],
            "count": 20,
            "start_day": 5,
            "span_days": 65,
            "reopen_rate": 0.45,
            "repeat_rate": 0.75,
            "status_pattern": ["Reopened", "Open", "In Progress", "Resolved"],
            "templates": [
                ("en", "Morning water supply pressure is extremely low in Kolar Zone-3 for past 10 days; overhead tanks remain empty after valve schedule change."),
                ("hi", "कोलार ज़ोन-3 में सुबह नल का पानी बहुत कम दबाव से आ रहा है, 10 दिनों से टंकी नहीं भर रही और पानी भी मटमैला है।"),
                ("en", "Dirty foul-smelling water coming through main distribution pipeline after repair work; repeat complaint after temporary closure."),
                ("hi", "पाइपलाइन मरम्मत के बाद से गंदा और बदबूदार पेयजल आ रहा है, पिछली शिकायत बिना स्थायी समाधान के बंद कर दी गई।"),
                ("en", "Booster pump feeder line fails during morning hours causing zero water supply on alternate days in Kolar Zone-3."),
            ],
            "resolution": "Temporary valve adjustment done; pressure dropped again after 4 days.",
        },
        # 2. Indore Electricity - Feeder transformer voltage fluctuation & evening outages
        {
            "department": "Electricity",
            "service_category": "Distribution Transformer & Voltage",
            "district": "Indore",
            "zones": ["Vijay Nagar Zone-2 (Aggregated)", "Rau Industrial Corridor (Aggregated)"],
            "count": 22,
            "start_day": 12,
            "span_days": 60,
            "reopen_rate": 0.40,
            "repeat_rate": 0.72,
            "status_pattern": ["Open", "Reopened", "In Progress", "Open"],
            "templates": [
                ("en", "Repeated evening voltage fluctuation and transformer tripping between 7 PM and 11 PM in Vijay Nagar Zone-2 damaging appliances."),
                ("hi", "विजय नगर ज़ोन-2 में शाम 7 से 11 बजे के बीच बार-बार वोल्टेज उतार-चढ़ाव और ट्रांसफार्मर ट्रिपिंग से बिजली कटौती हो रही है।"),
                ("en", "11kV feeder trips every night due to overloaded distribution transformer; line staff reset fuse temporarily without load balancing."),
                ("hi", "ओवरलोड ट्रांसफार्मर के कारण हर रात बिजली बंद हो जाती है, केवल फ्यूज बदलकर शिकायत बंद कर दी जाती है।"),
                ("en", "Unscheduled power cuts 3 to 4 times daily in Rau corridor; voltage drops below 160V during peak evening hours."),
            ],
            "resolution": "Fuse replaced on DTR; tripping recurred within 48 hours.",
        },
        # 3. Jabalpur Road Maintenance - Post-monsoon potholes & drain overflow at arterial junction
        {
            "department": "Road Maintenance",
            "service_category": "Road Patching & Stormwater Drainage",
            "district": "Jabalpur",
            "zones": ["Wright Town Ward-12 (Aggregated)", "Madan Mahal Chowk Zone (Aggregated)"],
            "count": 18,
            "start_day": 2,
            "span_days": 55,
            "reopen_rate": 0.35,
            "repeat_rate": 0.67,
            "status_pattern": ["Resolved", "Resolved", "In Progress", "Reopened"],
            "templates": [
                ("en", "Deep potholes and waterlogging near Madan Mahal junction causing severe traffic congestion and two-wheeler skids."),
                ("hi", "मदन महल चौक के पास सड़क पर गहरे गड्ढे और नाली जाम होने से जलभराव हो रहा है, दोपहिया वाहन फिसल रहे हैं।"),
                ("en", "Cold-mix road patch washed away again within two weeks because blocked roadside stormwater drain overflows onto carriageway."),
                ("hi", "सड़क की अस्थायी मरम्मत दो सप्ताह में फिर उखड़ गई क्योंकि बगल की नाली से पानी सड़क पर बहता रहता है।"),
                ("en", "Clogged culvert and broken asphalt stretch near Wright Town Ward-12; repeated grievances closed after gravel filling."),
            ],
            "resolution": "Stormwater drain desilted and hot-mix resurfacing completed in phase-1.",
        },
        # 4. Gwalior Public Service Certificates - Portal OTP & Tehsil verification bottleneck
        {
            "department": "Public Service Certificates",
            "service_category": "Income, Caste & Domicile Certificates",
            "district": "Gwalior",
            "zones": ["Lashkar Tehsil Cluster (Aggregated)", "Morar Lok Seva Zone (Aggregated)"],
            "count": 19,
            "start_day": 18,
            "span_days": 56,
            "reopen_rate": 0.32,
            "repeat_rate": 0.74,
            "status_pattern": ["Open", "In Progress", "Reopened", "Open"],
            "templates": [
                ("en", "Domicile and income certificate application pending beyond SLA at Lashkar Lok Seva Kendra due to portal OTP timeout and Patwari e-sign queue."),
                ("hi", "लश्कर लोक सेवा केंद्र में आय और निवास प्रमाणपत्र आवेदन 20 दिनों से लंबित है, पोर्टल ओटीपी विफल होने से सत्यापन अटका है।"),
                ("en", "Caste certificate rejected without clear reason code on e-district portal; applicant forced to re-apply multiple times."),
                ("hi", "ई-डिस्ट्रिक्ट पोर्टल पर जाति प्रमाणपत्र बिना स्पष्ट कारण के निरस्त हो रहा है, बार-बार आवेदन करना पड़ रहा है।"),
                ("en", "Digital signature verification error on Lok Seva certificate download; citizen visits centre repeatedly for corrected copy."),
            ],
            "resolution": "Application forwarded to Tehsil verifier queue; pending digital signature.",
        },
        # 5. Ujjain Municipal Services - Waste collection delay & open drain overflow
        {
            "department": "Municipal Services",
            "service_category": "Solid Waste Collection & Sanitation",
            "district": "Ujjain",
            "zones": ["Freeganj Ward-9 (Aggregated)", "Nanakheda Zone-4 (Aggregated)"],
            "count": 18,
            "start_day": 20,
            "span_days": 54,
            "reopen_rate": 0.39,
            "repeat_rate": 0.78,
            "status_pattern": ["Open", "Reopened", "Open", "In Progress"],
            "templates": [
                ("en", "Door-to-door garbage collection vehicle has skipped Freeganj Ward-9 lanes for 6 days; waste overflowing near secondary bin."),
                ("hi", "फ्रीगंज वार्ड-9 में कचरा संग्रहण वाहन 6 दिनों से नहीं आया है, कचरा पॉइंट पर गंदगी और बदबू फैल रही है।"),
                ("en", "Broken tipper vehicle schedule causes weekly garbage pileup and choked roadside drains in Nanakheda Zone-4."),
                ("hi", "नानाखेड़ा ज़ोन-4 में सफाई गाड़ी अनियमित आने से कचरा जमा होकर नाली में जा रहा है और मच्छर बढ़ रहे हैं।"),
                ("en", "Sanitation complaint closed with photo of empty main road while inner ward lane waste dump remains uncleared."),
            ],
            "resolution": "Special cleanliness drive logged; route irregularity persisted next week.",
        },
        # 6. Indore Water Supply - Acute recent spike (last 14 days) for Early Warning Centre
        {
            "department": "Water Supply",
            "service_category": "Pipeline Burst & Contamination",
            "district": "Indore",
            "zones": ["Bhawarkua Sector-4 (Aggregated)", "Sudama Nagar Zone (Aggregated)"],
            "count": 16,
            "start_day": 54,
            "span_days": 18,
            "reopen_rate": 0.50,
            "repeat_rate": 0.81,
            "status_pattern": ["Open", "Reopened", "Open", "Open"],
            "templates": [
                ("en", "Sudden sewer water mixing in Narmada drinking water pipeline in Bhawarkua Sector-4; foul smell and turbid supply."),
                ("hi", "भंवरकुआं सेक्टर-4 में नर्मदा पेयजल पाइपलाइन में सीवर का पानी मिल रहा है, पिछले सप्ताह से लगातार गंदा पानी आ रहा है।"),
                ("en", "Main distribution valve chamber leaking heavily causing muddy drinking water across Sudama Nagar Zone."),
                ("hi", "सुदामा नगर ज़ोन में वॉल्व चैंबर लीक होने से घरों में दूषित और बदबूदार पानी आ रहा है।"),
            ],
            "resolution": None,
        },
        # 7. Bhopal Streetlights & Municipal - Secondary recurring pattern
        {
            "department": "Municipal Services",
            "service_category": "Streetlight Maintenance",
            "district": "Bhopal",
            "zones": ["MP Nagar Zone-1 (Aggregated)", "Shahpura Ward-48 (Aggregated)"],
            "count": 14,
            "start_day": 10,
            "span_days": 58,
            "reopen_rate": 0.28,
            "repeat_rate": 0.64,
            "status_pattern": ["Open", "Resolved", "Reopened", "In Progress"],
            "templates": [
                ("en", "Entire stretch of 18 LED streetlights dark along MP Nagar arterial lane due to faulty timer feeder box."),
                ("hi", "एमपी नगर मुख्य मार्ग पर टाइमर पैनल खराब होने से 18 स्ट्रीट लाइट एक साथ बंद हैं, रात में अंधेरा रहता है।"),
                ("en", "Streetlight feeder timer trips after rain leaving Shahpura pedestrian stretch unlit despite bulb replacement."),
            ],
            "resolution": "Individual LED drivers checked; feeder timer relay needs replacement.",
        },
        # 8. Gwalior Electricity - Smart meter & erratic high billing
        {
            "department": "Electricity",
            "service_category": "Meter Reading & Billing Accuracy",
            "district": "Gwalior",
            "zones": ["City Centre Zone-1 (Aggregated)", "Thatipur Sector (Aggregated)"],
            "count": 13,
            "start_day": 15,
            "span_days": 52,
            "reopen_rate": 0.31,
            "repeat_rate": 0.69,
            "status_pattern": ["Open", "In Progress", "Reopened", "Resolved"],
            "templates": [
                ("en", "Estimated average electricity bill issued for 3 consecutive cycles despite functional smart meter in City Centre Zone-1."),
                ("hi", "सिटी सेंटर ज़ोन-1 में मीटर सही होने के बावजूद लगातार 3 महीने से औसत अनुमानित बिजली बिल भेजा जा रहा है।"),
                ("en", "Sudden 4x spike in monthly electricity bill due to wrong multiplying factor after meter replacement in Thatipur."),
            ],
            "resolution": "Provisional bill correction requested; billing master factor pending audit.",
        },
        # 9. Jabalpur Public Service Certificates - Birth/Marriage & Revenue copy delays
        {
            "department": "Public Service Certificates",
            "service_category": "Birth, Marriage & Land Record Copies",
            "district": "Jabalpur",
            "zones": ["Civil Lines Kendra (Aggregated)", "Ranjhi Zone-2 (Aggregated)"],
            "count": 11,
            "start_day": 22,
            "span_days": 48,
            "reopen_rate": 0.27,
            "repeat_rate": 0.55,
            "status_pattern": ["In Progress", "Open", "Resolved", "Reopened"],
            "templates": [
                ("en", "Certified Khasra and land record copy delayed 18 days because citizen SMS alert never triggers after document upload."),
                ("hi", "सिविल लाइंस केंद्र में खसरा और भूमि अभिलेख प्रमाणित प्रति 18 दिनों से लंबित है, एसएमएस अलर्ट नहीं मिल रहा।"),
                ("en", "Birth certificate spelling correction ticket closed without updating municipal portal record."),
            ],
            "resolution": "Record queued at tehsil desk; SMS gateway sync delayed.",
        },
        # 10. Ujjain Road Maintenance - Pre-monsoon / festival corridor road repairs (recent emergence)
        {
            "department": "Road Maintenance",
            "service_category": "Road Surface & Culvert Repair",
            "district": "Ujjain",
            "zones": ["Mahakal Approach Zone (Aggregated)", "Dewas Road Sector (Aggregated)"],
            "count": 11,
            "start_day": 46,
            "span_days": 24,
            "reopen_rate": 0.36,
            "repeat_rate": 0.64,
            "status_pattern": ["Open", "Open", "In Progress", "Reopened"],
            "templates": [
                ("en", "Repeated trench subsidence after utility cable digging on Dewas Road Sector causing deep ruts and dust."),
                ("hi", "देवास रोड सेक्टर में केबल खुदाई के बाद सड़क धंस रही है, गड्ढों और धूल से यात्रियों को परेशानी हो रही है।"),
                ("en", "Damaged speed breaker and broken shoulder along Mahakal approach corridor after utility pipeline repair."),
            ],
            "resolution": None,
        },
    ]


def generate_synthetic_records() -> List[Dict]:
    """Build 162 deterministic synthetic records (well above the 120 minimum)."""
    records: List[Dict] = []
    counter = 1001

    for spec in _pattern_specs():
        count = spec["count"]
        templates = spec["templates"]
        zones = spec["zones"]
        statuses = spec["status_pattern"]

        for idx in range(count):
            lang, raw_text = templates[idx % len(templates)]
            zone = zones[idx % len(zones)]
            day_offset = spec["start_day"] + int((idx / max(1, count - 1)) * spec["span_days"])
            created_at = _BASE_START + timedelta(days=day_offset, hours=(idx * 3) % 12, minutes=(idx * 17) % 60)

            # For Jabalpur Road Maintenance, simulate drop in last 20 days after intervention!
            if spec["district"] == "Jabalpur" and spec["department"] == "Road Maintenance" and day_offset > 42:
                if idx % 2 == 0:
                    created_at = _BASE_START + timedelta(days=20 + (idx % 12), hours=10)

            status = statuses[idx % len(statuses)]
            reopened = status == "Reopened" or ((idx % 10) / 10.0 < spec["reopen_rate"] and status != "Open")
            repeat_indicator = (idx % 10) / 10.0 < spec["repeat_rate"]
            if status == "Reopened":
                reopened = True
                repeat_indicator = True

            # Slight natural text variation while preserving core recurring semantics
            suffix = f" [Synthetic Ref Batch-{idx % 4 + 1}]" if idx % 3 == 0 else ""
            cleaned_text, redacted_count = redact_pii(raw_text + suffix)

            resolution_info = None
            if status in ("Resolved", "Reopened"):
                resolution_info = spec["resolution"]

            records.append(
                {
                    "complaint_id": f"SYN-MP-2026-{counter}",
                    "complaint_text": cleaned_text,
                    "language": lang,
                    "department": spec["department"],
                    "service_category": spec["service_category"],
                    "district": spec["district"],
                    "aggregated_location": zone,
                    "created_at": created_at,
                    "status": status,
                    "reopened": reopened,
                    "repeat_indicator": repeat_indicator,
                    "resolution_info": resolution_info,
                    "pii_redacted_count": redacted_count,
                }
            )
            counter += 1

    return records


def ensure_seed_data(db: Session) -> Dataset:
    """Seed the default SYNTHETIC DEMO DATA dataset and initial sample interventions if empty."""
    existing = db.query(Dataset).filter(Dataset.is_active.is_(True)).first()
    if existing:
        return existing

    any_ds = db.query(Dataset).first()
    if any_ds:
        any_ds.is_active = True
        db.commit()
        return any_ds

    records = generate_synthetic_records()
    dataset = Dataset(
        name="MP 5-District Synthetic Grievance Corpus (Oct–Nov 2026)",
        description=(
            "SYNTHETIC DEMO DATA: 162 anonymized bilingual (Hindi & English) public grievance records "
            "across Bhopal, Indore, Jabalpur, Gwalior, and Ujjain for repeat-pattern and root-cause simulation."
        ),
        source_type="synthetic_demo",
        is_active=True,
        row_count=len(records),
    )
    db.add(dataset)
    db.flush()

    for rec in records:
        db.add(Grievance(dataset_id=dataset.id, **rec))

    # Seed two realistic interventions so the Intervention Impact Tracker immediately demonstrates
    # before/after comparison on actual recorded dataset counts (with non-causal caveats).
    db.add_all(
        [
            Intervention(
                dataset_id=dataset.id,
                cluster_key=None,
                title="Stormwater Culvert Desilting & Hot-Mix Resurfacing (Jabalpur Phase-1)",
                recurring_problem="Repeated pothole washouts near Madan Mahal & Wright Town caused by overflowing blocked drains",
                department="Road Maintenance",
                service_category="Road Patching & Stormwater Drainage",
                district="Jabalpur",
                target_date="2026-10-25",
                status="Completed",
                action_details=(
                    "Cleared clogged roadside stormwater drains before applying hot-mix asphalt patching "
                    "instead of cold-mix gravel fills."
                ),
                expected_outcome="Reduce repeat pothole reopenings along Madan Mahal arterial stretch.",
                success_indicator=">= 40% reduction in Road Maintenance complaints over 25-day post-work window",
                baseline_start=_BASE_START,
                baseline_end=_BASE_START + timedelta(days=35),
                evaluation_start=_BASE_START + timedelta(days=36),
                evaluation_end=_BASE_START + timedelta(days=75),
                completion_notes="Drain desilting and phase-1 hot-mix work logged on 2026-10-24.",
                officer_feedback="Observed fewer repeat complaints after drain clearance; continue monitoring next rainfall.",
            ),
            Intervention(
                dataset_id=dataset.id,
                cluster_key=None,
                title="Kolar Zone-3 Booster Valve Pressure Audit & Line Flushing",
                recurring_problem="Low morning water pressure and post-repair turbidity in Bhopal Kolar Zone-3",
                department="Water Supply",
                service_category="Piped Water Supply & Pressure",
                district="Bhopal",
                target_date="2026-11-18",
                status="In Progress",
                action_details=(
                    "Audit distribution valve timing, install pressure loggers at tail-end junctions, "
                    "and enforce line flushing SOP after pipeline repairs."
                ),
                expected_outcome="Stabilize morning supply pressure and eliminate post-repair muddy water tickets.",
                success_indicator="Reduce Kolar Zone-3 repeat water complaints below 3 per fortnight",
                baseline_start=_BASE_START,
                baseline_end=_BASE_START + timedelta(days=45),
                evaluation_start=_BASE_START + timedelta(days=46),
                evaluation_end=_BASE_START + timedelta(days=75),
                completion_notes="Pressure loggers ordered; valve schedule audit underway.",
                officer_feedback="Requires coordination between maintenance crew and pump operator.",
            ),
        ]
    )

    record_audit_log(
        db,
        dataset_id=dataset.id,
        action_type="DATASET_SEEDED",
        entity_type="Dataset",
        entity_id=str(dataset.id),
        actor="System Initializer",
        summary=f"Initialized synthetic demo dataset with {len(records)} anonymized records and 2 baseline interventions.",
        details={"source_type": "synthetic_demo", "row_count": len(records)},
    )
    db.commit()
    db.refresh(dataset)
    return dataset
