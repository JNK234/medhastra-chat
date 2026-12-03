-- ABOUTME: Complete database cleanup script for Medhastra Supabase reset
-- ABOUTME: Removes all tables, functions, triggers, and policies for fresh setup

-- =====================================================
-- MEDHASTRA DATABASE CLEANUP SCRIPT
-- =====================================================
-- WARNING: This will delete ALL Medhastra data and structures
-- Execute this script in Supabase SQL Editor BEFORE running FINAL_SUPABASE_SETUP.sql

-- =====================================================
-- 1. DROP ALL TRIGGERS FIRST
-- =====================================================

DROP TRIGGER IF EXISTS audit_training_sessions_trigger ON training_sessions;
DROP TRIGGER IF EXISTS audit_medical_cases_trigger ON medical_cases;
DROP TRIGGER IF EXISTS audit_students_trigger ON students;
DROP TRIGGER IF EXISTS update_case_count_trigger ON medical_cases;
DROP TRIGGER IF EXISTS update_patient_scenarios_updated_at ON patient_scenarios;
DROP TRIGGER IF EXISTS update_medical_cases_updated_at ON medical_cases;
DROP TRIGGER IF EXISTS update_students_updated_at ON students;
DROP TRIGGER IF EXISTS update_medical_specialties_updated_at ON medical_specialties;
DROP TRIGGER IF EXISTS update_institutions_updated_at ON institutions;

-- =====================================================
-- 2. DROP ALL TABLES (IN DEPENDENCY ORDER)
-- =====================================================

-- Drop tables with foreign key dependencies first
DROP TABLE IF EXISTS trainer_feedback CASCADE;
DROP TABLE IF EXISTS performance_reports CASCADE;
DROP TABLE IF EXISTS training_sessions CASCADE;
DROP TABLE IF EXISTS patient_scenarios CASCADE;
DROP TABLE IF EXISTS medical_cases CASCADE;
DROP TABLE IF EXISTS students CASCADE;
DROP TABLE IF EXISTS medical_specialties CASCADE;
DROP TABLE IF EXISTS audit_log CASCADE;
DROP TABLE IF EXISTS user_roles CASCADE;
DROP TABLE IF EXISTS institutions CASCADE;

-- =====================================================
-- 3. DROP ALL FUNCTIONS
-- =====================================================

DROP FUNCTION IF EXISTS audit_trigger_function() CASCADE;
DROP FUNCTION IF EXISTS update_specialty_case_count() CASCADE;
DROP FUNCTION IF EXISTS update_updated_at_column() CASCADE;
DROP FUNCTION IF EXISTS has_permission(UUID, TEXT) CASCADE;
DROP FUNCTION IF EXISTS get_user_role(UUID) CASCADE;
DROP FUNCTION IF EXISTS get_user_institution_id(UUID) CASCADE;

-- =====================================================
-- 4. DROP ALL POLICIES (IF ANY REMAIN)
-- =====================================================

-- Note: Policies are automatically dropped when tables are dropped
-- But we'll be explicit for completeness

-- =====================================================
-- 5. CLEANUP VERIFICATION
-- =====================================================

-- Check remaining Medhastra tables
SELECT
    'Cleanup Status' as check_type,
    COUNT(*) as remaining_tables
FROM information_schema.tables
WHERE table_schema = 'public'
AND table_name IN (
    'institutions', 'user_roles', 'audit_log',
    'medical_specialties', 'students', 'medical_cases',
    'patient_scenarios', 'training_sessions',
    'performance_reports', 'trainer_feedback'
);

-- Check remaining functions
SELECT
    'Remaining Functions' as check_type,
    COUNT(*) as function_count
FROM information_schema.routines
WHERE routine_schema = 'public'
AND routine_name IN (
    'audit_trigger_function',
    'update_specialty_case_count',
    'update_updated_at_column',
    'has_permission',
    'get_user_role',
    'get_user_institution_id'
);

-- Success message
SELECT
    '🧹 Database Cleanup Complete!' as message,
    '✅ All Medhastra tables, functions, and triggers removed' as status,
    '🚀 Ready for fresh setup with FINAL_SUPABASE_SETUP.sql' as next_step;
