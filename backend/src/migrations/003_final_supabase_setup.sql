-- ABOUTME: Final comprehensive SQL script for complete Supabase setup
-- ABOUTME: Includes all tables, security policies, triggers, functions, and test data

-- =====================================================
-- MEDHASTRA SUPABASE SETUP SCRIPT (COMPLETE)
-- =====================================================
-- Execute this script in Supabase SQL Editor to set up the complete system
-- Order: Extensions → Tables → Triggers → Security → Functions → Policies → Test Data

-- =====================================================
-- 1. EXTENSIONS
-- =====================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =====================================================
-- 2. CORE TABLES
-- =====================================================

-- Medical Specialties table
CREATE TABLE IF NOT EXISTS medical_specialties (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT NOT NULL,
    case_count INTEGER DEFAULT 0 CHECK (case_count >= 0),
    difficulty_distribution JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Institutions table for multi-tenant architecture
CREATE TABLE IF NOT EXISTS institutions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(200) NOT NULL,
    domain VARCHAR(100) NOT NULL UNIQUE, -- e.g., 'stanford-med.edu'
    institution_type VARCHAR(50) DEFAULT 'medical_school' CHECK (
        institution_type IN ('medical_school', 'hospital', 'residency_program', 'training_center')
    ),
    settings JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT true,
    max_students INTEGER DEFAULT 1000 CHECK (max_students > 0),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT institutions_name_domain_unique UNIQUE (name, domain)
);

-- User roles for granular access control
CREATE TABLE IF NOT EXISTS user_roles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL, -- References auth.users via Supabase Auth
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE CASCADE,
    role_type VARCHAR(20) NOT NULL CHECK (
        role_type IN ('student', 'trainer', 'admin', 'super_admin')
    ),
    permissions JSONB DEFAULT '[]', -- Array of permission strings
    is_active BOOLEAN DEFAULT true,
    granted_by UUID, -- References auth.users
    granted_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP WITH TIME ZONE,

    CONSTRAINT user_roles_user_institution_unique UNIQUE (user_id, institution_id),
    CONSTRAINT user_roles_expiry_valid CHECK (expires_at IS NULL OR expires_at > granted_at)
);

