-- GRASP Emergency Response System - Enhanced Supabase Database Schema
-- "We persist raw reports, extracted facts, rule decisions, and final actions 
-- separately to ensure full traceability and auditability."
-- Run this in Supabase SQL Editor

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================
-- 🟢 CORE TABLES (MUST HAVE)
-- ============================================

-- 1. RAW_REPORTS ⭐ (CRITICAL - Raw input preservation)
CREATE TABLE raw_reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source TEXT NOT NULL DEFAULT 'web',  -- sms, social, web, api
    raw_text TEXT NOT NULL,
    received_at TIMESTAMPTZ DEFAULT NOW(),
    sender_hash TEXT,  -- privacy-safe sender identifier
    processed BOOLEAN DEFAULT FALSE,
    metadata JSONB
);

CREATE INDEX idx_raw_reports_processed ON raw_reports(processed);
CREATE INDEX idx_raw_reports_received ON raw_reports(received_at DESC);

-- 2. CRISIS_CASES (Final decisions)
CREATE TABLE crisis_cases (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    raw_report_id UUID REFERENCES raw_reports(id),
    rank INTEGER,
    need VARCHAR(255) NOT NULL,
    quantity INTEGER DEFAULT 1,
    location TEXT NOT NULL,
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    urgency_score DECIMAL(4, 2) DEFAULT 5.0,
    location_confidence INTEGER DEFAULT 50,
    status VARCHAR(20) DEFAULT 'active',
    escalation_level VARCHAR(20) DEFAULT 'normal',
    dispatcher_summary TEXT,
    sender_id VARCHAR(255) DEFAULT 'anonymous',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    resolved_at TIMESTAMPTZ
);

CREATE INDEX idx_crisis_cases_status ON crisis_cases(status);
CREATE INDEX idx_crisis_cases_urgency ON crisis_cases(urgency_score DESC);

