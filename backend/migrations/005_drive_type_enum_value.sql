DO $$
DECLARE
    enum_name TEXT;
BEGIN
    SELECT t.typname
    INTO enum_name
    FROM pg_attribute a
    JOIN pg_class c ON c.oid = a.attrelid
    JOIN pg_type t ON t.oid = a.atttypid
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = current_schema()
      AND c.relname = 'recruitment_drives'
      AND a.attname = 'drive_type'
      AND a.attnum > 0
      AND NOT a.attisdropped
      AND t.typtype = 'e';

    IF enum_name IS NOT NULL THEN
        EXECUTE format(
            'ALTER TYPE %I.%I ADD VALUE IF NOT EXISTS %L',
            current_schema(),
            enum_name,
            'INTERNSHIP_PPO'
        );
    END IF;
END
$$;
