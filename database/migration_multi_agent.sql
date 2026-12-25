-- Migration: Multi-Agent Data Support

-- 1. Add explanation_narrative to crisis_cases if it doesn't exist
ALTER TABLE crisis_cases 
ADD COLUMN IF NOT EXISTS explanation_narrative TEXT;

-- 2. Add fields to analysis_logs for better traceability
ALTER TABLE analysis_logs
ADD COLUMN IF NOT EXISTS raw_input TEXT,
ADD COLUMN IF NOT EXISTS sender_id TEXT;

-- 3. Ensure extracted_entities can store complex JSON
-- (Already JSONB in schema, just ensuring no constraints block it)

-- 4. Create index for faster narrative search (optional but good)
CREATE INDEX IF NOT EXISTS idx_crisis_cases_explanation ON crisis_cases using gin(to_tsvector('english', explanation_narrative));