-- 3. EXTRACTED_ENTITIES ⭐ (NER output - separate from decisions)
CREATE TABLE extracted_entities (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    raw_report_id UUID REFERENCES raw_reports(id),
    case_id UUID REFERENCES crisis_cases(id),
    place TEXT,
    needs JSONB,          -- [{need: "water", confidence: 0.9}]
    conditions JSONB,     -- [{condition: "flooding", severity: "high"}]
    urgency_cues JSONB,   -- ["urgent", "immediately", "dying"]
    time_cues JSONB,      -- ["since morning", "2 hours"]
    people_count TEXT,    -- "~50 people", "family of 4"
    secondary_needs JSONB,
    extracted_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_extracted_entities_case ON extracted_entities(case_id);
CREATE INDEX idx_extracted_entities_report ON extracted_entities(raw_report_id);

-- 4. DECISION_TRACE ⭐ (Explainability backbone)
CREATE TABLE decision_trace (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id UUID REFERENCES crisis_cases(id),
    rule_name TEXT NOT NULL,
    rule_type TEXT NOT NULL,  -- need / urgency / safety / escalation
    input_snapshot JSONB,
    output_snapshot JSONB,
    decision_reason TEXT,
    confidence DECIMAL(3, 2),
    fired_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_decision_trace_case ON decision_trace(case_id);
CREATE INDEX idx_decision_trace_rule ON decision_trace(rule_name);

-- 5. ANALYSIS_LOGS (Full pipeline trace)
CREATE TABLE analysis_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    raw_report_id UUID REFERENCES raw_reports(id),
    crisis_case_id UUID REFERENCES crisis_cases(id),
    gatekeeper_result JSONB,
    semantic_output JSONB,
    decision_output JSONB,
    matched_resources JSONB,
    full_narrative TEXT,
    urgency_explanation TEXT,
    warnings TEXT[],
    blocked_inferences TEXT[],
    processing_time_ms INTEGER,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_analysis_logs_case ON analysis_logs(crisis_case_id);

-- 6. RESOURCES
CREATE TYPE resource_type AS ENUM (
    'ambulance', 'boat', 'food', 'medical', 
    'volunteer', 'shelter', 'water', 'rescue'
);

CREATE TABLE resources (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    type resource_type NOT NULL,
    name VARCHAR(255),
    quantity INTEGER DEFAULT 1,
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    location_name VARCHAR(255),
    status VARCHAR(20) DEFAULT 'available',
    assigned_to UUID REFERENCES crisis_cases(id),
    contact_info VARCHAR(255),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_resources_status ON resources(status);

-- 7. RESOURCE_ASSIGNMENTS
CREATE TABLE resource_assignments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    resource_id UUID REFERENCES resources(id),
    crisis_case_id UUID REFERENCES crisis_cases(id),
    quantity_assigned INTEGER DEFAULT 1,
    status VARCHAR(20) DEFAULT 'pending',
    estimated_eta_minutes INTEGER,
    distance_km DECIMAL(6, 2),
    dispatched_at TIMESTAMPTZ,
    arrived_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 8. ALERT_CLUSTERS
CREATE TABLE alert_clusters (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    location_group VARCHAR(255) NOT NULL,
    need_type VARCHAR(255) NOT NULL,
    average_urgency DECIMAL(4, 2),
    total_alerts INTEGER DEFAULT 1,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 9. USERS
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE,
    name VARCHAR(255),
    role VARCHAR(50) DEFAULT 'dispatcher',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================
-- 🟡 OPTIONAL TABLES (HIGH-IMPACT)
-- ============================================

-- 10. CLARIFICATION_REQUESTS (Human-in-the-loop)
CREATE TABLE clarification_requests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id UUID REFERENCES crisis_cases(id),
    question TEXT NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',  -- pending, sent, replied, expired
    response TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    responded_at TIMESTAMPTZ
);

-- 11. INCIDENT_ENVELOPES (Aggregated incidents)
CREATE TABLE incident_envelopes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    location TEXT NOT NULL,
    severity_score INTEGER DEFAULT 50,
    active BOOLEAN DEFAULT TRUE,
    case_count INTEGER DEFAULT 0,
    first_seen TIMESTAMPTZ DEFAULT NOW(),
    last_updated TIMESTAMPTZ DEFAULT NOW()
);

-- 12. SYSTEM_EVENTS (Operational observability)
CREATE TABLE system_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    event_type TEXT NOT NULL,  -- ai_failure, retry, override, escalation
    severity TEXT DEFAULT 'info',  -- info, warning, error, critical
    metadata JSONB,
    occurred_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_system_events_type ON system_events(event_type);

-- ============================================
-- 📊 VIEWS
-- ============================================

CREATE OR REPLACE VIEW dashboard_stats AS
SELECT 
    (SELECT COUNT(*) FROM crisis_cases WHERE status = 'active') as total_active_cases,
    (SELECT COUNT(*) FROM resources WHERE status = 'available') as available_resources,
    (SELECT COUNT(*) FROM crisis_cases WHERE status = 'matched') as matched_cases,
    (SELECT COUNT(*) FROM raw_reports WHERE processed = FALSE) as pending_reports,
    (SELECT AVG(urgency_score) FROM crisis_cases WHERE status = 'active') as avg_urgency;

CREATE OR REPLACE VIEW active_incidents_view AS
SELECT 
    ie.id,
    ie.location,
    ie.severity_score,
    ie.case_count,
    ie.first_seen,
    ie.last_updated,
    COUNT(cc.id) as current_cases
FROM incident_envelopes ie
LEFT JOIN crisis_cases cc ON cc.location ILIKE '%' || ie.location || '%' AND cc.status = 'active'
WHERE ie.active = TRUE
GROUP BY ie.id;

CREATE OR REPLACE VIEW resource_utilization_view AS
SELECT 
    type,
    COUNT(*) as total,
    SUM(CASE WHEN status = 'available' THEN 1 ELSE 0 END) as available,
    SUM(CASE WHEN status = 'dispatched' THEN 1 ELSE 0 END) as dispatched,
    SUM(CASE WHEN status = 'busy' THEN 1 ELSE 0 END) as busy
FROM resources
GROUP BY type;

-- ============================================
-- RLS & REALTIME
-- ============================================

ALTER TABLE raw_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE crisis_cases ENABLE ROW LEVEL SECURITY;
ALTER TABLE extracted_entities ENABLE ROW LEVEL SECURITY;
ALTER TABLE decision_trace ENABLE ROW LEVEL SECURITY;
ALTER TABLE resources ENABLE ROW LEVEL SECURITY;

-- Allow anon access for development
CREATE POLICY "anon_read" ON raw_reports FOR SELECT TO anon USING (true);
CREATE POLICY "anon_insert" ON raw_reports FOR INSERT TO anon WITH CHECK (true);
CREATE POLICY "anon_read" ON crisis_cases FOR SELECT TO anon USING (true);
CREATE POLICY "anon_insert" ON crisis_cases FOR INSERT TO anon WITH CHECK (true);
CREATE POLICY "anon_update" ON crisis_cases FOR UPDATE TO anon USING (true);
CREATE POLICY "anon_read" ON extracted_entities FOR SELECT TO anon USING (true);
CREATE POLICY "anon_insert" ON extracted_entities FOR INSERT TO anon WITH CHECK (true);
CREATE POLICY "anon_read" ON decision_trace FOR SELECT TO anon USING (true);
CREATE POLICY "anon_insert" ON decision_trace FOR INSERT TO anon WITH CHECK (true);
CREATE POLICY "anon_read" ON resources FOR SELECT TO anon USING (true);
CREATE POLICY "anon_all" ON resources FOR ALL TO anon USING (true);

-- Realtime
ALTER PUBLICATION supabase_realtime ADD TABLE crisis_cases;
ALTER PUBLICATION supabase_realtime ADD TABLE resources;
ALTER PUBLICATION supabase_realtime ADD TABLE raw_reports;

-- ============================================
-- AUTO-UPDATE TRIGGERS
-- ============================================

CREATE OR REPLACE FUNCTION update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER crisis_cases_updated BEFORE UPDATE ON crisis_cases
    FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER resources_updated BEFORE UPDATE ON resources
    FOR EACH ROW EXECUTE FUNCTION update_timestamp();
