ALTER TABLE recruitment_drives
    ADD COLUMN IF NOT EXISTS package_lpa DOUBLE PRECISION;

ALTER TABLE recruitment_drives
    ADD COLUMN IF NOT EXISTS max_backlogs INTEGER;

ALTER TABLE recruitment_drives
    ADD COLUMN IF NOT EXISTS graduation_year INTEGER;

ALTER TABLE recruitment_drives
    ADD COLUMN IF NOT EXISTS deadline TIMESTAMP WITH TIME ZONE;

ALTER TABLE recruitment_drives
    ADD COLUMN IF NOT EXISTS is_active BOOLEAN;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'recruitment_drives'
          AND column_name = 'ctc_lpa'
    ) THEN
        EXECUTE '
            UPDATE recruitment_drives
            SET package_lpa = ctc_lpa
            WHERE package_lpa IS NULL AND ctc_lpa IS NOT NULL
        ';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'recruitment_drives'
          AND column_name = 'max_active_backlogs'
    ) THEN
        EXECUTE '
            UPDATE recruitment_drives
            SET max_backlogs = max_active_backlogs
            WHERE max_backlogs IS NULL
        ';
        EXECUTE 'ALTER TABLE recruitment_drives ALTER COLUMN max_active_backlogs SET DEFAULT 0';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'recruitment_drives'
          AND column_name = 'eligible_graduation_years'
    ) THEN
        EXECUTE '
            UPDATE recruitment_drives
            SET graduation_year = (eligible_graduation_years ->> 0)::INTEGER
            WHERE graduation_year IS NULL
              AND json_typeof(eligible_graduation_years) = ''array''
              AND json_array_length(eligible_graduation_years) > 0
        ';
        EXECUTE 'ALTER TABLE recruitment_drives ALTER COLUMN eligible_graduation_years SET DEFAULT ''[]''::json';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'recruitment_drives'
          AND column_name = 'application_deadline'
    ) THEN
        EXECUTE '
            UPDATE recruitment_drives
            SET deadline = application_deadline
            WHERE deadline IS NULL AND application_deadline IS NOT NULL
        ';
        EXECUTE 'ALTER TABLE recruitment_drives ALTER COLUMN application_deadline DROP NOT NULL';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'recruitment_drives'
          AND column_name = 'is_open'
    ) THEN
        EXECUTE '
            UPDATE recruitment_drives
            SET is_active = is_open
            WHERE is_active IS NULL
        ';
        EXECUTE 'ALTER TABLE recruitment_drives ALTER COLUMN is_open SET DEFAULT true';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'recruitment_drives'
          AND column_name = 'job_description'
    ) THEN
        EXECUTE 'ALTER TABLE recruitment_drives ALTER COLUMN job_description SET DEFAULT '
            || quote_literal('');
    END IF;
END
$$;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM recruitment_drives
        WHERE graduation_year IS NULL
    ) THEN
        RAISE EXCEPTION
            'Some drives have no eligible graduation year; set graduation_year before completing this migration';
    END IF;
END
$$;

ALTER TABLE recruitment_drives
    ALTER COLUMN graduation_year SET NOT NULL;

ALTER TABLE recruitment_drives
    ALTER COLUMN max_backlogs SET DEFAULT 0;

ALTER TABLE recruitment_drives
    ALTER COLUMN is_active SET DEFAULT true;
