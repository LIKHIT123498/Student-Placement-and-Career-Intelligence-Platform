ALTER TABLE applications
    ADD COLUMN IF NOT EXISTS match_score DOUBLE PRECISION;

ALTER TABLE interview_slots
    ADD COLUMN IF NOT EXISTS meeting_link_or_room VARCHAR(255);

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'applications'
          AND column_name = 'skill_match_score'
    ) THEN
        EXECUTE '
            UPDATE applications
            SET match_score = skill_match_score
            WHERE match_score IS NULL AND skill_match_score IS NOT NULL
        ';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'applications'
          AND column_name = 'updated_at'
    ) THEN
        EXECUTE 'ALTER TABLE applications ALTER COLUMN updated_at SET DEFAULT CURRENT_TIMESTAMP';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'interview_slots'
          AND column_name = 'room_or_link'
    ) THEN
        EXECUTE '
            UPDATE interview_slots
            SET meeting_link_or_room = room_or_link
            WHERE meeting_link_or_room IS NULL AND room_or_link IS NOT NULL
        ';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'interview_slots'
          AND column_name = 'is_booked'
    ) THEN
        EXECUTE 'ALTER TABLE interview_slots ALTER COLUMN is_booked SET DEFAULT true';
    END IF;
END
$$;

ALTER TABLE applications
    DROP CONSTRAINT IF EXISTS applications_student_id_fkey;

ALTER TABLE applications
    ADD CONSTRAINT applications_student_id_fkey
    FOREIGN KEY (student_id) REFERENCES student_profiles(id) ON DELETE CASCADE;

ALTER TABLE interview_slots
    DROP CONSTRAINT IF EXISTS interview_slots_application_id_fkey;

ALTER TABLE interview_slots
    ADD CONSTRAINT interview_slots_application_id_fkey
    FOREIGN KEY (application_id) REFERENCES applications(id) ON DELETE CASCADE;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM interview_slots
        WHERE application_id IS NULL
    ) THEN
        RAISE EXCEPTION
            'Some interview slots are unassigned; assign them to applications before completing this migration';
    END IF;
END
$$;

ALTER TABLE interview_slots
    ALTER COLUMN application_id SET NOT NULL;

ALTER TABLE applications
    ALTER COLUMN match_score SET DEFAULT 0;

CREATE UNIQUE INDEX IF NOT EXISTS uq_student_drive_application
    ON applications (student_id, drive_id);
