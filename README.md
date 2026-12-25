# ResQSense (GRASP) — Multi-Agent Emergency Intelligence & Dispatch Platform

<div align="center">

![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18.3-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.8-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![Google Gemini](https://img.shields.io/badge/Google%20Gemini-Multi--Agent-4285F4?style=for-the-badge&logo=google&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-Realtime%20DB-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)

**Explainable multi-agent emergency NER, deterministic safety gating, temporal urgency escalation, and live resource dispatch dashboard.**

</div>

---

## Table of Contents

- [Purpose & What Problem It Solves](#-purpose--what-problem-it-solves)
- [Innovation & Key Highlights](#-innovation--key-highlights)
- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Prerequisites & Step-by-Step Installation](#-prerequisites--step-by-step-installation)
- [Step-by-Step: How to Use ResQSense](#-step-by-step-how-to-use-resqsense)
- [Environment Variables](#-environment-variables)
- [Project Structure](#-project-structure)
- [Contributing & License](#-contributing--license)

---

## Purpose & What Problem It Solves

During floods, earthquakes, or large-scale disasters, rescue teams and emergency control rooms are overwhelmed by thousands of unstructured SMS messages, social posts, and helpline reports. Traditional triage systems fail in three critical ways:

1. **Alert Overload & Duplicate Chaos:** Dispatchers waste vital minutes manually reading duplicate panic messages instead of acting on ranked, deduplicated emergencies.
2. **Silence Bias (Blacked-Out Zones Get Ignored):** Automated queues only react to loud/noisy areas with active cell coverage, missing high-risk hazard zones that suddenly go silent due to power or network outages.
3. **LLM Hallucination Risk:** Pure LLM classifiers can invent GPS coordinates, exaggerate urgency scores, or make unsafe dispatch assumptions without an explainable audit trail.

**ResQSense (GRASP)** solves this by pairing deterministic rule gating (**GRASP RuleGatekeeper**) with explainable multi-agent AI reasoning, silent-area monitoring, temporal urgency escalation, and live geospatial resource matching — ensuring **precision over guessing** and **human-auditable dispatch decisions**.

---

## Innovation & Key Highlights

- **Deterministic Rule Gatekeeper (`RuleGatekeeper`)**: Non-LLM safety layer that enforces hard constraints, blocks unsupported inferences, caps urgency scores when no life threat is verified, and logs every blocked claim.
- **Multi-Agent Orchestration (`AgentOrchestrator`)**: Coordinates `SemanticAgent`, `LocationAgent`, `NewsGroundingAgent`, `POIAnalysisAgent`, `DecisionAgent`, `AdvisoryAgent`, `ResourceMatchingAgent`, and `ExplanationAgent` with full per-agent traces (`AgentTrace`).
- **Temporal Urgency Volatility (`UrgencyVolatilityEngine`)**: Detects repeated or unresolved distress signals from the same sender/area over time and escalates priority transparently.
- **Negative-Signal Silent Area Monitoring (`SilentAreaMonitor`)**: Flags high-risk hazard areas whose message volume drops abnormally below baseline to uncover isolated or offline emergencies.
- **Dispatcher Cognitive Load Control (`DispatcherLoadManager`)**: Clusters duplicate nearby alerts into a manageable priority queue.
- **Resilient API Key Rotation (`APIKeyManager`)**: Automatically rotates across `GEMINI_API_KEY` / `_1` / `_2` / `GEMINI_API_KEYS` with cooldown tracking, while cleanly falling back to **offline rule-based mode** if no Gemini key is provided.
- **Full Traceability Schema (`database/schema.sql`)**: Separates raw inputs (`raw_reports`), NER entities (`extracted_entities`), rule firing logs (`decision_trace`), and active dispatch cases (`crisis_cases`).

---

## Features

### Backend API (`backend/server.py`)
- `GET /` — Health check & orchestrator status
- `POST /analyze` — Analyzes a distress message through `AgentOrchestrator` + `CompleteNERPipeline`
- `GET /stack/prioritized` & `POST /stack/reset` — Inspects or clears clustered priority queues
- `GET /resources/dashboard` & `GET /resources/available/{resource_type}` — Live fleet status (`rescue_boat`, `water_tanker`, `medical_team`, `food_supply`, `shelter`, `transport`, etc.)

### Frontend Command Dashboard (`frontend/`)
- **Crisis Intake Panel**: Submit emergency text, inspect rule gatekeeper reasoning & warnings, and dispatch to the board
- **Priority Board & Case Inspector**: Sorted crisis cards with urgency breakdowns and full decision traces
- **Interactive Leaflet Map**: Clustered geospatial view showing severity colors, report counts, and live resources
- **Resource Registry**: Real-time Supabase-synced availability and assignment tracking

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, shadcn/ui, Leaflet (`react-leaflet`), Recharts, `@tanstack/react-query` |
| **Backend** | Python 3.10+, FastAPI, Uvicorn, Pydantic v2, `python-dotenv` |
| **AI & NLP** | Google Gemini (`google-generativeai`), deterministic regex/EntityClaim GRASP pipeline |
| **Database** | Supabase (PostgreSQL + Realtime subscriptions) |
| **Hosting** | Netlify (`netlify.toml`), Vercel (`vercel.json`), or any Docker/VPS host |

---

## Prerequisites & Step-by-Step Installation

### Prerequisites
- **Python 3.10+**
- **Node.js 18+** and `npm`
- **Supabase account** *(free tier works — required only if you want persistent DB + realtime dashboard sync)*
- **Google Gemini API key** *(optional — backend also works offline in deterministic rule-based mode)*

### Step 1: Clone the Repository
```bash
git clone https://github.com/SajivJess/ResQSense.git
cd ResQSense
```

### Step 2: Set Up Supabase Database (Optional for API-Only Testing)
1. Create a free project in [Supabase](https://supabase.com/).
2. Open **SQL Editor** in your Supabase dashboard, paste [`database/schema.sql`](database/schema.sql), and run it (plus migrations in [`database/`](database/) if needed).
3. Note your **Project URL**, **`anon` public key**, and **`service_role` key** (keep `service_role` strictly on the backend).

### Step 3: Install & Start the Backend (`backend/`)
```bash
cd backend

# Create and activate a virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit backend/.env to add GEMINI_API_KEY and/or SUPABASE_URL (or leave blank for offline rule-based mode)

# Start the FastAPI server on http://localhost:8000
python server.py
```

### Step 4: Install & Start the Frontend (`frontend/`)
Open a second terminal:
```bash
cd frontend
npm install
cp .env.example .env
# Edit frontend/.env with VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY, and VITE_API_URL=http://localhost:8000
npm run dev
```
Open the local URL printed by Vite (typically **http://localhost:5173** or **http://localhost:8080**).

---

## Step-by-Step: How to Use ResQSense

### A. Using the Web Dashboard
1. **Verify Connections:** Confirm the backend is running on port `8000` (and Supabase env vars are set in `frontend/.env`).
2. **Submit a Distress Report:** In the **Crisis Intake** panel, enter a sample message such as:
   > `"Flood water rising near Central Station road, 5 people trapped need rescue boat urgently"`
   Click **Analyze**.
3. **Inspect Explainable Triage:** Review the extracted **Need**, **Quantity**, **Location**, **Urgency Score**, **Gatekeeper blocked inferences/warnings**, and **Matched Resources**.
4. **Save to Dispatch Queue & Map:** Add the analyzed incident to push it onto the **Priority Board** and **Leaflet Map**, clustered by severity and report count.
5. **Run Demos & Verification Scripts:**
   ```bash
   cd backend
   python test_pipeline_logic.py
   python test_multi_need_logic.py
   python test_grasp_integration.py
   ```

### B. Calling the REST API Directly
```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"text": "10 people stranded near market with no drinking water urgent", "sender_id": "sms_01"}'
```

### C. Customizing for Your City / Organization
- Set `DEFAULT_HAZARD_AREA` and `DEFAULT_HAZARD_TYPE` in `backend/.env` for your region.
- Provide a custom JSON fleet via `RESOURCE_REGISTRY_FILE` in `backend/.env` to replace built-in sample fixtures.
- Set `VITE_MAP_DEFAULT_LAT` and `VITE_MAP_DEFAULT_LNG` in `frontend/.env` to center the map anywhere globally.

---

## Environment Variables

### Backend (`backend/.env` — see `backend/.env.example`)
| Variable | Description |
| :--- | :--- |
| `GEMINI_API_KEY` | Primary Google Gemini API key (optional for deterministic mode) |
| `GEMINI_API_KEY_1` / `_2` / `GEMINI_API_KEYS` | Optional multiple Gemini keys for automatic rotation & cooldown fallback |
| `SUPABASE_URL` | Your Supabase project URL |
| `SUPABASE_SERVICE_KEY` | Supabase service role key (server-side only; never expose in frontend) |
| `DEFAULT_HAZARD_AREA` / `DEFAULT_HAZARD_TYPE` | Optional default monitored area and hazard context |
| `RESOURCE_REGISTRY_FILE` | Optional JSON file path to override sample resource fixtures |
| `PORT` | Backend server port (default `8000`) |
| `ENVIRONMENT` | Deployment environment (`development` / `production`) |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins (e.g., `https://your-app.netlify.app,http://localhost:5173`) |

### Frontend (`frontend/.env` — see `frontend/.env.example`)
| Variable | Description |
| :--- | :--- |
| `VITE_SUPABASE_URL` | Supabase project URL |
| `VITE_SUPABASE_ANON_KEY` | Supabase public anonymous key |
| `VITE_API_URL` | Deployed or local GRASP FastAPI base URL (default `http://localhost:8000`) |
| `VITE_MAP_DEFAULT_LAT` / `VITE_MAP_DEFAULT_LNG` | Optional initial Leaflet map center coordinates |

---

## Project Structure

```text
ResQSense/
├── .gitignore                          # Ignores .env*, .venv/, node_modules/, __pycache__/
├── CONTRIBUTING.md                     # Local setup, testing & PR guidelines
├── LICENSE                             # MIT License
├── netlify.toml                        # Netlify frontend build & SPA redirect configuration
├── vercel.json                         # Vercel Python backend serverless configuration
├── README.md                           # Documentation & walkthrough
├── backend/
│   ├── .env.example                    # Backend environment template
│   ├── requirements.txt                # FastAPI, Uvicorn, Gemini, Supabase dependencies
│   ├── server.py                       # FastAPI entry point & REST endpoints
│   ├── api_key_manager.py              # Multi-key Gemini rotation & offline fallback
│   ├── complete_pipeline.py            # 9-stage GRASP intelligence pipeline
│   ├── rule_based_extractor.py         # Deterministic EntityClaim extractor
│   ├── llm_refiner.py                  # Gemini-assisted extraction & reasoning layer
│   ├── urgency_volatility.py           # Temporal escalation engine
│   ├── silent_area_monitor.py          # Negative-signal hazard zone detector
│   ├── dispatcher_load_manager.py      # Alert clustering & cognitive load manager
│   └── agents/                         # Multi-agent orchestration & safety gatekeeper
├── database/
│   └── schema.sql                      # Supabase PostgreSQL schema & indexes
├── docs/                               # Intelligence architecture & quickstart docs
└── frontend/
    ├── .env.example                    # Frontend environment template
    ├── package.json                    # Vite + React + Tailwind + Leaflet dependencies
    └── src/                            # Dashboard UI, Leaflet map, priority board & API clients
```

---

## Contributing & License

- See [CONTRIBUTING.md](CONTRIBUTING.md) for local testing (`test_pipeline_logic.py`, `vitest`, `npm run build`) and PR conventions.
- Built by **ResQSense Contributors** (`@SajivJess`, `@HackerHarish1419`) and released under the [MIT License](LICENSE).