-- Students table
CREATE TABLE IF NOT EXISTS students (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    specialty_preferences TEXT[] NOT NULL DEFAULT '{}',
    current_level VARCHAR(20) DEFAULT 'beginner' CHECK (current_level IN ('beginner', 'intermediate', 'advanced')),
    institution_id UUID REFERENCES institutions(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT students_specialty_preferences_not_empty CHECK (array_length(specialty_preferences, 1) > 0)
);

-- Medical Cases table
CREATE TABLE IF NOT EXISTS medical_cases (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(200) NOT NULL,
    specialty_id UUID NOT NULL REFERENCES medical_specialties(id) ON DELETE RESTRICT,
    difficulty_level VARCHAR(20) NOT NULL CHECK (difficulty_level IN ('beginner', 'intermediate', 'advanced')),
    patient_background JSONB NOT NULL,
    presenting_symptoms TEXT[] NOT NULL DEFAULT '{}',
    expected_findings JSONB NOT NULL,
    correct_diagnoses TEXT[] NOT NULL DEFAULT '{}',
    treatment_protocols JSONB NOT NULL,
    learning_objectives TEXT[] NOT NULL DEFAULT '{}',
    case_content JSONB NOT NULL,
    created_by UUID NOT NULL,
    version INTEGER DEFAULT 1 CHECK (version >= 1),
    is_active BOOLEAN DEFAULT false,
    institution_id UUID REFERENCES institutions(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT medical_cases_title_specialty_unique UNIQUE (title, specialty_id),
    CONSTRAINT medical_cases_symptoms_not_empty CHECK (array_length(presenting_symptoms, 1) > 0),
    CONSTRAINT medical_cases_diagnoses_valid CHECK (array_length(correct_diagnoses, 1) BETWEEN 2 AND 5),
    CONSTRAINT medical_cases_objectives_valid CHECK (array_length(learning_objectives, 1) BETWEEN 1 AND 5)
);

-- Patient Scenarios table
CREATE TABLE IF NOT EXISTS patient_scenarios (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id UUID NOT NULL REFERENCES medical_cases(id) ON DELETE CASCADE,
    patient_persona JSONB NOT NULL,
    symptom_progression JSONB NOT NULL,
    response_patterns JSONB NOT NULL,
    pain_descriptions JSONB NOT NULL,
    emotional_state JSONB NOT NULL,
    background_story TEXT NOT NULL CHECK (length(background_story) >= 50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Training Sessions table
CREATE TABLE IF NOT EXISTS training_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    student_id UUID NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    case_id UUID NOT NULL REFERENCES medical_cases(id) ON DELETE RESTRICT,
    session_type VARCHAR(20) DEFAULT 'practice' CHECK (session_type IN ('practice', 'assessment', 'retry')),
    current_phase VARCHAR(20) DEFAULT 'history' CHECK (
        current_phase IN ('history', 'review_systems', 'physical_exam', 'differential', 'lab_orders', 'assessment', 'treatment')
    ),
    phase_progress JSONB DEFAULT '{}',
    started_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP WITH TIME ZONE,
    total_duration INTEGER CHECK (total_duration >= 0),
    session_state JSONB DEFAULT '{}',
    student_responses JSONB DEFAULT '[]',
    agent_interactions JSONB DEFAULT '[]',
    final_score DECIMAL(5,2) CHECK (final_score BETWEEN 0 AND 100),
    is_completed BOOLEAN DEFAULT false,

    CONSTRAINT training_sessions_completion_consistency CHECK (
        (is_completed = true AND completed_at IS NOT NULL AND total_duration IS NOT NULL) OR
        (is_completed = false AND completed_at IS NULL)
    ),
    CONSTRAINT training_sessions_completion_time_valid CHECK (
        completed_at IS NULL OR completed_at > started_at
    )
);

-- Performance Reports table
CREATE TABLE IF NOT EXISTS performance_reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id UUID NOT NULL REFERENCES training_sessions(id) ON DELETE CASCADE,
    student_id UUID NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    overall_score DECIMAL(5,2) NOT NULL CHECK (overall_score BETWEEN 0 AND 100),
    phase_scores JSONB NOT NULL,
    diagnostic_accuracy DECIMAL(5,2) NOT NULL CHECK (diagnostic_accuracy BETWEEN 0 AND 100),
    communication_score DECIMAL(5,2) NOT NULL CHECK (communication_score BETWEEN 0 AND 100),
    time_efficiency DECIMAL(5,2) NOT NULL CHECK (time_efficiency BETWEEN 0 AND 100),
    areas_of_strength TEXT[] NOT NULL DEFAULT '{}',
    improvement_areas TEXT[] NOT NULL DEFAULT '{}',
    learning_recommendations TEXT[] NOT NULL DEFAULT '{}',
    detailed_feedback JSONB NOT NULL,
    generated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT performance_reports_strengths_not_empty CHECK (array_length(areas_of_strength, 1) > 0),
    CONSTRAINT performance_reports_improvements_not_empty CHECK (array_length(improvement_areas, 1) > 0),
    CONSTRAINT performance_reports_recommendations_not_empty CHECK (array_length(learning_recommendations, 1) > 0)
);

-- Trainer Feedback table
CREATE TABLE IF NOT EXISTS trainer_feedback (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id UUID NOT NULL REFERENCES training_sessions(id) ON DELETE CASCADE,
    phase VARCHAR(20) NOT NULL CHECK (
        phase IN ('history', 'review_systems', 'physical_exam', 'differential', 'lab_orders', 'assessment', 'treatment')
    ),
    feedback_type VARCHAR(20) NOT NULL CHECK (
        feedback_type IN ('encouragement', 'correction', 'hint', 'phase_transition')
    ),
    content TEXT NOT NULL CHECK (length(content) BETWEEN 10 AND 1000),
    educational_objective VARCHAR(200) NOT NULL CHECK (length(educational_objective) BETWEEN 5 AND 200),
    student_response_quality VARCHAR(20) NOT NULL CHECK (
        student_response_quality IN ('excellent', 'good', 'needs_improvement', 'poor')
    ),
    intervention_reason VARCHAR(300) NOT NULL CHECK (length(intervention_reason) BETWEEN 10 AND 300),
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Audit log for compliance and security tracking
CREATE TABLE IF NOT EXISTS audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID, -- References auth.users, NULL for system actions
    institution_id UUID REFERENCES institutions(id) ON DELETE CASCADE,
    action_type VARCHAR(50) NOT NULL CHECK (
        action_type IN ('create', 'read', 'update', 'delete', 'login', 'logout', 'access_denied', 'data_export')
    ),
    table_name VARCHAR(100),
    record_id UUID,
    old_values JSONB,
    new_values JSONB,
    metadata JSONB DEFAULT '{}', -- IP, user agent, etc.
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT audit_log_record_data_consistency CHECK (
        (table_name IS NOT NULL AND record_id IS NOT NULL) OR
        action_type IN ('login', 'logout', 'access_denied')
    )
);

-- Add institution_id to medical_specialties if not exists
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'medical_specialties' AND column_name = 'institution_id'
    ) THEN
        ALTER TABLE medical_specialties ADD COLUMN institution_id UUID REFERENCES institutions(id) ON DELETE CASCADE;
    END IF;
END
$$;

-- =====================================================
-- 3. INDEXES FOR PERFORMANCE
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_institutions_domain ON institutions(domain);
CREATE INDEX IF NOT EXISTS idx_institutions_is_active ON institutions(is_active);

CREATE INDEX IF NOT EXISTS idx_user_roles_user_id ON user_roles(user_id);
CREATE INDEX IF NOT EXISTS idx_user_roles_institution_id ON user_roles(institution_id);
CREATE INDEX IF NOT EXISTS idx_user_roles_role_type ON user_roles(role_type);
CREATE INDEX IF NOT EXISTS idx_user_roles_is_active ON user_roles(is_active);

CREATE INDEX IF NOT EXISTS idx_students_institution_id ON students(institution_id);
CREATE INDEX IF NOT EXISTS idx_medical_specialties_institution_id ON medical_specialties(institution_id);
CREATE INDEX IF NOT EXISTS idx_medical_cases_institution_id ON medical_cases(institution_id);

CREATE INDEX IF NOT EXISTS idx_medical_cases_specialty_id ON medical_cases(specialty_id);
CREATE INDEX IF NOT EXISTS idx_medical_cases_difficulty_level ON medical_cases(difficulty_level);
CREATE INDEX IF NOT EXISTS idx_medical_cases_is_active ON medical_cases(is_active);

CREATE INDEX IF NOT EXISTS idx_training_sessions_student_id ON training_sessions(student_id);
CREATE INDEX IF NOT EXISTS idx_training_sessions_case_id ON training_sessions(case_id);
CREATE INDEX IF NOT EXISTS idx_training_sessions_session_type ON training_sessions(session_type);
CREATE INDEX IF NOT EXISTS idx_training_sessions_is_completed ON training_sessions(is_completed);
CREATE INDEX IF NOT EXISTS idx_training_sessions_started_at ON training_sessions(started_at);

CREATE INDEX IF NOT EXISTS idx_performance_reports_student_id ON performance_reports(student_id);
CREATE INDEX IF NOT EXISTS idx_performance_reports_session_id ON performance_reports(session_id);
CREATE INDEX IF NOT EXISTS idx_performance_reports_generated_at ON performance_reports(generated_at);

CREATE INDEX IF NOT EXISTS idx_trainer_feedback_session_id ON trainer_feedback(session_id);
CREATE INDEX IF NOT EXISTS idx_trainer_feedback_phase ON trainer_feedback(phase);
CREATE INDEX IF NOT EXISTS idx_trainer_feedback_feedback_type ON trainer_feedback(feedback_type);

CREATE INDEX IF NOT EXISTS idx_patient_scenarios_case_id ON patient_scenarios(case_id);

CREATE INDEX IF NOT EXISTS idx_audit_log_user_id ON audit_log(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_institution_id ON audit_log(institution_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_timestamp ON audit_log(timestamp);
CREATE INDEX IF NOT EXISTS idx_audit_log_action_type ON audit_log(action_type);
CREATE INDEX IF NOT EXISTS idx_audit_log_table_record ON audit_log(table_name, record_id);

-- =====================================================
-- 4. TRIGGER FUNCTIONS
-- =====================================================

-- Triggers to update updated_at timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply timestamp triggers
DROP TRIGGER IF EXISTS update_institutions_updated_at ON institutions;
CREATE TRIGGER update_institutions_updated_at BEFORE UPDATE ON institutions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_medical_specialties_updated_at ON medical_specialties;
CREATE TRIGGER update_medical_specialties_updated_at BEFORE UPDATE ON medical_specialties
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_students_updated_at ON students;
CREATE TRIGGER update_students_updated_at BEFORE UPDATE ON students
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_medical_cases_updated_at ON medical_cases;
CREATE TRIGGER update_medical_cases_updated_at BEFORE UPDATE ON medical_cases
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_patient_scenarios_updated_at ON patient_scenarios;
CREATE TRIGGER update_patient_scenarios_updated_at BEFORE UPDATE ON patient_scenarios
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Function to update case counts in specialties
CREATE OR REPLACE FUNCTION update_specialty_case_count()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE medical_specialties
        SET case_count = case_count + 1
        WHERE id = NEW.specialty_id;
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE medical_specialties
        SET case_count = case_count - 1
        WHERE id = OLD.specialty_id;
        RETURN OLD;
    ELSIF TG_OP = 'UPDATE' AND OLD.specialty_id != NEW.specialty_id THEN
        UPDATE medical_specialties
        SET case_count = case_count - 1
        WHERE id = OLD.specialty_id;
        UPDATE medical_specialties
        SET case_count = case_count + 1
        WHERE id = NEW.specialty_id;
        RETURN NEW;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS update_case_count_trigger ON medical_cases;
CREATE TRIGGER update_case_count_trigger
    AFTER INSERT OR UPDATE OR DELETE ON medical_cases
    FOR EACH ROW EXECUTE FUNCTION update_specialty_case_count();

-- =====================================================
-- 5. SECURITY FUNCTIONS
-- =====================================================

-- Security definer functions for performance optimization
CREATE OR REPLACE FUNCTION get_user_institution_id(user_uuid UUID)
RETURNS UUID
LANGUAGE SQL
SECURITY DEFINER
STABLE
AS $$
    SELECT institution_id
    FROM user_roles
    WHERE user_id = user_uuid
      AND is_active = true
      AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
    LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION get_user_role(user_uuid UUID)
RETURNS TEXT
LANGUAGE SQL
SECURITY DEFINER
STABLE
AS $$
    SELECT role_type
    FROM user_roles
    WHERE user_id = user_uuid
      AND is_active = true
      AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
    LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION has_permission(user_uuid UUID, permission TEXT)
RETURNS BOOLEAN
LANGUAGE SQL
SECURITY DEFINER
STABLE
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM user_roles
        WHERE user_id = user_uuid
          AND is_active = true
          AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
          AND (
              permissions ? permission OR
              role_type = 'super_admin'
          )
    );
$$;

-- =====================================================
-- 6. ROW LEVEL SECURITY
-- =====================================================

-- Enable Row Level Security on all tables
ALTER TABLE institutions ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_roles ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE students ENABLE ROW LEVEL SECURITY;
ALTER TABLE medical_specialties ENABLE ROW LEVEL SECURITY;
ALTER TABLE medical_cases ENABLE ROW LEVEL SECURITY;
ALTER TABLE patient_scenarios ENABLE ROW LEVEL SECURITY;
ALTER TABLE training_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE performance_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE trainer_feedback ENABLE ROW LEVEL SECURITY;

-- Drop existing policies if they exist
DROP POLICY IF EXISTS "institution_isolation" ON institutions;
DROP POLICY IF EXISTS "user_roles_institution_isolation" ON user_roles;
DROP POLICY IF EXISTS "audit_log_institution_isolation" ON audit_log;
DROP POLICY IF EXISTS "students_institution_isolation" ON students;
DROP POLICY IF EXISTS "specialties_institution_isolation" ON medical_specialties;
DROP POLICY IF EXISTS "cases_institution_isolation" ON medical_cases;
DROP POLICY IF EXISTS "cases_trainer_modify" ON medical_cases;
DROP POLICY IF EXISTS "cases_trainer_update" ON medical_cases;
DROP POLICY IF EXISTS "scenarios_institution_isolation" ON patient_scenarios;
DROP POLICY IF EXISTS "sessions_secure_access" ON training_sessions;
DROP POLICY IF EXISTS "reports_secure_access" ON performance_reports;
DROP POLICY IF EXISTS "feedback_secure_access" ON trainer_feedback;

-- Comprehensive RLS Policies

-- Institutions: Users can only see their own institution
CREATE POLICY "institution_isolation" ON institutions
    FOR ALL TO authenticated
    USING (id = get_user_institution_id(auth.uid()));

-- User roles: Users can see roles within their institution
CREATE POLICY "user_roles_institution_isolation" ON user_roles
    FOR ALL TO authenticated
    USING (institution_id = get_user_institution_id(auth.uid()));

-- Audit log: Users can only see audit logs for their institution
CREATE POLICY "audit_log_institution_isolation" ON audit_log
    FOR SELECT TO authenticated
    USING (institution_id = get_user_institution_id(auth.uid()));

-- Students: Institution-based isolation
CREATE POLICY "students_institution_isolation" ON students
    FOR ALL TO authenticated
    USING (institution_id = get_user_institution_id(auth.uid()));

-- Medical specialties: Institution-based isolation
CREATE POLICY "specialties_institution_isolation" ON medical_specialties
    FOR ALL TO authenticated
    USING (institution_id = get_user_institution_id(auth.uid()));

-- Medical cases: Institution-based isolation + role-based create/update
CREATE POLICY "cases_institution_isolation" ON medical_cases
    FOR SELECT TO authenticated
    USING (institution_id = get_user_institution_id(auth.uid()));

CREATE POLICY "cases_trainer_modify" ON medical_cases
    FOR INSERT TO authenticated
    WITH CHECK (
        institution_id = get_user_institution_id(auth.uid()) AND
        get_user_role(auth.uid()) IN ('trainer', 'admin', 'super_admin')
    );

CREATE POLICY "cases_trainer_update" ON medical_cases
    FOR UPDATE TO authenticated
    USING (
        institution_id = get_user_institution_id(auth.uid()) AND
        get_user_role(auth.uid()) IN ('trainer', 'admin', 'super_admin')
    )
    WITH CHECK (
        institution_id = get_user_institution_id(auth.uid()) AND
        get_user_role(auth.uid()) IN ('trainer', 'admin', 'super_admin')
    );

-- Patient scenarios: Inherit from medical cases
CREATE POLICY "scenarios_institution_isolation" ON patient_scenarios
    FOR SELECT TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM medical_cases mc
            WHERE mc.id = patient_scenarios.case_id
              AND mc.institution_id = get_user_institution_id(auth.uid())
        )
    );

