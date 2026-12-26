DO $$
DECLARE
    column_length INTEGER;
BEGIN
    SELECT character_maximum_length
    INTO column_length
    FROM information_schema.columns
    WHERE table_schema = current_schema()
      AND table_name = 'companies'
      AND column_name = 'name'
      AND data_type = 'character varying';

    IF column_length IS NOT NULL AND column_length < 200 THEN
        ALTER TABLE companies ALTER COLUMN name TYPE VARCHAR(200);
    END IF;

    SELECT character_maximum_length
    INTO column_length
    FROM information_schema.columns
    WHERE table_schema = current_schema()
      AND table_name = 'companies'
      AND column_name = 'industry'
      AND data_type = 'character varying';

    IF column_length IS NOT NULL AND column_length < 120 THEN
        ALTER TABLE companies ALTER COLUMN industry TYPE VARCHAR(120);
    END IF;

    SELECT character_maximum_length
    INTO column_length
    FROM information_schema.columns
    WHERE table_schema = current_schema()
      AND table_name = 'recruitment_drives'
      AND column_name = 'drive_type'
      AND data_type = 'character varying';

    IF column_length IS NOT NULL AND column_length < 14 THEN
        ALTER TABLE recruitment_drives ALTER COLUMN drive_type TYPE VARCHAR(14);
    END IF;
END
$$;
