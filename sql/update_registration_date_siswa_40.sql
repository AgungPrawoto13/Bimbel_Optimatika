-- =======================================================
-- UPDATE REGISTRATION_DATE UNTUK 40 SISWA (MIX NOV & DES 2026)
-- Aman dijalankan di Neon Console -> SQL Editor
-- Mencocokkan berdasarkan name + phone agar tidak mengubah siswa lain
-- =======================================================

BEGIN;

UPDATE students AS s
SET registration_date = v.new_reg_date::DATE
FROM (
    VALUES
    -- === PANCA (5 Siswa SD) ===
    ('Aisyah Azzahra',    '081210000101', '2026-11-02'),
    ('Bintang Pratama',   '081210000102', '2026-11-09'),
    ('Cantika Kirana',    '081210000103', '2026-11-18'),
    ('Daffa Alfarezi',    '081210000104', '2026-12-03'),
    ('Elena Maulida',     '081210000105', '2026-12-11'),

    -- === FONKA (5 Siswa SD) ===
    ('Fathan Mubarak',    '081210000201', '2026-11-04'),
    ('Gita Permata',      '081210000202', '2026-11-12'),
    ('Hafiz Maulana',     '081210000203', '2026-11-24'),
    ('Intan Puspita',     '081210000204', '2026-12-04'),
    ('Jibran Arkana',     '081210000205', '2026-12-14'),

    -- === PRIME (5 Siswa SD) ===
    ('Kayla Maharani',    '081210000301', '2026-11-03'),
    ('Lutfi Rahman',      '081210000302', '2026-11-15'),
    ('Maira Safitri',     '081210000303', '2026-12-02'),
    ('Naufal Aziz',       '081210000304', '2026-12-08'),
    ('Olivia Kusuma',     '081210000305', '2026-12-16'),

    -- === MATIK SD (5 Siswa SD) ===
    ('Pratama Wijaya',    '081210000401', '2026-11-05'),
    ('Qonita Salma',      '081210000402', '2026-11-19'),
    ('Raka Aditya',       '081210000403', '2026-11-27'),
    ('Salsa Bella',       '081210000404', '2026-12-05'),
    ('Tegar Saputra',     '081210000405', '2026-12-18'),

    -- === SADHA SD (5 Siswa SD) ===
    ('Umar Faruq',        '081210000501', '2026-11-06'),
    ('Vina Amelia',       '081210000502', '2026-11-16'),
    ('Wildan Hakim',      '081210000503', '2026-12-01'),
    ('Xenia Rahma',       '081210000504', '2026-12-10'),
    ('Yusuf Ibrahim',     '081210000505', '2026-12-20'),

    -- === MATIK SMP (5 Siswa SMP) ===
    ('Zaki Ramadhan',     '081320000601', '2026-11-07'),
    ('Alika Nuraini',     '081320000602', '2026-11-20'),
    ('Bagus Setiawan',    '081320000603', '2026-11-28'),
    ('Citra Dewanti',     '081320000604', '2026-12-06'),
    ('Dimas Kurnia',      '081320000605', '2026-12-19'),

    -- === SADHA SMP (5 Siswa SMP) ===
    ('Ervina Lestari',    '081320000701', '2026-11-10'),
    ('Fariz Nugroho',     '081320000702', '2026-11-23'),
    ('Galuh Pratiwi',     '081320000703', '2026-12-03'),
    ('Hendra Saputra',    '081320000704', '2026-12-12'),
    ('Indah Permatasari', '081320000705', '2026-12-21'),

    -- === PRIVATE (5 Siswa SMP) ===
    ('Jihan Fadilah',     '081320000801', '2026-11-11'),
    ('Kevin Pratama',     '081320000802', '2026-11-25'),
    ('Larasati Putri',    '081320000803', '2026-12-04'),
    ('Maulana Yusuf',     '081320000804', '2026-12-15'),
    ('Nadia Khairunnisa', '081320000805', '2026-12-22')
) AS v(name, phone, new_reg_date)
WHERE s.name = v.name
  AND s.phone = v.phone;

COMMIT;

-- =======================================================
-- QUERY VERIFIKASI SETELAH UPDATE (OPSIONAL)
-- =======================================================
-- SELECT
--     TO_CHAR(registration_date, 'YYYY-MM') AS bulan,
--     COUNT(*) AS jumlah_siswa
-- FROM students
-- WHERE phone LIKE '081210000%' OR phone LIKE '081320000%'
-- GROUP BY TO_CHAR(registration_date, 'YYYY-MM')
-- ORDER BY bulan;