-- Training sessions: Secure institution-based access with proper isolation
CREATE POLICY "sessions_secure_access" ON training_sessions
    FOR ALL TO authenticated
    USING (
        -- The session must belong to a student within the user's institution
        student_id IN (
            SELECT s.id FROM students s
            WHERE s.institution_id = get_user_institution_id(auth.uid())
        )
        AND (
            -- EITHER: The user is a student viewing their own session
            (
                get_user_role(auth.uid()) = 'student' AND
                student_id = (
                    SELECT s.id FROM students s
                    WHERE s.email = (SELECT email FROM auth.users WHERE id = auth.uid())
                    AND s.institution_id = get_user_institution_id(auth.uid())
                    LIMIT 1
                )
            )
            -- OR: The user is a trainer/admin/super_admin within the same institution
            OR (get_user_role(auth.uid()) IN ('trainer', 'admin', 'super_admin'))
        )
    );

-- Performance reports: Secure institution-based access matching training sessions
CREATE POLICY "reports_secure_access" ON performance_reports
    FOR SELECT TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM training_sessions ts
            JOIN students s ON ts.student_id = s.id
            WHERE ts.id = performance_reports.session_id
              AND s.institution_id = get_user_institution_id(auth.uid())
              AND (
                  (
                      get_user_role(auth.uid()) = 'student' AND
                      s.email = (SELECT email FROM auth.users WHERE id = auth.uid()) AND
                      s.institution_id = get_user_institution_id(auth.uid())
                  ) OR
                  get_user_role(auth.uid()) IN ('trainer', 'admin', 'super_admin')
              )
        )
    );

