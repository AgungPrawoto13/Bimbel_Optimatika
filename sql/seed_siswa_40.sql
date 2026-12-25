-- =======================================================
-- BULK INSERT 40 DATA SISWA & WALI (BIMBEL OPTIMATIKA)
-- Kompatibel dengan Neon PostgreSQL
-- Pembagian:
--   • 25 siswa SD  : PANCA (5), FONKA (5), PRIME (5), MATIK SD (5), SADHA SD (5)
--   • 15 siswa SMP : MATIK SMP (5), SADHA SMP (5), PRIVATE (5)
-- Catatan:
--   • program_id otomatis dicari berdasarkan nama program di tabel programs
--   • nis otomatis melanjutkan nomor OPT-2026-XXX terakhir di tabel students
--   • Jangan jalankan file ini dua kali agar tidak menambah baris duplikat
-- =======================================================

BEGIN;

WITH base_seq AS (
    SELECT COALESCE(
        MAX(SUBSTRING(nis FROM '^OPT-2026-([0-9]+)$')::INT),
        0
    ) AS max_no
    FROM students
),
data_siswa (rn, name, gender, level, guardian_name, phone, prog_prefix, registration_date) AS (
    VALUES
    -- === PANCA (5 Siswa SD) ===
    ( 1, 'Aisyah Azzahra',      'P', 'SD',  'Ibu Nurhayati',      '081210000101', 'PANCA',     '2026-11-02'),
    ( 2, 'Bintang Pratama',     'L', 'SD',  'Bpk. Supriyanto',    '081210000102', 'PANCA',     '2026-11-09'),
    ( 3, 'Cantika Kirana',      'P', 'SD',  'Ibu Sri Rahayu',     '081210000103', 'PANCA',     '2026-11-18'),
    ( 4, 'Daffa Alfarezi',      'L', 'SD',  'Bpk. Wahyu Hidayat', '081210000104', 'PANCA',     '2026-12-03'),
    ( 5, 'Elena Maulida',       'P', 'SD',  'Ibu Kartika Sari',   '081210000105', 'PANCA',     '2026-12-11'),

    -- === FONKA (5 Siswa SD) ===
    ( 6, 'Fathan Mubarak',      'L', 'SD',  'Bpk. Ridwan Hakim',  '081210000201', 'FONKA',     '2026-11-04'),
    ( 7, 'Gita Permata',        'P', 'SD',  'Ibu Lestari',        '081210000202', 'FONKA',     '2026-11-12'),
    ( 8, 'Hafiz Maulana',       'L', 'SD',  'Bpk. Agus Salim',    '081210000203', 'FONKA',     '2026-11-24'),
    ( 9, 'Intan Puspita',       'P', 'SD',  'Ibu Yuliana',        '081210000204', 'FONKA',     '2026-12-04'),
    (10, 'Jibran Arkana',       'L', 'SD',  'Bpk. Kurniawan',     '081210000205', 'FONKA',     '2026-12-14'),

    -- === PRIME (5 Siswa SD) ===
    (11, 'Kayla Maharani',      'P', 'SD',  'Ibu Diana Putri',    '081210000301', 'PRIME',     '2026-11-03'),
    (12, 'Lutfi Rahman',        'L', 'SD',  'Bpk. Slamet Riyadi', '081210000302', 'PRIME',     '2026-11-15'),
    (13, 'Maira Safitri',       'P', 'SD',  'Ibu Endah Susanti',  '081210000303', 'PRIME',     '2026-12-02'),
    (14, 'Naufal Aziz',         'L', 'SD',  'Bpk. Teguh Santoso', '081210000304', 'PRIME',     '2026-12-08'),
    (15, 'Olivia Kusuma',       'P', 'SD',  'Ibu Retno Wulan',    '081210000305', 'PRIME',     '2026-12-16'),

    -- === MATIK SD (5 Siswa SD) ===
    (16, 'Pratama Wijaya',      'L', 'SD',  'Bpk. Bambang Irawan','081210000401', 'MATIK SD',  '2026-11-05'),
    (17, 'Qonita Salma',        'P', 'SD',  'Ibu Halimah',        '081210000402', 'MATIK SD',  '2026-11-19'),
    (18, 'Raka Aditya',         'L', 'SD',  'Bpk. Hermawan',      '081210000403', 'MATIK SD',  '2026-11-27'),
    (19, 'Salsa Bella',         'P', 'SD',  'Ibu Fitria',         '081210000404', 'MATIK SD',  '2026-12-05'),
    (20, 'Tegar Saputra',       'L', 'SD',  'Bpk. Suryadi',       '081210000405', 'MATIK SD',  '2026-12-18'),

    -- === SADHA SD (5 Siswa SD) ===
    (21, 'Umar Faruq',          'L', 'SD',  'Bpk. Mulyono',       '081210000501', 'SADHA SD',  '2026-11-06'),
    (22, 'Vina Amelia',         'P', 'SD',  'Ibu Hartati',        '081210000502', 'SADHA SD',  '2026-11-16'),
    (23, 'Wildan Hakim',        'L', 'SD',  'Bpk. Sutrisno',      '081210000503', 'SADHA SD',  '2026-12-01'),
    (24, 'Xenia Rahma',         'P', 'SD',  'Ibu Wati',           '081210000504', 'SADHA SD',  '2026-12-10'),
    (25, 'Yusuf Ibrahim',       'L', 'SD',  'Bpk. Ismail',        '081210000505', 'SADHA SD',  '2026-12-20'),

    -- === MATIK SMP (5 Siswa SMP) ===
    (26, 'Zaki Ramadhan',       'L', 'SMP', 'Bpk. Gunawan',       '081320000601', 'MATIK SMP', '2026-11-07'),
    (27, 'Alika Nuraini',       'P', 'SMP', 'Ibu Marlina',        '081320000602', 'MATIK SMP', '2026-11-20'),
    (28, 'Bagus Setiawan',      'L', 'SMP', 'Bpk. Haryanto',      '081320000603', 'MATIK SMP', '2026-11-28'),
    (29, 'Citra Dewanti',       'P', 'SMP', 'Ibu Kusmiyati',      '081320000604', 'MATIK SMP', '2026-12-06'),
    (30, 'Dimas Kurnia',        'L', 'SMP', 'Bpk. Widodo',        '081320000605', 'MATIK SMP', '2026-12-19'),

    -- === SADHA SMP (5 Siswa SMP) ===
    (31, 'Ervina Lestari',      'P', 'SMP', 'Ibu Sulastri',       '081320000701', 'SADHA SMP', '2026-11-10'),
    (32, 'Fariz Nugroho',       'L', 'SMP', 'Bpk. Darmawan',      '081320000702', 'SADHA SMP', '2026-11-23'),
    (33, 'Galuh Pratiwi',       'P', 'SMP', 'Ibu Rohmah',         '081320000703', 'SADHA SMP', '2026-12-03'),
    (34, 'Hendra Saputra',      'L', 'SMP', 'Bpk. Sukardi',       '081320000704', 'SADHA SMP', '2026-12-12'),
    (35, 'Indah Permatasari',   'P', 'SMP', 'Ibu Murniati',       '081320000705', 'SADHA SMP', '2026-12-21'),

    -- === PRIVATE (5 Siswa SMP) ===
    (36, 'Jihan Fadilah',       'P', 'SMP', 'Ibu Rina Marliana',  '081320000801', 'PRIVATE',   '2026-11-11'),
    (37, 'Kevin Pratama',       'L', 'SMP', 'Bpk. Andi Wijaya',   '081320000802', 'PRIVATE',   '2026-11-25'),
    (38, 'Larasati Putri',      'P', 'SMP', 'Ibu Santi Dewi',     '081320000803', 'PRIVATE',   '2026-12-04'),
    (39, 'Maulana Yusuf',       'L', 'SMP', 'Bpk. Rahman Ali',    '081320000804', 'PRIVATE',   '2026-12-15'),
    (40, 'Nadia Khairunnisa',   'P', 'SMP', 'Ibu Fatimah',        '081320000805', 'PRIVATE',   '2026-12-22')
)
INSERT INTO students (
    nis, name, gender, level, guardian_name, phone, program_id, status, registration_date
)
SELECT
    'OPT-2026-' || LPAD((b.max_no + d.rn)::TEXT, 3, '0'),
    d.name,
    d.gender,
    d.level,
    d.guardian_name,
    d.phone,
    (
        SELECT p.id
        FROM programs p
        WHERE UPPER(TRIM(p.name)) = UPPER(TRIM(d.prog_prefix))
           OR UPPER(TRIM(p.name)) LIKE UPPER(TRIM(d.prog_prefix)) || '%'
        ORDER BY p.id ASC
        LIMIT 1
    ),
    'Aktif',
    d.registration_date::DATE
FROM data_siswa d
CROSS JOIN base_seq b
ON CONFLICT (nis) DO NOTHING;

COMMIT;

-- =======================================================
-- QUERY VERIFIKASI SETELAH INSERT (OPSIONAL)
-- =======================================================
-- SELECT
--     COALESCE(p.name, 'TIDAK TERHUBUNG (NULL)') AS program,
--     s.level,
--     COUNT(*) AS jumlah_siswa
-- FROM students s
-- LEFT JOIN programs p ON s.program_id = p.id
-- GROUP BY p.name, s.level
-- ORDER BY s.level, p.name;
