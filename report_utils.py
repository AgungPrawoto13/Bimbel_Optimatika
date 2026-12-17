"""
Utilitas pembuatan laporan Excel (.xlsx) dan CSV (.csv) untuk Bimbel Optimatika.
Mendukung openpyxl (dengan styling lengkap) serta fallback OOXML standar Python
sehingga export .xlsx tetap berjalan di berbagai lingkungan Python.
"""

import csv
from datetime import datetime, timezone, timedelta
import io
import re
from xml.sax.saxutils import escape as xml_escape
import zipfile


def _now_wib_str():
    """Mengembalikan timestamp saat ini dalam WIB."""
    now_wib = datetime.now(timezone(timedelta(hours=7)))
    return now_wib.strftime("%d/%m/%Y %H:%M WIB")


def _safe_sheet_title(title):
    """Membersihkan nama sheet Excel agar valid (maks 31 karakter, tanpa karakter terlarang)."""
    cleaned = re.sub(r'[\[\]\*\?/\\:]', '-', str(title or 'Laporan')).strip()
    return (cleaned or 'Laporan')[:31]


def _col_letter(idx_1_based):
    """Mengonversi indeks kolom 1-based menjadi huruf kolom Excel (1 -> A, 27 -> AA)."""
    res = ""
    n = idx_1_based
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