-- Trainer feedback: Secure institution-based access
CREATE POLICY "feedback_secure_access" ON trainer_feedback
    FOR ALL TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM training_sessions ts
            JOIN students s ON ts.student_id = s.id
            WHERE ts.id = trainer_feedback.session_id
              AND s.institution_id = get_user_institution_id(auth.uid())
              AND (
                  (
                      get_user_role(auth.uid()) = 'student' AND
                      s.email = (SELECT email FROM auth.users WHERE id = auth.uid()) AND
                      s.institution_id = get_user_institution_id(auth.uid())
                  ) OR
                  get_user_role(auth.uid()) IN ('trainer', 'admin', 'super_admin')
              )
        )
    );

-- =====================================================
-- 7. AUDIT LOGGING
-- =====================================================

-- Audit logging trigger function (FIXED version)
CREATE OR REPLACE FUNCTION audit_trigger_function()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    INSERT INTO audit_log (
        user_id,
        institution_id,
        action_type,
        table_name,
        record_id,
        old_values,
        new_values,
        metadata
    ) VALUES (
        auth.uid(),
        CASE
            WHEN TG_TABLE_NAME = 'institutions' THEN COALESCE(NEW.id, OLD.id)
            WHEN TG_TABLE_NAME IN ('students', 'medical_specialties', 'medical_cases') THEN
                COALESCE(NEW.institution_id, OLD.institution_id)
            ELSE get_user_institution_id(auth.uid())
        END,
        -- FIXED: Map database operations to audit action types
        CASE TG_OP
            WHEN 'INSERT' THEN 'create'
            WHEN 'UPDATE' THEN 'update'
            WHEN 'DELETE' THEN 'delete'
            ELSE lower(TG_OP)
        END,
        TG_TABLE_NAME,
        CASE
            WHEN TG_OP = 'DELETE' THEN OLD.id::UUID
            ELSE NEW.id::UUID
        END,
        CASE
            WHEN TG_OP IN ('UPDATE', 'DELETE') THEN to_jsonb(OLD)
            ELSE NULL
        END,
        CASE
            WHEN TG_OP IN ('INSERT', 'UPDATE') THEN to_jsonb(NEW)
            ELSE NULL
        END,
        jsonb_build_object(
            'ip', current_setting('request.header.x-forwarded-for', true),
            'user_agent', current_setting('request.header.user-agent', true)
        )
    );

    RETURN COALESCE(NEW, OLD);
