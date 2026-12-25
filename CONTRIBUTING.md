# Contributing to ResQSense (GRASP)

Thank you for your interest in contributing to **ResQSense**! Please follow these guidelines to keep the codebase portable, secure, and easy for anyone to run.

## Local Development Setup

1. **Fork & clone** the repository.
2. **Never commit secrets**: use `.env` locally (ignored via `.gitignore`) copied from `backend/.env.example` and `frontend/.env.example`.
3. **Database**: import [`database/schema.sql`](database/schema.sql) into a free Supabase project, or run the backend standalone for rule-based / in-memory intelligence testing.
4. **Backend (`backend/`)**:
   ```bash
   cd backend
   pip install -r requirements.txt
   cp .env.example .env
   python server.py
   ```
5. **Frontend (`frontend/`)**:
   ```bash
   cd frontend
   npm install
   cp .env.example .env
   npm run dev
   ```

## Running Tests & Checks

- **Backend pipeline logic:**
  ```bash
  cd backend
  python test_pipeline_logic.py
  python test_multi_need_logic.py
  python test_grasp_integration.py
  ```
- **Frontend build & tests:**
  ```bash
  cd frontend
  npm run build
  npm test
  ```

## Customizing Region & Resources

- Set `DEFAULT_HAZARD_AREA` and `DEFAULT_HAZARD_TYPE` in `backend/.env` to change the default monitored area.
- Set `RESOURCE_REGISTRY_FILE` in `backend/.env` to load your own JSON resource fleet instead of the built-in demo fixtures.
- Set `VITE_MAP_DEFAULT_LAT` and `VITE_MAP_DEFAULT_LNG` in `frontend/.env` to center the Leaflet map on your region.

## Pull Request Checklist

- Keep changes focused and well-documented.
- Avoid hardcoded local filesystem paths, personal domains, or API tokens.
- Verify frontend builds (`npm run build`) and backend tests pass before opening a PR.
