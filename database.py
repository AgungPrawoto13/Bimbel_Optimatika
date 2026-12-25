from datetime import date, datetime, timezone, timedelta
import html as html_lib
import os
import re
import sys
import threading
import time
import json
from urllib.parse import urlparse, parse_qs
from http.server import HTTPServer, SimpleHTTPRequestHandler
PSYCOPG_V3 = True
try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:
    try:
        import psycopg2 as psycopg
        import psycopg2.extras
        PSYCOPG_V3 = False
    except ImportError:
        raise ImportError("Modul 'psycopg' belum terpasang. Pastikan file requirements.txt berisi 'psycopg[binary]' dan 'psycopg'.")
from dotenv import load_dotenv

# Memuat variabel lingkungan dari file .env
load_dotenv(override=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC_DIR = os.path.join(BASE_DIR, 'public')
HTML_FILE = os.path.join(PUBLIC_DIR, 'program.html')
TUTOR_HTML_FILE = os.path.join(PUBLIC_DIR, 'tutor.html')
ROOM_HTML_FILE = os.path.join(PUBLIC_DIR, 'ruang_belajar.html')
JADWAL_HTML_FILE = os.path.join(PUBLIC_DIR, 'jadwal.html')
PEMBAYARAN_HTML_FILE = os.path.join(PUBLIC_DIR, 'pembayaran.html')
TAGIHAN_HTML_FILE = os.path.join(PUBLIC_DIR, 'tagihan.html')
SISWA_HTML_FILE = os.path.join(PUBLIC_DIR, 'siswa.html')
DASHBOARD_HTML_FILE = os.path.join(PUBLIC_DIR, 'dashboard.html')


# =============================================================================
# 1. KONEKSI KE DATABASE NEON POSTGRESQL
# =============================================================================

def create_new_connection():
    """Membuka dan mengembalikan koneksi baru ke Neon PostgreSQL"""
    try:
        # 1. Coba ambil dari file .env atau Environment Variable terlebih dahulu
        db_url = os.getenv("DATABASE_URL")

        # 2. Jika belum ada di .env, coba ambil dari Streamlit Secrets (Streamlit Cloud)
        if not db_url:
            try:
                import streamlit as st
                if hasattr(st, "secrets") and "DATABASE_URL" in st.secrets:
                    db_url = st.secrets["DATABASE_URL"]
            except Exception:
                pass

        if db_url:
            return psycopg.connect(db_url)

        return psycopg.connect(
            dbname=os.getenv("POSTGRES_DB_NAME"),
            user=os.getenv("POSTGRES_USERNAME"),
            password=os.getenv("POSTGRES_PASSWORD"),
            host=os.getenv("POSTGRES_HOST"),
            port=os.getenv("POSTGRES_PORT", 5432),
        )
    except psycopg.Error as e:
        raise Exception(f"Gagal menghubungkan ke database Neon: {e}")

get_connection = create_new_connection


# =============================================================================
# 2. FUNGSI PENGELOLAAN DATA PROGRAM (CRUD)
# =============================================================================

def _ensure_program_tariff_column(conn):
    """Memastikan kolom tarif/harga (price) tersedia pada tabel programs."""
    with conn.cursor() as cur:
        try:
            cur.execute("ALTER TABLE programs ADD COLUMN IF NOT EXISTS price NUMERIC(12, 2);")
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass


def get_programs():
    """Mengambil semua daftar program beserta tarifnya dari database Neon PostgreSQL"""
    conn = create_new_connection()
    try:
        _ensure_program_tariff_column(conn)
        if PSYCOPG_V3:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute("SELECT id, name, level, sessions_per_month, price FROM programs ORDER BY id ASC;")
                rows = cur.fetchall()
        else:
            with conn.cursor(cursor_factory=psycopg.extras.RealDictCursor) as cur:
                cur.execute("SELECT id, name, level, sessions_per_month, price FROM programs ORDER BY id ASC;")
                rows = [dict(r) for r in cur.fetchall()]
        for r in rows:
            raw_price = r.get("price")
            r["price"] = int(round(float(raw_price))) if raw_price is not None and float(raw_price) > 0 else None
        return rows
    finally:
        conn.close()


def add_program(name, level, sessions=8, price=None):
    """Menambahkan program baru ke database Neon PostgreSQL"""
    conn = create_new_connection()
    try:
        _ensure_program_tariff_column(conn)
        parsed_price = int(round(float(price))) if price is not None and str(price).strip() != "" else None
        if parsed_price is not None and parsed_price <= 0:
            raise ValueError("Harga/tarif program harus lebih besar dari Rp 0.")
        with conn.cursor() as cur:
            try:
                cur.execute("ALTER TABLE programs ALTER COLUMN level TYPE VARCHAR(60);")
            except Exception:
                pass
            cur.execute(
                "INSERT INTO programs (name, level, sessions_per_month, price) VALUES (%s, %s, %s, %s) RETURNING id;",
                (name, level, sessions, parsed_price)
            )
            new_id = cur.fetchone()[0]
        conn.commit()
        return new_id
    finally:
        conn.close()


def delete_program(identifier):
    """Menghapus program berdasarkan ID atau Nama dari database Neon PostgreSQL"""
    conn = create_new_connection()
    try:
        with conn.cursor() as cur:
            if isinstance(identifier, int) or (isinstance(identifier, str) and identifier.isdigit()):
                cur.execute("DELETE FROM programs WHERE id = %s;", (int(identifier),))
            else:
                cur.execute("DELETE FROM programs WHERE name = %s;", (identifier,))
            deleted = cur.rowcount > 0
        conn.commit()
        return deleted
    finally:
        conn.close()


def update_program(identifier, name, level, sessions=8, price=None):
    """Memperbarui data program berdasarkan ID atau Nama di database Neon PostgreSQL"""
    conn = create_new_connection()
    try:
        _ensure_program_tariff_column(conn)
        has_price = price is not None and str(price).strip() != ""
        parsed_price = int(round(float(price))) if has_price else None
        if parsed_price is not None and parsed_price <= 0:
            raise ValueError("Harga/tarif program harus lebih besar dari Rp 0.")
        with conn.cursor() as cur:
            try:
                cur.execute("ALTER TABLE programs ALTER COLUMN level TYPE VARCHAR(60);")
            except Exception:
                pass
            if isinstance(identifier, int) or (isinstance(identifier, str) and identifier.isdigit()):
                if has_price:
                    cur.execute(
                        "UPDATE programs SET name = %s, level = %s, sessions_per_month = %s, price = %s WHERE id = %s;",
                        (name, level, int(sessions), parsed_price, int(identifier))
                    )
                else:
                    cur.execute(
                        "UPDATE programs SET name = %s, level = %s, sessions_per_month = %s WHERE id = %s;",
                        (name, level, int(sessions), int(identifier))
                    )
            else:
                if has_price:
                    cur.execute(
                        "UPDATE programs SET level = %s, sessions_per_month = %s, price = %s WHERE name = %s;",
                        (level, int(sessions), parsed_price, identifier)
                    )
                else:
                    cur.execute(
                        "UPDATE programs SET level = %s, sessions_per_month = %s WHERE name = %s;",
                        (level, int(sessions), identifier)
                    )
            updated = cur.rowcount > 0
        conn.commit()
        return updated
    finally:
        conn.close()


def set_program_price(program_id, price):
    """Menetapkan atau memperbarui tarif harga bulanan untuk suatu program belajar."""
    if not program_id:
        raise ValueError("ID program wajib dipilih.")
    try:
        amt = int(round(float(price or 0)))
    except (TypeError, ValueError):
        raise ValueError("Nominal tarif program tidak valid.")
    if amt <= 0:
        raise ValueError("Tarif program harus lebih besar dari Rp 0.")

    conn = create_new_connection()
    try:
        _ensure_program_tariff_column(conn)
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE programs SET price = %s WHERE id = %s;",
                (amt, int(program_id)),
            )
            if cur.rowcount == 0:
                raise ValueError(f"Program dengan ID {program_id} tidak ditemukan.")
        conn.commit()
        return amt
    finally:
        conn.close()


# =============================================================================
# 2B. FUNGSI PENGELOLAAN DATA TUTOR (CRUD)
# =============================================================================

def get_tutors():
    """Mengambil semua daftar tutor dari database Neon PostgreSQL"""
    conn = create_new_connection()
    try:
        # Pembersihan otomatis jika masih ada data legacy 'Matematika SD & SMP' di tabel tutors
        try:
            with conn.cursor() as cur_clean:
                cur_clean.execute(
                    """
                    UPDATE tutors
                    SET specialty = COALESCE(
                        (SELECT name FROM programs WHERE name ILIKE '%MATIK SD%' LIMIT 1),
                        (SELECT name FROM programs WHERE name ILIKE '%Matematika SD%' LIMIT 1),
                        (SELECT name FROM programs ORDER BY id ASC LIMIT 1),
                        'MATIK SD'
                    )
                    WHERE specialty ILIKE '%Matematika SD & SMP%';
                    """
                )
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass

        if PSYCOPG_V3:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute("SELECT id, name, specialty, phone, email, status FROM tutors ORDER BY id ASC;")
                rows = cur.fetchall()
        else:
            with conn.cursor(cursor_factory=psycopg.extras.RealDictCursor) as cur:
                cur.execute("SELECT id, name, specialty, phone, email, status FROM tutors ORDER BY id ASC;")
                rows = [dict(r) for r in cur.fetchall()]

        # Pastikan tidak ada string legacy 'Matematika SD & SMP' yang lolos
        for t in rows:
            if "matematika sd & smp" in str(t.get('specialty') or "").strip().lower():
                t['specialty'] = 'MATIK SD'

        return rows
    finally:
        conn.close()


def add_tutor(name, specialty, phone, status='Aktif', email=None):
    """Menambahkan tutor baru ke database Neon PostgreSQL"""
    conn = create_new_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO tutors (name, specialty, phone, email, status) VALUES (%s, %s, %s, %s, %s) RETURNING id;",
                (name, specialty, phone, email, status)
            )
            new_id = cur.fetchone()[0]
        conn.commit()
        return new_id
    finally:
        conn.close()


def delete_tutor(identifier):
    """Menghapus tutor berdasarkan ID atau Nama dari database Neon PostgreSQL"""
    conn = create_new_connection()
    try:
        with conn.cursor() as cur:
            if isinstance(identifier, int) or (isinstance(identifier, str) and identifier.isdigit()):
                cur.execute("DELETE FROM tutors WHERE id = %s;", (int(identifier),))
            else:
                cur.execute("DELETE FROM tutors WHERE name = %s;", (identifier,))
            deleted = cur.rowcount > 0
        conn.commit()
        return deleted
    finally:
        conn.close()


def update_tutor(tutor_id, name, specialty, phone, status='Aktif', email=None):
    """Memperbarui data tutor berdasarkan ID di database Neon PostgreSQL"""
    conn = create_new_connection()
    try:
        with conn.cursor() as cur:
            if email:
                cur.execute(
                    "UPDATE tutors SET name = %s, specialty = %s, phone = %s, status = %s, email = %s WHERE id = %s;",
                    (name, specialty, phone, status, email, int(tutor_id))
                )
            else:
                cur.execute(
                    "UPDATE tutors SET name = %s, specialty = %s, phone = %s, status = %s WHERE id = %s;",
                    (name, specialty, phone, status, int(tutor_id))
                )
            updated = cur.rowcount > 0
        conn.commit()
        return updated
    finally:
        conn.close()


# =============================================================================
# 2C. FUNGSI PENGELOLAAN DATA RUANG BELAJAR (CRUD)
# =============================================================================

def get_rooms():
    """Mengambil semua daftar ruang belajar dari database Neon PostgreSQL"""
    conn = create_new_connection()
    try:
        if PSYCOPG_V3:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute("SELECT id, name, capacity, facilities FROM rooms ORDER BY id ASC;")
                return cur.fetchall()
        else:
            with conn.cursor(cursor_factory=psycopg.extras.RealDictCursor) as cur:
                cur.execute("SELECT id, name, capacity, facilities FROM rooms ORDER BY id ASC;")
                return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def add_room(name, capacity=5, facilities=None):
    """Menambahkan ruang belajar baru ke database Neon PostgreSQL"""
    conn = create_new_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO rooms (name, capacity, facilities) VALUES (%s, %s, %s) RETURNING id;",
                (name, int(capacity), facilities)
            )
            new_id = cur.fetchone()[0]
        conn.commit()
        return new_id
    finally:
        conn.close()


def delete_room(identifier):
    """Menghapus ruang belajar beserta jadwal terkait berdasarkan ID atau Nama dari Neon PostgreSQL"""
    conn = create_new_connection()
    try:
        _ensure_schedules_decoupled(conn)
        with conn.cursor() as cur:
            if isinstance(identifier, int) or (isinstance(identifier, str) and identifier.isdigit()):
                cur.execute("SELECT id FROM rooms WHERE id = %s;", (int(identifier),))
            else:
                cur.execute("SELECT id FROM rooms WHERE name = %s;", (identifier,))
            row = cur.fetchone()
            if not row:
                return False
            target_id = row[0]
            cur.execute(
                """
                DELETE FROM schedules
                WHERE room_id = %s
                   OR study_group_id IN (SELECT id FROM study_groups WHERE room_id = %s);
                """,
                (target_id, target_id),
            )
            cur.execute("DELETE FROM rooms WHERE id = %s;", (target_id,))
            deleted = cur.rowcount > 0
        conn.commit()
        return deleted
    finally:
        conn.close()


HARI_ID = {
    0: "Senin",
    1: "Selasa",
    2: "Rabu",
    3: "Kamis",
    4: "Jumat",
    5: "Sabtu",
    6: "Minggu",
}

ALLOWED_SCHEDULE_DAYS = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat")


def _validate_schedule_day(day):
    """Memastikan hari jadwal program hanya berada pada Senin s/d Jumat."""
    clean = str(day or "").strip().lower()
    mapping = {d.lower(): d for d in ALLOWED_SCHEDULE_DAYS}
    if clean not in mapping:
        raise ValueError("Jadwal program hanya dapat diatur pada hari Senin s/d Jumat.")
    return mapping[clean]


def get_indonesian_day_name(val):
    """Mengembalikan nama hari bahasa Indonesia ('Senin'..'Minggu') dari objek date/datetime/string."""
    dt = _parse_date_only(val)
    if not dt:
        return ""
    return HARI_ID.get(dt.weekday(), "")


def next_weekday_date(ref_date=None, target_day_name=None, min_offset_days=1):
    """Mengembalikan tanggal kerja (Senin–Jumat) terdekat >= ref_date + min_offset_days (opsional sesuai target_day_name)."""
    base = _parse_date_only(ref_date) or datetime.now(timezone(timedelta(hours=7))).date()
    cand = base + timedelta(days=int(min_offset_days or 0))
    if target_day_name:
        clean = str(target_day_name).strip().lower()
        target_wd = next((k for k, v in HARI_ID.items() if v.lower() == clean), None)
        if target_wd is not None:
            while cand.weekday() != target_wd:
                cand += timedelta(days=1)
            return cand
    while cand.weekday() >= 5:
        cand += timedelta(days=1)
    return cand


_SCHEDULES_DECOUPLE_LOCK = threading.Lock()
_SCHEDULES_DECOUPLED_DONE = False


def _ensure_schedules_decoupled(conn):
    """Memastikan tabel schedules memiliki kolom mandiri (group_name, program_id, tutor_id, room_id)
    serta FK study_group_id menggunakan ON DELETE SET NULL agar jadwal tidak terikat ke study_groups."""
    global _SCHEDULES_DECOUPLED_DONE
    if _SCHEDULES_DECOUPLED_DONE:
        return
    with _SCHEDULES_DECOUPLE_LOCK:
        if _SCHEDULES_DECOUPLED_DONE:
            return
        try:
            with conn.cursor() as cur:
                cur.execute("ALTER TABLE schedules ADD COLUMN IF NOT EXISTS group_name VARCHAR(150);")
                cur.execute("ALTER TABLE schedules ADD COLUMN IF NOT EXISTS program_id INTEGER REFERENCES programs(id) ON DELETE SET NULL;")
                cur.execute("ALTER TABLE schedules ADD COLUMN IF NOT EXISTS tutor_id INTEGER REFERENCES tutors(id) ON DELETE SET NULL;")
                cur.execute("ALTER TABLE schedules ADD COLUMN IF NOT EXISTS room_id INTEGER REFERENCES rooms(id) ON DELETE SET NULL;")
                cur.execute(
                    """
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
                    """
                )
                cur.execute(
                    """
                    DO $$
                    DECLARE
                        fk_name TEXT;
                        fk_deltype CHAR;
                    BEGIN
                        SELECT c.conname, c.confdeltype INTO fk_name, fk_deltype
                        FROM pg_constraint c
                        JOIN pg_attribute a
                          ON a.attrelid = c.conrelid AND a.attnum = ANY(c.conkey)
                        WHERE c.conrelid = 'public.schedules'::regclass
                          AND c.contype = 'f'
                          AND a.attname = 'study_group_id'
                        LIMIT 1;

                        IF fk_name IS NOT NULL AND fk_deltype != 'n' THEN
                            EXECUTE format('ALTER TABLE public.schedules DROP CONSTRAINT %I', fk_name);
                            ALTER TABLE public.schedules
                                ADD CONSTRAINT schedules_study_group_id_fkey
                                FOREIGN KEY (study_group_id)
                                REFERENCES public.study_groups(id)
                                ON DELETE SET NULL;
                        ELSIF fk_name IS NULL THEN
                            ALTER TABLE public.schedules
                                ADD CONSTRAINT schedules_study_group_id_fkey
                                FOREIGN KEY (study_group_id)
                                REFERENCES public.study_groups(id)
                                ON DELETE SET NULL;
                        END IF;
                    END $$;
                    """
                )
            conn.commit()
            _SCHEDULES_DECOUPLED_DONE = True
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass


def _fetch_schedules(room_id=None):
    """Helper terpadu mengambil jadwal kelas (semua ruang atau per room_id) dari Neon PostgreSQL."""
    conn = create_new_connection()
    _ensure_schedules_decoupled(conn)
    where_clause = "WHERE COALESCE(s.room_id, sg.room_id) = %s" if room_id is not None else ""
    query = f"""
        SELECT
            s.id AS schedule_id,
            s.day,
            s.start_time,
            s.end_time,
            s.study_group_id,
            COALESCE(s.group_name, sg.name, p.name, '-') AS group_name,
            COALESCE(s.room_id, sg.room_id) AS room_id,
            COALESCE(s.tutor_id, sg.tutor_id) AS tutor_id,
            COALESCE(s.program_id, sg.program_id) AS program_id,
            COALESCE(r.name, '-') AS room_name,
            COALESCE(t.name, '-') AS tutor_name,
            COALESCE(t.specialty, p.name, '-') AS subject_name,
            COALESCE(p.name, s.group_name, sg.name, '-') AS program_name,
            COALESCE(p.level, '-') AS program_level
        FROM schedules s
        LEFT JOIN study_groups sg ON s.study_group_id = sg.id
        LEFT JOIN rooms r ON COALESCE(s.room_id, sg.room_id) = r.id
        LEFT JOIN tutors t ON COALESCE(s.tutor_id, sg.tutor_id) = t.id
        LEFT JOIN programs p ON COALESCE(s.program_id, sg.program_id) = p.id
        {where_clause}
        ORDER BY
            CASE s.day
                WHEN 'Senin' THEN 1
                WHEN 'Selasa' THEN 2
                WHEN 'Rabu' THEN 3
                WHEN 'Kamis' THEN 4
                WHEN 'Jumat' THEN 5
                WHEN 'Sabtu' THEN 6
                WHEN 'Minggu' THEN 7
                ELSE 8
            END,
            s.start_time ASC,
            s.id ASC;
    """
    params = (int(room_id),) if room_id is not None else ()
    try:
        if PSYCOPG_V3:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(query, params)
                rows = cur.fetchall()
        else:
            with conn.cursor(cursor_factory=psycopg.extras.RealDictCursor) as cur:
                cur.execute(query, params)
                rows = [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()

    now_wib = datetime.now(timezone(timedelta(hours=7)))
    hari_ini = HARI_ID.get(now_wib.weekday(), "")
    jam_sekarang = now_wib.strftime("%H:%M")

    for r in rows:
        day_str = str(r.get("day") or "").strip()
        start_str = str(r.get("start_time") or "").strip()
        end_str = str(r.get("end_time") or "").strip()
        r["is_ongoing"] = (
            day_str.lower() == hari_ini.lower()
            and bool(start_str)
            and bool(end_str)
            and start_str <= jam_sekarang <= end_str
        )
    return rows


def get_room_schedules(room_id):
    """Mengambil jadwal kelas yang berlangsung / terdaftar di suatu ruang belajar."""
    return _fetch_schedules(room_id=room_id)


def get_all_schedules():
    """Mengambil seluruh jadwal belajar lintas ruang dari Neon PostgreSQL."""
    return _fetch_schedules(room_id=None)


def _compute_session_status(day_str, start_str, end_str, now_wib=None):
    """Menentukan status sesi belajar ('Berlangsung', 'Selesai', 'Malam Ini', 'Akan Datang', atau 'Terjadwal')."""
    if now_wib is None:
        now_wib = datetime.now(timezone(timedelta(hours=7)))
    hari_ini = HARI_ID.get(now_wib.weekday(), "")
    jam_sekarang = now_wib.strftime("%H:%M")
    d_clean = str(day_str or "").strip()
    s_clean = str(start_str or "").strip()
    e_clean = str(end_str or "").strip()

    if d_clean.lower() == hari_ini.lower() and s_clean and e_clean:
        if s_clean <= jam_sekarang <= e_clean:
            return "Berlangsung", "ongoing"
        if jam_sekarang > e_clean:
            return "Selesai", "done"
        if s_clean >= "18:00":
            return "Malam Ini", "evening"
        return "Akan Datang", "upcoming"
    return "Terjadwal", "scheduled"


def _schedule_dedup_key(row):
    """Kunci unik gabungan schedules & study_groups untuk menyingkirkan duplikat baris study_groups."""
    norm = lambda v: re.sub(r"\s+", " ", str(v or "").strip().lower())
    return (
        norm(row.get("group_name")),
        row.get("program_id"),
        row.get("tutor_id"),
        row.get("room_id"),
        norm(row.get("day")),
        str(row.get("start_time") or "").strip(),
        str(row.get("end_time") or "").strip(),
    )


def get_dashboard_schedules(day_name=None, now_wib=None):
    """Mengambil sesi jadwal unik dari tabel schedules + study_groups untuk dashboard."""
    if now_wib is None:
        now_wib = datetime.now(timezone(timedelta(hours=7)))
    hari_ini = HARI_ID.get(now_wib.weekday(), "Senin")
    rows = _fetch_schedules(room_id=None)

    seen = set()
    unique_rows = []
    for r in rows:
        key = _schedule_dedup_key(r)
        if key in seen:
            continue
        seen.add(key)

        if day_name and str(r.get("day") or "").strip().lower() != str(day_name).strip().lower():
            continue

        status_label, status_kind = _compute_session_status(
            r.get("day"), r.get("start_time"), r.get("end_time"), now_wib=now_wib
        )
        item = dict(r)
        item["session_status"] = status_label
        item["status_kind"] = status_kind
        unique_rows.append(item)

    return {"today": hari_ini, "schedules": unique_rows}


def _level_badge_class(level_str):
    """Memetakan label jenjang program ke kelas badge CSS dashboard."""
    lvl = str(level_str or "").strip().upper()
    if "PRA" in lvl:
        return "badge-level badge-pra"
    if "SMP" in lvl:
        return "badge-level badge-smp"
    return "badge-level badge-sd"


def build_dashboard_jadwal_rows_html(schedules, selected_day):
    """Membangun baris <tr> untuk tabel Jadwal & Sesi Belajar Hari Ini di dashboard.html."""
    show_all = str(selected_day or "").strip().lower() == "semua"
    filtered = (
        list(schedules or [])
        if show_all
        else [
            s for s in (schedules or [])
            if str(s.get("day") or "").strip().lower() == str(selected_day or "").strip().lower()
        ]
    )
    if not filtered:
        safe_day = html_lib.escape(str(selected_day or "Hari Ini"))
        msg = (
            "Belum ada jadwal sesi belajar terdaftar di database."
            if show_all
            else f"Belum ada jadwal sesi belajar untuk hari {safe_day}."
        )
        return f'                  <tr><td colspan="4" class="text-center py-4 text-muted">{msg}</td></tr>\n'

    rows_html = []
    for s in filtered:
        group_name = html_lib.escape(str(s.get("group_name") or s.get("program_name") or "-"))
        day_label = html_lib.escape(str(s.get("day") or "-"))
        start_time = html_lib.escape(str(s.get("start_time") or "-"))
        end_time = html_lib.escape(str(s.get("end_time") or "-"))
        time_display = f"{day_label} · {start_time} - {end_time}" if show_all else f"{start_time} - {end_time}"
        level_raw = str(s.get("program_level") or "-").strip() or "-"
        level_badge = _level_badge_class(level_raw)
        safe_level = html_lib.escape(level_raw)
        prog_name = html_lib.escape(str(s.get("program_name") or "-"))
        tutor_name = html_lib.escape(str(s.get("tutor_name") or "-"))
        room_name = html_lib.escape(str(s.get("room_name") or "-"))

        kind = s.get("status_kind") or "scheduled"
        status_label = html_lib.escape(str(s.get("session_status") or "Terjadwal"))
        if kind == "ongoing":
            status_html = (
                f'<span class="session-live-indicator">'
                f'<span class="status-dot-pulse"></span> {status_label}</span>'
            )
        elif kind == "done":
            status_html = f'<span class="badge-status badge-status-lunas">{status_label}</span>'
        elif kind == "upcoming":
            status_html = f'<span class="badge-status badge-status-belum">{status_label}</span>'
        else:
            status_html = f'<span class="badge-status badge-status-nonaktif">{status_label}</span>'

        rows_html.append(
            f"""                  <tr>
                    <td>
                      <div class="fw-bold text-dark">{group_name}</div>
                      <div class="small text-muted"><i class="bi bi-clock me-1"></i>{time_display}</div>
                    </td>
                    <td>
                      <span class="{level_badge}">{safe_level}</span>
                      <div class="small text-muted mt-1">{prog_name}</div>
                    </td>
                    <td>
                      <div class="fw-semibold">{tutor_name}</div>
                      <span class="badge-room mt-1"><i class="bi bi-geo-alt"></i> {room_name}</span>
                    </td>
                    <td class="text-end">
                      {status_html}
                    </td>
                  </tr>"""
        )
    return "\n".join(rows_html) + "\n"


def inject_dashboard_jadwal_html(raw_html, payload=None):
    """Menyisipkan data jadwal unik dari schedules + study_groups ke markup dashboard.html."""
    if payload is None:
        payload = get_dashboard_schedules()
    hari_ini = payload.get("today") or "Senin"
    all_scheds = payload.get("schedules") or []
    has_today = any(
        str(s.get("day") or "").strip().lower() == str(hari_ini).strip().lower()
        for s in all_scheds
    )
    is_weekday = hari_ini in ALLOWED_SCHEDULE_DAYS
    default_day = hari_ini if (is_weekday and (has_today or not all_scheds)) else "Semua"
    rows_html = build_dashboard_jadwal_rows_html(all_scheds, default_day)

    start_tag = "<!-- DATA_JADWAL_HARI_INI_START -->"
    end_tag = "<!-- DATA_JADWAL_HARI_INI_END -->"
    if start_tag in raw_html and end_tag in raw_html:
        before = raw_html.split(start_tag, 1)[0]
        after = raw_html.split(end_tag, 1)[1]
        raw_html = f"{before}{start_tag}\n{rows_html}                {end_tag}{after}"

    for day_opt in ("Semua", "Senin", "Selasa", "Rabu", "Kamis", "Jumat"):
        sel_attr = " selected" if day_opt.lower() == default_day.lower() else ""
        raw_html = re.sub(
            rf'<option value="{day_opt}"(?:\s+selected)?>',
            f'<option value="{day_opt}"{sel_attr}>',
            raw_html,
        )

    json_start = "<!-- DATA_JADWAL_JSON_START -->"
    json_end = "<!-- DATA_JADWAL_JSON_END -->"
    if json_start in raw_html and json_end in raw_html:
        safe_sched_json = json.dumps(all_scheds).replace("</", "<\\/")
        safe_today_json = json.dumps(hari_ini)
        payload_block = (
            f"{json_start}\n"
            f"    window.__DASHBOARD_TODAY__ = {safe_today_json};\n"
            f"    window.__DASHBOARD_SCHEDULES__ = {safe_sched_json};\n"
            f"    {json_end}"
        )
        before_j = raw_html.split(json_start, 1)[0]
        after_j = raw_html.split(json_end, 1)[1]
        raw_html = f"{before_j}{payload_block}{after_j}"

    return raw_html


def get_dashboard_student_stats(students=None):
    """Menghitung total siswa, sebaran jenjang (SD/SMP/PRA), dan persentase aktif dari tabel students."""
    if students is None:
        students = get_students()
    total = len(students)
    sd_cnt = 0
    smp_cnt = 0
    pra_cnt = 0
    aktif_cnt = 0
    for st_row in students:
        lvl = str(st_row.get("level") or "").upper()
        if "SMP" in lvl:
            smp_cnt += 1
        elif "PRA" in lvl:
            pra_cnt += 1
        else:
            sd_cnt += 1
        if str(st_row.get("status") or "Aktif").strip().lower() == "aktif":
            aktif_cnt += 1
    active_pct = round((aktif_cnt / total) * 100) if total > 0 else 0
    return {
        "students_count": total,
        "sd_count": sd_cnt,
        "smp_count": smp_cnt,
        "pra_count": pra_cnt,
        "active_count": aktif_cnt,
        "active_pct": active_pct,
    }


def inject_dashboard_siswa_kpi_html(raw_html, students=None):
    """Memperbarui KPI Data Siswa Bimbel (total, sebaran jenjang, dan status aktif) pada markup dashboard.html."""
    stats = get_dashboard_student_stats(students=students)
    total = stats["students_count"]
    sd_cnt = stats["sd_count"]
    smp_cnt = stats["smp_count"]
    pra_cnt = stats["pra_count"]
    active_pct = stats["active_pct"]

    pra_pill = (
        f'\n                <span class="badge-tag-pill" style="background:#f3e8ff; color:#7e22ce;">{pra_cnt} PRA</span>'
        if pra_cnt > 0 else ""
    )

    kpi_start = "<!-- KPI_SISWA_START -->"
    kpi_end = "<!-- KPI_SISWA_END -->"
    if kpi_start in raw_html and kpi_end in raw_html:
        block = (
            f"{kpi_start}\n"
            f'              <div class="kpi-value" id="kpiSiswaCount">{total} Siswa</div>\n'
            f'              <div class="kpi-subtitle mb-3" id="kpiSiswaBadges">{pra_pill}\n'
            f'                <span class="badge-tag-pill" style="background:#e6f0ff; color:#1e50bb;">{sd_cnt} SD</span>\n'
            f'                <span class="badge-tag-pill" style="background:#ebf4ff; color:#3182ce;">{smp_cnt} SMP</span>\n'
            f'              </div>\n'
            f"              {kpi_end}"
        )
        before_k = raw_html.split(kpi_start, 1)[0]
        after_k = raw_html.split(kpi_end, 1)[1]
        raw_html = f"{before_k}{block}{after_k}"

    st_start = "<!-- KPI_SISWA_STATUS_START -->"
    st_end = "<!-- KPI_SISWA_STATUS_END -->"
    if st_start in raw_html and st_end in raw_html:
        st_block = (
            f"{st_start}\n"
            f'              <span class="text-muted" id="kpiSiswaStatus">Status: {active_pct}% Aktif</span>\n'
            f"              {st_end}"
        )
        before_s = raw_html.split(st_start, 1)[0]
        after_s = raw_html.split(st_end, 1)[1]
        raw_html = f"{before_s}{st_block}{after_s}"

    return raw_html


def get_dashboard_billing_stats(summary=None):
    """Menghitung total pembayaran masuk (payments), total tagihan (bills), dan status tagihan."""
    if summary is None:
        summary = get_billing_summary()
    bills = summary.get("bills") or []
    stats = summary.get("stats") or {}
    total_masuk = sum(int(round(float(b.get("paid_amount") or 0))) for b in bills)
    total_tagihan = sum(int(round(float(b.get("total_amount") or 0))) for b in bills)
    return {
        "total_masuk": total_masuk,
        "total_tagihan": total_tagihan,
        "total_masuk_str": format_rupiah(total_masuk),
        "total_tagihan_str": format_rupiah(total_tagihan),
        "lunas": int(stats.get("lunas") or 0),
        "belum": int(stats.get("belum_lunas") or 0),
        "menunggak": int(stats.get("menunggak") or 0),
    }


def inject_dashboard_billing_kpi_html(raw_html, billing_stats=None):
    """Memperbarui KPI Pembayaran & SPP (total kas masuk, total tagihan, Lunas/Belum/Menunggak) di dashboard.html."""
    if billing_stats is None:
        billing_stats = get_dashboard_billing_stats()

    pay_start = "<!-- KPI_PEMBAYARAN_START -->"
    pay_end = "<!-- KPI_PEMBAYARAN_END -->"
    if pay_start in raw_html and pay_end in raw_html:
        pay_block = (
            f"{pay_start}\n"
            f'              <div class="kpi-value" id="kpiTotalBayar">{html_lib.escape(billing_stats["total_masuk_str"])}</div>\n'
            f'              <div class="kpi-subtitle mb-3" id="kpiBayarBadges">\n'
            f'                <span class="badge-tag-pill" style="background:#eaf7ee; color:#137333;">{billing_stats["lunas"]} Lunas</span>\n'
            f'                <span class="badge-tag-pill" style="background:#fef7e0; color:#92400e;">{billing_stats["belum"]} Belum</span>\n'
            f'                <span class="badge-tag-pill" style="background:#fce8e6; color:#c5221f;">{billing_stats["menunggak"]} Menunggak</span>\n'
            f'              </div>\n'
            f"              {pay_end}"
        )
        before_p = raw_html.split(pay_start, 1)[0]
        after_p = raw_html.split(pay_end, 1)[1]
        raw_html = f"{before_p}{pay_block}{after_p}"

    tot_start = "<!-- KPI_PEMBAYARAN_TOTAL_START -->"
    tot_end = "<!-- KPI_PEMBAYARAN_TOTAL_END -->"
    if tot_start in raw_html and tot_end in raw_html:
        tot_block = (
            f"{tot_start}\n"
            f'              <span class="text-muted" id="kpiTotalTagihan">Total Tagihan: {html_lib.escape(billing_stats["total_tagihan_str"])}</span>\n'
            f"              {tot_end}"
        )
        before_t = raw_html.split(tot_start, 1)[0]
        after_t = raw_html.split(tot_end, 1)[1]
        raw_html = f"{before_t}{tot_block}{after_t}"

    return raw_html


def strip_dashboard_welcome_banner(raw_html):
    """Menghapus welcome-banner statis dari dashboard.html saat dirender bersama banner native Streamlit."""
    wb_start = "<!-- WELCOME_BANNER_START -->"
    wb_end = "<!-- WELCOME_BANNER_END -->"
    if wb_start in raw_html and wb_end in raw_html:
        before_w = raw_html.split(wb_start, 1)[0]
        after_w = raw_html.split(wb_end, 1)[1]
        raw_html = f"{before_w}{after_w}"
    return raw_html


def strip_dashboard_kpi_row(raw_html):
    """Menghapus baris KPI statis dari dashboard.html saat dirender oleh kartu KPI native Streamlit."""
    kpi_row_start = "<!-- ROW_KPI_START -->"
    kpi_row_end = "<!-- ROW_KPI_END -->"
    if kpi_row_start in raw_html and kpi_row_end in raw_html:
        before_r = raw_html.split(kpi_row_start, 1)[0]
        after_r = raw_html.split(kpi_row_end, 1)[1]
        raw_html = f"{before_r}{after_r}"
    return raw_html


def _format_wa_phone(phone_str):
    """Mengubah nomor telepon Indonesia menjadi format wa.me (62...), atau string kosong jika tidak valid."""
    digits = re.sub(r"\D+", "", str(phone_str or ""))
    if not digits:
        return ""
    if digits.startswith("0"):
        digits = "62" + digits[1:]
    elif digits.startswith("8"):
        digits = "62" + digits
    return digits


def inject_dashboard_spp_monitoring_html(raw_html, summary=None):
    """Menyinkronkan tabel Monitoring SPP & Tagihan Siswa di dashboard.html dari tabel bills & students.program_id."""
    if summary is None:
        summary = get_billing_summary()
    bills = summary.get("bills") or []

    sub_start = "<!-- DATA_SPP_SUBTITLE_START -->"
    sub_end = "<!-- DATA_SPP_SUBTITLE_END -->"
    recent_bills = bills[:5]
    if sub_start in raw_html and sub_end in raw_html:
        if bills:
            latest_period = str(bills[0].get("period") or "Berjalan")
            sub_text = (
                f"Menampilkan {len(recent_bills)} tagihan terbaru dari total {len(bills)} tagihan "
                f"(periode {html_lib.escape(latest_period)})."
            )
        else:
            sub_text = "Belum ada invoice tagihan SPP yang diterbitkan."
        before_sub = raw_html.split(sub_start, 1)[0]
        after_sub = raw_html.split(sub_end, 1)[1]
        raw_html = (
            f"{before_sub}{sub_start}\n"
            f'                <p class="page-subtitle mb-0" id="sppMonitoringSubtitle">{sub_text}</p>\n'
            f"                {sub_end}{after_sub}"
        )

    spp_start = "<!-- DATA_SPP_MONITORING_START -->"
    spp_end = "<!-- DATA_SPP_MONITORING_END -->"
    if spp_start in raw_html and spp_end in raw_html:
        if not recent_bills:
            rows_html = (
                '                  <tr><td colspan="4" class="text-center py-4 text-muted">'
                "Belum ada data tagihan SPP di database Neon.</td></tr>\n"
            )
        else:
            from urllib.parse import quote
            rows_list = []
            for b in recent_bills:
                inv_no = html_lib.escape(str(b.get("invoice_no") or "-"))
                stu_name = html_lib.escape(str(b.get("student_name") or "Siswa"))
                prog_name = html_lib.escape(str(b.get("program_name") or "Bimbel"))
                due_str = html_lib.escape(str(b.get("due_date_str") or "-"))
                amt_str = html_lib.escape(format_rupiah(b.get("total_amount") or 0))

                if b.get("is_lunas"):
                    due_cls = "small text-muted"
                    amt_cls = "text-success"
                    rcpt = html_lib.escape(str(b.get("receipt_no") or "-"))
                    status_html = (
                        '<span class="badge-status badge-status-lunas mb-1">LUNAS</span>\n'
                        f'                      <div class="small text-muted">Kwitansi #{rcpt}</div>'
                    )
                elif str(b.get("status") or "").lower() == "menunggak":
                    due_cls = "small text-danger fw-semibold"
                    amt_cls = "text-danger"
                    wa_num = _format_wa_phone(b.get("phone"))
                    if wa_num:
                        wali = str(b.get("guardian_name") or "Bapak/Ibu").strip()
                        msg = quote(
                            f"Halo {wali}, mengingatkan tagihan SPP Optimatika an. {b.get('student_name', '')} "
                            f"({b.get('invoice_no', '')}) sebesar {format_rupiah(b.get('total_amount') or 0)}."
                        )
                        action_link = (
                            f'<a href="https://wa.me/{wa_num}?text={msg}" target="_blank" '
                            'class="small text-decoration-none fw-semibold text-success">'
                            '<i class="bi bi-whatsapp"></i> Ingatkan Wali</a>'
                        )
                    else:
                        action_link = (
                            '<a href="pembayaran.html" onclick="return navigateMenu(\'Pembayaran\', \'pembayaran.html\');" '
                            'class="small text-decoration-none fw-semibold text-danger">'
                            'Bayar Sekarang &rarr;</a>'
                        )
                    status_html = (
                        '<span class="badge-status badge-status-menunggak mb-1">MENUNGGAK</span>\n'
                        f'                      <div>{action_link}</div>'
                    )
                else:
                    due_cls = "small text-muted"
                    amt_cls = "text-dark"
                    status_html = (
                        '<span class="badge-status badge-status-belum mb-1">BELUM LUNAS</span>\n'
                        '                      <div><a href="pembayaran.html" onclick="return navigateMenu(\'Pembayaran\', \'pembayaran.html\');" class="small text-decoration-none fw-semibold text-primary">Bayar Sekarang &rarr;</a></div>'
                    )

                rows_list.append(
                    f"""                  <tr>
                    <td>
                      <strong class="text-dark">{inv_no}</strong>
                      <div class="{due_cls}">Jatuh tempo: {due_str}</div>
                    </td>
                    <td>
                      <div class="fw-bold">{stu_name}</div>
                      <div class="small text-muted">{prog_name}</div>
                    </td>
                    <td>
                      <strong class="{amt_cls}">{amt_str}</strong>
                    </td>
                    <td class="text-end">
                      {status_html}
                    </td>
                  </tr>"""
                )
            rows_html = "\n".join(rows_list) + "\n"

        before_spp = raw_html.split(spp_start, 1)[0]
        after_spp = raw_html.split(spp_end, 1)[1]
        raw_html = f"{before_spp}{spp_start}\n{rows_html}                {spp_end}{after_spp}"

    return raw_html


def _normalize_program_label(text):
    """Menormalisasi nama program/bidang tutor agar perbandingan tahan spasi di sekitar tanda kurung."""
    s = re.sub(r'\s+', ' ', str(text or '').strip().lower())
    s = re.sub(r'\(\s+', '(', s)
    s = re.sub(r'\s+\)', ')', s)
    return s


def tutor_matches_program(tutor_specialty, program_name):
    """Memeriksa apakah bidang keahlian tutor selaras dengan nama program/kelompok."""
    norm_spec = _normalize_program_label(tutor_specialty)
    norm_prog = _normalize_program_label(program_name)
    if not norm_spec or not norm_prog:
        return False
    if norm_spec == norm_prog:
        return True
    base_spec = norm_spec.split('(', 1)[0].strip()
    base_prog = norm_prog.split('(', 1)[0].strip()
    return bool(base_spec and base_prog and base_spec == base_prog)


def _check_tutor_specialty(cur, program_id, tutor_id):
    """Memastikan tutor yang dipilih sesuai dengan bidang mata pelajaran/program kelompok."""
    if not program_id or not tutor_id:
        return
    cur.execute("SELECT name FROM programs WHERE id = %s;", (int(program_id),))
    prow = cur.fetchone()
    cur.execute("SELECT name, specialty FROM tutors WHERE id = %s;", (int(tutor_id),))
    trow = cur.fetchone()
    if prow and trow and prow[0] and trow[1]:
        if not tutor_matches_program(trow[1], prow[0]):
            raise ValueError(
                f"BIDANG TUTOR TIDAK SESUAI! {trow[0]} khusus bidang {trow[1]}, bukan {prow[0]}."
            )


def _check_schedule_conflict(cur, day, start_time, end_time, room_id=None, tutor_id=None, exclude_schedule_id=None):
    """Memeriksa bentrok ruang maupun bentrok tutor pada hari yang sama dengan irisan jam."""
    if room_id:
        room_query = """
            SELECT COALESCE(r.name, 'Ruang'), s.start_time, s.end_time, COALESCE(p.name, s.group_name, sg.name)
            FROM schedules s
            LEFT JOIN study_groups sg ON s.study_group_id = sg.id
            LEFT JOIN rooms r ON COALESCE(s.room_id, sg.room_id) = r.id
            LEFT JOIN programs p ON COALESCE(s.program_id, sg.program_id) = p.id
            WHERE LOWER(s.day) = LOWER(%s)
              AND COALESCE(s.room_id, sg.room_id) = %s
              AND s.start_time < %s
              AND %s < s.end_time
        """
        params = [day, int(room_id), end_time, start_time]
        if exclude_schedule_id:
            room_query += " AND s.id != %s"
            params.append(int(exclude_schedule_id))
        room_query += " LIMIT 1;"

        cur.execute(room_query, tuple(params))
        room_hit = cur.fetchone()
        if room_hit:
            raise ValueError(
                f"JADWAL BENTROK! {room_hit[0]} sudah digunakan kelas {room_hit[3]} "
                f"pada hari {day} pukul {room_hit[1]}–{room_hit[2]}."
            )

    if tutor_id:
        tutor_query = """
            SELECT COALESCE(t.name, 'Tutor'), s.start_time, s.end_time, COALESCE(r.name, 'Ruang')
            FROM schedules s
            LEFT JOIN study_groups sg ON s.study_group_id = sg.id
            LEFT JOIN tutors t ON COALESCE(s.tutor_id, sg.tutor_id) = t.id
            LEFT JOIN rooms r ON COALESCE(s.room_id, sg.room_id) = r.id
            WHERE LOWER(s.day) = LOWER(%s)
              AND COALESCE(s.tutor_id, sg.tutor_id) = %s
              AND s.start_time < %s
              AND %s < s.end_time
        """
        params = [day, int(tutor_id), end_time, start_time]
        if exclude_schedule_id:
            tutor_query += " AND s.id != %s"
            params.append(int(exclude_schedule_id))
        tutor_query += " LIMIT 1;"

        cur.execute(tutor_query, tuple(params))
        tutor_hit = cur.fetchone()
        if tutor_hit:
            raise ValueError(
                f"TUTOR BENTROK! {tutor_hit[0]} sudah mengajar di {tutor_hit[3]} "
                f"pada hari {day} pukul {tutor_hit[1]}–{tutor_hit[2]}."
            )


def check_conflict(day, start_time, end_time, room_id=None, tutor_id=None, exclude_schedule_id=None):
    """Memeriksa apakah terdapat bentrok jadwal pada hari, jam, ruang, atau tutor tertentu di Neon PostgreSQL."""
    try:
        valid_day = _validate_schedule_day(day)
    except ValueError as e:
        return {"conflict": True, "message": str(e)}

    conn = create_new_connection()
    try:
        _ensure_schedules_decoupled(conn)
        with conn.cursor() as cur:
            try:
                _check_schedule_conflict(cur, valid_day, start_time, end_time, room_id=room_id, tutor_id=tutor_id, exclude_schedule_id=exclude_schedule_id)
                return {"conflict": False, "message": "Jadwal dan ruangan aman (tidak bentrok)."}
            except ValueError as e:
                return {"conflict": True, "message": str(e)}
    finally:
        conn.close()


def add_room_schedule(room_id, tutor_id, program_id, day, start_time, end_time, group_name=None):
    """Memeriksa bentrok lalu menambahkan jadwal kelas langsung ke tabel schedules (tanpa insert ke study_groups)."""
    valid_day = _validate_schedule_day(day)
    start_clean = str(start_time or "").strip()
    end_clean = str(end_time or "").strip()
    if not start_clean or not end_clean:
        raise ValueError("Jam mulai dan jam selesai wajib diisi.")
    if start_clean >= end_clean:
        raise ValueError("Jam selesai harus lebih akhir dari jam mulai.")

    conn = create_new_connection()
    try:
        _ensure_schedules_decoupled(conn)
        with conn.cursor() as cur:
            _check_tutor_specialty(cur, program_id, tutor_id)
            _check_schedule_conflict(cur, valid_day, start_clean, end_clean, room_id=room_id, tutor_id=tutor_id)

            if not group_name:
                prog_label = "Kelas"
                if program_id:
                    cur.execute("SELECT name FROM programs WHERE id = %s;", (int(program_id),))
                    row = cur.fetchone()
                    if row and row[0]:
                        prog_label = row[0]
                group_name = prog_label

            cur.execute(
                """
                INSERT INTO schedules (study_group_id, group_name, program_id, tutor_id, room_id, day, start_time, end_time)
                VALUES (NULL, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id;
                """,
                (
                    group_name,
                    int(program_id) if program_id else None,
                    int(tutor_id) if tutor_id else None,
                    int(room_id) if room_id else None,
                    valid_day,
                    start_clean,
                    end_clean,
                ),
            )
            sched_id = cur.fetchone()[0]
        conn.commit()
        return sched_id
    finally:
        conn.close()


add_schedule = add_room_schedule


def delete_room_schedule(schedule_id):
    """Menghapus satu jadwal kelas berdasarkan schedule_id (tidak menyentuh study_groups)."""
    conn = create_new_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM schedules WHERE id = %s;", (int(schedule_id),))
            deleted = cur.rowcount > 0
        conn.commit()
        return deleted
    finally:
        conn.close()


delete_schedule = delete_room_schedule


def update_room_schedule(schedule_id, room_id, tutor_id, program_id, day, start_time, end_time, group_name=None):
    """Memeriksa bentrok lalu memperbarui jadwal kelas langsung di tabel schedules (tanpa mengubah study_groups)."""
    valid_day = _validate_schedule_day(day)
    start_clean = str(start_time or "").strip()
    end_clean = str(end_time or "").strip()
    if not start_clean or not end_clean:
        raise ValueError("Jam mulai dan jam selesai wajib diisi.")
    if start_clean >= end_clean:
        raise ValueError("Jam selesai harus lebih akhir dari jam mulai.")

    conn = create_new_connection()
    try:
        _ensure_schedules_decoupled(conn)
        with conn.cursor() as cur:
            _check_tutor_specialty(cur, program_id, tutor_id)
            _check_schedule_conflict(cur, valid_day, start_clean, end_clean, room_id=room_id, tutor_id=tutor_id, exclude_schedule_id=int(schedule_id))

            cur.execute("SELECT id FROM schedules WHERE id = %s;", (int(schedule_id),))
            if not cur.fetchone():
                raise ValueError(f"Jadwal dengan ID {schedule_id} tidak ditemukan.")

            if not group_name:
                prog_label = "Kelas"
                if program_id:
                    cur.execute("SELECT name FROM programs WHERE id = %s;", (int(program_id),))
                    prow = cur.fetchone()
                    if prow and prow[0]:
                        prog_label = prow[0]
                group_name = prog_label

            cur.execute(
                """
                UPDATE schedules
                SET group_name = %s, program_id = %s, tutor_id = %s, room_id = %s,
                    day = %s, start_time = %s, end_time = %s
                WHERE id = %s;
                """,
                (
                    group_name,
                    int(program_id) if program_id else None,
                    int(tutor_id) if tutor_id else None,
                    int(room_id) if room_id else None,
                    valid_day,
                    start_clean,
                    end_clean,
                    int(schedule_id),
                ),
            )
            updated = cur.rowcount > 0
        conn.commit()
        return updated
    finally:
        conn.close()


update_schedule = update_room_schedule


# =============================================================================
# 2C2. FUNGSI PENGELOLAAN KELOMPOK BELAJAR & ANGGOTA (CRUD)
# =============================================================================

_STUDY_GROUP_DDL_LOCK = threading.Lock()


def _ensure_study_group_tables(conn):
    """Menghapus tabel study_group_members (jika ada) dan memastikan kolom student_id ada di study_groups."""
    with _STUDY_GROUP_DDL_LOCK:
        with conn.cursor() as cur:
            cur.execute("SELECT to_regclass('public.study_group_members');")
            old_tbl = cur.fetchone()
            if old_tbl and old_tbl[0]:
                cur.execute("DROP TABLE IF EXISTS public.study_group_members CASCADE;")
            cur.execute("DROP TYPE IF EXISTS public.study_group_members CASCADE;")

            cur.execute(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'study_groups'
                  AND column_name = 'student_id';
                """
            )
            if not cur.fetchone():
                cur.execute(
                    "ALTER TABLE study_groups ADD COLUMN IF NOT EXISTS student_id INTEGER;"
                )

            cur.execute(
                """
                SELECT 1
                FROM pg_constraint c
                JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = ANY(c.conkey)
                WHERE c.conrelid = 'public.study_groups'::regclass
                  AND c.confrelid = 'public.students'::regclass
                  AND c.contype = 'f'
                  AND a.attname = 'student_id';
                """
            )
            if not cur.fetchone():
                cur.execute(
                    "UPDATE study_groups SET student_id = NULL WHERE student_id IS NOT NULL AND student_id NOT IN (SELECT id FROM students);"
                )
                cur.execute(
                    """
                    ALTER TABLE study_groups
                    ADD CONSTRAINT fk_study_groups_student
                    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE SET NULL;
                    """
                )
        conn.commit()


def get_study_groups():
    """Mengambil kelompok belajar dari study_groups beserta program, tutor, ruang, jadwal, dan daftar siswanya."""
    conn = create_new_connection()
    try:
        _ensure_study_group_tables(conn)
        _ensure_schedules_decoupled(conn)
        group_query = """
            SELECT
                sg.id AS id,
                sg.name AS name,
                sg.program_id,
                sg.tutor_id,
                sg.room_id,
                sg.student_id,
                COALESCE(p.name, sg.name, '-') AS program_name,
                COALESCE(p.level, '-') AS program_level,
                COALESCE(t.name, '-') AS tutor_name,
                COALESCE(t.specialty, '') AS tutor_specialty,
                COALESCE(r.name, '-') AS room_name,
                COALESCE(NULLIF(r.capacity, 0), 5) AS room_capacity,
                st.name AS student_name
            FROM study_groups sg
            LEFT JOIN programs p ON sg.program_id = p.id
            LEFT JOIN tutors t ON sg.tutor_id = t.id
            LEFT JOIN rooms r ON sg.room_id = r.id
            LEFT JOIN students st ON sg.student_id = st.id
            ORDER BY sg.id ASC;
        """
        sched_query = """
            SELECT id AS schedule_id, study_group_id, program_id, tutor_id, room_id, day, start_time, end_time
            FROM schedules
            ORDER BY id ASC;
        """
        if PSYCOPG_V3:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(group_query)
                rows = list(cur.fetchall())
                cur.execute(sched_query)
                scheds = list(cur.fetchall())
        else:
            with conn.cursor(cursor_factory=psycopg.extras.RealDictCursor) as cur:
                cur.execute(group_query)
                rows = [dict(r) for r in cur.fetchall()]
                cur.execute(sched_query)
                scheds = [dict(r) for r in cur.fetchall()]

        scheds_by_group = {}
        scheds_by_tuple = {}
        for s in scheds:
            sc_obj = {
                "schedule_id": int(s["schedule_id"]),
                "day": str(s["day"]),
                "start_time": str(s["start_time"]),
                "end_time": str(s["end_time"]),
            }
            if s.get("study_group_id") is not None:
                scheds_by_group.setdefault(s["study_group_id"], []).append(sc_obj)
            tkey = (s.get("program_id"), s.get("tutor_id"), s.get("room_id"))
            if all(v is not None for v in tkey):
                scheds_by_tuple.setdefault(tkey, []).append(sc_obj)

        grouped = {}
        ordered_keys = []
        for g in rows:
            gid = int(g["id"])
            key = (
                str(g["name"] or "").strip().lower(),
                g.get("program_id"),
                g.get("tutor_id"),
                g.get("room_id"),
            )
            if key not in grouped:
                cap = int(g.get("room_capacity") or 5)
                grouped[key] = {
                    "id": gid,
                    "row_ids": [],
                    "name": str(g["name"]),
                    "program_id": g.get("program_id"),
                    "program_name": str(g.get("program_name") or "-"),
                    "program_level": str(g.get("program_level") or "-"),
                    "tutor_id": g.get("tutor_id"),
                    "tutor_name": str(g.get("tutor_name") or "-"),
                    "tutor_specialty": str(g.get("tutor_specialty") or ""),
                    "room_id": g.get("room_id"),
                    "room_name": str(g.get("room_name") or "-"),
                    "capacity": cap if cap > 0 else 5,
                    "members": [],
                    "schedules": [],
                    "_seen_students": set(),
                    "_seen_scheds": set(),
                }
                ordered_keys.append(key)

            entry = grouped[key]
            entry["row_ids"].append(gid)

            if g.get("student_id") is not None and g.get("student_name"):
                sid = int(g["student_id"])
                if sid not in entry["_seen_students"]:
                    entry["_seen_students"].add(sid)
                    entry["members"].append({
                        "member_id": gid,
                        "study_group_id": gid,
                        "student_id": sid,
                        "student_name": str(g["student_name"]),
                    })

            for sc in scheds_by_group.get(gid, []):
                if sc["schedule_id"] not in entry["_seen_scheds"]:
                    entry["_seen_scheds"].add(sc["schedule_id"])
                    entry["schedules"].append(sc)

            gtuple = (g.get("program_id"), g.get("tutor_id"), g.get("room_id"))
            if all(v is not None for v in gtuple):
                for sc in scheds_by_tuple.get(gtuple, []):
                    if sc["schedule_id"] not in entry["_seen_scheds"]:
                        entry["_seen_scheds"].add(sc["schedule_id"])
                        entry["schedules"].append(sc)

        result = []
        for key in ordered_keys:
            entry = grouped[key]
            entry.pop("_seen_students", None)
            entry.pop("_seen_scheds", None)
            entry["schedule_summary"] = ", ".join(
                f"{s['day']} {s['start_time']}–{s['end_time']}" for s in entry["schedules"]
            ) or "Belum dijadwalkan"
            result.append(entry)
        return result
    finally:
        conn.close()


def _check_student_not_in_any_group(cur, student_id):
    """Memastikan siswa belum terdaftar di kelompok belajar lain sebelum didaftarkan."""
    cur.execute(
        """
        SELECT sg.id, sg.name, COALESCE(p.name, sg.name, '-') AS prog_name
        FROM study_groups sg
        LEFT JOIN programs p ON sg.program_id = p.id
        WHERE sg.student_id = %s
        LIMIT 1;
        """,
        (int(student_id),),
    )
    existing = cur.fetchone()
    if existing:
        raise ValueError(
            f"Siswa sudah terdaftar di kelompok '{existing[1]}' ({existing[2]})! "
            "Siswa tidak dapat didaftarkan ke kelompok lain sebelum dikeluarkan dari kelompok tersebut."
        )


def add_study_group(name, program_id, tutor_id=None, room_id=None, student_id=None):
    """Menambahkan kelompok belajar baru ke tabel study_groups di Neon PostgreSQL."""
    clean_name = str(name or "").strip()
    if not clean_name:
        raise ValueError("Nama kelompok belajar wajib diisi.")

    conn = create_new_connection()
    try:
        _ensure_study_group_tables(conn)
        with conn.cursor() as cur:
            _check_tutor_specialty(cur, program_id, tutor_id)
            if student_id:
                _check_student_not_in_any_group(cur, student_id)
            cur.execute(
                """
                INSERT INTO study_groups (name, program_id, tutor_id, room_id, student_id)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id;
                """,
                (
                    clean_name,
                    int(program_id) if program_id else None,
                    int(tutor_id) if tutor_id else None,
                    int(room_id) if room_id else None,
                    int(student_id) if student_id else None,
                ),
            )
            new_id = cur.fetchone()[0]
        conn.commit()
        return new_id
    finally:
        conn.close()


def _get_group_sibling_rows(cur, group_id):
    """Mengambil seluruh baris study_groups yang termasuk satu kelompok logis."""
    cur.execute(
        "SELECT name, program_id, tutor_id, room_id FROM study_groups WHERE id = %s;",
        (int(group_id),),
    )
    base = cur.fetchone()
    if not base:
        return None, []
    g_name, prog_id, tutor_id, room_id = base
    cur.execute(
        """
        SELECT sg.id, sg.student_id, COALESCE(NULLIF(r.capacity, 0), 5) AS cap
        FROM study_groups sg
        LEFT JOIN rooms r ON sg.room_id = r.id
        WHERE LOWER(TRIM(sg.name)) = LOWER(TRIM(%s))
          AND sg.program_id IS NOT DISTINCT FROM %s
          AND sg.tutor_id IS NOT DISTINCT FROM %s
          AND sg.room_id IS NOT DISTINCT FROM %s
        ORDER BY sg.id ASC;
        """,
        (g_name, prog_id, tutor_id, room_id),
    )
    return (g_name, prog_id, tutor_id, room_id), cur.fetchall()


def delete_study_group(group_id):
    """Menghapus kelompok belajar di study_groups tanpa menghapus jadwal di tabel schedules."""
    if not group_id:
        raise ValueError("ID kelompok belajar wajib diisi.")
    conn = create_new_connection()
    try:
        _ensure_study_group_tables(conn)
        _ensure_schedules_decoupled(conn)
        with conn.cursor() as cur:
            _, siblings = _get_group_sibling_rows(cur, int(group_id))
            target_ids = [r[0] for r in siblings] if siblings else [int(group_id)]
            # Lepas referensi agar data jadwal tetap aman dan tidak ikut terhapus
            cur.execute("UPDATE schedules SET study_group_id = NULL WHERE study_group_id = ANY(%s);", (target_ids,))
            cur.execute("DELETE FROM study_groups WHERE id = ANY(%s);", (target_ids,))
            deleted = cur.rowcount > 0
        conn.commit()
        return deleted
    finally:
        conn.close()


def add_study_group_member(group_id, student_id, is_inhal=False, source_day=None, target_day=None, notes=None):
    """Menambahkan student_id ke kelompok belajar pada tabel study_groups dengan validasi kuota & duplikat."""
    if not group_id or not student_id:
        raise ValueError("Kelompok dan siswa wajib dipilih.")

    conn = create_new_connection()
    try:
        _ensure_study_group_tables(conn)
        with conn.cursor() as cur:
            base, siblings = _get_group_sibling_rows(cur, int(group_id))
            if not base:
                raise ValueError("Kelompok belajar tidak ditemukan.")

            g_name, prog_id, tutor_id, room_id = base
            capacity = int(siblings[0][2] or 5)

            if any(r[1] == int(student_id) for r in siblings):
                raise ValueError("Siswa sudah terdaftar di kelompok ini!")

            _check_student_not_in_any_group(cur, student_id)

            filled_count = sum(1 for r in siblings if r[1] is not None)
            if filled_count >= capacity:
                raise ValueError(
                    f"Kelompok '{g_name}' sudah penuh ({filled_count}/{capacity} siswa). Anggota baru tidak dapat ditambahkan!"
                )

            empty_row = next((r[0] for r in siblings if r[1] is None), None)
            if empty_row is not None:
                cur.execute(
                    "UPDATE study_groups SET student_id = %s WHERE id = %s;",
                    (int(student_id), empty_row),
                )
                row_id = empty_row
            else:
                cur.execute(
                    """
                    INSERT INTO study_groups (name, program_id, tutor_id, room_id, student_id)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id;
                    """,
                    (g_name, prog_id, tutor_id, room_id, int(student_id)),
                )
                row_id = cur.fetchone()[0]
        conn.commit()
        return row_id
    finally:
        conn.close()


def remove_study_group_member(member_row_id):
    """Mengeluarkan siswa dari study_groups (menjaga baris jadwal/kelompok utama tetap utuh)."""
    if not member_row_id:
        raise ValueError("ID anggota wajib diisi.")
    conn = create_new_connection()
    try:
        _ensure_study_group_tables(conn)
        with conn.cursor() as cur:
            _, siblings = _get_group_sibling_rows(cur, int(member_row_id))
            cur.execute("SELECT COUNT(*) FROM schedules WHERE study_group_id = %s;", (int(member_row_id),))
            has_sched = int(cur.fetchone()[0] or 0) > 0

            if has_sched or len(siblings) <= 1:
                cur.execute("UPDATE study_groups SET student_id = NULL WHERE id = %s;", (int(member_row_id),))
            else:
                cur.execute("DELETE FROM study_groups WHERE id = %s;", (int(member_row_id),))
            updated = cur.rowcount > 0
        conn.commit()
        return updated
    finally:
        conn.close()


# =============================================================================
# 2C3. FUNGSI JADWAL PENGGANTI / INHAL SISWA BERHALANGAN (CRUD NEON)
# =============================================================================

_INHAL_DDL_LOCK = threading.Lock()
ALLOWED_INHAL_STATUSES = ("Terjadwal", "Selesai", "Dibatalkan")


def _ensure_inhal_table(conn):
    """Memastikan tabel inhal_schedules tersedia di Neon PostgreSQL."""
    with _INHAL_DDL_LOCK:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS inhal_schedules (
                    id SERIAL PRIMARY KEY,
                    student_id INTEGER REFERENCES students(id) ON DELETE CASCADE,
                    program_id INTEGER REFERENCES programs(id) ON DELETE SET NULL,
                    tutor_id INTEGER REFERENCES tutors(id) ON DELETE SET NULL,
                    room_id INTEGER REFERENCES rooms(id) ON DELETE SET NULL,
                    target_group_id INTEGER REFERENCES study_groups(id) ON DELETE SET NULL,
                    absent_date DATE,
                    absent_day VARCHAR(20) NOT NULL,
                    reason VARCHAR(100) DEFAULT 'Berhalangan',
                    replacement_date DATE,
                    replacement_day VARCHAR(20) NOT NULL,
                    start_time VARCHAR(10) NOT NULL,
                    end_time VARCHAR(10) NOT NULL,
                    mode VARCHAR(30) DEFAULT 'Jadwal Baru',
                    status VARCHAR(30) DEFAULT 'Terjadwal',
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
        conn.commit()


def _normalize_time_hhmm(time_str):
    """Menormalisasi input jam menjadi format HH:MM (24 jam) dan memvalidasinya."""
    clean = str(time_str or "").strip().replace(".", ":")
    m = re.match(r'^(\d{1,2}):(\d{2})$', clean)
    if not m:
        raise ValueError("Format jam harus HH:MM, contoh 15:00.")
    hh, mm = int(m.group(1)), int(m.group(2))
    if hh < 0 or hh > 23 or mm < 0 or mm > 59:
        raise ValueError("Jam atau menit tidak valid (gunakan format 00:00 s/d 23:59).")
    return f"{hh:02d}:{mm:02d}"


def get_inhal_schedules(status=None):
    """Mengambil seluruh daftar jadwal pengganti (inhal) siswa berhalangan dari Neon PostgreSQL."""
    conn = create_new_connection()
    try:
        _ensure_inhal_table(conn)
        where_clause = "WHERE LOWER(TRIM(COALESCE(ih.status, 'Terjadwal'))) = LOWER(TRIM(%s))" if status else ""
        params = (status,) if status else ()
        query = f"""
            SELECT
                ih.id,
                ih.student_id,
                COALESCE(st.name, '-') AS student_name,
                COALESCE(st.level, '-') AS student_level,
                COALESCE(st.nis, '') AS student_nis,
                COALESCE(st.phone, '') AS guardian_phone,
                ih.program_id,
                COALESCE(p.name, '-') AS program_name,
                ih.tutor_id,
                COALESCE(t.name, '-') AS tutor_name,
                ih.room_id,
                COALESCE(r.name, '-') AS room_name,
                ih.target_group_id,
                COALESCE(sg.name, '-') AS target_group_name,
                ih.absent_date,
                ih.absent_day,
                COALESCE(ih.reason, 'Berhalangan') AS reason,
                ih.replacement_date,
                ih.replacement_day,
                ih.start_time,
                ih.end_time,
                COALESCE(ih.mode, 'Jadwal Baru') AS mode,
                COALESCE(ih.status, 'Terjadwal') AS status,
                COALESCE(ih.notes, '') AS notes,
                ih.created_at
            FROM inhal_schedules ih
            LEFT JOIN students st ON ih.student_id = st.id
            LEFT JOIN programs p ON ih.program_id = p.id
            LEFT JOIN tutors t ON ih.tutor_id = t.id
            LEFT JOIN rooms r ON ih.room_id = r.id
            LEFT JOIN study_groups sg ON ih.target_group_id = sg.id
            {where_clause}
            ORDER BY
                CASE COALESCE(ih.status, 'Terjadwal')
                    WHEN 'Terjadwal' THEN 1
                    WHEN 'Selesai' THEN 2
                    ELSE 3
                END,
                ih.replacement_date DESC NULLS LAST,
                ih.id DESC;
        """
        if PSYCOPG_V3:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(query, params)
                rows = list(cur.fetchall())
        else:
            with conn.cursor(cursor_factory=psycopg.extras.RealDictCursor) as cur:
                cur.execute(query, params)
                rows = [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()

    for r in rows:
        abs_dt = _parse_date_only(r.get("absent_date"))
        rep_dt = _parse_date_only(r.get("replacement_date"))
        r["absent_date"] = abs_dt.isoformat() if abs_dt else ""
        r["absent_date_str"] = abs_dt.strftime("%d/%m/%Y") if abs_dt else "-"
        r["replacement_date"] = rep_dt.isoformat() if rep_dt else ""
        r["replacement_date_str"] = rep_dt.strftime("%d/%m/%Y") if rep_dt else "-"
    return rows


def get_group_inhal_counts(replacement_day=None, replacement_date=None):
    """Menghitung jumlah siswa inhal aktif (Terjadwal) per target_group_id."""
    conn = create_new_connection()
    try:
        _ensure_inhal_table(conn)
        rep_dt = _parse_date_only(replacement_date)
        clauses = ["target_group_id IS NOT NULL", "COALESCE(status, 'Terjadwal') = 'Terjadwal'"]
        params = []
        if replacement_day:
            clauses.append("LOWER(TRIM(replacement_day)) = LOWER(TRIM(%s))")
            params.append(str(replacement_day).strip())
        if rep_dt:
            clauses.append("(replacement_date IS NULL OR replacement_date = %s)")
            params.append(rep_dt)

        query = f"""
            SELECT target_group_id, COUNT(*)
            FROM inhal_schedules
            WHERE {' AND '.join(clauses)}
            GROUP BY target_group_id;
        """
        with conn.cursor() as cur:
            cur.execute(query, tuple(params))
            return {int(row[0]): int(row[1]) for row in cur.fetchall() if row[0] is not None}
    finally:
        conn.close()


def _check_inhal_conflict(cur, replacement_day, start_time, end_time, room_id=None, tutor_id=None, replacement_date=None, exclude_inhal_id=None):
    """Memeriksa bentrok antar jadwal pengganti mandiri yang masih berstatus Terjadwal."""
    rep_dt = _parse_date_only(replacement_date)
    date_filter = "AND (ih.replacement_date IS NULL OR ih.replacement_date = %s)" if rep_dt else ""

    if room_id:
        q_room = f"""
            SELECT COALESCE(r.name, 'Ruang'), ih.start_time, ih.end_time, COALESCE(st.name, 'Siswa')
            FROM inhal_schedules ih
            LEFT JOIN rooms r ON ih.room_id = r.id
            LEFT JOIN students st ON ih.student_id = st.id
            WHERE COALESCE(ih.status, 'Terjadwal') = 'Terjadwal'
              AND COALESCE(ih.mode, 'Jadwal Baru') = 'Jadwal Baru'
              AND LOWER(ih.replacement_day) = LOWER(%s)
              AND ih.room_id = %s
              AND ih.start_time < %s
              AND %s < ih.end_time
              {date_filter}
        """
        params = [replacement_day, int(room_id), end_time, start_time]
        if rep_dt:
            params.append(rep_dt)
        if exclude_inhal_id:
            q_room += " AND ih.id != %s"
            params.append(int(exclude_inhal_id))
        q_room += " LIMIT 1;"
        cur.execute(q_room, tuple(params))
        hit = cur.fetchone()
        if hit:
            raise ValueError(
                f"RUANG BENTROK (JADWAL PENGGANTI)! {hit[0]} sudah dijadwalkan untuk kelas pengganti {hit[3]} "
                f"pada hari {replacement_day} pukul {hit[1]}–{hit[2]}."
            )

    if tutor_id:
        q_tutor = f"""
            SELECT COALESCE(t.name, 'Tutor'), ih.start_time, ih.end_time, COALESCE(r.name, 'Ruang')
            FROM inhal_schedules ih
            LEFT JOIN tutors t ON ih.tutor_id = t.id
            LEFT JOIN rooms r ON ih.room_id = r.id
            WHERE COALESCE(ih.status, 'Terjadwal') = 'Terjadwal'
              AND COALESCE(ih.mode, 'Jadwal Baru') = 'Jadwal Baru'
              AND LOWER(ih.replacement_day) = LOWER(%s)
              AND ih.tutor_id = %s
              AND ih.start_time < %s
              AND %s < ih.end_time
              {date_filter}
        """
        params = [replacement_day, int(tutor_id), end_time, start_time]
        if rep_dt:
            params.append(rep_dt)
        if exclude_inhal_id:
            q_tutor += " AND ih.id != %s"
            params.append(int(exclude_inhal_id))
        q_tutor += " LIMIT 1;"
        cur.execute(q_tutor, tuple(params))
        hit = cur.fetchone()
        if hit:
            raise ValueError(
                f"TUTOR BENTROK (JADWAL PENGGANTI)! {hit[0]} sudah memiliki kelas pengganti di {hit[3]} "
                f"pada hari {replacement_day} pukul {hit[1]}–{hit[2]}."
            )


def add_inhal_schedule(
    student_id,
    program_id=None,
    absent_day=None,
    replacement_day=None,
    start_time="15:00",
    end_time="16:30",
    room_id=None,
    tutor_id=None,
    target_group_id=None,
    absent_date=None,
    replacement_date=None,
    reason="Berhalangan",
    mode="Jadwal Baru",
    notes=None,
):
    """Membuat jadwal pengganti (inhal) baru untuk siswa yang berhalangan hadir dan menyimpannya ke Neon."""
    if not student_id:
        raise ValueError("Siswa wajib dipilih.")

    abs_dt = _parse_date_only(absent_date)
    rep_dt = _parse_date_only(replacement_date)

    if abs_dt is not None:
        actual_abs_day = get_indonesian_day_name(abs_dt)
        if actual_abs_day not in ALLOWED_SCHEDULE_DAYS:
            raise ValueError(
                f"Tanggal berhalangan ({abs_dt.strftime('%d/%m/%Y')}) jatuh pada hari {actual_abs_day}. "
                "Jadwal bimbel hanya berlangsung pada hari Senin s/d Jumat."
            )
        if absent_day is not None and str(absent_day).strip():
            parsed_abs_day = _validate_schedule_day(absent_day)
            if parsed_abs_day != actual_abs_day:
                raise ValueError(
                    f"Tanggal berhalangan ({abs_dt.strftime('%d/%m/%Y')}) adalah hari {actual_abs_day}, bukan {parsed_abs_day}."
                )
        valid_absent_day = actual_abs_day
    else:
        valid_absent_day = _validate_schedule_day(absent_day or "Senin")

    if rep_dt is not None:
        actual_rep_day = get_indonesian_day_name(rep_dt)
        if actual_rep_day not in ALLOWED_SCHEDULE_DAYS:
            raise ValueError(
                f"Tanggal pengganti ({rep_dt.strftime('%d/%m/%Y')}) jatuh pada hari {actual_rep_day}. "
                "Jadwal pengganti hanya dapat dibuat pada hari Senin s/d Jumat."
            )
        if replacement_day is not None and str(replacement_day).strip():
            parsed_rep_day = _validate_schedule_day(replacement_day)
            if parsed_rep_day != actual_rep_day:
                raise ValueError(
                    f"Tanggal pengganti ({rep_dt.strftime('%d/%m/%Y')}) adalah hari {actual_rep_day}, bukan {parsed_rep_day}."
                )
        valid_repl_day = actual_rep_day
    else:
        valid_repl_day = _validate_schedule_day(replacement_day or "Selasa")

    start_clean = _normalize_time_hhmm(start_time)
    end_clean = _normalize_time_hhmm(end_time)
    if start_clean >= end_clean:
        raise ValueError("Jam selesai harus lebih akhir dari jam mulai.")

    clean_mode = "Gabung Kelompok" if str(mode or "").strip().lower() == "gabung kelompok" else "Jadwal Baru"
    clean_reason = str(reason or "Berhalangan").strip() or "Berhalangan"
    clean_notes = str(notes or "").strip()

    conn = create_new_connection()
    try:
        _ensure_study_group_tables(conn)
        _ensure_inhal_table(conn)
        with conn.cursor() as cur:
            cur.execute("SELECT id, name, program_id FROM students WHERE id = %s;", (int(student_id),))
            srow = cur.fetchone()
            if not srow:
                raise ValueError("Data siswa tidak ditemukan di database.")
            resolved_prog_id = int(program_id) if program_id else srow[2]

            resolved_group_id = int(target_group_id) if target_group_id else None
            resolved_tutor_id = int(tutor_id) if tutor_id else None
            resolved_room_id = int(room_id) if room_id else None

            if clean_mode == "Gabung Kelompok":
                if not resolved_group_id:
                    raise ValueError("Kelompok belajar tujuan wajib dipilih untuk mode Gabung Kelompok.")
                base, siblings = _get_group_sibling_rows(cur, resolved_group_id)
                if not base:
                    raise ValueError("Kelompok belajar tujuan tidak ditemukan.")
                g_name, g_prog_id, g_tutor_id, g_room_id = base
                resolved_prog_id = resolved_prog_id or g_prog_id
                resolved_tutor_id = resolved_tutor_id or g_tutor_id
                resolved_room_id = resolved_room_id or g_room_id
                sibling_ids = [r[0] for r in siblings]
                capacity = int(siblings[0][2] or 5)
                regular_count = sum(1 for r in siblings if r[1] is not None)

                # Cek apakah siswa memang anggota reguler kelompok yang sama
                if any(r[1] == int(student_id) for r in siblings):
                    raise ValueError(
                        f"Siswa '{srow[1]}' sudah menjadi anggota reguler di '{g_name}'. "
                        "Pilih kelompok lain atau gunakan mode 'Jadwal Baru'."
                    )

                # Cek kuota: anggota reguler + siswa inhal aktif pada kelompok & hari/tanggal yang sama
                inhal_cnt_query = """
                    SELECT COUNT(*)
                    FROM inhal_schedules
                    WHERE target_group_id = ANY(%s)
                      AND COALESCE(status, 'Terjadwal') = 'Terjadwal'
                      AND LOWER(TRIM(replacement_day)) = LOWER(TRIM(%s))
                """
                cnt_params = [sibling_ids, valid_repl_day]
                if rep_dt:
                    inhal_cnt_query += " AND (replacement_date IS NULL OR replacement_date = %s)"
                    cnt_params.append(rep_dt)
                cur.execute(inhal_cnt_query + ";", tuple(cnt_params))
                active_inhal_cnt = int(cur.fetchone()[0] or 0)

                if regular_count + active_inhal_cnt >= capacity:
                    raise ValueError(
                        f"Kuota kelompok '{g_name}' pada hari {valid_repl_day} sudah penuh "
                        f"({regular_count} reguler + {active_inhal_cnt} inhal / kapasitas {capacity})."
                    )
            else:
                if not resolved_prog_id or not resolved_tutor_id or not resolved_room_id:
                    raise ValueError("Program, Tutor, dan Ruang Belajar wajib dipilih untuk membuat jadwal pengganti baru.")
                _check_tutor_specialty(cur, resolved_prog_id, resolved_tutor_id)
                _check_schedule_conflict(
                    cur,
                    valid_repl_day,
                    start_clean,
                    end_clean,
                    room_id=resolved_room_id,
                    tutor_id=resolved_tutor_id,
                )
                _check_inhal_conflict(
                    cur,
                    valid_repl_day,
                    start_clean,
                    end_clean,
                    room_id=resolved_room_id,
                    tutor_id=resolved_tutor_id,
                    replacement_date=rep_dt,
                )

            # Cegah siswa yang sama ter-double-booking di hari & jam pengganti yang sama
            dup_query = """
                SELECT id FROM inhal_schedules
                WHERE student_id = %s
                  AND COALESCE(status, 'Terjadwal') = 'Terjadwal'
                  AND LOWER(TRIM(replacement_day)) = LOWER(TRIM(%s))
                  AND start_time < %s
                  AND %s < end_time
            """
            dup_params = [int(student_id), valid_repl_day, end_clean, start_clean]
            if rep_dt:
                dup_query += " AND (replacement_date IS NULL OR replacement_date = %s)"
                dup_params.append(rep_dt)
            cur.execute(dup_query + " LIMIT 1;", tuple(dup_params))
            if cur.fetchone():
                raise ValueError(
                    f"Siswa '{srow[1]}' sudah memiliki jadwal pengganti aktif pada hari {valid_repl_day} "
                    f"pukul {start_clean}–{end_clean}."
                )

            cur.execute(
                """
                INSERT INTO inhal_schedules (
                    student_id, program_id, tutor_id, room_id, target_group_id,
                    absent_date, absent_day, reason, replacement_date, replacement_day,
                    start_time, end_time, mode, status, notes
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Terjadwal', %s)
                RETURNING id;
                """,
                (
                    int(student_id),
                    resolved_prog_id,
                    resolved_tutor_id,
                    resolved_room_id,
                    resolved_group_id,
                    abs_dt,
                    valid_absent_day,
                    clean_reason,
                    rep_dt,
                    valid_repl_day,
                    start_clean,
                    end_clean,
                    clean_mode,
                    clean_notes,
                ),
            )
            new_id = cur.fetchone()[0]
        conn.commit()
        return new_id
    finally:
        conn.close()


def update_inhal_status(inhal_id, status):
    """Memperbarui status jadwal pengganti (Terjadwal / Selesai / Dibatalkan) di Neon."""
    if not inhal_id:
        raise ValueError("ID jadwal pengganti wajib diisi.")
    clean_status = str(status or "").strip()
    if clean_status not in ALLOWED_INHAL_STATUSES:
        raise ValueError(f"Status harus salah satu dari: {', '.join(ALLOWED_INHAL_STATUSES)}.")
    conn = create_new_connection()
    try:
        _ensure_inhal_table(conn)
        with conn.cursor() as cur:
            cur.execute("UPDATE inhal_schedules SET status = %s WHERE id = %s;", (clean_status, int(inhal_id)))
            updated = cur.rowcount > 0
        conn.commit()
        return updated
    finally:
        conn.close()


def delete_inhal_schedule(inhal_id):
    """Menghapus data jadwal pengganti dari Neon PostgreSQL."""
    if not inhal_id:
        raise ValueError("ID jadwal pengganti wajib diisi.")
    conn = create_new_connection()
    try:
        _ensure_inhal_table(conn)
        with conn.cursor() as cur:
            cur.execute("DELETE FROM inhal_schedules WHERE id = %s;", (int(inhal_id),))
            deleted = cur.rowcount > 0
        conn.commit()
        return deleted
    finally:
        conn.close()


# =============================================================================
# 2D. FUNGSI PENGELOLAAN DATA TAGIHAN & PEMBAYARAN (CRUD)
# =============================================================================

def format_rupiah(nominal):
    """Memformat angka menjadi string Rp xxx.xxx"""
    val = int(round(float(nominal or 0)))
    return f"Rp {val:,}".replace(",", ".")


def _parse_date_only(val):
    """Mengonversi datetime/date/string YYYY-MM-DD menjadi objek date (atau None)."""
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    try:
        return datetime.strptime(str(val)[:10], "%Y-%m-%d").date()
    except Exception:
        return None


def _parse_period_ym_and_due(period, due_day=5):
    """Menghitung kode YYYYMM dan tanggal jatuh tempo (default tanggal 5) sesuai periode tagihan."""
    today_wib = datetime.now(timezone(timedelta(hours=7))).date()
    bln_map = {
        'januari': 1, 'februari': 2, 'maret': 3, 'april': 4,
        'mei': 5, 'juni': 6, 'juli': 7, 'agustus': 8,
        'september': 9, 'oktober': 10, 'november': 11, 'desember': 12,
    }
    m = re.search(r'(\w+)\s+(\d{4})', str(period or ''))
    if m:
        bln_num = bln_map.get(m.group(1).lower())
        year_num = int(m.group(2))
        if bln_num:
            return f"{year_num}{bln_num:02d}", date(year_num, bln_num, due_day)
    return f"{today_wib.year}{today_wib.month:02d}", date(today_wib.year, today_wib.month, due_day)


def _compute_bill_due_date(period, registration_date=None, due_day=5):
    """
    Menghitung tanggal jatuh tempo tagihan (setiap tanggal 5).
    Jika siswa mendaftar pada bulan & tahun periode setelah tanggal 5 (hari > 5),
    maka tagihan jatuh tempo pada tanggal 5 bulan berikutnya.
    """
    _, base_due = _parse_period_ym_and_due(period, due_day=due_day)
    reg_dt = _parse_date_only(registration_date)
    if reg_dt and reg_dt.year == base_due.year and reg_dt.month == base_due.month and reg_dt.day > due_day:
        if base_due.month == 12:
            return date(base_due.year + 1, 1, due_day)
        return date(base_due.year, base_due.month + 1, due_day)
    return base_due


def get_default_due_date(ref_date=None, due_day=5):
    """Mengembalikan tanggal jatuh tempo default (tanggal 5 bulan berjalan atau bulan berikutnya jika > tgl 5)."""
    dt = _parse_date_only(ref_date) or datetime.now(timezone(timedelta(hours=7))).date()
    if dt.day > due_day:
        if dt.month == 12:
            return date(dt.year + 1, 1, due_day)
        return date(dt.year, dt.month + 1, due_day)
    return date(dt.year, dt.month, due_day)


def _sync_period_due_dates(cur):
    """Menyelaraskan due_date tagihan terbitan periode (TGH-YYYYMM-NNN) & membersihkan tagihan periode sebelum bulan daftar siswa."""
    try:
        cur.execute(
            """
            SELECT
                b.id,
                b.period,
                b.due_date,
                s.registration_date,
                s.created_at,
                (SELECT COUNT(*) FROM payments p WHERE p.bill_id = b.id) AS pay_cnt
            FROM bills b
            LEFT JOIN students s ON b.student_id = s.id
            WHERE b.invoice_no ~ '^TGH-[0-9]{6}-[0-9]{3}$'
              AND b.period IS NOT NULL;
            """
        )
        for b_id, b_period, b_due, s_reg, s_created, pay_cnt in cur.fetchall():
            reg_dt = _parse_date_only(s_reg) or _parse_date_only(s_created)
            _, period_base_due = _parse_period_ym_and_due(b_period, due_day=5)
            if reg_dt and (reg_dt.year, reg_dt.month) > (period_base_due.year, period_base_due.month) and int(pay_cnt or 0) == 0:
                cur.execute("DELETE FROM bills WHERE id = %s;", (b_id,))
                continue
            expected_due = _compute_bill_due_date(b_period, registration_date=reg_dt, due_day=5)
            current_due = _parse_date_only(b_due)
            if current_due != expected_due:
                cur.execute("UPDATE bills SET due_date = %s WHERE id = %s;", (expected_due, b_id))
    except Exception:
        pass


def _ensure_cascade_fk(cur, child_table, child_col, parent_table, constraint_name):
    """Memastikan foreign key child_table(child_col) -> parent_table(id) memakai ON DELETE CASCADE."""
    try:
        cur.execute("SELECT to_regclass(%s), to_regclass(%s);", (f"public.{child_table}", f"public.{parent_table}"))
        tbls = cur.fetchone()
        if not tbls or not tbls[0] or not tbls[1]:
            return

        cur.execute(
            """
            SELECT c.conname, c.confdeltype
            FROM pg_constraint c
            JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = ANY(c.conkey)
            WHERE c.conrelid = %s::regclass
              AND c.confrelid = %s::regclass
              AND c.contype = 'f'
              AND a.attname = %s;
            """,
            (f"public.{child_table}", f"public.{parent_table}", child_col),
        )
        existing = cur.fetchall()
        has_cascade = any(row[1] == "c" for row in existing)
        if has_cascade:
            return

        for conname, _ in existing:
            cur.execute(f'ALTER TABLE {child_table} DROP CONSTRAINT IF EXISTS "{conname}";')

        # Bersihkan referensi yatim agar ADD CONSTRAINT tidak gagal pada data lama
        cur.execute(
            f"DELETE FROM {child_table} WHERE {child_col} IS NOT NULL AND {child_col} NOT IN (SELECT id FROM {parent_table});"
        )
        cur.execute(
            f"ALTER TABLE {child_table} ADD CONSTRAINT {constraint_name} "
            f"FOREIGN KEY ({child_col}) REFERENCES {parent_table}(id) ON DELETE CASCADE;"
        )
    except Exception:
        pass


def _ensure_billing_tables_and_seed(conn):
    """Memastikan tabel bills & payments ada serta menyelaraskan jatuh tempo tanpa mengisi data dummy otomatis."""
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS bills (
                id SERIAL PRIMARY KEY,
                invoice_no VARCHAR(50) UNIQUE NOT NULL,
                student_id INTEGER,
                student_name VARCHAR(150),
                program_name VARCHAR(100),
                amount NUMERIC(12, 2) NOT NULL,
                due_date DATE NOT NULL,
                status VARCHAR(20) DEFAULT 'Belum Lunas',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        cur.execute("ALTER TABLE bills ADD COLUMN IF NOT EXISTS student_name VARCHAR(150);")
        cur.execute("ALTER TABLE bills ADD COLUMN IF NOT EXISTS program_name VARCHAR(100);")
        cur.execute("ALTER TABLE bills ADD COLUMN IF NOT EXISTS period VARCHAR(50) DEFAULT 'Oktober 2026';")

        cur.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                id SERIAL PRIMARY KEY,
                receipt_no VARCHAR(50) UNIQUE NOT NULL,
                bill_id INTEGER REFERENCES bills(id) ON DELETE CASCADE,
                amount NUMERIC(12, 2) NOT NULL,
                payment_date DATE NOT NULL,
                payment_method VARCHAR(50) DEFAULT 'Transfer Bank',
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        _ensure_cascade_fk(cur, "payments", "bill_id", "bills", "fk_payments_bill_cascade")
        _ensure_cascade_fk(cur, "bills", "student_id", "students", "fk_bills_student_cascade")

        cur.execute("SELECT COUNT(*) FROM bills;")
        bill_count = cur.fetchone()[0]
        if bill_count > 0:
            _sync_period_due_dates(cur)
    conn.commit()


def get_billing_summary():
    """Mengambil daftar tagihan beserta total dibayar, sisa, status, dan ringkasan angka."""
    conn = create_new_connection()
    try:
        _ensure_billing_tables_and_seed(conn)
        query = """
            SELECT
                b.id AS bill_id,
                b.invoice_no,
                COALESCE(st.name, b.student_name, 'Siswa') AS student_name,
                COALESCE(pr.name, b.program_name, 'Bimbel') AS program_name,
                COALESCE(pr.level, '') AS program_level,
                COALESCE(st.guardian_name, '') AS guardian_name,
                COALESCE(st.phone, '') AS phone,
                COALESCE(b.period, 'Oktober 2026') AS period,
                b.amount AS total_amount,
                b.due_date,
                COALESCE(SUM(p.amount), 0) AS paid_amount,
                COUNT(p.id) AS payment_count,
                MAX(p.receipt_no) AS receipt_no
            FROM bills b
            LEFT JOIN students st ON b.student_id = st.id
            LEFT JOIN programs pr ON st.program_id = pr.id
            LEFT JOIN payments p ON b.id = p.bill_id
            GROUP BY b.id, b.invoice_no, st.name, b.student_name, pr.name, pr.level, st.guardian_name, st.phone, b.program_name, b.period, b.amount, b.due_date
            ORDER BY b.id ASC;
        """
        if PSYCOPG_V3:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(query)
                rows = cur.fetchall()
        else:
            with conn.cursor(cursor_factory=psycopg.extras.RealDictCursor) as cur:
                cur.execute(query)
                rows = [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()

    today_wib = datetime.now(timezone(timedelta(hours=7))).date()
    bills = []
    stats = {"lunas": 0, "belum_lunas": 0, "menunggak": 0, "sudah_bayar": 0, "belum_bayar": 0}

    for r in rows:
        total_amt = int(round(float(r.get("total_amount") or 0)))
        paid_amt = int(round(float(r.get("paid_amount") or 0)))
        remaining = max(0, total_amt - paid_amt)

        due_raw = r.get("due_date")
        if isinstance(due_raw, datetime):
            due_dt = due_raw.date()
        elif isinstance(due_raw, date):
            due_dt = due_raw
        else:
            try:
                due_dt = datetime.strptime(str(due_raw)[:10], "%Y-%m-%d").date()
            except Exception:
                due_dt = today_wib

        if remaining <= 0:
            status_label = "Lunas"
            badge_class = "badge-status badge-status-lunas"
            is_lunas = True
            stats["lunas"] += 1
            stats["sudah_bayar"] += 1
        elif today_wib > due_dt:
            status_label = "Menunggak"
            badge_class = "badge-status badge-status-menunggak"
            is_lunas = False
            stats["menunggak"] += 1
            stats["belum_bayar"] += 1
        else:
            status_label = "Belum lunas"
            badge_class = "badge-status badge-status-belum"
            is_lunas = False
            stats["belum_lunas"] += 1
            stats["belum_bayar"] += 1

        bills.append({
            "bill_id": int(r["bill_id"]),
            "invoice_no": str(r["invoice_no"]),
            "student_name": str(r["student_name"]),
            "program_name": str(r["program_name"]),
            "program_level": str(r.get("program_level") or ""),
            "guardian_name": str(r.get("guardian_name") or ""),
            "phone": str(r.get("phone") or ""),
            "receipt_no": str(r.get("receipt_no") or ""),
            "period": str(r.get("period") or "Oktober 2026"),
            "total_amount": total_amt,
            "paid_amount": paid_amt,
            "remaining_amount": remaining,
            "due_date": due_dt.isoformat(),
            "due_date_str": due_dt.strftime("%d/%m/%Y"),
            "status": status_label,
            "badge_class": badge_class,
            "is_lunas": is_lunas,
            "payment_count": int(r.get("payment_count") or 0),
        })

    bills.sort(
        key=lambda b: (
            _parse_period_ym_and_due(b["period"])[0],
            b["due_date"],
            b["bill_id"],
        ),
        reverse=True,
    )

    return {"bills": bills, "stats": stats}


def _format_indonesian_period(dt):
    """Mengubah objek date menjadi string periode bahasa Indonesia, misal 'Desember 2026'."""
    bulan_names = {
        1: 'Januari', 2: 'Februari', 3: 'Maret', 4: 'April',
        5: 'Mei', 6: 'Juni', 7: 'Juli', 8: 'Agustus',
        9: 'September', 10: 'Oktober', 11: 'November', 12: 'Desember',
    }
    return f"{bulan_names.get(dt.month, 'Oktober')} {dt.year}"


def add_bill(student_name, program_name, amount, due_date=None, student_id=None, period=None):
    """Menambahkan tagihan siswa baru ke Neon PostgreSQL."""
    amt = int(round(float(amount or 0)))
    if not student_name or amt <= 0:
        raise ValueError("Nama siswa dan nominal tagihan valid wajib diisi.")

    today_wib = datetime.now(timezone(timedelta(hours=7))).date()
    if not due_date:
        due_dt = get_default_due_date(today_wib)
    elif isinstance(due_date, datetime):
        due_dt = due_date.date()
    elif isinstance(due_date, date):
        due_dt = due_date
    else:
        try:
            due_dt = datetime.strptime(str(due_date)[:10], "%Y-%m-%d").date()
        except Exception:
            due_dt = get_default_due_date(today_wib)

    resolved_period = (period or _format_indonesian_period(due_dt)).strip()

    conn = create_new_connection()
    try:
        _ensure_billing_tables_and_seed(conn)
        with conn.cursor() as cur:
            resolved_student_id = student_id
            if resolved_student_id is None:
                try:
                    cur.execute(
                        "SELECT id FROM students WHERE LOWER(TRIM(name)) = LOWER(TRIM(%s)) LIMIT 1;",
                        (student_name.strip(),),
                    )
                    s_row = cur.fetchone()
                    if s_row:
                        resolved_student_id = s_row[0]
                except Exception:
                    resolved_student_id = None

            inv_no = f"TGH-{datetime.now().strftime('%Y%m%d')}-{int(time.time() * 1000) % 10000:04d}"
            cur.execute(
                """
                INSERT INTO bills (invoice_no, student_id, student_name, program_name, amount, due_date, status, period)
                VALUES (%s, %s, %s, %s, %s, %s, 'Belum Lunas', %s)
                RETURNING id;
                """,
                (inv_no, resolved_student_id, student_name.strip(), (program_name or "Bimbel").strip(), amt, due_dt, resolved_period),
            )
            bill_id = cur.fetchone()[0]
        conn.commit()
        return bill_id
    finally:
        conn.close()


def add_payment(bill_id, amount, payment_method="Transfer Bank", notes=None):
    """Mencatat pembayaran untuk tagihan siswa ke tabel payments di Neon PostgreSQL."""
    amt = int(round(float(amount or 0)))

    today_wib = datetime.now(timezone(timedelta(hours=7))).date()
    conn = create_new_connection()
    try:
        _ensure_billing_tables_and_seed(conn)
        with conn.cursor() as cur:
            cur.execute("SELECT amount FROM bills WHERE id = %s;", (int(bill_id),))
            row = cur.fetchone()
            if not row:
                raise ValueError("Data tagihan tidak ditemukan.")
            bill_total = float(row[0] or 0)

            cur.execute("SELECT COALESCE(SUM(amount), 0) FROM payments WHERE bill_id = %s;", (int(bill_id),))
            already_paid = float(cur.fetchone()[0] or 0)

            if already_paid >= bill_total:
                raise ValueError("Tagihan Sudah di Bayar !!")

            if amt <= 0:
                raise ValueError("Nominal pembayaran harus lebih besar dari 0.")

            remaining = int(round(bill_total - already_paid))
            if amt != remaining:
                raise ValueError("Pembayaran tidak bisa di cicil !!")

            rcpt_no = f"KWT-{datetime.now().strftime('%Y%m%d')}-{int(time.time() * 1000) % 10000:04d}"
            cur.execute(
                """
                INSERT INTO payments (receipt_no, bill_id, amount, payment_date, payment_method, notes)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id;
                """,
                (rcpt_no, int(bill_id), amt, today_wib, payment_method, notes or "Pembayaran tagihan"),
            )
            pay_id = cur.fetchone()[0]

            new_status = "Lunas" if (already_paid + amt) >= bill_total else "Belum Lunas"
            cur.execute("UPDATE bills SET status = %s WHERE id = %s;", (new_status, int(bill_id)))
        conn.commit()
        return pay_id
    finally:
        conn.close()


def delete_bill_payment(bill_id):
    """
    Jika tagihan punya riwayat pembayaran, menghapus seluruh pembayaran pada tagihan tsb (reset ke belum bayar).
    Jika belum ada pembayaran sama sekali, menghapus tagihan tsb.
    """
    conn = create_new_connection()
    try:
        _ensure_billing_tables_and_seed(conn)
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM payments WHERE bill_id = %s;", (int(bill_id),))
            pay_count = cur.fetchone()[0]
            if pay_count > 0:
                cur.execute("DELETE FROM payments WHERE bill_id = %s;", (int(bill_id),))
                cur.execute("UPDATE bills SET status = 'Belum Lunas' WHERE id = %s;", (int(bill_id),))
                action_type = "reset_payment"
            else:
                cur.execute("DELETE FROM bills WHERE id = %s;", (int(bill_id),))
                action_type = "deleted_bill"
        conn.commit()
        return action_type
    finally:
        conn.close()


def get_bills_by_period(period="Oktober 2026"):
    """Mengambil daftar tagihan berdasarkan periode tertentu dari Neon PostgreSQL."""
    summary = get_billing_summary()
    all_bills = summary["bills"]
    filtered = [
        b for b in all_bills
        if str(b.get("period") or "Oktober 2026").strip().lower() == str(period).strip().lower()
    ]
    filtered.sort(key=lambda b: b["bill_id"])
    return filtered


def publish_bills_for_period(period="Oktober 2026"):
    """
    Menerbitkan tagihan untuk seluruh siswa aktif pada periode tertentu di Neon PostgreSQL.
    Validasi wajib: setiap siswa aktif harus terdaftar di suatu program dan program tsb harus memiliki tarif > 0.
    Jatuh tempo selalu tanggal 5; jika siswa mendaftar pada bulan periode setelah tanggal 5, jatuh tempo bergeser ke tanggal 5 bulan berikutnya.
    """
    conn = create_new_connection()
    try:
        _ensure_program_tariff_column(conn)
        _ensure_student_tables_and_seed(conn)
        _ensure_billing_tables_and_seed(conn)
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    s.id,
                    s.name,
                    s.program_id,
                    s.registration_date,
                    s.created_at,
                    p.id AS prog_id,
                    p.name AS program_name,
                    p.price AS program_price
                FROM students s
                LEFT JOIN programs p ON s.program_id = p.id
                WHERE LOWER(COALESCE(s.status, 'Aktif')) = 'aktif'
                ORDER BY s.id ASC;
            """)
            students = cur.fetchall()

            if not students:
                raise ValueError("Tidak ada siswa aktif yang terdaftar. Tambahkan siswa dan programnya terlebih dahulu.")

            cur.execute(
                """
                SELECT student_id, student_name, invoice_no
                FROM bills
                WHERE LOWER(TRIM(COALESCE(period, 'Oktober 2026'))) = LOWER(TRIM(%s));
                """,
                (period,),
            )
            existing_rows = cur.fetchall()
            existing_student_ids = {r[0] for r in existing_rows if r[0] is not None}
            existing_unlinked_names = {
                str(r[1]).strip().lower()
                for r in existing_rows
                if r[0] is None and r[1]
            }

            ym, period_base_due = _parse_period_ym_and_due(period, due_day=5)
            period_ym_tuple = (period_base_due.year, period_base_due.month)

            students_data = []
            for s in students:
                s_id, s_name, s_prog_id, s_reg_date, s_created_at, p_id, p_name, p_price = s
                reg_dt = _parse_date_only(s_reg_date) or _parse_date_only(s_created_at)

                # Siswa yang baru mendaftar di bulan setelah periode tagihan tidak ditagih pada periode sebelumnya
                if reg_dt and (reg_dt.year, reg_dt.month) > period_ym_tuple:
                    continue

                if s_id in existing_student_ids:
                    continue
                if str(s_name or "").strip().lower() in existing_unlinked_names:
                    continue

                if s_prog_id is None or p_id is None:
                    raise ValueError(
                        f"Siswa '{s_name}' belum didaftarkan ke program belajar! "
                        "Daftarkan siswa ke program di menu Siswa dan Wali terlebih dahulu."
                    )

                tarif_val = int(round(float(p_price or 0))) if p_price is not None else 0
                if tarif_val <= 0:
                    raise ValueError(
                        f"Tarif/harga untuk program '{p_name}' (diikuti oleh {s_name}) belum ditetapkan! "
                        "Tetapkan harga tarif di menu Tagihan terlebih dahulu."
                    )

                due_dt = _compute_bill_due_date(period, registration_date=reg_dt, due_day=5)
                students_data.append((s_id, s_name, p_name, tarif_val, due_dt))

            if not students_data:
                if not existing_rows:
                    raise ValueError(
                        f"Tidak ada siswa aktif yang sudah terdaftar pada periode {period}."
                    )
                return get_bills_by_period(period)

            cur.execute(
                "SELECT invoice_no FROM bills WHERE invoice_no LIKE %s;",
                (f"TGH-{ym}-%",),
            )
            used_invoices = {r[0] for r in cur.fetchall() if r[0]}
            max_seq = 0
            for inv in used_invoices:
                seq_m = re.search(rf'^TGH-{re.escape(ym)}-(\d+)$', str(inv))
                if seq_m:
                    max_seq = max(max_seq, int(seq_m.group(1)))

            next_seq = max_seq + 1
            for s_id, s_name, p_name, amt, due_dt in students_data:
                inv_no = f"TGH-{ym}-{next_seq:03d}"
                while inv_no in used_invoices:
                    next_seq += 1
                    inv_no = f"TGH-{ym}-{next_seq:03d}"
                used_invoices.add(inv_no)
                next_seq += 1

                cur.execute(
                    """
                    INSERT INTO bills (invoice_no, student_id, student_name, program_name, amount, due_date, status, period)
                    VALUES (%s, %s, %s, %s, %s, %s, 'Belum Lunas', %s)
                    ON CONFLICT (invoice_no) DO NOTHING;
                    """,
                    (inv_no, s_id, s_name, p_name, amt, due_dt, period),
                )
        conn.commit()
        return get_bills_by_period(period)
    finally:
        conn.close()


# =============================================================================
# 2E. FUNGSI PENGELOLAAN DATA SISWA DAN WALI (CRUD)
# =============================================================================

def _ensure_student_tables_and_seed(conn):
    """Memastikan struktur tabel students lengkap dan data awal siswa tersedia di Neon PostgreSQL"""
    try:
        with conn.cursor() as cur:
            # 1. Pastikan kolom level & registration_date ada
            cur.execute("ALTER TABLE students ADD COLUMN IF NOT EXISTS level VARCHAR(20) DEFAULT 'SD';")
            cur.execute("ALTER TABLE students ADD COLUMN IF NOT EXISTS registration_date DATE DEFAULT CURRENT_DATE;")
            try:
                cur.execute("ALTER TABLE students ALTER COLUMN gender DROP NOT NULL;")
            except Exception:
                pass
            try:
                cur.execute("ALTER TABLE students ALTER COLUMN guardian_name DROP NOT NULL;")
            except Exception:
                pass
            try:
                cur.execute("ALTER TABLE students ALTER COLUMN phone DROP NOT NULL;")
            except Exception:
                pass

            # 2. Cek apakah tabel siswa masih kosong
            cur.execute("SELECT COUNT(*) FROM students;")
            count = cur.fetchone()[0]
            if count == 0:
                demo_students = [
                    ('OPT-2026-001', 'Alya Putri', 'P', 'SD', 'Ibu Ratna', '0812-3456-7801', 'Aktif', date(2026, 10, 2)),
                    ('OPT-2026-002', 'Bagas Pratama', 'L', 'SMP', 'Bapak Hendra', '0813-2211-4402', 'Aktif', date(2026, 10, 4)),
                    ('OPT-2026-003', 'Citra Maharani', 'P', 'SMP', 'Ibu Sari', '0857-9012-3305', 'Aktif', date(2026, 10, 10)),
                    ('OPT-2026-004', 'Dimas Aditya', 'L', 'SMP', 'Bapak Joko', '0821-7788-9906', 'Aktif', date(2026, 10, 3)),
                    ('OPT-2026-005', 'Eka Lestari', 'P', 'SD', 'Ibu Wulan', '0878-1234-5507', 'Aktif', date(2026, 10, 12)),
                ]
                cur.executemany(
                    """
                    INSERT INTO students (nis, name, gender, level, guardian_name, phone, status, registration_date)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (nis) DO NOTHING;
                    """,
                    demo_students,
                )
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass


def get_students():
    """Mengambil semua daftar siswa dari database Neon PostgreSQL"""
    conn = create_new_connection()
    try:
        _ensure_program_tariff_column(conn)
        _ensure_student_tables_and_seed(conn)
        query = """
            SELECT 
                s.id, 
                s.nis, 
                s.name, 
                COALESCE(s.gender, 'L') AS gender, 
                COALESCE(s.level, 'SD') AS level, 
                COALESCE(s.guardian_name, '-') AS guardian_name, 
                COALESCE(s.phone, '-') AS phone, 
                s.program_id, 
                pr.name AS program_name,
                pr.price AS program_price,
                COALESCE(s.status, 'Aktif') AS status,
                COALESCE(s.registration_date, s.created_at::date) AS registration_date,
                s.created_at
            FROM students s
            LEFT JOIN programs pr ON s.program_id = pr.id
            ORDER BY s.id ASC;
        """
        if PSYCOPG_V3:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(query)
                rows = cur.fetchall()
        else:
            with conn.cursor(cursor_factory=psycopg.extras.RealDictCursor) as cur:
                cur.execute(query)
                rows = [dict(r) for r in cur.fetchall()]
        for r in rows:
            reg_dt = _parse_date_only(r.get("registration_date")) or _parse_date_only(r.get("created_at"))
            r["registration_date"] = reg_dt.isoformat() if reg_dt else ""
            raw_p = r.get("program_price")
            r["program_price"] = int(round(float(raw_p))) if raw_p is not None and float(raw_p) > 0 else None
        return rows
    finally:
        conn.close()


def add_student(name, level='SD', guardian_name='-', phone='-', gender='L', nis=None, status='Aktif', program_id=None, registration_date=None):
    """Menambahkan data siswa baru ke database Neon PostgreSQL"""
    if not name or not str(name).strip():
        raise ValueError("Nama siswa wajib diisi.")

    clean_name = str(name).strip()
    clean_level = (level or 'SD').strip().upper()
    clean_guardian = (guardian_name or '-').strip()
    clean_phone = (phone or '-').strip()
    clean_gender = (gender or 'L').strip().upper()
    clean_status = (status or 'Aktif').strip()
    today_wib = datetime.now(timezone(timedelta(hours=7))).date()
    reg_dt = _parse_date_only(registration_date) or today_wib
    resolved_prog_id = int(program_id) if program_id is not None and str(program_id).strip().isdigit() else None

    conn = create_new_connection()
    try:
        _ensure_student_tables_and_seed(conn)
        with conn.cursor() as cur:
            if resolved_prog_id is not None:
                cur.execute("SELECT id FROM programs WHERE id = %s;", (resolved_prog_id,))
                if not cur.fetchone():
                    raise ValueError("Program belajar yang dipilih tidak ditemukan.")

            if not nis or not str(nis).strip():
                cur.execute("SELECT COALESCE(MAX(id), 0) FROM students;")
                max_id = cur.fetchone()[0] or 0
                auto_nis = f"OPT-2026-{(int(max_id) + 1):03d}"
                cur.execute("SELECT id FROM students WHERE nis = %s;", (auto_nis,))
                if cur.fetchone():
                    auto_nis = f"OPT-2026-{int(time.time()) % 10000:04d}"
                final_nis = auto_nis
            else:
                final_nis = str(nis).strip()

            cur.execute(
                """
                INSERT INTO students (nis, name, gender, level, guardian_name, phone, program_id, status, registration_date)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id;
                """,
                (final_nis, clean_name, clean_gender, clean_level, clean_guardian, clean_phone, resolved_prog_id, clean_status, reg_dt)
            )
            new_id = cur.fetchone()[0]
        conn.commit()
        return new_id
    finally:
        conn.close()


def update_student(student_id, name=None, level=None, guardian_name=None, phone=None, gender=None, status=None, program_id=None, nis=None, registration_date=None):
    """Memperbarui data siswa di database Neon PostgreSQL"""
    if not student_id:
        raise ValueError("ID siswa wajib diisi.")

    conn = create_new_connection()
    try:
        _ensure_student_tables_and_seed(conn)
        with conn.cursor() as cur:
            cur.execute("SELECT id, nis, name, gender, level, guardian_name, phone, status, program_id, registration_date FROM students WHERE id = %s;", (int(student_id),))
            row = cur.fetchone()
            if not row:
                raise ValueError(f"Siswa dengan ID {student_id} tidak ditemukan.")

            cur_nis, cur_name, cur_gender, cur_lvl, cur_guardian, cur_phone, cur_status, cur_prog, cur_reg = (
                row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[9]
            )

            new_name = str(name).strip() if name and str(name).strip() else cur_name
            new_level = (level or cur_lvl or 'SD').strip().upper()
            new_guardian = str(guardian_name).strip() if guardian_name is not None and str(guardian_name).strip() else cur_guardian
            new_phone = str(phone).strip() if phone is not None and str(phone).strip() else cur_phone
            new_gender = (gender or cur_gender or 'L').strip().upper()
            new_status = (status or cur_status or 'Aktif').strip()
            new_nis = (nis or cur_nis).strip()
            if program_id is not None and str(program_id).strip() != "":
                new_prog = int(program_id) if str(program_id).strip().isdigit() else None
                if new_prog is not None:
                    cur.execute("SELECT id FROM programs WHERE id = %s;", (new_prog,))
                    if not cur.fetchone():
                        raise ValueError("Program belajar yang dipilih tidak ditemukan.")
            else:
                new_prog = cur_prog
            new_reg = _parse_date_only(registration_date) or cur_reg

            cur.execute(
                """
                UPDATE students 
                SET nis = %s, name = %s, gender = %s, level = %s, guardian_name = %s, phone = %s, status = %s, program_id = %s, registration_date = %s
                WHERE id = %s;
                """,
                (new_nis, new_name, new_gender, new_level, new_guardian, new_phone, new_status, new_prog, new_reg, int(student_id))
            )
            updated = cur.rowcount > 0
        conn.commit()
        return updated
    finally:
        conn.close()


def delete_student(identifier):
    """Menghapus siswa beserta tagihan (bills), pembayaran (payments), dan absensi terkait di Neon PostgreSQL."""
    conn = create_new_connection()
    try:
        _ensure_billing_tables_and_seed(conn)
        with conn.cursor() as cur:
            s_id = None
            s_name = None
            if isinstance(identifier, int) or (isinstance(identifier, str) and identifier.isdigit()):
                cur.execute("SELECT id, name FROM students WHERE id = %s LIMIT 1;", (int(identifier),))
                res = cur.fetchone()
                if res:
                    s_id, s_name = res[0], res[1]
            else:
                cur.execute(
                    "SELECT id, name FROM students WHERE nis = %s OR LOWER(TRIM(name)) = LOWER(TRIM(%s)) LIMIT 1;",
                    (str(identifier).strip(), str(identifier).strip()),
                )
                res = cur.fetchone()
                if res:
                    s_id, s_name = res[0], res[1]

            if s_id is not None:
                # Hapus payments & bills milik siswa ini (termasuk tagihan lama yang student_id-nya masih NULL)
                if s_name:
                    cur.execute(
                        """
                        DELETE FROM payments
                        WHERE bill_id IN (
                            SELECT id FROM bills
                            WHERE student_id = %s
                               OR (student_id IS NULL AND LOWER(TRIM(student_name)) = LOWER(TRIM(%s)))
                        );
                        """,
                        (s_id, s_name),
                    )
                    cur.execute(
                        """
                        DELETE FROM bills
                        WHERE student_id = %s
                           OR (student_id IS NULL AND LOWER(TRIM(student_name)) = LOWER(TRIM(%s)));
                        """,
                        (s_id, s_name),
                    )
                else:
                    cur.execute("DELETE FROM payments WHERE bill_id IN (SELECT id FROM bills WHERE student_id = %s);", (s_id,))
                    cur.execute("DELETE FROM bills WHERE student_id = %s;", (s_id,))

                try:
                    cur.execute("UPDATE study_groups SET student_id = NULL WHERE student_id = %s;", (s_id,))
                except Exception:
                    pass
                try:
                    cur.execute("DELETE FROM attendances WHERE student_id = %s;", (s_id,))
                except Exception:
                    pass
                cur.execute("DELETE FROM students WHERE id = %s;", (s_id,))
                deleted = cur.rowcount > 0
            else:
                deleted = False
        conn.commit()
        return deleted
    finally:
        conn.close()


# =============================================================================
# 3. FUNGSI SINKRONISASI OTOMATIS KE FILE HTML
# =============================================================================

def sync_ke_html():
    """
    Mengambil data terbaru dari Neon PostgreSQL via get_programs(),
    lalu menuliskan langsung baris tabelnya ke dalam file public/program.html.
    """
    if not os.path.exists(HTML_FILE):
        raise FileNotFoundError(f"File tidak ditemukan: {HTML_FILE}")

    # 1. Tarik data terbaru dari database Neon
    programs = get_programs()

    # 2. Susun template baris HTML (<tr>)
    if not programs:
        rows_html = '              <tr><td colspan="4" class="text-center py-4 text-muted">Belum ada data program di database Neon.</td></tr>\n'
    else:
        rows_list = []
        for p in programs:
            level_display = str(p.get('level') or 'SD I - VI').strip()
            level_upper = level_display.upper()
            badge_class = "badge-level"
            if "PRASEKOLAH" in level_upper or "PRA" in level_upper:
                badge_class += " badge-pra"
            elif "SMP" in level_upper:
                badge_class += " badge-smp"
            else:
                badge_class += " badge-sd"

            p_name = str(p['name']).replace("'", "\\'")
            js_name = str(p['name']).replace("\\", "\\\\").replace("'", "\\'")
            js_level = level_display.replace("\\", "\\\\").replace("'", "\\'")
            safe_name = html_lib.escape(str(p['name']))
            safe_level = html_lib.escape(level_display)

            row = f"""              <tr>
                <td><strong>{safe_name}</strong></td>
                <td><span class="{badge_class}">{safe_level}</span></td>
                <td><span class="session-count">{p['sessions_per_month']}×</span></td>
                <td class="text-end pe-4">
                  <button type="button" class="btn-edit-pill" onclick="bukaModalEditProgram({p['id']}, '{js_name}', '{js_level}', {p['sessions_per_month']})">Edit</button>
                  <a href="?page=program.html&action=hapus&id={p['id']}&name={p_name}" target="_top" class="btn-delete-pill" style="text-decoration: none; display: inline-block;" onclick="return confirm('Yakin ingin menghapus program \'{p_name}\' dari database Neon?');">Hapus</a>
                </td>
              </tr>"""
            rows_list.append(row)
        rows_html = "\n".join(rows_list) + "\n"

    # 3. Baca isi file program.html saat ini
    with open(HTML_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # 4. Ganti isi antara tag penanda <!-- DATA_PROGRAM_START --> dan <!-- DATA_PROGRAM_END -->
    start_tag = '<!-- DATA_PROGRAM_START -->'
    end_tag = '<!-- DATA_PROGRAM_END -->'

    if start_tag in content and end_tag in content:
        before = content.split(start_tag)[0]
        after = content.split(end_tag)[1]
        new_content = f"{before}{start_tag}\n{rows_html}              {end_tag}{after}"
    else:
        # Fallback jika penanda belum ada di tabel
        import re
        pattern = r'(<tbody id="programListBody">)(.*?)(</tbody>)'
        replacement = f'\\1\n              {start_tag}\n{rows_html}              {end_tag}\n            \\3'
        new_content = re.sub(pattern, replacement, content, flags=re.DOTALL)

    # 5. Tulis hasil kembali ke file program.html
    with open(HTML_FILE, 'w', encoding='utf-8') as f:
        f.write(new_content)

    return len(programs)


def sync_tutor_ke_html():
    """
    Mengambil data terbaru dari Neon PostgreSQL via get_tutors(),
    lalu menuliskan langsung baris tabelnya ke dalam file public/tutor.html.
    """
    if not os.path.exists(TUTOR_HTML_FILE):
        raise FileNotFoundError(f"File tidak ditemukan: {TUTOR_HTML_FILE}")

    tutors = get_tutors()
    aktif_count = sum(1 for t in tutors if str(t.get('status', 'Aktif')).strip().lower() == 'aktif')

    if not tutors:
        rows_html = '              <tr><td colspan="5" class="text-center py-4 text-muted">Belum ada data tutor di database Neon.</td></tr>\n'
    else:
        rows_list = []
        for t in tutors:
            status = str(t.get('status') or 'Aktif')
            is_aktif = status.strip().lower() == 'aktif'
            badge_class = "badge-status badge-status-aktif" if is_aktif else "badge-status badge-status-nonaktif"

            safe_name = html_lib.escape(str(t['name']))
            safe_specialty = html_lib.escape(str(t['specialty']))
            safe_phone = html_lib.escape(str(t['phone']))
            safe_status = html_lib.escape(status)
            js_name = str(t['name']).replace("\\", "\\\\").replace("'", "\\'")
            js_specialty = str(t.get('specialty') or '').replace("\\", "\\\\").replace("'", "\\'")
            js_phone = str(t.get('phone') or '').replace("\\", "\\\\").replace("'", "\\'")
            js_status = str(status).replace("\\", "\\\\").replace("'", "\\'")

            row = f"""              <tr>
                <td><strong>{safe_name}</strong></td>
                <td>{safe_specialty}</td>
                <td>{safe_phone}</td>
                <td><span class="{badge_class}">{safe_status}</span></td>
                <td class="text-end pe-4">
                  <button type="button" class="btn-edit-pill" onclick="bukaModalEditTutor({int(t['id'])}, '{js_name}', '{js_specialty}', '{js_phone}', '{js_status}')">Edit</button>
                  <button type="button" class="btn-delete-pill" onclick="hapusTutor(this, '{js_name}', {int(t['id'])})">Hapus</button>
                </td>
              </tr>"""
            rows_list.append(row)
        rows_html = "\n".join(rows_list) + "\n"

    with open(TUTOR_HTML_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    start_tag = '<!-- DATA_TUTOR_START -->'
    end_tag = '<!-- DATA_TUTOR_END -->'

    if start_tag in content and end_tag in content:
        before = content.split(start_tag)[0]
        after = content.split(end_tag)[1]
        new_content = f"{before}{start_tag}\n{rows_html}              {end_tag}{after}"
    else:
        pattern = r'(<tbody id="tutorListBody">)(.*?)(</tbody>)'
        replacement = f'\\1\n              {start_tag}\n{rows_html}              {end_tag}\n            \\3'
        new_content = re.sub(pattern, replacement, content, flags=re.DOTALL)

    new_content = re.sub(
        r'(<p class="page-subtitle" id="tutorSubtitle">)(.*?)(</p>)',
        f'\\1{aktif_count} tutor aktif\\3',
        new_content,
        flags=re.DOTALL,
    )

    with open(TUTOR_HTML_FILE, 'w', encoding='utf-8') as f:
        f.write(new_content)

    return len(tutors)


def sync_ruang_ke_html():
    """
    Mengambil data terbaru dari Neon PostgreSQL via get_rooms(),
    lalu menuliskan langsung grid kartu ruang belajar ke dalam file public/ruang_belajar.html.
    """
    if not os.path.exists(ROOM_HTML_FILE):
        raise FileNotFoundError(f"File tidak ditemukan: {ROOM_HTML_FILE}")

    rooms = get_rooms()

    if not rooms:
        cards_html = '        <div class="col-12"><div class="custom-card text-center text-muted py-4">Belum ada data ruang belajar di database Neon.</div></div>\n'
    else:
        cards_list = []
        for r in rooms:
            safe_name = html_lib.escape(str(r['name']))
            capacity = int(r.get('capacity') or 0)
            js_name = str(r['name']).replace("\\", "\\\\").replace("'", "\\'")

            card = f"""        <div class="col-12 col-md-4 col-lg-3">
          <div class="custom-card mb-0 h-100 d-flex flex-column justify-content-between">
            <div>
              <h5 class="fw-bold mb-2 text-dark">{safe_name}</h5>
              <p class="text-muted mb-3" style="font-size: 14.5px;">
                Kapasitas <strong>{capacity}</strong> siswa
              </p>
            </div>
            <div class="d-flex gap-2">
              <button type="button" class="btn-view-pill w-50 text-center" onclick="lihatRuang('{js_name}', {int(r['id'])})">
                Lihat
              </button>
              <button type="button" class="btn-delete-pill w-50 text-center" onclick="hapusRuang(this, '{js_name}', {int(r['id'])})">
                Hapus
              </button>
            </div>
          </div>
        </div>"""
            cards_list.append(card)
        cards_html = "\n".join(cards_list) + "\n"

    with open(ROOM_HTML_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    start_tag = '<!-- DATA_ROOM_START -->'
    end_tag = '<!-- DATA_ROOM_END -->'

    if start_tag in content and end_tag in content:
        before = content.split(start_tag)[0]
        after = content.split(end_tag)[1]
        new_content = f"{before}{start_tag}\n{cards_html}        {end_tag}{after}"
    else:
        pattern = r'(<div class="row g-4" id="roomCardContainer">)(.*?)(</div>\s*</main>)'
        replacement = f'\\1\n        {start_tag}\n{cards_html}        {end_tag}\n      \\3'
        new_content = re.sub(pattern, replacement, content, flags=re.DOTALL)

    with open(ROOM_HTML_FILE, 'w', encoding='utf-8') as f:
        f.write(new_content)

    return len(rooms)


def sync_jadwal_ke_html():
    """
    Mengambil data jadwal terbaru dari Neon PostgreSQL via get_all_schedules(),
    lalu menuliskan langsung baris tabelnya ke dalam file public/jadwal.html.
    """
    if not os.path.exists(JADWAL_HTML_FILE):
        raise FileNotFoundError(f"File tidak ditemukan: {JADWAL_HTML_FILE}")

    schedules = get_all_schedules()

    if not schedules:
        rows_html = '              <tr><td colspan="7" class="text-center py-4 text-muted">Belum ada data jadwal di database Neon.</td></tr>\n'
    else:
        rows_list = []
        for idx_no, s in enumerate(schedules, start=1):
            safe_day = html_lib.escape(str(s.get('day') or '-'))
            safe_start = html_lib.escape(str(s.get('start_time') or ''))
            safe_end = html_lib.escape(str(s.get('end_time') or ''))
            safe_time = f"{safe_start}–{safe_end}"
            safe_group = html_lib.escape(str(s.get('program_name') or s.get('group_name') or '-'))
            safe_tutor = html_lib.escape(str(s.get('tutor_name') or '-'))
            safe_room = html_lib.escape(str(s.get('room_name') or '-'))
            js_info = f"{s.get('day')} - {s.get('program_name') or s.get('group_name')}".replace("\\", "\\\\").replace("'", "\\'")
            js_day = str(s.get('day') or 'Senin').replace("\\", "\\\\").replace("'", "\\'")
            prog_id = int(s.get('program_id') or 0)
            tutor_id = int(s.get('tutor_id') or 0)
            room_id = int(s.get('room_id') or 0)

            row = f"""              <tr data-hari="{safe_day}" data-ruang="{safe_room}" data-tutor="{safe_tutor}" data-waktu="{safe_time}">
                <td class="col-no text-muted fw-semibold">{idx_no}</td>
                <td><strong>{safe_day}</strong></td>
                <td>{safe_time}</td>
                <td>{safe_group}</td>
                <td>{safe_tutor}</td>
                <td>{safe_room}</td>
                <td class="text-end pe-4 admin-only-jadwal">
                  <button type="button" class="btn-edit-pill" onclick="bukaModalEditJadwal({int(s['schedule_id'])}, '{js_day}', '{safe_start}', '{safe_end}', {prog_id}, {tutor_id}, {room_id})">Edit</button>
                  <button type="button" class="btn-delete-pill" onclick="hapusJadwal(this, '{js_info}', {int(s['schedule_id'])})">Hapus</button>
                </td>
              </tr>"""
            rows_list.append(row)
        rows_html = "\n".join(rows_list) + "\n"

    with open(JADWAL_HTML_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    start_tag = '<!-- DATA_JADWAL_START -->'
    end_tag = '<!-- DATA_JADWAL_END -->'

    if start_tag in content and end_tag in content:
        before = content.split(start_tag)[0]
        after = content.split(end_tag)[1]
        new_content = f"{before}{start_tag}\n{rows_html}              {end_tag}{after}"
    else:
        pattern = r'(<tbody id="scheduleListBody">)(.*?)(</tbody>)'
        replacement = f'\\1\n              {start_tag}\n{rows_html}              {end_tag}\n            \\3'
        new_content = re.sub(pattern, replacement, content, flags=re.DOTALL)

    with open(JADWAL_HTML_FILE, 'w', encoding='utf-8') as f:
        f.write(new_content)

    try:
        sync_dashboard_ke_html()
    except Exception:
        pass

    return len(schedules)


def sync_dashboard_ke_html(day_name=None):
    """Menyinkronkan Jadwal & Sesi Belajar Hari Ini dari schedules + study_groups ke public/dashboard.html."""
    if not os.path.exists(DASHBOARD_HTML_FILE):
        raise FileNotFoundError(f"File tidak ditemukan: {DASHBOARD_HTML_FILE}")

    payload = get_dashboard_schedules(day_name=day_name)
    with open(DASHBOARD_HTML_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    new_content = inject_dashboard_jadwal_html(content, payload=payload)
    try:
        new_content = inject_dashboard_siswa_kpi_html(new_content)
    except Exception:
        pass
    try:
        billing_sum = get_billing_summary()
        new_content = inject_dashboard_billing_kpi_html(new_content, billing_stats=get_dashboard_billing_stats(summary=billing_sum))
        new_content = inject_dashboard_spp_monitoring_html(new_content, summary=billing_sum)
    except Exception:
        pass
    with open(DASHBOARD_HTML_FILE, 'w', encoding='utf-8') as f:
        f.write(new_content)

    return len(payload.get("schedules") or [])


def sync_pembayaran_ke_html():
    """Menyinkronkan data tagihan & pembayaran terbaru ke public/pembayaran.html."""
    if not os.path.exists(PEMBAYARAN_HTML_FILE):
        raise FileNotFoundError(f"File tidak ditemukan: {PEMBAYARAN_HTML_FILE}")

    summary = get_billing_summary()
    bills = summary["bills"]
    stats = summary["stats"]

    if not bills:
        rows_html = '              <tr><td colspan="8" class="text-center py-4 text-muted">Belum ada data tagihan pembayaran di database Neon.</td></tr>\n'
    else:
        rows_list = []
        for b in bills:
            safe_name = html_lib.escape(b["student_name"])
            safe_period = html_lib.escape(b["period"])
            js_name = b["student_name"].replace("\\", "\\\\").replace("'", "\\'")
            btn_label = "Reset Bayar" if b["paid_amount"] > 0 else "Hapus"
            row = f"""              <tr>
                <td><strong>{safe_name}</strong></td>
                <td>{safe_period}</td>
                <td>{html_lib.escape(b["due_date_str"])}</td>
                <td>{format_rupiah(b["total_amount"])}</td>
                <td>{format_rupiah(b["paid_amount"])}</td>
                <td>{format_rupiah(b["remaining_amount"])}</td>
                <td><span class="{b["badge_class"]}">{html_lib.escape(b["status"])}</span></td>
                <td class="text-end pe-4">
                  <button type="button" class="btn-delete-pill" onclick="hapusPembayaran({b['bill_id']}, '{js_name}', {b['paid_amount']})">{btn_label}</button>
                </td>
              </tr>"""
            rows_list.append(row)
        rows_html = "\n".join(rows_list) + "\n"

    unpaid_bills = [b for b in bills if not b.get("is_lunas") and int(b.get("remaining_amount") or 0) > 0]
    options_html = "\n".join(
        f'                <option value="{b["bill_id"]}" data-sisa="{b["remaining_amount"]}" data-paid="{b["paid_amount"]}" data-total="{b["total_amount"]}">{html_lib.escape(b["student_name"])} ({html_lib.escape(b["period"])}) · tagihan {format_rupiah(b["remaining_amount"])}</option>'
        for b in unpaid_bills
    ) or ('                <option value="">Semua tagihan sudah lunas</option>' if bills else '                <option value="">Belum ada tagihan</option>')

    try:
        students = get_students()
    except Exception:
        students = []

    student_options_html = "\n".join(
        f'                <option value="{int(s["id"])}" data-name="{html_lib.escape(str(s["name"]))}">{html_lib.escape(str(s["name"]))} ({html_lib.escape(str(s.get("level") or "-"))})</option>'
        for s in students
    ) or '                <option value="">Belum ada data siswa</option>'

    with open(PEMBAYARAN_HTML_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    start_tag = '<!-- DATA_PEMBAYARAN_START -->'
    end_tag = '<!-- DATA_PEMBAYARAN_END -->'
    if start_tag in content and end_tag in content:
        before = content.split(start_tag)[0]
        after = content.split(end_tag)[1]
        content = f"{before}{start_tag}\n{rows_html}              {end_tag}{after}"

    content = re.sub(r'(<div class="stat-value" id="statLunas">)(.*?)(</div>)', f'\\1{stats["lunas"]}\\3', content, flags=re.DOTALL)
    content = re.sub(r'(<div class="stat-value" id="statBelum">)(.*?)(</div>)', f'\\1{stats["belum_lunas"]}\\3', content, flags=re.DOTALL)
    content = re.sub(r'(<div class="stat-value" id="statMenunggak">)(.*?)(</div>)', f'\\1{stats["menunggak"]}\\3', content, flags=re.DOTALL)
    content = re.sub(
        r'(<select class="form-select-custom" id="selectTagihan">)(.*?)(</select>)',
        f'\\1\n{options_html}\n              \\3',
        content,
        flags=re.DOTALL,
    )
    content = re.sub(
        r'(<select class="form-select-custom" id="newBillStudent" required>)(.*?)(</select>)',
        f'\\1\n{student_options_html}\n              \\3',
        content,
        flags=re.DOTALL,
    )

    with open(PEMBAYARAN_HTML_FILE, 'w', encoding='utf-8') as f:
        f.write(content)

    try:
        sync_dashboard_ke_html()
    except Exception:
        pass

    return len(bills)


def sync_tagihan_ke_html(period="Oktober 2026"):
    """Menyinkronkan daftar tagihan per periode ke public/tagihan.html dengan kolom STATUS terpisah."""
    if not os.path.exists(TAGIHAN_HTML_FILE):
        raise FileNotFoundError(f"File tidak ditemukan: {TAGIHAN_HTML_FILE}")

    bills = get_bills_by_period(period)

    if not bills:
        rows_html = """              <tr id="emptyRow">
                <td colspan="7" class="text-center py-5 text-muted" style="font-size: 14.5px;">
                  Belum ada tagihan pada periode ini.
                </td>
              </tr>\n"""
    else:
        rows_list = []
        for b in bills:
            badge_status = (
                '<span class="badge-status badge-status-lunas" style="font-size: 11.5px; padding: 3px 10px;">Sudah Bayar</span>'
                if b["is_lunas"]
                else '<span class="badge-status badge-status-belum" style="font-size: 11.5px; padding: 3px 10px;">Belum Bayar</span>'
            )
            row = f"""              <tr>
                <td><code>{html_lib.escape(b["invoice_no"])}</code></td>
                <td><strong>{html_lib.escape(b["student_name"])}</strong></td>
                <td>{html_lib.escape(b["program_name"])}</td>
                <td>{html_lib.escape(b.get("period") or period)}</td>
                <td>{html_lib.escape(b.get("due_date_str") or "-")}</td>
                <td>{badge_status}</td>
                <td class="text-end pe-4"><strong>{format_rupiah(b["total_amount"])}</strong></td>
              </tr>"""
            rows_list.append(row)
        rows_html = "\n".join(rows_list) + "\n"

    with open(TAGIHAN_HTML_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    start_tag = '<!-- DATA_TAGIHAN_START -->'
    end_tag = '<!-- DATA_TAGIHAN_END -->'
    if start_tag in content and end_tag in content:
        before = content.split(start_tag)[0]
        after = content.split(end_tag)[1]
        content = f"{before}{start_tag}\n{rows_html}              {end_tag}{after}"

    with open(TAGIHAN_HTML_FILE, 'w', encoding='utf-8') as f:
        f.write(content)

    return len(bills)


def sync_siswa_ke_html():
    """
    Mengambil data terbaru dari Neon PostgreSQL via get_students(),
    lalu menuliskan langsung baris tabelnya ke dalam file public/siswa.html.
    """
    if not os.path.exists(SISWA_HTML_FILE):
        raise FileNotFoundError(f"File tidak ditemukan: {SISWA_HTML_FILE}")

    students = get_students()
    total_count = len(students)

    if not students:
        rows_html = '              <tr><td colspan="6" class="text-center py-4 text-muted">Belum ada data siswa di database Neon.</td></tr>\n'
    else:
        rows_list = []
        for s in students:
            lvl = str(s.get('level') or 'SD').upper()
            badge_class = "badge-level"
            if lvl == "SMP":
                badge_class += " badge-smp"

            safe_name = html_lib.escape(str(s['name']))
            safe_nis = html_lib.escape(str(s.get('nis') or ''))
            safe_prog = html_lib.escape(str(s.get('program_name') or 'Belum daftar program'))
            prog_id_val = int(s['program_id']) if s.get('program_id') else ''
            reg_date_val = str(s.get('registration_date') or '')
            safe_guardian = html_lib.escape(str(s.get('guardian_name') or '-'))
            safe_phone = html_lib.escape(str(s.get('phone') or '-'))
            js_name = str(s['name']).replace("\\", "\\\\").replace("'", "\\'")
            js_guardian = str(s.get('guardian_name') or '').replace("\\", "\\\\").replace("'", "\\'")
            js_phone = str(s.get('phone') or '').replace("\\", "\\\\").replace("'", "\\'")

            nis_badge = f' <small class="text-muted" style="font-size: 11px;">({safe_nis})</small>' if safe_nis else ''
            prog_cell = (
                f'<span class="badge-level">{safe_prog}</span>'
                if s.get('program_name')
                else '<span class="badge-status badge-status-belum">Belum terdaftar</span>'
            )

            row = f"""              <tr>
                <td><strong>{safe_name}</strong>{nis_badge}</td>
                <td><span class="{badge_class}">{lvl}</span></td>
                <td>{prog_cell}</td>
                <td>{safe_guardian}</td>
                <td>{safe_phone}</td>
                <td class="text-end pe-4">
                  <button type="button" class="btn-edit-pill" onclick="bukaModalEdit({int(s['id'])}, '{js_name}', '{lvl}', '{js_guardian}', '{js_phone}', '{prog_id_val}', '{reg_date_val}')">Edit</button>
                  <button type="button" class="btn-delete-pill" onclick="hapusBaris(this, '{js_name}', {int(s['id'])})">Hapus</button>
                </td>
              </tr>"""
            rows_list.append(row)
        rows_html = "\n".join(rows_list) + "\n"

    with open(SISWA_HTML_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    start_tag = '<!-- DATA_SISWA_START -->'
    end_tag = '<!-- DATA_SISWA_END -->'

    if start_tag in content and end_tag in content:
        before = content.split(start_tag)[0]
        after = content.split(end_tag)[1]
        new_content = f"{before}{start_tag}\n{rows_html}              {end_tag}{after}"
    else:
        pattern = r'(<tbody id="studentListBody">)(.*?)(</tbody>)'
        replacement = f'\\1\n              {start_tag}\n{rows_html}              {end_tag}\n            \\3'
        new_content = re.sub(pattern, replacement, content, flags=re.DOTALL)

    new_content = re.sub(
        r'(<p class="page-subtitle" id="totalSiswaText">)(.*?)(</p>)',
        f'\\1{total_count} siswa terdaftar\\3',
        new_content
    )

    with open(SISWA_HTML_FILE, 'w', encoding='utf-8') as f:
        f.write(new_content)

    return total_count


# =============================================================================
# 4. HANDLER STANDBY: PENERIMA KLIK TOMBOL DARI BROWSER KE NEON
# =============================================================================

class StandbyHandler(SimpleHTTPRequestHandler):
    """Handler bawaan Python untuk mendengarkan aksi tombol Hapus / Tambah dari browser"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=PUBLIC_DIR, **kwargs)

    def end_headers(self):
        # Header CORS agar tombol berfungsi baik dibuka via file:/// maupun localhost
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def _send_json(self, status_code, payload):
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode('utf-8'))

    def do_GET(self):
        parsed = urlparse(self.path)

        # 1. Endpoint Aksi Hapus Program dari Tombol di Browser
        if parsed.path == '/api/hapus':
            params = parse_qs(parsed.query)
            target = params.get('name', [None])[0] or params.get('id', [None])[0]

            if target:
                success = delete_program(target)
                sync_ke_html()
                print(f"[{time.strftime('%H:%M:%S')}] 🗑️ Tombol Hapus diklik dari browser! Berhasil menghapus program '{target}' dari Neon PostgreSQL.")
                self._send_json(200, {"success": success, "message": f"Program '{target}' dihapus"})
                return
            self._send_json(400, {"error": "Nama program tidak ditemukan"})
            return

        # 2. Endpoint Aksi Tambah Program dari Form di Browser
        elif parsed.path == '/api/tambah':
            params = parse_qs(parsed.query)
            name = params.get('name', [''])[0]
            level = params.get('level', ['SD'])[0]
            sessions = int(params.get('sessions', [8])[0])

            if name:
                new_id = add_program(name, level, sessions)
                sync_ke_html()
                print(f"[{time.strftime('%H:%M:%S')}] ➕ Program baru '{name}' ({level}) berhasil ditambahkan ke Neon PostgreSQL (ID: {new_id}).")
                self._send_json(200, {"success": True, "id": new_id})
                return

        elif parsed.path in ('/api/program/ubah', '/api/program/edit'):
            params = parse_qs(parsed.query)
            target = params.get('id', [None])[0] or params.get('name', [None])[0]
            name = params.get('name', [''])[0].strip()
            level = params.get('level', ['SD'])[0].strip()
            try:
                sessions = int(params.get('sessions', [8])[0])
            except (ValueError, TypeError):
                sessions = 8

            if target and name:
                try:
                    success = update_program(target, name, level, sessions)
                    sync_ke_html()
                    print(f"[{time.strftime('%H:%M:%S')}] ✏️ Program '{target}' berhasil diperbarui ke Neon PostgreSQL ({name}, {level}, {sessions}x).")
                    self._send_json(200, {"success": success, "message": f"Program '{name}' berhasil diperbarui"})
                except Exception as e:
                    self._send_json(500, {"success": False, "error": str(e)})
                return
            self._send_json(400, {"success": False, "error": "ID/Nama program dan nama baru wajib diisi"})
            return

        # 3. Endpoint CRUD Tutor untuk public/tutor.html
        elif parsed.path == '/api/tutor/list':
            try:
                tutors = get_tutors()
                programs = get_programs()
                self._send_json(200, {"success": True, "tutors": tutors, "programs": programs})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/program/list':
            try:
                programs = get_programs()
                self._send_json(200, {"success": True, "programs": programs})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/tutor/tambah':
            params = parse_qs(parsed.query)
            name = params.get('name', [''])[0].strip()
            specialty = params.get('specialty', [''])[0].strip()
            phone = params.get('phone', [''])[0].strip()
            status = params.get('status', ['Aktif'])[0].strip() or 'Aktif'

            if name and specialty:
                try:
                    new_id = add_tutor(name, specialty, phone, status=status)
                    sync_tutor_ke_html()
                    print(f"[{time.strftime('%H:%M:%S')}] ➕ Tutor baru '{name}' ({specialty}) berhasil ditambahkan ke Neon PostgreSQL (ID: {new_id}).")
                    self._send_json(200, {"success": True, "id": new_id})
                except Exception as e:
                    self._send_json(500, {"success": False, "error": str(e)})
                return
            self._send_json(400, {"success": False, "error": "Nama tutor dan mata pelajaran wajib diisi"})
            return

        elif parsed.path == '/api/tutor/hapus':
            params = parse_qs(parsed.query)
            target = params.get('id', [None])[0] or params.get('name', [None])[0]

            if target:
                try:
                    success = delete_tutor(target)
                    sync_tutor_ke_html()
                    print(f"[{time.strftime('%H:%M:%S')}] 🗑️ Tutor '{target}' dihapus dari Neon PostgreSQL.")
                    self._send_json(200, {"success": success, "message": f"Tutor '{target}' dihapus"})
                except Exception as e:
                    self._send_json(500, {"success": False, "error": str(e)})
                return
            self._send_json(400, {"success": False, "error": "ID atau nama tutor tidak ditemukan"})
            return

        elif parsed.path in ('/api/tutor/ubah', '/api/tutor/edit'):
            params = parse_qs(parsed.query)
            t_id = params.get('id', [None])[0]
            name = params.get('name', [''])[0].strip()
            specialty = params.get('specialty', [''])[0].strip()
            phone = params.get('phone', [''])[0].strip()
            status = params.get('status', ['Aktif'])[0].strip() or 'Aktif'

            if t_id and name and specialty:
                try:
                    success = update_tutor(int(t_id), name, specialty, phone, status=status)
                    sync_tutor_ke_html()
                    print(f"[{time.strftime('%H:%M:%S')}] ✏️ Tutor ID {t_id} ('{name}') berhasil diperbarui di Neon PostgreSQL.")
                    self._send_json(200, {"success": success, "message": f"Tutor '{name}' berhasil diperbarui"})
                except Exception as e:
                    self._send_json(500, {"success": False, "error": str(e)})
                return
            self._send_json(400, {"success": False, "error": "ID tutor, nama, dan bidang wajib diisi"})
            return

        # 4. Endpoint CRUD Ruang Belajar untuk public/ruang_belajar.html
        elif parsed.path == '/api/ruang/list':
            try:
                rooms = get_rooms()
                self._send_json(200, {"success": True, "rooms": rooms})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/ruang/tambah':
            params = parse_qs(parsed.query)
            name = params.get('name', [''])[0].strip()
            try:
                capacity = int(params.get('capacity', [5])[0])
            except (TypeError, ValueError):
                capacity = 5

            if name and capacity >= 1:
                try:
                    new_id = add_room(name, capacity)
                    sync_ruang_ke_html()
                    print(f"[{time.strftime('%H:%M:%S')}] ➕ Ruang '{name}' (kapasitas {capacity}) berhasil ditambahkan ke Neon PostgreSQL (ID: {new_id}).")
                    self._send_json(200, {"success": True, "id": new_id})
                except Exception as e:
                    self._send_json(500, {"success": False, "error": str(e)})
                return
            self._send_json(400, {"success": False, "error": "Nama ruang dan kapasitas valid wajib diisi"})
            return

        elif parsed.path == '/api/ruang/hapus':
            params = parse_qs(parsed.query)
            target = params.get('id', [None])[0] or params.get('name', [None])[0]

            if target:
                try:
                    success = delete_room(target)
                    sync_ruang_ke_html()
                    sync_jadwal_ke_html()
                    print(f"[{time.strftime('%H:%M:%S')}] 🗑️ Ruang '{target}' dihapus dari Neon PostgreSQL.")
                    self._send_json(200, {"success": success, "message": f"Ruang '{target}' dihapus"})
                except Exception as e:
                    self._send_json(500, {"success": False, "error": str(e)})
                return
            self._send_json(400, {"success": False, "error": "ID atau nama ruang tidak ditemukan"})
            return

        elif parsed.path == '/api/ruang/jadwal':
            params = parse_qs(parsed.query)
            room_id = params.get('room_id', [None])[0]
            if not room_id or not str(room_id).isdigit():
                self._send_json(400, {"success": False, "error": "room_id tidak valid"})
                return
            try:
                rooms = get_rooms()
                room_info = next((r for r in rooms if int(r["id"]) == int(room_id)), None)
                schedules = get_room_schedules(int(room_id))
                tutors = get_tutors()
                programs = get_programs()
                self._send_json(200, {
                    "success": True,
                    "room": room_info,
                    "schedules": schedules,
                    "tutors": tutors,
                    "programs": programs,
                })
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/ruang/jadwal/tambah':
            params = parse_qs(parsed.query)
            room_id = params.get('room_id', [None])[0]
            tutor_id = params.get('tutor_id', [None])[0]
            program_id = params.get('program_id', [None])[0]
            group_name = params.get('group_name', [None])[0]
            day = params.get('day', ['Senin'])[0].strip() or 'Senin'
            start_time = params.get('start_time', ['15:00'])[0].strip() or '15:00'
            end_time = params.get('end_time', ['16:30'])[0].strip() or '16:30'

            if not room_id or not str(room_id).isdigit():
                self._send_json(400, {"success": False, "error": "room_id wajib valid"})
                return
            try:
                sched_id = add_room_schedule(
                    int(room_id),
                    int(tutor_id) if tutor_id and str(tutor_id).isdigit() else None,
                    int(program_id) if program_id and str(program_id).isdigit() else None,
                    day,
                    start_time,
                    end_time,
                    group_name=group_name,
                )
                sync_jadwal_ke_html()
                self._send_json(200, {"success": True, "id": sched_id})
            except ValueError as e:
                self._send_json(409, {"success": False, "error": str(e)})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/ruang/jadwal/hapus':
            params = parse_qs(parsed.query)
            sched_id = params.get('id', [None])[0]
            if not sched_id or not str(sched_id).isdigit():
                self._send_json(400, {"success": False, "error": "id jadwal tidak valid"})
                return
            try:
                success = delete_room_schedule(int(sched_id))
                sync_jadwal_ke_html()
                self._send_json(200, {"success": success})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        # 5. Endpoint CRUD Jadwal Terpadu untuk public/jadwal.html
        elif parsed.path == '/api/jadwal/list':
            try:
                schedules = get_all_schedules()
                programs = get_programs()
                tutors = get_tutors()
                rooms = get_rooms()
                self._send_json(200, {
                    "success": True,
                    "schedules": schedules,
                    "programs": programs,
                    "tutors": tutors,
                    "rooms": rooms,
                })
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/jadwal/tambah':
            params = parse_qs(parsed.query)
            room_id = params.get('room_id', [None])[0]
            tutor_id = params.get('tutor_id', [None])[0]
            program_id = params.get('program_id', [None])[0]
            group_name = params.get('group_name', [None])[0]
            day = params.get('day', ['Senin'])[0].strip() or 'Senin'
            start_time = params.get('start_time', ['15:00'])[0].strip() or '15:00'
            end_time = params.get('end_time', ['16:30'])[0].strip() or '16:30'

            if not room_id or not str(room_id).isdigit() or not tutor_id or not str(tutor_id).isdigit():
                self._send_json(400, {"success": False, "error": "Ruang dan Tutor wajib dipilih"})
                return
            try:
                sched_id = add_schedule(
                    int(room_id),
                    int(tutor_id),
                    int(program_id) if program_id and str(program_id).isdigit() else None,
                    day,
                    start_time,
                    end_time,
                    group_name=group_name,
                )
                sync_jadwal_ke_html()
                self._send_json(200, {"success": True, "id": sched_id})
            except ValueError as e:
                self._send_json(409, {"success": False, "error": str(e)})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/jadwal/hapus':
            params = parse_qs(parsed.query)
            sched_id = params.get('id', [None])[0]
            if not sched_id or not str(sched_id).isdigit():
                self._send_json(400, {"success": False, "error": "id jadwal tidak valid"})
                return
            try:
                success = delete_schedule(int(sched_id))
                sync_jadwal_ke_html()
                self._send_json(200, {"success": success})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path in ('/api/jadwal/ubah', '/api/jadwal/edit'):
            params = parse_qs(parsed.query)
            sched_id = params.get('id', [None])[0]
            room_id = params.get('room_id', [None])[0]
            tutor_id = params.get('tutor_id', [None])[0]
            program_id = params.get('program_id', [None])[0]
            group_name = params.get('group_name', [None])[0]
            day = params.get('day', ['Senin'])[0].strip() or 'Senin'
            start_time = params.get('start_time', ['15:00'])[0].strip() or '15:00'
            end_time = params.get('end_time', ['16:30'])[0].strip() or '16:30'

            if not sched_id or not str(sched_id).isdigit():
                self._send_json(400, {"success": False, "error": "id jadwal tidak valid"})
                return
            if not room_id or not str(room_id).isdigit() or not tutor_id or not str(tutor_id).isdigit():
                self._send_json(400, {"success": False, "error": "Ruang dan Tutor wajib dipilih"})
                return
            try:
                success = update_schedule(
                    int(sched_id),
                    int(room_id),
                    int(tutor_id),
                    int(program_id) if program_id and str(program_id).isdigit() else None,
                    day,
                    start_time,
                    end_time,
                    group_name=group_name,
                )
                sync_jadwal_ke_html()
                print(f"[{time.strftime('%H:%M:%S')}] ✏️ Jadwal ID {sched_id} berhasil diperbarui di Neon PostgreSQL.")
                self._send_json(200, {"success": success, "message": f"Jadwal ID {sched_id} berhasil diperbarui"})
            except ValueError as e:
                self._send_json(409, {"success": False, "error": str(e)})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/jadwal/cek_bentrok':
            params = parse_qs(parsed.query)
            day = params.get('day', ['Selasa'])[0].strip() or 'Selasa'
            start_time = params.get('start_time', ['15:30'])[0].strip()
            end_time = params.get('end_time', ['17:00'])[0].strip()
            room_id = params.get('room_id', [None])[0]
            tutor_id = params.get('tutor_id', [None])[0]

            res = check_conflict(
                day,
                start_time,
                end_time,
                room_id=int(room_id) if room_id and str(room_id).isdigit() else None,
                tutor_id=int(tutor_id) if tutor_id and str(tutor_id).isdigit() else None,
            )
            self._send_json(200, {"success": True, **res})
            return

        # 6. Endpoint CRUD Pembayaran & Read Tagihan (pembayaran.html & tagihan.html)
        elif parsed.path == '/api/pembayaran/list':
            try:
                summary = get_billing_summary()
                try:
                    students = get_students()
                except Exception:
                    students = []
                self._send_json(200, {"success": True, **summary, "students": students})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/tagihan/list':
            params = parse_qs(parsed.query)
            periode = params.get('periode', [None])[0]
            try:
                programs = get_programs()
                if periode:
                    bills = get_bills_by_period(periode)
                    self._send_json(200, {"success": True, "bills": bills, "periode": periode, "programs": programs})
                else:
                    summary = get_billing_summary()
                    self._send_json(200, {"success": True, **summary, "programs": programs})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/tagihan/tarif/simpan':
            params = parse_qs(parsed.query)
            prog_id = params.get('program_id', [None])[0]
            price = params.get('price', [0])[0]
            try:
                amt = set_program_price(int(prog_id) if prog_id and str(prog_id).isdigit() else None, price)
                programs = get_programs()
                self._send_json(200, {"success": True, "price": amt, "programs": programs})
            except ValueError as e:
                self._send_json(400, {"success": False, "error": str(e)})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/tagihan/terbitkan':
            params = parse_qs(parsed.query)
            periode = params.get('periode', ['Oktober 2026'])[0].strip() or 'Oktober 2026'
            try:
                bills = publish_bills_for_period(periode)
                sync_tagihan_ke_html(periode)
                sync_pembayaran_ke_html()
                self._send_json(200, {"success": True, "bills": bills, "periode": periode})
            except ValueError as e:
                self._send_json(400, {"success": False, "error": str(e)})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/pembayaran/catat':
            params = parse_qs(parsed.query)
            bill_id = params.get('bill_id', [None])[0]
            amount = params.get('amount', [0])[0]
            method = params.get('method', ['Transfer Bank'])[0]
            if not bill_id or not str(bill_id).isdigit():
                self._send_json(400, {"success": False, "error": "Tagihan wajib dipilih"})
                return
            try:
                pay_id = add_payment(int(bill_id), amount, payment_method=method)
                sync_pembayaran_ke_html()
                sync_tagihan_ke_html()
                self._send_json(200, {"success": True, "id": pay_id})
            except ValueError as e:
                self._send_json(400, {"success": False, "error": str(e)})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/pembayaran/tambah_tagihan':
            params = parse_qs(parsed.query)
            student_id = params.get('student_id', [None])[0]
            student_name = params.get('student_name', [''])[0].strip()
            program_name = params.get('program_name', ['Bimbel'])[0].strip()
            amount = params.get('amount', [0])[0]
            due_date = params.get('due_date', [None])[0]
            try:
                resolved_sid = int(student_id) if student_id and str(student_id).isdigit() else None
                b_id = add_bill(student_name, program_name, amount, due_date=due_date, student_id=resolved_sid)
                sync_pembayaran_ke_html()
                sync_tagihan_ke_html()
                self._send_json(200, {"success": True, "id": b_id})
            except ValueError as e:
                self._send_json(400, {"success": False, "error": str(e)})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/pembayaran/hapus':
            params = parse_qs(parsed.query)
            bill_id = params.get('bill_id', [None])[0]
            if not bill_id or not str(bill_id).isdigit():
                self._send_json(400, {"success": False, "error": "bill_id tidak valid"})
                return
            try:
                action_type = delete_bill_payment(int(bill_id))
                sync_pembayaran_ke_html()
                sync_tagihan_ke_html()
                self._send_json(200, {"success": True, "action": action_type})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        # 7. Endpoint CRUD Siswa untuk public/siswa.html
        elif parsed.path == '/api/siswa/list':
            try:
                students = get_students()
                programs = get_programs()
                self._send_json(200, {"success": True, "students": students, "programs": programs})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/siswa/tambah':
            params = parse_qs(parsed.query)
            name = params.get('name', [''])[0].strip()
            level = params.get('level', ['SD'])[0].strip() or 'SD'
            guardian = params.get('guardian_name', ['-'])[0].strip() or '-'
            phone = params.get('phone', ['-'])[0].strip() or '-'
            gender = params.get('gender', ['L'])[0].strip() or 'L'
            status = params.get('status', ['Aktif'])[0].strip() or 'Aktif'
            nis = params.get('nis', [None])[0]
            program_id = params.get('program_id', [None])[0]
            registration_date = params.get('registration_date', [None])[0]

            if name:
                try:
                    new_id = add_student(
                        name,
                        level=level,
                        guardian_name=guardian,
                        phone=phone,
                        gender=gender,
                        nis=nis,
                        status=status,
                        program_id=program_id,
                        registration_date=registration_date,
                    )
                    try:
                        sync_siswa_ke_html()
                    except Exception:
                        pass
                    print(f"[{time.strftime('%H:%M:%S')}] ➕ Siswa baru '{name}' ({level}) berhasil ditambahkan ke Neon PostgreSQL (ID: {new_id}).")
                    self._send_json(200, {"success": True, "id": new_id})
                except ValueError as e:
                    self._send_json(400, {"success": False, "error": str(e)})
                except Exception as e:
                    self._send_json(500, {"success": False, "error": str(e)})
                return
            self._send_json(400, {"success": False, "error": "Nama siswa wajib diisi"})
            return

        elif parsed.path == '/api/siswa/ubah' or parsed.path == '/api/siswa/edit':
            params = parse_qs(parsed.query)
            s_id = params.get('id', [None])[0]
            name = params.get('name', [None])[0]
            level = params.get('level', [None])[0]
            guardian = params.get('guardian_name', [None])[0]
            phone = params.get('phone', [None])[0]
            status = params.get('status', [None])[0]
            gender = params.get('gender', [None])[0]
            nis = params.get('nis', [None])[0]
            program_id = params.get('program_id', [None])[0]
            registration_date = params.get('registration_date', [None])[0]

            if s_id and str(s_id).isdigit():
                try:
                    success = update_student(
                        int(s_id),
                        name=name,
                        level=level,
                        guardian_name=guardian,
                        phone=phone,
                        status=status,
                        gender=gender,
                        nis=nis,
                        program_id=program_id,
                        registration_date=registration_date,
                    )
                    try:
                        sync_siswa_ke_html()
                    except Exception:
                        pass
                    print(f"[{time.strftime('%H:%M:%S')}] ✏️ Siswa ID {s_id} berhasil diperbarui di Neon PostgreSQL.")
                    self._send_json(200, {"success": success, "message": f"Siswa ID {s_id} diperbarui"})
                except Exception as e:
                    self._send_json(500, {"success": False, "error": str(e)})
                return
            self._send_json(400, {"success": False, "error": "ID siswa valid wajib diisi"})
            return

        elif parsed.path == '/api/siswa/hapus':
            params = parse_qs(parsed.query)
            target = params.get('id', [None])[0] or params.get('name', [None])[0]

            if target:
                try:
                    success = delete_student(target)
                    for sync_fn in (sync_siswa_ke_html, sync_tagihan_ke_html, sync_pembayaran_ke_html):
                        try:
                            sync_fn()
                        except Exception:
                            pass
                    print(f"[{time.strftime('%H:%M:%S')}] 🗑️ Siswa '{target}' beserta tagihan & pembayarannya dihapus dari Neon PostgreSQL.")
                    self._send_json(200, {"success": success, "message": f"Siswa '{target}' dihapus"})
                except Exception as e:
                    self._send_json(500, {"success": False, "error": str(e)})
                return
            self._send_json(400, {"success": False, "error": "ID atau nama siswa tidak ditemukan"})
            return

        # 8. Endpoint CRUD Kelompok Belajar & Anggota (kelompok_belajar.html)
        elif parsed.path == '/api/kelompok/list':
            try:
                self._send_json(200, {
                    "success": True,
                    "groups": get_study_groups(),
                    "students": get_students(),
                    "programs": get_programs(),
                    "tutors": get_tutors(),
                    "rooms": get_rooms(),
                    "schedules": get_all_schedules(),
                })
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/kelompok/tambah':
            params = parse_qs(parsed.query)
            name = params.get('name', [''])[0].strip()
            program_id = params.get('program_id', [None])[0]
            tutor_id = params.get('tutor_id', [None])[0]
            room_id = params.get('room_id', [None])[0]
            try:
                new_id = add_study_group(
                    name,
                    int(program_id) if program_id and str(program_id).isdigit() else None,
                    int(tutor_id) if tutor_id and str(tutor_id).isdigit() else None,
                    int(room_id) if room_id and str(room_id).isdigit() else None,
                )
                self._send_json(200, {"success": True, "id": new_id})
            except ValueError as e:
                self._send_json(400, {"success": False, "error": str(e)})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/kelompok/hapus':
            params = parse_qs(parsed.query)
            group_id = params.get('id', [None])[0]
            if not group_id or not str(group_id).isdigit():
                self._send_json(400, {"success": False, "error": "id kelompok tidak valid"})
                return
            try:
                success = delete_study_group(int(group_id))
                sync_jadwal_ke_html()
                self._send_json(200, {"success": success})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/kelompok/anggota/tambah':
            params = parse_qs(parsed.query)
            group_id = params.get('group_id', [None])[0]
            student_id = params.get('student_id', [None])[0]
            is_inhal = str(params.get('is_inhal', ['false'])[0]).lower() in ('true', '1', 'yes')
            source_day = params.get('source_day', [None])[0]
            target_day = params.get('target_day', [None])[0]
            try:
                mid = add_study_group_member(
                    int(group_id) if group_id and str(group_id).isdigit() else None,
                    int(student_id) if student_id and str(student_id).isdigit() else None,
                    is_inhal=is_inhal,
                    source_day=source_day,
                    target_day=target_day,
                )
                self._send_json(200, {"success": True, "id": mid})
            except ValueError as e:
                self._send_json(400, {"success": False, "error": str(e)})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/kelompok/anggota/hapus':
            params = parse_qs(parsed.query)
            member_id = params.get('id', [None])[0]
            if not member_id or not str(member_id).isdigit():
                self._send_json(400, {"success": False, "error": "id anggota tidak valid"})
                return
            try:
                success = remove_study_group_member(int(member_id))
                self._send_json(200, {"success": success})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/dashboard/stats':
            try:
                stats = get_dashboard_student_stats()
                try:
                    stats.update(get_dashboard_billing_stats())
                except Exception:
                    pass
                self._send_json(200, {"success": True, "data": stats})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        elif parsed.path == '/api/dashboard/schedules':
            params = parse_qs(parsed.query)
            day_filter = params.get('day', [None])[0]
            try:
                payload = get_dashboard_schedules(day_name=day_filter)
                self._send_json(200, {"success": True, **payload})
            except Exception as e:
                self._send_json(500, {"success": False, "error": str(e)})
            return

        # 8. Default: sajikan file HTML/CSS/JS
        super().do_GET()

    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8') if content_length > 0 else ""
        if self.headers.get('Content-Type', '').startswith('application/json') and body:
            try:
                data = json.loads(body)
                from urllib.parse import urlencode
                query_str = urlencode({k: str(v) for k, v in data.items()})
                self.path = f"{self.path.split('?')[0]}?{query_str}"
            except Exception:
                pass
        elif body and '=' in body:
            self.path = f"{self.path.split('?')[0]}?{body}"
        return self.do_GET()

    def log_message(self, format, *args):
        # Meredam log HTTP default agar tampilan terminal tetap bersih
        return


def start_standby_mode(port=8000):
    """
    Menjalankan database.py dalam mode STANDBY / SIAGA.
    database.py akan terus aktif mendengarkan perintah dari browser (seperti tombol Hapus),
    sekaligus otomatis memperbarui data di Neon PostgreSQL!
    """
    # 1. Sinkronisasi awal ke HTML
    try:
        total = sync_ke_html()
        total_tutors = sync_tutor_ke_html()
        total_rooms = sync_ruang_ke_html()
        total_jadwal = sync_jadwal_ke_html()
        sync_dashboard_ke_html()
        total_bayar = sync_pembayaran_ke_html()
        sync_tagihan_ke_html()
        total_students = sync_siswa_ke_html()
        print(f"[{time.strftime('%H:%M:%S')}] ✓ Sinkronisasi awal sukses. Total: {total} program, {total_tutors} tutor, {total_rooms} ruang, {total_jadwal} jadwal, {total_students} siswa, {total_bayar} tagihan.")
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] ! Peringatan sinkronisasi awal: {e}")

    # 2. Jalankan listener standby di port 8000
    HTTPServer.allow_reuse_address = True
    try:
        server = HTTPServer(('0.0.0.0', port), StandbyHandler)
    except OSError:
        # Fallback jika port 8000 terpakai
        port = 8080
        server = HTTPServer(('0.0.0.0', port), StandbyHandler)

    print("\n" + "=" * 60)
    print("   [STANDBY MODE] DATABASE.PY AKTIF & SIAGA DI TERMINAL")
    print("=" * 60)
    print(f"✓ Status: STANDBY di port {port}")
    print(f"✓ Tombol Hapus di browser kini TERHUBUNG LANGSUNG ke Neon!")
    print(f"✓ Akses web: http://localhost:{port}/program.html")
    print("✓ Tekan [CTRL + C] di terminal jika ingin menghentikan standby.\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n✓ Mode standby dihentikan. database.py selesai.")
    finally:
        server.server_close()


# =============================================================================
# 5. RUNNER CLI INTERAKTIF (python database.py)
# =============================================================================
if __name__ == '__main__':
    args = sys.argv[1:]

    # OPSI 1: MODE STANDBY -> python database.py standby
    if len(args) >= 1 and args[0].lower() in ['standby', 'watch', 'monitor', 'live']:
        start_standby_mode(port=8000)

    # OPSI 2: Hapus data langsung lewat terminal -> python database.py hapus <nama/id>
    elif len(args) >= 2 and args[0].lower() in ['hapus', 'delete']:
        target = args[1]
        print(f"\nMenghapus program '{target}' dari database Neon...")
        if delete_program(target):
            print(f"✓ Berhasil menghapus program '{target}' dari database Neon.")
        else:
            print(f"! Program '{target}' tidak ditemukan di database.")
        print("\nMelakukan sinkronisasi ulang ke public/program.html...")
        total = sync_ke_html()
        print(f"✓ Selesai! public/program.html berhasil diperbarui (Total: {total} program).")

    # OPSI 3: Tambah data lewat terminal -> python database.py tambah "Nama" Jenjang Sesi
    elif len(args) >= 3 and args[0].lower() in ['tambah', 'add']:
        nama = args[1]
        jenjang = args[2]
        sesi = int(args[3]) if len(args) > 3 else 8
        print(f"\nMenambahkan program '{nama}' ({jenjang}, {sesi}x) ke database Neon...")
        new_id = add_program(nama, jenjang, sesi)
        print(f"✓ Sukses menambahkan program! ID baru: {new_id}")
        print("\nMelakukan sinkronisasi ke public/program.html...")
        total = sync_ke_html()
        print(f"✓ Selesai! public/program.html berhasil diperbarui (Total: {total} program).")

    # OPSI 4: Default (python database.py) -> Tes koneksi & Sync 1x
    else:
        print("=" * 60)
        print("   OPTIMATIKA - PENGELOLAAN DATABASE NEON & SYNC HTML")
        print("=" * 60)
        try:
            print("\n1. Menguji koneksi ke Neon PostgreSQL...")
            conn = create_new_connection()
            print("✓ Sukses terhubung ke database Neon PostgreSQL!")
            conn.close()

            print("\n2. Melakukan sinkronisasi data ke semua file HTML...")
            total = sync_ke_html()
            total_tutors = sync_tutor_ke_html()
            total_rooms = sync_ruang_ke_html()
            total_jadwal = sync_jadwal_ke_html()
            total_bayar = sync_pembayaran_ke_html()
            sync_tagihan_ke_html()
            print(f"✓ Sukses! program ({total}), tutor ({total_tutors}), ruang ({total_rooms}), jadwal ({total_jadwal}), tagihan/pembayaran ({total_bayar}) berhasil diperbarui.")

            print("\n3. Daftar Program Belajar Saat Ini:")
            programs = get_programs()
            print("   " + "-" * 52)
            print(f"   {'ID':<5} | {'NAMA PROGRAM':<22} | {'JENJANG':<8} | {'PERTEMUAN'}")
            print("   " + "-" * 52)
            for p in programs:
                print(f"   {p['id']:<5} | {p['name']:<22} | {p['level']:<8} | {p['sessions_per_month']}x / bulan")
            print("   " + "-" * 52)

            print("\n💡 Tips:")
            print(" • Agar tombol Hapus di browser AKTIF : python database.py standby")
            print(" • Tambah program lewat terminal     : python database.py tambah \"Nama Program\" Jenjang Pertemuan")
            print(" • Hapus program lewat terminal      : python database.py hapus \"Nama Program\"")
            print("=" * 60)

        except Exception as e:
            print(f"\n✗ Terjadi kendala: {e}")