END;
$$;

-- Apply audit triggers to sensitive tables
DROP TRIGGER IF EXISTS audit_students_trigger ON students;
CREATE TRIGGER audit_students_trigger
    AFTER INSERT OR UPDATE OR DELETE ON students
    FOR EACH ROW EXECUTE FUNCTION audit_trigger_function();

DROP TRIGGER IF EXISTS audit_medical_cases_trigger ON medical_cases;
CREATE TRIGGER audit_medical_cases_trigger
    AFTER INSERT OR UPDATE OR DELETE ON medical_cases
    FOR EACH ROW EXECUTE FUNCTION audit_trigger_function();

DROP TRIGGER IF EXISTS audit_training_sessions_trigger ON training_sessions;
CREATE TRIGGER audit_training_sessions_trigger
    AFTER INSERT OR UPDATE OR DELETE ON training_sessions
    FOR EACH ROW EXECUTE FUNCTION audit_trigger_function();

-- =====================================================
-- 8. PERMISSIONS
-- =====================================================

-- Grant necessary permissions
GRANT USAGE ON SCHEMA public TO authenticated;
GRANT SELECT ON institutions TO authenticated;
GRANT SELECT ON user_roles TO authenticated;
GRANT SELECT ON audit_log TO authenticated;

-- =====================================================
-- 9. INITIAL DATA
-- =====================================================

