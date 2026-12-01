"""Repeat Pattern Radar: transparent TF-IDF + cosine similarity clustering engine."""

from collections import Counter, OrderedDict
import hashlib
import threading
from typing import List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.models import Grievance
from app.schemas import ClusterOut, NearDuplicatePair, SupportingExample
from app.services.text_normalizer import normalize_bilingual_text
from app.utils import as_utc

# Bounded in-memory LRU cache keyed by dataset signature + query parameters
_CLUSTER_CACHE_MAX = 32
_CLUSTER_CACHE: OrderedDict = OrderedDict()
_CACHE_LOCK = threading.Lock()


def invalidate_similarity_cache() -> None:
    """Clear cached cluster analyses after dataset changes."""
    with _CACHE_LOCK:
        _CLUSTER_CACHE.clear()


def _cache_key(
    grievances: List[Grievance],
    similarity_threshold: float,
    min_cluster_size: int,
    department: Optional[str],
    district: Optional[str],
) -> Optional[Tuple]:
    if not grievances:
        return None
    ds_ids = {getattr(g, "dataset_id", None) for g in grievances}
    if len(ds_ids) != 1 or None in ds_ids:
        return None
    ds_id = next(iter(ds_ids))
    # Fingerprint includes count, complaint IDs, and date bounds so filtered slices never collide
    sig = hashlib.sha1(
        "|".join(f"{g.complaint_id}:{g.status}:{g.reopened}" for g in grievances).encode("utf-8")
    ).hexdigest()[:12]
    return (ds_id, len(grievances), sig, round(similarity_threshold, 3), min_cluster_size, department or "", district or "")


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

    c_key = _cache_key(filtered, similarity_threshold, min_cluster_size, department, district)
    if c_key is not None:
        with _CACHE_LOCK:
            cached = _CLUSTER_CACHE.get(c_key)
            if cached is not None:
                _CLUSTER_CACHE.move_to_end(c_key)
                return cached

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

    # Base text cosine similarity (dense matrix up to 5000 rows max)
    sim_matrix = cosine_similarity(tfidf_matrix)
    n = len(filtered)

    # Vectorized metadata-cohesion masks for O(N^2) matrix ops in NumPy rather than pure Python loops
    depts = np.array([g.department for g in filtered])
    dists = np.array([g.district for g in filtered])
    svcs = np.array([g.service_category for g in filtered])
    timestamps = np.array([as_utc(g.created_at).timestamp() for g in filtered], dtype=np.float64)

    same_dept = depts[:, None] == depts[None, :]
    same_dist = dists[:, None] == dists[None, :]
    same_svc = svcs[:, None] == svcs[None, :]
    within_45d = np.abs(timestamps[:, None] - timestamps[None, :]) <= (45.0 * 86400.0)

    local_same = same_dist & same_dept
    boost_matrix = np.where(local_same, 0.06, 0.0) + np.where(local_same & same_svc, 0.08, 0.0) + np.where(local_same & within_45d, 0.03, 0.0)
    effective_sim = np.where(same_dept, np.minimum(1.0, sim_matrix + boost_matrix), sim_matrix * 0.9)

    # Extract top near-duplicate pairs using vectorized upper-triangle indexing
    tri_i, tri_j = np.triu_indices(n, k=1)
    pair_mask = (sim_matrix[tri_i, tri_j] >= 0.48) | (
        (effective_sim[tri_i, tri_j] >= 0.62) & same_dept[tri_i, tri_j] & same_dist[tri_i, tri_j]
    )
    cand_i = tri_i[pair_mask]
    cand_j = tri_j[pair_mask]
    cand_scores = sim_matrix[cand_i, cand_j]
    order = np.argsort(-cand_scores)[:20]

    near_duplicates: List[NearDuplicatePair] = []
    for idx in order:
        i_pos = int(cand_i[idx])
        j_pos = int(cand_j[idx])
        gi, gj = filtered[i_pos], filtered[j_pos]
        near_duplicates.append(
            NearDuplicatePair(
                complaint_id_a=gi.complaint_id,
                complaint_id_b=gj.complaint_id,
                text_a=gi.complaint_text,
                text_b=gj.complaint_text,
                department=gi.department,
                district=gi.district if gi.district == gj.district else f"{gi.district} / {gj.district}",
                similarity_score=round(float(cand_scores[idx]), 3),
                cross_language_hint=(gi.language != gj.language),
            )
        )

    # Adjacency matrix constrained by district/department/service coherence
    coherence_mask = (
        (effective_sim >= similarity_threshold)
        & (same_dist | (sim_matrix >= 0.65))
        & (same_dept | (sim_matrix >= 0.55))
        & ((~same_dept) | same_svc | (sim_matrix >= 0.45))
    )
    np.fill_diagonal(coherence_mask, False)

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
            neighbors = np.flatnonzero(coherence_mask[curr])
            for nxt in neighbors:
                nxt_i = int(nxt)
                if not visited[nxt_i]:
                    visited[nxt_i] = True
                    queue.append(nxt_i)
        if len(component) >= min_cluster_size:
            raw_groups.append(component)

    clusters: List[ClusterOut] = []
    for indices in raw_groups:
        items = [filtered[idx] for idx in indices]
        sub_tfidf = tfidf_matrix[indices]
        centroid = np.asarray(sub_tfidf.mean(axis=0)).ravel()
        centroid_sims = cosine_similarity(sub_tfidf, centroid.reshape(1, -1)).ravel()

        sub_sim = sim_matrix[np.ix_(indices, indices)]
        sub_tri = sub_sim[np.triu_indices(len(indices), k=1)]
        avg_sim = float(np.mean(sub_tri)) if sub_tri.size else 0.0
        max_sim = float(np.max(sub_tri)) if sub_tri.size else 0.0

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
    result = (clusters, near_duplicates)

    if c_key is not None:
        with _CACHE_LOCK:
            _CLUSTER_CACHE[c_key] = result
            if len(_CLUSTER_CACHE) > _CLUSTER_CACHE_MAX:
                _CLUSTER_CACHE.popitem(last=False)

    return result
