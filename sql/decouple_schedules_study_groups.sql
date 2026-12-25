-- =======================================================
-- MIGRASI: PISAHKAN TABEL schedules DARI study_groups
-- Tujuan:
--   1. Tambah kolom group_name, program_id, tutor_id, room_id di tabel schedules
--   2. Salin nilai relasi dari study_groups untuk jadwal yang sudah ada
--   3. Ubah FK schedules.study_group_id dari ON DELETE CASCADE -> ON DELETE SET NULL
--      sehingga hapus kelompok di study_groups TIDAK menghapus jadwal
-- Aman dijalankan berulang kali (idempotent) di Neon Console -> SQL Editor
-- =======================================================

BEGIN;

ALTER TABLE schedules ADD COLUMN IF NOT EXISTS group_name VARCHAR(150);
ALTER TABLE schedules ADD COLUMN IF NOT EXISTS program_id INTEGER REFERENCES programs(id) ON DELETE SET NULL;
ALTER TABLE schedules ADD COLUMN IF NOT EXISTS tutor_id INTEGER REFERENCES tutors(id) ON DELETE SET NULL;
ALTER TABLE schedules ADD COLUMN IF NOT EXISTS room_id INTEGER REFERENCES rooms(id) ON DELETE SET NULL;

-- Backfill jadwal lama dari study_groups
UPDATE schedules s
SET
    group_name = COALESCE(s.group_name, sg.name),
    program_id = COALESCE(s.program_id, sg.program_id),
    tutor_id   = COALESCE(s.tutor_id, sg.tutor_id),
    room_id    = COALESCE(s.room_id, sg.room_id)
FROM study_groups sg
WHERE s.study_group_id = sg.id
  AND (
      s.group_name IS NULL
      OR s.program_id IS NULL
      OR s.tutor_id IS NULL
      OR s.room_id IS NULL
  );

-- Ubah constraint FK study_group_id agar ON DELETE SET NULL (tidak ikut hapus jadwal)
DO $$
DECLARE
    fk_name TEXT;
BEGIN
    SELECT c.conname INTO fk_name
    FROM pg_constraint c
    JOIN pg_attribute a
      ON a.attrelid = c.conrelid AND a.attnum = ANY(c.conkey)
    WHERE c.conrelid = 'public.schedules'::regclass
      AND c.contype = 'f'
      AND a.attname = 'study_group_id'
    LIMIT 1;

    IF fk_name IS NOT NULL THEN
        EXECUTE format('ALTER TABLE public.schedules DROP CONSTRAINT %I', fk_name);
    END IF;

    ALTER TABLE public.schedules
        ADD CONSTRAINT schedules_study_group_id_fkey
        FOREIGN KEY (study_group_id)
        REFERENCES public.study_groups(id)
        ON DELETE SET NULL;
END $$;

COMMIT;

-- =======================================================
-- QUERY VERIFIKASI (OPSIONAL)
-- =======================================================
-- SELECT id, day, start_time, end_time, group_name, program_id, tutor_id, room_id, study_group_id
-- FROM schedules
-- ORDER BY id ASC;