-- Create initial super admin institution for system management
INSERT INTO institutions (
    id,
    name,
    domain,
    institution_type,
    settings
) VALUES (
    '00000000-0000-0000-0000-000000000000',
    'System Administration',
    'system.medhastra.local',
    'training_center',
    '{"is_system": true}'
) ON CONFLICT (domain) DO NOTHING;

-- Create test medical specialty
INSERT INTO medical_specialties (
    id,
    name,
    description,
    case_count,
    institution_id
) VALUES (
    '550e8400-e29b-41d4-a716-446655440000',
    'Cardiology',
    'Heart and cardiovascular system disorders',
    0,
    '00000000-0000-0000-0000-000000000000'
) ON CONFLICT (name) DO NOTHING;

-- Create test medical case
INSERT INTO medical_cases (
    id,
    title,
    specialty_id,
    difficulty_level,
    patient_background,
    presenting_symptoms,
    expected_findings,
    correct_diagnoses,
    treatment_protocols,
    learning_objectives,
    case_content,
    created_by,
    is_active,
    institution_id
) VALUES (
    '660e8400-e29b-41d4-a716-446655440001',
    'Acute Chest Pain Assessment',
    '550e8400-e29b-41d4-a716-446655440000',
    'intermediate',
    '{"age": 45, "gender": "male", "medical_history": ["hypertension", "diabetes"]}',
    ARRAY['chest pain', 'shortness of breath', 'diaphoresis'],
    '{"physical_exam": {"heart_rate": "elevated", "blood_pressure": "normal"}}',
    ARRAY['myocardial infarction', 'unstable angina', 'pulmonary embolism'],
    '{"emergency": ["ECG", "cardiac_enzymes", "chest_X-ray"]}',
    ARRAY['assess chest pain', 'differential diagnosis', 'emergency protocols'],
    '{"scenario": "Patient presents to ER with acute onset chest pain"}',
    '00000000-0000-0000-0000-000000000000',
    true,
    '00000000-0000-0000-0000-000000000000'
) ON CONFLICT (title, specialty_id) DO NOTHING;

