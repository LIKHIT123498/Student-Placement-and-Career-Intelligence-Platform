ALTER TABLE resumes
    ADD COLUMN IF NOT EXISTS raw_text TEXT;

ALTER TABLE resumes
    ADD COLUMN IF NOT EXISTS extracted_skills JSON;

ALTER TABLE resumes
    DROP CONSTRAINT IF EXISTS resumes_student_id_fkey;

ALTER TABLE resumes
    ADD CONSTRAINT resumes_student_id_fkey
    FOREIGN KEY (student_id) REFERENCES student_profiles(id) ON DELETE CASCADE;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'resumes'
          AND column_name = 'extracted_text'
    ) THEN
        EXECUTE '
            UPDATE resumes
            SET raw_text = extracted_text
            WHERE raw_text IS NULL AND extracted_text IS NOT NULL
        ';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'resumes'
          AND column_name = 'parsed_skills'
    ) THEN
        EXECUTE '
            UPDATE resumes
            SET extracted_skills = parsed_skills
            WHERE extracted_skills IS NULL AND parsed_skills IS NOT NULL
        ';
        EXECUTE 'ALTER TABLE resumes ALTER COLUMN parsed_skills SET DEFAULT ''[]''::json';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'resumes'
          AND column_name = 'is_primary'
    ) THEN
        EXECUTE 'ALTER TABLE resumes ALTER COLUMN is_primary SET DEFAULT false';
    END IF;
END
$$;
