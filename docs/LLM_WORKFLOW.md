# GRASP Multi-Agent Workflow: System Architecture

## 1. Overview
The GRASP Intelligence Layer transforms unstructured emergency reports into actionable dispatch data using a **Semantic -> Decision -> Grounding** pipeline.

---

## 2. High-Level Architecture
[Input: Raw Text]
       ⬇
AGENTS PIPELINE (Series & Parallel)
1. Semantic Agent (Extraction)
2. Location Agent (Resolution)
3. News Grounding Agent (Real-Time Context)
4. POI Analysis Agent (Landmark Inference)
5. Decision Agent (Escalation Logic)
6. Rule Gatekeeper (Safety Validation)
7. Resource Matching Agent (Allocation)
8. Explanation Agent (Summarization)
       ⬇
[Output: Analysis Result + Deployment]

---

## 3. Agent Responsibilities

### Phase 1: Understanding (Extraction)
*   **Semantic Agent (`semantic_agent.py`)** \[Model: Gemini 2.5 Flash]
    *   **Role:** Extracts raw entities (Needs, Quantities, Urgency Cues).
    *   **Key Logic:** Handles typos ("fud", "wtr"), context disambiguation ("in water" = Rescue), and informal language.
    *   **Output:** `SemanticOutput` (Candidates).

*   **Location Agent (`location_agent.py`)** \[Model: Gemini 2.5 Flash + Maps API]
    *   **Role:** Resolves vague locations to precise coordinates.
    *   **Key Logic:** "metro pillar 45" -> specific lat/lng.
    *   **Output:** `LocationResult` (Matched address, confidence).

### Phase 2: Contextualization (Grounding)
*   **News Grounding Agent (`news_grounding_agent.py`)** \[Google Search]
    *   **Role:** Verifies if the location is in an active emergency zone (e.g., Red Alert, Flood).
    *   **Output:** `NewsContext` (Is Active Emergency: T/F).

*   **POI Analysis Agent (`poi_analysis_agent.py`)** \[Maps Places API]
    *   **Role:** Identifies nearby landmarks (Temples, Stations, Malls) if location is vague.
    *   **Output:** `POIResult` (List of probable locations).

### Phase 3: Reasoning (Decision)
*   **Decision Agent (`decision_agent.py`)** \[Model: Gemini 2.5 Flash]
    *   **Role:** The "Brain". Synthesizes extraction + context to determine final Need & Urgency.
    *   **Logic:**
        *   *Life Threat:* "Suffocating" -> Urgency 100
        *   *Vulnerable:* "Elderly/Heart Patient" -> +10 Urgency
        *   *Context:* "Active Flood Zone" -> +30 Urgency
    *   **Output:** `DecisionOutput` (Final decision + detailed reasoning).

### Phase 4: Safety & action
*   **Rule Gatekeeper (`rule_gatekeeper.py`)** \[Deterministic]
    *   **Role:** Safety net. Overrides LLM if it misses critical keywords (e.g., "stuck" MUST be Rescue).
    *   **Output:** Validated Decision.

*   **Resource Matching Agent (`resource_matching_agent.py`)**
    *   **Role:** Finds nearest available resources (e.g., Navy Boat, Ambulance) based on Need & Location.
    *   **Output:** `ResourceMatch` (Deployable Unit).

---

## 4. Data Flow Example
**Input:** `"heart patient stuck in lift... water entering"`

1.  **Semantic:** Extracts `Need: Medical, Rescue`, `Context: Flood`, `Location: Lift`.
2.  **Location:** Resolves "Lift" (generic) -> Checks building context.
3.  **News:** Confirms "Heavy Rain Alert" in city.
4.  **Decision:**
    *   *Input:* Medical + Rescue + Flood + Red Alert.
    *   *Reasoning:* "Life threat (suffocation risk/medical emergency) in active flood zone."
    *   *Outcome:* Urgency 100 (Critical).
5.  **Gatekeeper:** Passes (Matches safety rules).
6.  **Resource:** Matches "Ambulance" & "Fire Rescue".
7.  **Output:** Deployment Order.

