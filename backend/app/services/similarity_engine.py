"""Repeat Pattern Radar: transparent TF-IDF + cosine similarity clustering engine."""

import hashlib
from collections import Counter
from datetime import datetime, timezone
from typing import List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.models import Grievance
from app.schemas import ClusterOut, NearDuplicatePair, SupportingExample
from app.services.text_normalizer import normalize_bilingual_text


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _stable_cluster_key(department: str, service: str, districts: List[str], top_terms: List[str]) -> str:
    dist_scope = "+".join(sorted(d.lower() for d in districts[:3]))
    seed = f"{department.lower()}|{service.lower()}|{dist_scope}|{'-'.join(top_terms[:3])}"
    digest = hashlib.sha1(seed.encode("utf-8")).hexdigest()[:10]
    return f"CL-{digest.upper()}"


def _make_example(g: Grievance, sim_to_centroid: float) -> SupportingExample:
    return SupportingExample(
        complaint_id=g.complaint_id,
        complaint_text=g.complaint_text,
        language=g.language,
        district=g.district,
        aggregated_location=g.aggregated_location,
        created_at=g.created_at,
        status=g.status,
        reopened=g.reopened,
        similarity_to_centroid=round(float(sim_to_centroid), 3),
    )


def analyze_repeat_patterns(
    grievances: List[Grievance],
    *,
    similarity_threshold: float = 0.32,
    min_cluster_size: int = 3,
    department: Optional[str] = None,
    district: Optional[str] = None,
) -> Tuple[List[ClusterOut], List[NearDuplicatePair]]:
    """Detect recurring grievance clusters and near-duplicate pairs using TF-IDF & cosine similarity."""
    filtered = [
        g for g in grievances
        if (not department or g.department == department)
        and (not district or g.district == district)
    ]
    if len(filtered) < 2:
        return [], []

    # Vectorize service category + normalized grievance narratives while strictly enforcing
    # district & service coherence during clustering so separate districts never bleed together.
    corpus = [normalize_bilingual_text(f"{g.service_category} {g.complaint_text}") for g in filtered]
    if not any(corpus):
        return [], []

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        min_df=1,
        max_features=4500,
        sublinear_tf=True,
        token_pattern=r"(?u)[\w\u0900-\u097F]{2,}",
    )
    tfidf_matrix = vectorizer.fit_transform(corpus)
    feature_names = np.array(vectorizer.get_feature_names_out())

    # Base text cosine similarity
    sim_matrix = cosine_similarity(tfidf_matrix)
    n = len(filtered)

    # Metadata-aware weighting: apply cohesion boosts only within the same district & department
    # so localized infrastructure issues in different districts do not merge into single-district totals.
    effective_sim = sim_matrix.copy()
    near_duplicates: List[NearDuplicatePair] = []

    for i in range(n):
        gi = filtered[i]
        for j in range(i + 1, n):
            gj = filtered[j]
            text_sim = float(sim_matrix[i, j])
            if gi.district == gj.district and gi.department == gj.department:
                boost = 0.06
                if gi.service_category == gj.service_category:
                    boost += 0.08
                days_apart = abs((_as_utc(gi.created_at) - _as_utc(gj.created_at)).total_seconds()) / 86400.0
                if days_apart <= 45:
                    boost += 0.03
                combined = min(1.0, text_sim + boost)
            elif gi.department == gj.department:
                # Different districts in same department rely purely on direct text similarity
                combined = text_sim
            else:
                # Cross-department patterns require stronger direct text similarity
                combined = text_sim * 0.9

            effective_sim[i, j] = combined
            effective_sim[j, i] = combined

            if text_sim >= 0.48 or (combined >= 0.62 and gi.department == gj.department and gi.district == gj.district):
                if len(near_duplicates) < 40:
                    near_duplicates.append(
                        NearDuplicatePair(
                            complaint_id_a=gi.complaint_id,
                            complaint_id_b=gj.complaint_id,
                            text_a=gi.complaint_text,
                            text_b=gj.complaint_text,
                            department=gi.department,
                            district=gi.district if gi.district == gj.district else f"{gi.district} / {gj.district}",
                            similarity_score=round(text_sim, 3),
                            cross_language_hint=(gi.language != gj.language),
                        )
                    )

    near_duplicates.sort(key=lambda p: p.similarity_score, reverse=True)

    # Connected-components clustering constrained by district/department/service coherence
    visited = [False] * n
    raw_groups: List[List[int]] = []

    for start in range(n):
        if visited[start]:
            continue
        queue = [start]
        visited[start] = True
        component = []
        while queue:
            curr = queue.pop(0)
            component.append(curr)
            gc = filtered[curr]
            for nxt in range(n):
                if visited[nxt] or effective_sim[curr, nxt] < similarity_threshold:
                    continue
                gn = filtered[nxt]
                same_dept = gc.department == gn.department
                same_dist = gc.district == gn.district
                same_svc = gc.service_category == gn.service_category
                raw_text_sim = float(sim_matrix[curr, nxt])

                # Cross-district merging is allowed only for very strong narrative matches (e.g., statewide portal outage)
                if not same_dist and raw_text_sim < 0.65:
                    continue
                # Within same district, different departments or different service categories require direct text evidence
                if not same_dept and raw_text_sim < 0.55:
                    continue
                if same_dept and not same_svc and raw_text_sim < 0.45:
                    continue

                visited[nxt] = True
                queue.append(nxt)

        if len(component) >= min_cluster_size:
            raw_groups.append(component)

    clusters: List[ClusterOut] = []
    for indices in raw_groups:
        items = [filtered[idx] for idx in indices]
        sub_tfidf = tfidf_matrix[indices]
        centroid = np.asarray(sub_tfidf.mean(axis=0)).ravel()
        centroid_sims = cosine_similarity(sub_tfidf, centroid.reshape(1, -1)).ravel()

        # Pairwise text similarity stats inside cluster
        pair_scores = []
        for a_pos in range(len(indices)):
            for b_pos in range(a_pos + 1, len(indices)):
                pair_scores.append(float(sim_matrix[indices[a_pos], indices[b_pos]]))

        avg_sim = float(np.mean(pair_scores)) if pair_scores else 0.0
        max_sim = float(np.max(pair_scores)) if pair_scores else 0.0

        # Top TF-IDF terms describing this cluster
        top_idx = centroid.argsort()[::-1][:8]
        top_terms = [str(feature_names[idx]) for idx in top_idx if centroid[idx] > 0][:6]

        dept_counts = Counter(g.department for g in items)
        svc_counts = Counter(g.service_category for g in items)
        dist_counts = Counter(g.district for g in items)
        loc_counts = Counter(g.aggregated_location for g in items)

        primary_dept = dept_counts.most_common(1)[0][0]
        primary_svc = svc_counts.most_common(1)[0][0]
        primary_dist = dist_counts.most_common(1)[0][0]
        districts = [d for d, _ in dist_counts.most_common()]
        locations = [loc for loc, _ in loc_counts.most_common(4)]

        # Pick top representative examples by similarity to centroid (include diverse languages if present)
        ranked = sorted(zip(items, centroid_sims), key=lambda pair: pair[1], reverse=True)
        chosen_examples: List[SupportingExample] = []
        seen_langs = set()
        for g_item, c_sim in ranked:
            if len(chosen_examples) < 5:
                chosen_examples.append(_make_example(g_item, c_sim))
                seen_langs.add(g_item.language)
        if "hi" not in seen_langs:
            for g_item, c_sim in ranked:
                if g_item.language == "hi":
                    chosen_examples[-1] = _make_example(g_item, c_sim)
                    break

        cluster_key = _stable_cluster_key(primary_dept, primary_svc, districts, top_terms)
        scope_label = primary_dist if len(districts) == 1 else f"Multi-District ({', '.join(districts[:3])})"
        title = f"{scope_label}: {primary_svc} ({', '.join(top_terms[:3])})"

        clusters.append(
            ClusterOut(
                cluster_key=cluster_key,
                title=title,
                department=primary_dept,
                service_category=primary_svc,
                districts=districts,
                primary_district=primary_dist,
                aggregated_locations=locations,
                complaint_count=len(items),
                repeat_count=sum(1 for g in items if g.repeat_indicator),
                reopened_count=sum(1 for g in items if g.reopened),
                unresolved_count=sum(1 for g in items if g.status in ("Open", "In Progress", "Reopened")),
                avg_similarity_score=round(avg_sim, 3),
                max_similarity_score=round(max_sim, 3),
                time_period_start=min(g.created_at for g in items),
                time_period_end=max(g.created_at for g in items),
                languages_present=sorted({g.language for g in items}),
                top_terms=top_terms,
                examples=chosen_examples,
                detection_method=(
                    "Scikit-learn TF-IDF (1–2 word n-grams over normalized bilingual Hindi/English text) "
                    "+ cosine similarity with district/department/service/time-window cohesion."
                ),
            )
        )

    clusters.sort(key=lambda c: (c.complaint_count, c.reopened_count, c.avg_similarity_score), reverse=True)
    return clusters, near_duplicates[:20]