def _to_csv_bytes(headers, rows):
    """Mengonversi header dan baris data menjadi bytes CSV ber-BOM (utf-8-sig)."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    for r in rows:
        writer.writerow(["" if v is None else v for v in r])
    return buf.getvalue().encode("utf-8-sig")


def _build_xlsx_with_openpyxl(sheets):
    """Membangun workbook Excel (.xlsx) terformat menggunakan openpyxl."""
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    # Hapus sheet default setelah sheet pertama dibuat
    default_ws = wb.active

    navy_fill = PatternFill(start_color="131F38", end_color="131F38", fill_type="solid")
    sub_fill = PatternFill(start_color="EFF6FF", end_color="EFF6FF", fill_type="solid")
    zebra_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
    total_fill = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")

    title_font = Font(name="Calibri", size=14, bold=True, color="131F38")
    meta_font = Font(name="Calibri", size=10, italic=True, color="475569")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    body_font = Font(name="Calibri", size=10.5, color="121826")
    total_font = Font(name="Calibri", size=11, bold=True, color="131F38")

    thin_side = Side(border_style="thin", color="CBD5E1")
    border_cell = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    for sheet_spec in sheets:
        ws = wb.create_sheet(title=_safe_sheet_title(sheet_spec["name"]))
        headers = sheet_spec["headers"]
        rows = sheet_spec["rows"]
        title = sheet_spec.get("title") or sheet_spec["name"]
        subtitle = sheet_spec.get("subtitle") or ""
        currency_cols = set(sheet_spec.get("currency_cols") or [])
        summary_row = sheet_spec.get("summary_row")

        num_cols = max(len(headers), 1)
        last_col = get_column_letter(num_cols)

        # Baris 1: Judul Laporan
        ws.merge_cells(f"A1:{last_col}1")
        ws["A1"] = title
        ws["A1"].font = title_font
        ws["A1"].alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[1].height = 26

        # Baris 2: Subjudul & Tanggal Cetak
        ws.merge_cells(f"A2:{last_col}2")
        meta_parts = [p for p in [subtitle, f"Dicetak: {_now_wib_str()}", f"Total data: {len(rows)}"] if p]
        ws["A2"] = " | ".join(meta_parts)
        ws["A2"].font = meta_font
        ws["A2"].fill = sub_fill
        ws["A2"].alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[2].height = 20

        # Baris 4: Header Tabel
        header_row_idx = 4
        ws.row_dimensions[header_row_idx].height = 24
        for col_idx, h in enumerate(headers, start=1):
            cell = ws.cell(row=header_row_idx, column=col_idx, value=str(h))
            cell.font = header_font
            cell.fill = navy_fill
            cell.border = border_cell
            cell.alignment = Alignment(
                horizontal="right" if (col_idx - 1) in currency_cols else "center",
                vertical="center",
                wrap_text=True,
            )

        # Baris Data
        cur_row = header_row_idx + 1
        for r_idx, row_vals in enumerate(rows):
            ws.row_dimensions[cur_row].height = 20
            use_zebra = (r_idx % 2 == 1)
            for col_idx, val in enumerate(row_vals, start=1):
                c0 = col_idx - 1
                cell = ws.cell(row=cur_row, column=col_idx, value=val)
                cell.font = body_font
                cell.border = border_cell
                if use_zebra:
                    cell.fill = zebra_fill
                if c0 in currency_cols and isinstance(val, (int, float)):
                    cell.number_format = '"Rp "#,##0'
                    cell.alignment = Alignment(horizontal="right", vertical="center")
                elif c0 == 0 and isinstance(val, int):
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                else:
                    cell.alignment = Alignment(horizontal="left", vertical="center")
            cur_row += 1

        # Baris Ringkasan / Total (opsional)
        if summary_row:
            ws.row_dimensions[cur_row].height = 22
            for col_idx, val in enumerate(summary_row, start=1):
                c0 = col_idx - 1
                cell = ws.cell(row=cur_row, column=col_idx, value=val)
                cell.font = total_font
                cell.fill = total_fill
                cell.border = border_cell
                if c0 in currency_cols and isinstance(val, (int, float)):
                    cell.number_format = '"Rp "#,##0'
                    cell.alignment = Alignment(horizontal="right", vertical="center")
                else:
                    cell.alignment = Alignment(horizontal="left", vertical="center")

        # Freeze header & auto-width kolom
        ws.freeze_panes = f"A{header_row_idx + 1}"
        for col_idx in range(1, num_cols + 1):
            col_ltr = get_column_letter(col_idx)
            max_len = len(str(headers[col_idx - 1]))
            for row_vals in rows:
                if col_idx - 1 < len(row_vals):
                    val_str = str(row_vals[col_idx - 1] if row_vals[col_idx - 1] is not None else "")
                    if (col_idx - 1) in currency_cols and isinstance(row_vals[col_idx - 1], (int, float)):
                        val_str = f"Rp {int(row_vals[col_idx - 1]):,}"
                    max_len = max(max_len, len(val_str))
            if summary_row and col_idx - 1 < len(summary_row) and summary_row[col_idx - 1] is not None:
                s_str = str(summary_row[col_idx - 1])
                if (col_idx - 1) in currency_cols and isinstance(summary_row[col_idx - 1], (int, float)):
                    s_str = f"Rp {int(summary_row[col_idx - 1]):,}"
                max_len = max(max_len, len(s_str))
            ws.column_dimensions[col_ltr].width = min(max(max_len + 4, 10), 48)

    if default_ws in wb.worksheets and len(wb.worksheets) > 1:
        wb.remove(default_ws)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def _build_xlsx_minimal_ooxml(sheets):
    """Fallback pembuat file .xlsx standar OOXML murni memakai library bawaan Python (zipfile)."""
    shared_strings = []
    shared_map = {}

    def intern_str(val):
        s = "" if val is None else str(val)
        if s not in shared_map:
            shared_map[s] = len(shared_strings)
            shared_strings.append(s)
        return shared_map[s]

    sheet_xml_blobs = []
    workbook_sheets_xml = []
    rel_sheets_xml = []
    override_sheets_xml = []

    for idx, sheet_spec in enumerate(sheets, start=1):
        sname = _safe_sheet_title(sheet_spec["name"])
        headers = sheet_spec["headers"]
        rows = sheet_spec["rows"]
        title = sheet_spec.get("title") or sname
        subtitle = sheet_spec.get("subtitle") or ""
        summary_row = sheet_spec.get("summary_row")
        currency_cols = set(sheet_spec.get("currency_cols") or [])

        num_cols = max(len(headers), 1)
        col_widths = []
        for c_idx in range(num_cols):
            w = len(str(headers[c_idx]))
            for rv in rows:
                if c_idx < len(rv) and rv[c_idx] is not None:
                    w = max(w, len(str(rv[c_idx])))
            col_widths.append(min(max(w + 4, 10), 48))

        cols_xml = "".join(
            f'<col min="{c_i}" max="{c_i}" width="{w}" customWidth="1"/>'
            for c_i, w in enumerate(col_widths, start=1)
        )

        row_entries = []

        def make_row(r_num, values, style_id=0, is_currency_aware=False):
            cells = []
            for c_i, val in enumerate(values, start=1):
                ref = f"{_col_letter(c_i)}{r_num}"
                if isinstance(val, (int, float)) and not isinstance(val, bool):
                    st_attr = f' s="{style_id}"' if style_id else ""
                    cells.append(f'<c r="{ref}"{st_attr}><v>{val}</v></c>')
                else:
                    s_idx = intern_str(val)
                    st_attr = f' s="{style_id}"' if style_id else ""
                    cells.append(f'<c r="{ref}" t="s"{st_attr}><v>{s_idx}</v></c>')
            return f'<row r="{r_num}">{"".join(cells)}</row>'

        row_entries.append(make_row(1, [title], style_id=1))
        meta_parts = [p for p in [subtitle, f"Dicetak: {_now_wib_str()}", f"Total data: {len(rows)}"] if p]
        row_entries.append(make_row(2, [" | ".join(meta_parts)], style_id=0))
        row_entries.append(make_row(4, [str(h) for h in headers], style_id=1))

        cur_r = 5
        for rv in rows:
            row_entries.append(make_row(cur_r, rv, style_id=0, is_currency_aware=True))
            cur_r += 1
        if summary_row:
            row_entries.append(make_row(cur_r, summary_row, style_id=1))

        sheet_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<cols>{cols_xml}</cols>'
            f'<sheetData>{"".join(row_entries)}</sheetData>'
            '</worksheet>'
        )
        sheet_xml_blobs.append((f"xl/worksheets/sheet{idx}.xml", sheet_xml.encode("utf-8")))
        workbook_sheets_xml.append(
            f'<sheet name="{xml_escape(sname)}" sheetId="{idx}" r:id="rId{idx}"/>'
        )
        rel_sheets_xml.append(
            f'<Relationship Id="rId{idx}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{idx}.xml"/>'
        )
        override_sheets_xml.append(
            f'<Override PartName="/xl/worksheets/sheet{idx}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )

    n_sheets = len(sheets)
    rel_styles_id = n_sheets + 1
    rel_sst_id = n_sheets + 2

    sst_items = "".join(
        f'<si><t xml:space="preserve">{xml_escape(s)}</t></si>'
        for s in shared_strings
    )
    sst_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        f'count="{len(shared_strings)}" uniqueCount="{len(shared_strings)}">{sst_items}</sst>'
    )

    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="2">'
        '<font><sz val="11"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
        '</fonts>'
        '<fills count="3">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FF131F38"/></patternFill></fill>'
        '</fills>'
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="2">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
        '</cellXfs>'
        '</styleSheet>'
    )

    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets>{"".join(workbook_sheets_xml)}</sheets>'
        '</workbook>'
    )

    workbook_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'{"".join(rel_sheets_xml)}'
        f'<Relationship Id="rId{rel_styles_id}" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        f'<Relationship Id="rId{rel_sst_id}" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/>'
        '</Relationships>'
    )

    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        '</Relationships>'
    )

    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        f'{"".join(override_sheets_xml)}'
        '<Override PartName="/xl/styles.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '<Override PartName="/xl/sharedStrings.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>'
        '</Types>'
    )

    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml.encode("utf-8"))
        zf.writestr("_rels/.rels", root_rels_xml.encode("utf-8"))
        zf.writestr("xl/workbook.xml", workbook_xml.encode("utf-8"))
        zf.writestr("xl/_rels/workbook.xml.rels", workbook_rels_xml.encode("utf-8"))
        zf.writestr("xl/styles.xml", styles_xml.encode("utf-8"))
        zf.writestr("xl/sharedStrings.xml", sst_xml.encode("utf-8"))
        for path, blob in sheet_xml_blobs:
            zf.writestr(path, blob)
    return out.getvalue()


def generate_excel_bytes(sheets):
    """Menghasilkan bytes file .xlsx dari daftar definisi sheet."""
    try:
        return _build_xlsx_with_openpyxl(sheets)
    except ImportError:
        return _build_xlsx_minimal_ooxml(sheets)


# =============================================================================
# PEMBENTUK DATASET LAPORAN (TAGIHAN, SISWA, TUTOR, JADWAL)
# =============================================================================

def build_bills_sheet(bills, title_period="Semua Periode"):
    """Menyiapkan spesifikasi sheet laporan tagihan & pembayaran siswa."""
    headers = [
        "No",
        "No. Tagihan",
        "Nama Siswa",
        "Orang Tua / Wali",
        "No. Telepon",
        "Program",
        "Jenjang",
        "Periode",
        "Jatuh Tempo",
        "Nominal Tagihan (Rp)",
        "Sudah Dibayar (Rp)",
        "Sisa Tagihan (Rp)",
        "Status",
        "No. Kwitansi",
    ]
    rows = []
    tot_tagihan = 0
    tot_dibayar = 0
    tot_sisa = 0
    for idx, b in enumerate(bills or [], start=1):
        amt = int(round(float(b.get("total_amount") or b.get("amount") or 0)))
        paid = int(round(float(b.get("paid_amount") or 0)))
        rem = int(round(float(b.get("remaining_amount") if b.get("remaining_amount") is not None else max(0, amt - paid))))
        tot_tagihan += amt
        tot_dibayar += paid
        tot_sisa += rem
        rows.append([
            idx,
            str(b.get("invoice_no") or "-"),
            str(b.get("student_name") or "-"),
            str(b.get("guardian_name") or "-"),
            str(b.get("phone") or "-"),
            str(b.get("program_name") or "-"),
            str(b.get("program_level") or "-"),
            str(b.get("period") or "-"),
            str(b.get("due_date_str") or b.get("due_date") or "-"),
            amt,
            paid,
            rem,
            str(b.get("status") or ("Lunas" if b.get("is_lunas") else "Belum lunas")),
            str(b.get("receipt_no") or "-"),
        ])

    summary_row = [
        "",
        "TOTAL",
        f"{len(rows)} tagihan",
        "",
        "",
        "",
        "",
        "",
        "",
        tot_tagihan,
        tot_dibayar,
        tot_sisa,
        "",
        "",
    ] if rows else None

    return {
        "name": "Tagihan Siswa",
        "title": "LAPORAN TAGIHAN & PEMBAYARAN SPP SISWA - BIMBEL OPTIMATIKA",
        "subtitle": f"Periode: {title_period}",
        "headers": headers,
        "rows": rows,
        "currency_cols": [9, 10, 11],
        "summary_row": summary_row,
    }


def build_students_sheet(students, study_groups=None, subtitle="Seluruh Data Siswa"):
    """Menyiapkan spesifikasi sheet laporan data siswa."""
    group_map = {}
    for g in (study_groups or []):
        gname = str(g.get("name") or "-")
        for m in (g.get("members") or []):
            sid = m.get("student_id")
            if sid is not None:
                group_map[sid] = gname

    headers = [
        "No",
        "NIS",
        "Nama Siswa",
        "JK",
        "Jenjang",
        "Program Belajar",
        "Kelompok Belajar",
        "Nama Orang Tua / Wali",
        "No. Telepon Wali",
        "Tanggal Daftar",
        "Status",
    ]
    rows = []
    for idx, s in enumerate(students or [], start=1):
        sid = s.get("id")
        rows.append([
            idx,
            str(s.get("nis") or "-"),
            str(s.get("name") or "-"),
            str(s.get("gender") or "-"),
            str(s.get("level") or "-"),
            str(s.get("program_name") or "Belum terdaftar"),
            group_map.get(sid, "-"),
            str(s.get("guardian_name") or "-"),
            str(s.get("phone") or "-"),
            str(s.get("registration_date") or "-"),
            str(s.get("status") or "Aktif"),
        ])

    return {
        "name": "Data Siswa",
        "title": "LAPORAN DATA SISWA & ORANG TUA/WALI - BIMBEL OPTIMATIKA",
        "subtitle": subtitle or "Seluruh Data Siswa",
        "headers": headers,
        "rows": rows,
        "currency_cols": [],
        "summary_row": None,
    }


def build_tutors_sheet(tutors, schedules=None, subtitle="Seluruh Data Tutor"):
    """Menyiapkan spesifikasi sheet laporan data tutor beserta ringkasan jadwal mengajar."""
    sched_by_tutor = {}
    for sc in (schedules or []):
        tid = sc.get("tutor_id")
        if tid is not None:
            sched_by_tutor.setdefault(tid, []).append(
                f"{sc.get('day')} {sc.get('start_time')}-{sc.get('end_time')} ({sc.get('program_name')} · {sc.get('room_name')})"
            )

    headers = [
        "No",
        "Nama Tutor",
        "Bidang / Mata Pelajaran",
        "No. Telepon",
        "Email",
        "Status",
        "Jumlah Jadwal",
        "Daftar Jadwal Mengajar",
    ]
    rows = []
    for idx, t in enumerate(tutors or [], start=1):
        tid = t.get("id")
        t_scheds = sched_by_tutor.get(tid, [])
        rows.append([
            idx,
            str(t.get("name") or "-"),
            str(t.get("specialty") or "-"),
            str(t.get("phone") or "-"),
            str(t.get("email") or "-"),
            str(t.get("status") or "Aktif"),
            len(t_scheds),
            "; ".join(t_scheds) if t_scheds else "-",
        ])

    return {
        "name": "Data Tutor",
        "title": "LAPORAN DATA TUTOR PENGAJAR - BIMBEL OPTIMATIKA",
        "subtitle": subtitle or "Seluruh Data Tutor",
        "headers": headers,
        "rows": rows,
        "currency_cols": [],
        "summary_row": None,
    }


def build_schedules_sheet(schedules, subtitle="Jadwal Belajar Reguler"):
    """Menyiapkan spesifikasi sheet laporan jadwal reguler."""
    headers = [
        "No",
        "Hari",
        "Jam Mulai",
        "Jam Selesai",
        "Kelompok",
        "Program",
        "Jenjang",
        "Tutor",
        "Ruang Belajar",
    ]
    rows = []
    for idx, sc in enumerate(schedules or [], start=1):
        rows.append([
            idx,
            str(sc.get("day") or "-"),
            str(sc.get("start_time") or "-"),
            str(sc.get("end_time") or "-"),
            str(sc.get("group_name") or sc.get("program_name") or "-"),
            str(sc.get("program_name") or "-"),
            str(sc.get("program_level") or "-"),
            str(sc.get("tutor_name") or "-"),
            str(sc.get("room_name") or "-"),
        ])

    return {
        "name": "Jadwal Reguler",
        "title": "LAPORAN JADWAL BELAJAR REGULER - BIMBEL OPTIMATIKA",
        "subtitle": subtitle or "Jadwal Belajar Reguler",
        "headers": headers,
        "rows": rows,
        "currency_cols": [],
        "summary_row": None,
    }


def build_inhal_sheet(inhal_schedules, subtitle="Jadwal Pengganti (Siswa Berhalangan / Inhal)"):
    """Menyiapkan spesifikasi sheet laporan jadwal pengganti siswa berhalangan."""
    headers = [
        "No",
        "Nama Siswa",
        "Jenjang",
        "Program / Materi",
        "Mode",
        "Hari Berhalangan",
        "Tgl Berhalangan",
        "Alasan",
        "Hari Pengganti",
        "Tgl Pengganti",
        "Jam Mulai",
        "Jam Selesai",
        "Ruang Belajar",
        "Tutor",
        "Kelompok Tujuan",
        "Status",
        "Catatan",
    ]
    rows = []
    for idx, ih in enumerate(inhal_schedules or [], start=1):
        rows.append([
            idx,
            str(ih.get("student_name") or "-"),
            str(ih.get("student_level") or "-"),
            str(ih.get("program_name") or "-"),
            str(ih.get("mode") or "Jadwal Baru"),
            str(ih.get("absent_day") or "-"),
            str(ih.get("absent_date_str") or "-"),
            str(ih.get("reason") or "-"),
            str(ih.get("replacement_day") or "-"),
            str(ih.get("replacement_date_str") or "-"),
            str(ih.get("start_time") or "-"),
            str(ih.get("end_time") or "-"),
            str(ih.get("room_name") or "-"),
            str(ih.get("tutor_name") or "-"),
            str(ih.get("target_group_name") or "-"),
            str(ih.get("status") or "Terjadwal"),
            str(ih.get("notes") or "-"),
        ])

    return {
        "name": "Jadwal Pengganti",
        "title": "LAPORAN JADWAL PENGGANTI (INHAL) - BIMBEL OPTIMATIKA",
        "subtitle": subtitle or "Jadwal Pengganti (Siswa Berhalangan)",
        "headers": headers,
        "rows": rows,
        "currency_cols": [],
        "summary_row": None,
    }


def export_bills_excel(bills, title_period="Semua Periode"):
    return generate_excel_bytes([build_bills_sheet(bills, title_period=title_period)])


def export_bills_csv(bills):
    spec = build_bills_sheet(bills)
    return _to_csv_bytes(spec["headers"], spec["rows"])


def export_students_excel(students, study_groups=None, subtitle="Seluruh Data Siswa"):
    return generate_excel_bytes([build_students_sheet(students, study_groups=study_groups, subtitle=subtitle)])


def export_students_csv(students, study_groups=None):
    spec = build_students_sheet(students, study_groups=study_groups)
    return _to_csv_bytes(spec["headers"], spec["rows"])


def export_tutors_excel(tutors, schedules=None, subtitle="Seluruh Data Tutor"):
    return generate_excel_bytes([build_tutors_sheet(tutors, schedules=schedules, subtitle=subtitle)])


def export_tutors_csv(tutors, schedules=None):
    spec = build_tutors_sheet(tutors, schedules=schedules)
    return _to_csv_bytes(spec["headers"], spec["rows"])


def export_schedules_excel(schedules, inhal_schedules=None, subtitle="Jadwal Belajar"):
    sheets = [build_schedules_sheet(schedules, subtitle=subtitle)]
    if inhal_schedules is not None:
        sheets.append(build_inhal_sheet(inhal_schedules))
    return generate_excel_bytes(sheets)


def export_schedules_csv(schedules):
    spec = build_schedules_sheet(schedules)
    return _to_csv_bytes(spec["headers"], spec["rows"])


def export_inhal_excel(inhal_schedules, subtitle="Jadwal Pengganti (Inhal)"):
    return generate_excel_bytes([build_inhal_sheet(inhal_schedules, subtitle=subtitle)])


def export_inhal_csv(inhal_schedules):
    spec = build_inhal_sheet(inhal_schedules)
    return _to_csv_bytes(spec["headers"], spec["rows"])


def export_all_reports_excel(students, tutors, schedules, inhal_schedules, bills, study_groups=None):
    """Menghasilkan workbook Excel lengkap berisi seluruh laporan Bimbel Optimatika (5 sheet)."""
    sheets = [
        build_bills_sheet(bills, title_period="Semua Periode"),
        build_students_sheet(students, study_groups=study_groups, subtitle="Seluruh Data Siswa"),
        build_tutors_sheet(tutors, schedules=schedules, subtitle="Seluruh Data Tutor"),
        build_schedules_sheet(schedules, subtitle="Seluruh Jadwal Reguler"),
        build_inhal_sheet(inhal_schedules, subtitle="Seluruh Jadwal Pengganti (Inhal)"),
    ]
    return generate_excel_bytes(sheets)
