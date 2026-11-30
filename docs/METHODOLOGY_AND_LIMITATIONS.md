# Methodology, Transparency & Limitations

## 1. Honest Positioning: Transparent Analytics, Not a Trained Black-Box AI

GrievanceIQ MP does **not** use a trained deep-learning model or external LLM API for its core analytics. Instead, it uses a deterministic, explainable pipeline built on Scikit-learn and domain heuristics:

1. **Bilingual Text Normalization (`text_normalizer.py`):**
   - Applies Unicode `NFKC` normalization and lowercasing.
   - Removes English and Hindi stopwords.
   - Bridges key Devanagari Hindi and Hinglish service terms (e.g., `पानी` -> `water`, `वोल्टेज` -> `voltage`, `सड़क`/`गड्ढे` -> `road potholes`, `प्रमाणपत्र` -> `certificate`) so Hindi and English complaints describing the same operational failure can co-cluster.

2. **TF-IDF + Cosine Similarity Clustering (`similarity_engine.py`):**
   - Vectorizes normalized department + service + narrative text using `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)`.
   - Computes pairwise cosine similarity (`cosine_similarity`) and applies modest metadata cohesion boosts when two tickets share department, service category, district, and a 45-day window.
   - Groups connected components exceeding the configurable similarity threshold (default `0.32`).

3. **Root-Cause Hypothesis Generation (`root_cause_engine.py`):**
   - Matches cluster TF-IDF terms, reopen rates, and repeat indicators against documented service-delivery failure rules.
   - Scores confidence (`Low`, `Moderate`, `High`) from cluster size, internal cosine cohesion, repeat/reopen corroboration, and keyword coverage.
   - Every hypothesis is explicitly tagged as an **unverified analytical hypothesis** with stated field-verification limitations.

4. **Before-and-After Intervention Comparison (`intervention_service.py`):**
   - Counts recorded complaints for the matching department and district in the user-defined baseline vs. follow-up windows.
   - Displays observed percentage change alongside an explicit non-causation notice: external factors (weather, seasonal demand, reporting shifts) can affect volume.

## 2. Key Limitations

- **No Field Telemetry Integrated:** Pipeline PSI, transformer SCADA kVA, vehicle GPS logs, and portal server traces are outside the CSV schema.
- **Bilingual Bridge Coverage:** Cross-language matching relies on a curated vocabulary bridge; rare regional phrasing outside the bridge relies on shared transliterated/metadata terms.
- **Prototype Scale:** In-memory `O(N^2)` pairwise similarity is fast for prototype volumes (up to 5,000 rows) and should be replaced with approximate nearest neighbors (e.g., FAISS / pgvector) for statewide 100k+ monthly CM Helpline 181 volumes.
- **Human-in-the-Loop Requirement:** The platform never auto-closes tickets, never scores individual officer performance punitively, and never takes automated adverse action.
