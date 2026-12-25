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

- [Project Description](#-project-description)
- [Innovation & Key Highlights](#-innovation--key-highlights)
- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
- [Environment Variables](#-environment-variables)

---

## Project Description

**ResQSense (GRASP)** is a full-stack emergency response intelligence and dispatch platform that converts unstructured crisis messages (SMS, social posts, web reports) into structured, geolocated, and explainable incident records.

It combines:
1. **A FastAPI Multi-Agent & Situational Intelligence Backend (`backend/`)** that pairs deterministic rule-based extraction (`RuleBasedExtractor`, `RuleGatekeeper`) with specialized Google Gemini agents (`AgentOrchestrator`) and temporal/spatial intelligence engines (`UrgencyVolatilityEngine`, `SilentAreaMonitor`, `DispatcherLoadManager`).
2. **A Real-Time React + TypeScript Dispatch Command Dashboard (`frontend/`)** backed by **Supabase** PostgreSQL & Realtime subscriptions (`crisis_cases`, `resources`, `analysis_logs`, `raw_reports`, `extracted_entities`, `decision_trace`) and interactive **Leaflet** mapping.

---

## Innovation & Key Highlights

- **Deterministic Rule Gatekeeper (`RuleGatekeeper`)**: Acts as a strict non-LLM controller layer that enforces hard constraints, blocks unsafe or unsupported LLM inferences, caps urgency scores when no life threat is verified, and overrides misclassified rescue cues.
- **Multi-Agent Orchestration (`AgentOrchestrator`)**: Coordinates specialized agents across extraction, grounding, decision-making, resource allocation, and explanation (`SemanticAgent`, `LocationAgent`, `NewsGroundingAgent`, `POIAnalysisAgent`, `DecisionAgent`, `AdvisoryAgent`, `ResourceMatchingAgent`, `ExplanationAgent`) with per-agent execution traces (`AgentTrace`).
- **Temporal Urgency Volatility (`UrgencyVolatilityEngine`)**: Detects unresolved or repeated distress signals from the same sender or area over time and boosts urgency with transparent contributing-factor breakdowns.
- **Negative-Signal Silent Area Monitoring (`SilentAreaMonitor`)**: Flags high-risk hazard zones (such as flood warnings) where message volume drops suspiciously below baseline, surfacing communication blackouts or stranded areas rather than optimizing solely for noisy zones.
- **Dispatcher Cognitive Load Control (`DispatcherLoadManager`)**: Clusters duplicate or nearby alerts and prioritizes the active dispatch stack so human operators avoid decision overload.
- **Resilient API Key Rotation (`APIKeyManager`)**: Automatically rotates between `GEMINI_API_KEY_1` and `GEMINI_API_KEY_2` with failure cooldown tracking.
- **Full Auditability in Supabase (`database/schema.sql`)**: Separates raw inputs (`raw_reports`), NER outputs (`extracted_entities`), rule firing logs (`decision_trace`), and active dispatch cases (`crisis_cases`).

---

## Features

### Backend Intelligence & API (`backend/server.py`)
- `GET /` — Service health & multi-agent orchestrator status
- `POST /analyze` — Runs incoming crisis text through both `AgentOrchestrator` and `CompleteNERPipeline` (`normalization`, `rule_based_extractor`, `fallback_handler`, `urgency_volatility`, `silent_area_monitor`, `dispatcher_load_manager`)
- `GET /stack/prioritized` & `POST /stack/reset` — Inspects or resets clustered priority alert queues
- `GET /resources/dashboard` & `GET /resources/available/{resource_type}` — Queries live resource availability across ambulances, boats, food, medical, shelter, water, volunteers, and rescue units

### Frontend Command Center (`frontend/src/`)
- **Live Crisis Intake (`CrisisInputPanel.tsx`)**: Submits incident reports to the GRASP API and persists structured cases to Supabase
- **Interactive Geospatial Map (`MapPanel.tsx`)**: Visualizes incidents and resources using `leaflet` and `react-leaflet`
- **Priority Board & Case Inspector (`PriorityBoard.tsx`, `CrisisCard.tsx`, `CaseDetailPanel.tsx`, `AnalysisCard.jsx`)**: Displays ranked cases, urgency scores, blocked inferences, warnings, and agent narratives
- **Resource Registry & Summary Bar (`ResourceRegistry.tsx`, `ResourceCard.tsx`, `SummaryBar.tsx`)**: Real-time Supabase-synced asset status tracking and dispatch assignment

---

## Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend Framework** | React 18, TypeScript, Vite, Tailwind CSS, shadcn/ui (Radix UI) | Command dashboard UI, state management (`@tanstack/react-query`), routing (`react-router-dom`) |
| **Mapping & Charts** | Leaflet, `react-leaflet`, Recharts | Crisis & resource map visualization and metrics |
| **Database & Realtime** | Supabase (`@supabase/supabase-js`, `supabase` Python client) | PostgreSQL persistence (`raw_reports`, `crisis_cases`, `resources`, `decision_trace`) & live channel sync |
| **Backend API** | FastAPI, Uvicorn, Pydantic, `python-dotenv` | REST inference endpoints, CORS configuration, lifecycle state management |
| **AI & NLP** | Google Gemini (`google-generativeai`), custom regex/entity pipeline | Multi-agent semantic extraction, POI/news grounding, LLM refinement (`LLMRefiner`), explainable fallback |
| **Deployment** | Netlify (`netlify.toml`), Render / Vercel | Frontend static hosting and Python API hosting |

---

## Project Structure

```text
ResQSense/
├── .gitignore                          # Ignores .env*, .venv/, node_modules/, __pycache__/, binaries
├── CONTRIBUTING.md                     # Local setup, testing & PR guidelines
├── LICENSE                             # MIT License
├── netlify.toml                        # Netlify frontend build & SPA redirect configuration
├── vercel.json                         # Vercel Python backend serverless configuration
├── README.md                           # Root repository documentation
├── backend/
│   ├── .env.example                    # Backend environment template
│   ├── .gitignore                      # Backend ignore rules
│   ├── requirements.txt                # FastAPI, Uvicorn, Gemini, Supabase dependencies
│   ├── server.py                       # FastAPI entry point & REST endpoints
│   ├── api_key_manager.py              # Multi-key Gemini rotation & cooldown handler
│   ├── complete_pipeline.py            # 9-stage GRASP intelligence pipeline
│   ├── text_normalizer.py              # Text cleaning & repetition normalization
│   ├── rule_based_extractor.py         # Deterministic EntityClaim extractor
│   ├── llm_refiner.py                  # Gemini-assisted extraction & reasoning layer
│   ├── fallback_handler.py             # Confidence-scored fallback inference
│   ├── urgency_volatility.py           # Temporal escalation engine
│   ├── silent_area_monitor.py          # Negative-signal hazard zone detector
│   ├── dispatcher_load_manager.py      # Alert clustering & cognitive load manager
│   ├── dispatcher_explainer.py         # Human-readable dispatcher briefings
│   └── agents/                         # Multi-agent orchestration system
│       ├── agent_orchestrator.py       # End-to-end multi-agent coordinator
│       ├── rule_gatekeeper.py          # Non-LLM safety & constraint validator
│       ├── semantic_agent.py           # Need/quantity/urgency extraction agent
│       ├── location_agent.py           # Landmark & coordinate resolution agent
│       ├── news_grounding_agent.py     # Real-time emergency context verification
│       ├── poi_analysis_agent.py       # Point-of-interest landmark inference
│       ├── decision_agent.py           # Escalation & synthesis agent
│       ├── advisory_agent.py           # Context enrichment & checks
│       ├── resource_matching_agent.py  # Live resource distance/ETA matching
│       └── explanation_agent.py        # Dispatcher narrative generator
├── database/
│   └── schema.sql                      # Supabase PostgreSQL schema & indexes
├── docs/
│   ├── README.md                       # Intelligence layer deep-dive docs
│   ├── LLM_WORKFLOW.md                 # Multi-agent pipeline architecture
│   ├── GRASP_STEP1_SUMMARY.md          # Step 1 EntityClaim design summary
│   ├── IMPLEMENTATION_SUMMARY.md       # Module summary
│   └── QUICKSTART.md                   # Demo & presentation quickstart
└── frontend/
    ├── .env.example                    # Frontend environment template
    ├── package.json                    # Vite + React + Tailwind + Leaflet dependencies
    └── src/
        ├── App.tsx                     # Root application & router
        ├── pages/Index.tsx             # Main dispatch dashboard
        ├── lib/api.ts                  # Backend FastAPI client
        ├── lib/supabase.ts             # Supabase client & realtime subscriptions
        └── components/                 # Crisis panels, map, priority board, resources
```

---

## Getting Started

### 1. Database Setup (Supabase)
Run the SQL script in [`database/schema.sql`](database/schema.sql) inside your Supabase SQL Editor to create `raw_reports`, `crisis_cases`, `extracted_entities`, `decision_trace`, `resources`, and `analysis_logs`.

### 2. Backend Setup (`backend/`)
> **Tip:** The backend supports an offline deterministic mode out of the box if no `GEMINI_API_KEY` is set; adding a Gemini key enables full multi-agent LLM grounding.

```bash
cd backend
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Optional: fill in GEMINI_API_KEY and Supabase keys in backend/.env
python server.py
```
The FastAPI server starts on `http://localhost:8000` (or the `PORT` environment variable).

### 3. Frontend Setup (`frontend/`)
```bash
cd frontend
npm install
cp .env.example .env
# Fill in VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY, and VITE_API_URL
npm run dev
```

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
| `ENVIRONMENT` | Deployment environment (e.g., `development` / `production`) |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins (e.g., `https://your-app.netlify.app,http://localhost:5173`) |

### Frontend (`frontend/.env` — see `frontend/.env.example`)
| Variable | Description |
| :--- | :--- |
| `VITE_SUPABASE_URL` | Supabase project URL |
| `VITE_SUPABASE_ANON_KEY` | Supabase public anonymous key |
| `VITE_API_URL` | Deployed or local GRASP FastAPI base URL (default `http://localhost:8000`) |
| `VITE_MAP_DEFAULT_LAT` / `VITE_MAP_DEFAULT_LNG` | Optional initial Leaflet map center coordinates |

---

## Contributing & License

- See [CONTRIBUTING.md](CONTRIBUTING.md) for local testing (`test_pipeline_logic.py`, `vitest`, `npm run build`) and PR conventions.
- Built by **ResQSense Contributors** (`@SajivJess`, `@HackerHarish1419`) and released under the [MIT License](LICENSE).
