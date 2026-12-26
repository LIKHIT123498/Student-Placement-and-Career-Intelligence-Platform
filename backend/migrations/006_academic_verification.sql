ALTER TABLE student_profiles
    ADD COLUMN IF NOT EXISTS academic_records_verified BOOLEAN NOT NULL DEFAULT false;
