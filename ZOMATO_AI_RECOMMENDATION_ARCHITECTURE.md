# Zomato AI Recommendation Service — Architecture

**Dataset:** [ManikaSaini/zomato-restaurant-recommendation](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation)  
**Scale:** ~51,717 restaurants · ~574 MB  
**User inputs:** City, price (budget for two)  
**Recommendation engine:** [Groq](https://groq.com/) LLM (via Groq API)  
**Interface:** **CLI** for current development → **Web UI** in a later iteration  
**Scope:** Five development phases — no deployment phase.

---

## 1. System Overview

The service recommends restaurants from the Zomato dataset based on **city** and **maximum price for two**. After hard filters produce a candidate set (Step 3), a **Groq-hosted LLM** ranks and explains picks using structured restaurant context (ratings, cuisines, dishes, cost). During development, the user interacts via a **command-line interface**; the same pipeline will later power a **Web UI** without changing Steps 1–4.

```mermaid
flowchart LR
    subgraph Phase1["Step 1 — Data Input"]
        HF[Hugging Face Dataset]
        ETL[Clean & Normalize]
        STORE[(Processed Store)]
    end

    subgraph Phase2["Step 2 — User Input"]
        CLI_IN[CLI: City + Price]
        VAL[Validation]
    end

    subgraph Phase3["Step 3 — Integrate"]
        MERGE[Query Builder]
        FILTER[City & Price Filter]
    end

    subgraph Phase4["Step 4 — Recommendation"]
        GROQ[Groq LLM]
        PARSE[Parse Top-K JSON]
    end

    subgraph Phase5["Step 5 — Display"]
        CLI_OUT[CLI Table / Text]
        WEB[Web UI - later]
    end

    HF --> ETL --> STORE
    CLI_IN --> VAL --> MERGE
    STORE --> FILTER
    MERGE --> FILTER --> GROQ --> PARSE --> CLI_OUT
    PARSE -.-> WEB
```

### Dataset schema (reference)

| Column | Role in system |
|--------|----------------|
| `name` | Display title |
| `address` | **City extraction** (e.g. parse trailing city from address) |
| `location` | Locality / neighborhood (secondary filter or display) |
| `approx_cost(for two people)` | **Price filter** (numeric, INR for two) |
| `rate` | Quality signal (parse `4.1/5` → float) |
| `votes` | Popularity signal |
| `cuisines`, `dish_liked`, `rest_type` | Context sent to Groq LLM for ranking |
| `reviews_list` | Optional truncated snippet in LLM prompt |
| `online_order`, `book_table` | Optional badges in display |
| `listed_in(city)` | Locality label — do **not** confuse with user “city” |

---

## 2. High-Level Component Map

| Layer | Responsibility |
|-------|----------------|
| **Data layer** | Load HF dataset, clean, persist processed table |
| **Input layer** | Capture & validate city and max price |
| **Integration layer** | Map user inputs to dataset fields; build candidate set |
| **Recommendation layer** | Groq LLM: rank Top-K and short rationale from candidate JSON |
| **Presentation layer** | **Now:** CLI formatted output · **Later:** Web UI (Streamlit / React) |

**Suggested stack:** Python 3.11+, `datasets` / `pandas`, `groq` Python SDK, `python-dotenv` for `GROQ_API_KEY`, `click` or `argparse` (CLI). Web UI layer added later; optional thin FastAPI wrapper when exposing the same contract to a frontend.

---

## 3. Phase-Wise Development (5 Steps)

### Step 1 — Input the Zomato Data

**Goal:** Ingest the Hugging Face dataset and produce a clean, query-ready restaurant catalog.

#### Activities

1. **Download** dataset via Hugging Face `datasets` or export to Parquet/CSV locally.
2. **Parse & normalize fields:**
   - `rate`: `"4.1/5"` → `4.1` (float); handle missing/`NEW` as null.
   - `approx_cost(for two people)`: strip non-digits → integer INR.
   - `votes`: string → integer.
   - **City:** derive from `address` (last token after comma, or regex for known metros: Bangalore, Mumbai, Delhi, etc.). Store as `city_normalized` (title case).
3. **Deduplicate** by `name` + `address` where duplicates exist.
4. **Handle nulls:** drop or impute rows missing `name`, `city_normalized`, or cost when they block filtering.
5. **Persist** processed data (e.g. `data/processed/restaurants.parquet`) with a version tag and row count checksum.

#### Deliverables

- Reproducible ingestion script/notebook.
- Processed schema document (column names after rename).
- Data quality report: row count, cities covered, cost min/max, % missing ratings.

#### Exit criteria

- ≥95% of rows have valid `city_normalized` and numeric `cost_for_two`.
- Single source of truth table loadable in &lt;5s for filtering (indexed by city if needed).

```mermaid
flowchart TD
    A[load_dataset HF] --> B[Parse rate cost votes]
    B --> C[Extract city from address]
    C --> D[Dedupe + null handling]
    D --> E[Save processed parquet]
```

---

### Step 2 — User Input

**Goal:** Capture **city** and **price** with validation before integration and Groq recommendation run.

**Interface (development):** CLI prompts or flags — Web UI form comes later (Step 5 evolution).

#### User inputs

| Input | Type | Rules |
|-------|------|--------|
| **City** | string | Required; match against distinct `city_normalized` (case-insensitive); CLI may list valid cities on `--help` or invalid input |
| **Max price (for two)** | number | Required; positive integer (INR) |

#### Activities

1. **CLI entry (MVP):**
   - Interactive: `Enter city:` / `Max budget (₹ for two):`
   - Or flags: `python main.py recommend --city Bangalore --max-price 800`
2. **Validation:**
   - City exists in catalog → else stderr: “No restaurants found for this city.” + hint to run `list-cities`.
   - Price positive integer; warn if likely to yield zero candidates for that city.
3. **Output contract** (internal, shared by CLI and future Web UI):

   `{ "city": "Bangalore", "max_price": 800 }`

4. **Future (Web UI):** same contract via HTTP body or form POST — no change to validation logic.

#### Deliverables

- `input/schemas.py` — request model.
- `cli/commands.py` — `recommend`, `list-cities` (optional).
- Validation rules and error message spec.

#### Exit criteria

- Invalid input exits CLI with non-zero code and clear message.
- Valid input produces a single request object passed to Step 3.

---

### Step 3 — Integrate

**Goal:** Connect **processed data** (Step 1) with **user preferences** (Step 2) and produce a **candidate set** for ranking.

#### Activities

1. **Query builder:** translate user request into filters:
   - `city_normalized == user.city` (case-insensitive)
   - `cost_for_two <= user.max_price`
   - Optional: `cost_for_two >= user.min_price` if provided
2. **Candidate retrieval:** return all matching rows; if count &gt; **50–80**, pre-truncate by `votes` then `rate` before Groq call (token/latency guard).
3. **LLM context payload:** serialize each candidate to a compact JSON object for the prompt:
   - `id`, `name`, `rate`, `votes`, `cost_for_two`, `cuisines`, `location`, `rest_type`, `dish_liked` (truncated), `online_order`, `book_table`
4. **Empty state:** zero candidates → CLI message only; **do not** call Groq.

#### Deliverables

- Integration module API: `get_candidates(city, max_price) -> List[Restaurant]`
- Unit tests: known city + price → expected count bounds.
- Logging: filter time, candidate count per request.

#### Exit criteria

- Integration latency &lt;200ms on processed data for typical city.
- LLM payload schema consistent for all non-empty candidate sets.

```mermaid
sequenceDiagram
    participant User
    participant Input as Step 2 Input
    participant Int as Step 3 Integrate
    participant Data as Step 1 Store

    User->>Input: city, max_price
    Input->>Int: validated request
    Int->>Data: filter by city & price
    Data-->>Int: candidate restaurants + features
    Int-->>User: candidate set (internal)
```

---

### Step 4 — Recommendation (Groq LLM)

**Goal:** Use a **Groq-hosted LLM** to select and rank **Top-K** restaurants from the Step 3 candidate list, with a one-line reason per pick.

#### Groq integration

| Item | Choice |
|------|--------|
| **API** | [Groq Cloud API](https://console.groq.com/) via official `groq` Python SDK |
| **Auth** | `GROQ_API_KEY` in environment (`.env` locally, never committed) |
| **Model** | e.g. `llama-3.3-70b-versatile` or `llama-3.1-8b-instant` (configurable in `config.yaml`) |
| **Parameters** | `temperature=0.2` (low for stable picks), `max_tokens` sized for JSON response |

#### Prompt design

1. **System message:** You are a restaurant recommender. You may only choose from the provided candidate list. Output valid JSON only. Do not invent restaurants or IDs.
2. **User message:** Include:
   - User context: city, max_price (INR for two).
   - Candidate array (from Step 3).
   - Task: Pick top **K** (default 10), ordered best-first. Prefer high rating, strong votes, good value within budget, and cuisine diversity where ties exist.
3. **Required response schema (JSON):**

```json
{
  "recommendations": [
    {
      "id": "<candidate id from payload>",
      "rank": 1,
      "reason": "Highly rated North Indian spot within budget."
    }
  ]
}
```

#### Post-processing (guardrails)

1. **Parse** LLM output with `json.loads`; on failure, retry once with “return JSON only” or fall back to deterministic sort by `rate` then `votes`.
2. **Validate** every `id` exists in the candidate set; drop unknown IDs (hallucination guard).
3. **Enrich** each item from the dataset row (name, address, cuisines, cost, etc.) for Step 5 display.
4. **Re-check** cost ≤ `max_price` and city match; if LLM returns invalid row, skip it.

```mermaid
flowchart TD
    C[Candidates JSON] --> P[Build Groq prompt]
    P --> API[Groq chat.completions]
    API --> J[Parse JSON response]
    J --> V[Validate IDs + budget]
    V --> E[Enrich from dataset]
    E --> OUT[Ranked recommendations]
```

#### Deliverables

- `recommendation/groq_ranker.py` — `recommend_with_groq(candidates, city, max_price, k=10)`.
- `recommendation/prompts.py` — system/user templates.
- `config.yaml` — `groq_model`, `temperature`, `top_k`, `max_candidates_for_llm`.
- Retry/fallback logic and logging (latency, token usage if exposed).

#### Exit criteria

- Every displayed restaurant was in the Step 3 candidate list (no hallucinated names).
- All recommendations respect city and price filters after validation.
- CLI receives structured list + optional Groq-generated `reason` per row.

#### Cost & latency notes

- Batch candidates to ≤80 rows per request to stay within context limits.
- Cache nothing sensitive; log request id only in dev.

---

### Step 5 — Display to the User

**Goal:** Present Groq-ranked recommendations to the user. **Phase 1 (now): CLI.** **Phase 2 (later): Web UI** — same response contract, different renderer.

#### Shared display model (per restaurant)

| Field | Source |
|-------|--------|
| Rank | Groq response `rank` |
| Name | Dataset `name` |
| Rating | `rate` |
| Cost | `cost_for_two` |
| Cuisines | `cuisines` |
| Locality | `location` |
| Address | `address` (truncated in CLI) |
| Badges | `online_order`, `book_table` |
| **Why recommended** | Groq `reason` string |

#### Phase 5a — CLI (current development)

**Flows**

1. User runs `recommend` → prompts or flags for city + price.
2. Spinner line: `Filtering restaurants…` then `Asking Groq for recommendations…`
3. **Table or numbered list** to stdout (e.g. `rich` library: table with columns Rank, Name, Rating, ₹, Cuisines, Locality, Reason).
4. **Empty:** `No restaurants found in {city} under ₹{max_price}. Try a higher budget.`
5. **Errors:** validation → exit 1; Groq API failure → message + fallback list if ranker fallback ran.

**Example CLI output (conceptual)**

```
Recommendations for Bangalore (max ₹800 for two)
──────────────────────────────────────────────────
#1  Jalsa          ★4.1  ₹800  Banashankari
    North Indian, Mughlai, Chinese
    → Highly rated, popular buffet option within budget.
...
```

#### Phase 5b — Web UI (later, out of current sprint)

- Reuse the same JSON contract below; add Streamlit or React frontend.
- Input: city dropdown + price field (Step 2 web variant).
- Display: cards/grid; loading state during Groq call.
- No change to Steps 1, 3, 4; optional FastAPI route `POST /recommend` wrapping existing Python functions.

#### Response contract (CLI + future Web UI)

```json
{
  "city": "Bangalore",
  "max_price": 800,
  "total": 10,
  "source": "groq",
  "model": "llama-3.3-70b-versatile",
  "restaurants": [
    {
      "rank": 1,
      "id": "candidate-uuid-or-index",
      "name": "Jalsa",
      "rating": 4.1,
      "cost_for_two": 800,
      "cuisines": "North Indian, Mughlai, Chinese",
      "location": "Banashankari",
      "address": "942, 21st Main Road, 2nd Stage, Banashankari, Bangalore",
      "online_order": true,
      "book_table": true,
      "reason": "Highly rated, popular buffet option within budget."
    }
  ]
}
```

#### Deliverables

- **Now:** `display/cli_renderer.py` + `main.py` entrypoint.
- **Later:** `display/web_app.py` or frontend project (documented as follow-up, not blocking CLI MVP).

#### Exit criteria

- **CLI:** End-to-end run from terminal: city + price → formatted Top-K with Groq reasons.
- **Web (later):** Same pipeline, different presentation layer only.

---

## 4. End-to-End Data Flow

```mermaid
flowchart TB
    subgraph S1[Step 1]
        D1[HF Zomato Dataset]
        D2[Processed Parquet]
    end

    subgraph S2[Step 2]
        U1[User: City]
        U2[User: Max Price]
    end

    subgraph S3[Step 3]
        F1[Filter city + price]
        F2[LLM candidate payload]
    end

    subgraph S4[Step 4]
        G1[Groq LLM]
        G2[Validate + Enrich]
    end

    subgraph S5[Step 5]
        C1[CLI Output]
        W1[Web UI later]
    end

    D1 --> D2
    U1 --> F1
    U2 --> F1
    D2 --> F1
    F1 --> F2 --> G1 --> G2 --> C1
    G2 -.-> W1
```

---

## 5. Logical Module Structure (implementation guide)

```
zomato-ai-recommendation/
├── .env.example               # GROQ_API_KEY= (not committed)
├── main.py                    # CLI entry: recommend | list-cities
├── config.yaml                # groq_model, top_k, data paths
├── data/
│   ├── ingest.py              # Step 1: HF → processed
│   └── processed/
│       └── restaurants.parquet
├── input/
│   ├── schemas.py             # Step 2: request models
│   └── validators.py
├── cli/
│   └── commands.py            # Step 2 + 5a: argparse/click
├── integration/
│   └── candidate_builder.py   # Step 3: filter + LLM payload
├── recommendation/
│   ├── groq_ranker.py         # Step 4: Groq API + parse
│   ├── prompts.py
│   └── fallback_ranker.py     # rate/votes fallback if Groq fails
├── display/
│   ├── cli_renderer.py        # Step 5a: rich table / plain text
│   └── web/                   # Step 5b: later (Streamlit/React)
└── requirements.txt           # groq, datasets, pandas, click, rich, python-dotenv
```

---

## 6. Cross-Cutting Concerns

| Concern | Approach |
|---------|----------|
| **Performance** | Cap candidates sent to Groq (~80); index by `city_normalized` |
| **Groq reliability** | JSON-only prompt, ID validation, single retry, local fallback ranker |
| **Secrets** | `GROQ_API_KEY` via env only; never log full prompt in production |
| **Consistency** | Pin HF dataset revision; pin `groq_model` in config for reproducible dev |
| **Testing** | Mock Groq in unit tests; integration test with real API optional/manual |
| **Extensibility** | Web UI plugs into same `recommend()` return type as CLI renderer |

---

## 7. Phase Timeline & Dependencies

| Phase | Depends on | Primary output |
|-------|------------|----------------|
| **1 — Data input** | — | Clean `restaurants.parquet` |
| **2 — User input** | City list from Step 1 | Validated request object |
| **3 — Integrate** | Steps 1 + 2 | Filtered candidates + features |
| **4 — Recommendation** | Step 3 + `GROQ_API_KEY` | Groq-ranked Top-K + `reason` per item |
| **5 — Display** | Steps 2–4 | **CLI** formatted results (Web UI later) |

```mermaid
gantt
    title Development order (no deployment)
    dateFormat  YYYY-MM-DD
    section Pipeline
    Step 1 Data Input           :a1, 2026-05-01, 7d
    Step 2 User Input           :a2, after a1, 5d
    Step 3 Integrate            :a3, after a2, 5d
    Step 4 Recommendation       :a4, after a3, 10d
    Step 5 Display CLI          :a5, after a4, 5d
    Step 5b Web UI later        :a6, after a5, 10d
```

---

## 8. Success Criteria (Service-Level)

1. User runs **CLI** with **city** and **max price** → receives up to **10** Groq-picked restaurants, all in city and within budget after validation.
2. Each result includes a short **Groq-generated reason**; no restaurant outside the filtered set appears.
3. Traceable path: CLI input → filter count → Groq JSON → validate IDs → CLI table.
4. All five steps runnable locally with **Groq API** + processed data (no deployment).
5. **Web UI** can replace CLI display later without rewriting ingestion, integration, or Groq ranker.

---

## 9. Out of Scope (Explicit)

- Deployment (Docker, K8s, CI/CD, hosting)
- User accounts, auth, payment
- Real-time Zomato API sync (static HF dataset only)
- Geolocation / map routing (future: use `address` + lat/long if added to dataset)
- **Web UI** (explicitly deferred after CLI MVP; not part of initial five-step completion)

---

## 10. Quick Reference — User Story

> As a user, I run the CLI and enter **Bangalore** and **₹800** maximum for two. The system loads the Zomato catalog, filters matching restaurants, sends the shortlist to **Groq**, and prints a ranked table with names, ratings, cuisines, localities, and a one-line reason for each pick. Later, the same flow will power a **Web UI** without changing how recommendations are generated.

This document is the single architecture artifact for the Zomato AI Recommendation Service five-phase build.