-- =====================================================
-- 10. COMMENTS FOR DOCUMENTATION
-- =====================================================

COMMENT ON TABLE institutions IS 'Multi-tenant institution management for medical training platform';
COMMENT ON TABLE user_roles IS 'Role-based access control with institution isolation';
COMMENT ON TABLE audit_log IS 'Comprehensive audit trail for compliance and security';
COMMENT ON FUNCTION get_user_institution_id(UUID) IS 'Performance-optimized function to get user institution';
COMMENT ON FUNCTION get_user_role(UUID) IS 'Performance-optimized function to get user role';
COMMENT ON FUNCTION has_permission(UUID, TEXT) IS 'Performance-optimized permission checking';

-- =====================================================
-- SETUP COMPLETE
-- =====================================================

-- Verification query
SELECT
    'SETUP COMPLETE' as status,
    COUNT(DISTINCT table_name) as tables_created
FROM information_schema.tables
WHERE table_schema = 'public'
AND table_type = 'BASE TABLE'
AND table_name IN (
    'institutions', 'user_roles', 'audit_log',
    'medical_specialties', 'students', 'medical_cases',
    'patient_scenarios', 'training_sessions',
    'performance_reports', 'trainer_feedback'
);

-- Success message
SELECT
    '🎉 Medhastra Supabase Setup Complete!' as message,
    '✅ All tables, triggers, policies, and functions created' as details,
    '🔒 Row Level Security enabled with multi-tenant isolation' as security,
    '📊 Test data inserted and ready for testing' as data_status;
