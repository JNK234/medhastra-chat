-- ABOUTME: Fix audit trigger function to handle training_sessions table without institution_id field
-- ABOUTME: This script replaces the audit function to properly handle tables that don't have direct institution_id fields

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
            WHEN TG_TABLE_NAME = 'training_sessions' THEN (
                -- Get institution_id through the students table
                SELECT s.institution_id
                FROM students s
                WHERE s.id = COALESCE(NEW.student_id, OLD.student_id)
                LIMIT 1
            )
            ELSE get_user_institution_id(auth.uid())
        END,
        -- Map database operations to audit action types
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
        '{}'::jsonb
    );

    RETURN CASE
        WHEN TG_OP = 'DELETE' THEN OLD
        ELSE NEW
    END;
END;
$$;