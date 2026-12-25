-- Add missing column for Action Recommendation
ALTER TABLE crisis_cases 
ADD COLUMN IF NOT EXISTS action_recommendation TEXT;

-- Verify columns (optional)
SELECT column_name, data_type 
FROM information_schema.columns 
WHERE table_name = 'crisis_cases';
