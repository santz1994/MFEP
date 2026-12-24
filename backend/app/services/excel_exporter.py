from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.data.preset_kafe import PARAMETER_RUBRIC
from app.schemas.mfep_schema import (
    MfepCalculationRequest,
    MfepCalculationResponse,
    SubcriterionSchema,
)


def export_mfep_to_xlsx(
    payload: MfepCalculationRequest,
    calculation: MfepCalculationResponse,
) -> BytesIO:
    """Menghasilkan file Excel (.xlsx) hasil perhitungan MFEP murni."""
    wb = Workbook()

    # Warna & gaya konsisten dengan SPK_MFEP_Kafe_Purwakarta.xlsx
    navy_fill = PatternFill("solid", fgColor="1B365D")
    teal_fill = PatternFill("solid", fgColor="335C67")
    soft_blue_fill = PatternFill("solid", fgColor="EEF4FA")
    summary_fill = PatternFill("solid", fgColor="E8EEF5")
    winner_fill = PatternFill("solid", fgColor="E6F4EA")
    zebra_fill = PatternFill("solid", fgColor="F7F9FC")
    cream_fill = PatternFill("solid", fgColor="FFF9E6")

    title_font = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
    subtitle_font = Font(name="Calibri", size=10, italic=True, color="E2E8F0")
    section_font = Font(name="Calibri", size=11, bold=True, color="1B365D")
    header_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    bold_font = Font(name="Calibri", size=10, bold=True, color="1E293B")
    regular_font = Font(name="Calibri", size=10, color="1E293B")

    thin_side = Side(style="thin", color="CBD5E1")
    border_all = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    align_center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    align_left = Alignment(horizontal="left", vertical="center", wrap_text=True)
    align_right = Alignment(horizontal="right", vertical="center")

    # =========================================================================
    # SHEET 1: Perhitungan MFEP
    # =========================================================================
    ws1 = wb.active
    ws1.title = "Perhitungan MFEP"

    n_criteria = len(payload.criteria)
    total_cols = 2 + (n_criteria * 2) + 3  # Kode, Nama, (E, WE)*m, TWE, Rank, Status
    last_col_letter = get_column_letter(total_cols)

    ws1.merge_cells(f"A1:{last_col_letter}1")
    ws1["A1"] = "HASIL PERHITUNGAN SPK — METODE MFEP (MULTI-FACTOR EVALUATION PROCESS)"
    ws1["A1"].font = title_font
    ws1["A1"].fill = navy_fill
    ws1["A1"].alignment = align_center
    ws1.row_dimensions[1].height = 28

    ws1.merge_cells(f"A2:{last_col_letter}2")
    ws1["A2"] = "Rumus MFEP Murni: E = Rata-rata Subkriteria (1–5)  |  WE = W × E  |  TWE = Σ(W × E)"
    ws1["A2"].font = subtitle_font
    ws1["A2"].fill = navy_fill
    ws1["A2"].alignment = align_center
    ws1.row_dimensions[2].height = 20

    # Bagian 1: Bobot Kriteria
    ws1["A4"] = "1. BOBOT KRITERIA UTAMA (W) — TOTAL BOBOT = 1.00"
    ws1["A4"].font = section_font

    weight_headers = ["Kode", "Kriteria Utama", "Jumlah Subkriteria", "Bobot (W)", "Persentase"]
    for col_idx, text in enumerate(weight_headers, start=1):
        cell = ws1.cell(row=5, column=col_idx, value=text)
        cell.font = header_font
        cell.fill = teal_fill
        cell.alignment = align_center
        cell.border = border_all

    row_idx = 6
    total_sub = 0
    for c in payload.criteria:
        sub_count = len(c.subcriterion_codes())
        total_sub += sub_count
        vals = [c.code, c.name, sub_count, c.weight, c.weight]
        for col_idx, val in enumerate(vals, start=1):
            cell = ws1.cell(row=row_idx, column=col_idx, value=val)
            cell.font = regular_font
            cell.border = border_all
            if col_idx == 2:
                cell.alignment = align_left
            elif col_idx == 4:
                cell.number_format = "0.00"
                cell.fill = soft_blue_fill
                cell.alignment = align_center
            elif col_idx == 5:
                cell.number_format = "0.0%"
                cell.alignment = align_center
            else:
                cell.alignment = align_center
        row_idx += 1

    # Baris Total Bobot
    ws1.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=2)
    ws1.cell(row=row_idx, column=1, value="Total (ΣW = 1.00)").alignment = align_center
    ws1.cell(row=row_idx, column=3, value=total_sub).alignment = align_center
    w_total_cell = ws1.cell(row=row_idx, column=4, value=calculation.total_weight)
    w_total_cell.number_format = "0.00"
    w_total_cell.alignment = align_center
    pct_total_cell = ws1.cell(row=row_idx, column=5, value=calculation.total_weight)
    pct_total_cell.number_format = "0.0%"
    pct_total_cell.alignment = align_center
    for col_idx in range(1, 6):
        cell = ws1.cell(row=row_idx, column=col_idx)
        cell.font = bold_font
        cell.fill = summary_fill
        cell.border = border_all

    # Bagian 2: Matriks E, WE, TWE, Rank, Status
    matrix_start = row_idx + 2
    ws1.cell(
        row=matrix_start,
        column=1,
        value="2. MATRIKS EVALUASI FAKTOR (E), WEIGHTED EVALUATION (WE), TWE, DAN PERINGKAT",
    ).font = section_font

    weight_row = matrix_start + 1
    header_row_1 = matrix_start + 2
    header_row_2 = matrix_start + 3

    ws1.merge_cells(start_row=weight_row, start_column=1, end_row=weight_row, end_column=2)
    ws1.cell(row=weight_row, column=1, value="Bobot Kriteria (W)").font = bold_font
    ws1.cell(row=weight_row, column=1).fill = summary_fill
    ws1.cell(row=weight_row, column=1).alignment = align_center
    ws1.cell(row=weight_row, column=1).border = border_all
    ws1.cell(row=weight_row, column=2).border = border_all

    ws1.merge_cells(start_row=header_row_1, start_column=1, end_row=header_row_2, end_column=1)
    ws1.cell(row=header_row_1, column=1, value="Kode")
    ws1.merge_cells(start_row=header_row_1, start_column=2, end_row=header_row_2, end_column=2)
    ws1.cell(row=header_row_1, column=2, value="Alternatif")

    col_cursor = 3
    for c in payload.criteria:
        ws1.merge_cells(
            start_row=weight_row,
            start_column=col_cursor,
            end_row=weight_row,
            end_column=col_cursor + 1,
        )
        w_cell = ws1.cell(row=weight_row, column=col_cursor, value=c.weight)
        w_cell.number_format = "0.00"
        w_cell.font = bold_font
        w_cell.fill = soft_blue_fill
        w_cell.alignment = align_center
        w_cell.border = border_all
        ws1.cell(row=weight_row, column=col_cursor + 1).border = border_all

        ws1.merge_cells(
            start_row=header_row_1,
            start_column=col_cursor,
            end_row=header_row_1,
            end_column=col_cursor + 1,
        )
        ws1.cell(row=header_row_1, column=col_cursor, value=f"{c.code}: {c.name}")
        ws1.cell(row=header_row_2, column=col_cursor, value="E")
        ws1.cell(row=header_row_2, column=col_cursor + 1, value="WE")
        col_cursor += 2

    twe_col = col_cursor
    rank_col = col_cursor + 1
    status_col = col_cursor + 2

    ws1.merge_cells(
        start_row=weight_row,
        start_column=twe_col,
        end_row=weight_row,
        end_column=status_col,
    )
    tw_cell = ws1.cell(row=weight_row, column=twe_col, value=f"Total W = {calculation.total_weight:.2f}")
    tw_cell.font = bold_font
    tw_cell.fill = summary_fill
    tw_cell.alignment = align_center
    for c_i in range(twe_col, status_col + 1):
        ws1.cell(row=weight_row, column=c_i).border = border_all

    for col_idx, label in [(twe_col, "TWE"), (rank_col, "Rank"), (status_col, "Status")]:
        ws1.merge_cells(
            start_row=header_row_1,
            start_column=col_idx,
            end_row=header_row_2,
            end_column=col_idx,
        )
        ws1.cell(row=header_row_1, column=col_idx, value=label)

    for r in (header_row_1, header_row_2):
        for c_i in range(1, total_cols + 1):
            cell = ws1.cell(row=r, column=c_i)
            cell.font = header_font
            cell.fill = navy_fill
            cell.alignment = align_center
            cell.border = border_all

    # Baris hasil alternatif (diurutkan sesuai ranking)
    data_row = header_row_2 + 1
    for idx, res in enumerate(calculation.results):
        is_winner = res.rank == 1
        row_fill = winner_fill if is_winner else (zebra_fill if idx % 2 == 1 else None)

        ws1.cell(row=data_row, column=1, value=res.code).alignment = align_center
        ws1.cell(row=data_row, column=2, value=res.name).alignment = align_left

        col_cursor = 3
        for c in payload.criteria:
            e_cell = ws1.cell(row=data_row, column=col_cursor, value=res.factor_evaluation[c.code])
            e_cell.number_format = "0.00"
            e_cell.alignment = align_right

            we_cell = ws1.cell(row=data_row, column=col_cursor + 1, value=res.weighted_evaluation[c.code])
            we_cell.number_format = "0.0000"
            we_cell.alignment = align_right
            col_cursor += 2

        twe_cell = ws1.cell(row=data_row, column=twe_col, value=res.twe)
        twe_cell.number_format = "0.0000"
        twe_cell.alignment = align_right

        rank_cell = ws1.cell(row=data_row, column=rank_col, value=res.rank)
        rank_cell.number_format = "0"
        rank_cell.alignment = align_center

        status_cell = ws1.cell(row=data_row, column=status_col, value=res.status)
        status_cell.alignment = align_center

        for c_i in range(1, total_cols + 1):
            cell = ws1.cell(row=data_row, column=c_i)
            cell.font = bold_font if is_winner or c_i in (twe_col, rank_col) else regular_font
            if row_fill is not None:
                cell.fill = row_fill
            cell.border = border_all

        data_row += 1

    # Baris Rata-rata
    ws1.merge_cells(start_row=data_row, start_column=1, end_row=data_row, end_column=2)
    ws1.cell(row=data_row, column=1, value=f"Rata-rata {len(calculation.results)} Alternatif").alignment = align_center

    col_cursor = 3
    for c in payload.criteria:
        ae = ws1.cell(row=data_row, column=col_cursor, value=calculation.averages.factor_evaluation[c.code])
        ae.number_format = "0.00"
        ae.alignment = align_right
        awe = ws1.cell(row=data_row, column=col_cursor + 1, value=calculation.averages.weighted_evaluation[c.code])
        awe.number_format = "0.0000"
        awe.alignment = align_right
        col_cursor += 2

    atwe = ws1.cell(row=data_row, column=twe_col, value=calculation.averages.twe)
    atwe.number_format = "0.0000"
    atwe.alignment = align_right
    ws1.cell(row=data_row, column=rank_col, value="-").alignment = align_center
    ws1.cell(row=data_row, column=status_col, value="Metode MFEP").alignment = align_center

    for c_i in range(1, total_cols + 1):
        cell = ws1.cell(row=data_row, column=c_i)
        cell.font = bold_font
        cell.fill = summary_fill
        cell.border = border_all

    # Lebar kolom Sheet 1
    ws1.column_dimensions["A"].width = 10
    ws1.column_dimensions["B"].width = 30
    for c_i in range(3, twe_col):
        ws1.column_dimensions[get_column_letter(c_i)].width = 11
    ws1.column_dimensions[get_column_letter(twe_col)].width = 12
    ws1.column_dimensions[get_column_letter(rank_col)].width = 8
    ws1.column_dimensions[get_column_letter(status_col)].width = 22

    # =========================================================================
    # SHEET 2: Penilaian Subkriteria
    # =========================================================================
    ws2 = wb.create_sheet(title="Penilaian Subkriteria")
    sub_total_cols = 4 + len(payload.alternatives)
    sub_last_col = get_column_letter(sub_total_cols)

    ws2.merge_cells(f"A1:{sub_last_col}1")
    ws2["A1"] = "LEMBAR PENILAIAN SUBKRITERIA (SKALA 1–5)"
    ws2["A1"].font = title_font
    ws2["A1"].fill = navy_fill
    ws2["A1"].alignment = align_center
    ws2.row_dimensions[1].height = 26

    headers_s2 = ["Kode", "Kriteria Utama", "Subkriteria", "Arah"] + [
        f"{alt.code}\n{alt.name}" for alt in payload.alternatives
    ]
    for col_idx, text in enumerate(headers_s2, start=1):
        cell = ws2.cell(row=3, column=col_idx, value=text)
        cell.font = header_font
        cell.fill = teal_fill
        cell.alignment = align_center
        cell.border = border_all
    ws2.row_dimensions[3].height = 28

    s2_row = 4
    rubric_lookup = {item.code: item for item in PARAMETER_RUBRIC}

    for criterion in payload.criteria:
        sub_codes = criterion.subcriterion_codes()
        for sub_item in criterion.subcriteria:
            if isinstance(sub_item, SubcriterionSchema):
                sub_code = sub_item.code
                sub_name = sub_item.name
                direction = "Inversi" if sub_item.direction == "inversi" else "Benefit"
            else:
                sub_code = sub_item
                rubric_item = rubric_lookup.get(sub_code)
                sub_name = rubric_item.subcriterion_name if rubric_item else sub_code
                direction = (
                    "Inversi"
                    if (rubric_item and rubric_item.direction == "inversi")
                    else "Benefit"
                )

            ws2.cell(row=s2_row, column=1, value=sub_code).alignment = align_center
            ws2.cell(row=s2_row, column=2, value=f"{criterion.code}. {criterion.name}").alignment = align_left
            ws2.cell(row=s2_row, column=3, value=sub_name).alignment = align_left
            ws2.cell(row=s2_row, column=4, value=direction).alignment = align_center

            for c_i in range(1, 5):
                ws2.cell(row=s2_row, column=c_i).font = regular_font
                ws2.cell(row=s2_row, column=c_i).border = border_all

            for alt_idx, alt in enumerate(payload.alternatives):
                cell = ws2.cell(row=s2_row, column=5 + alt_idx, value=alt.scores[sub_code])
                cell.font = regular_font
                cell.fill = cream_fill
                cell.alignment = align_center
                cell.number_format = "0"
                cell.border = border_all

            s2_row += 1

        # Baris Rata-rata E per kriteria
        ws2.cell(row=s2_row, column=1, value=criterion.code).alignment = align_center
        ws2.cell(row=s2_row, column=2, value=f"Rata-rata {criterion.code} (Nilai E)").alignment = align_left
        ws2.cell(row=s2_row, column=3, value="Otomatis ke Sheet 1").alignment = align_left
        ws2.cell(row=s2_row, column=4, value="AUTO").alignment = align_center

        for alt_idx, alt in enumerate(payload.alternatives):
            avg_val = sum(alt.scores[sc] for sc in sub_codes) / len(sub_codes)
            cell = ws2.cell(row=s2_row, column=5 + alt_idx, value=round(avg_val, 4))
            cell.number_format = "0.00"
            cell.alignment = align_center

        for c_i in range(1, sub_total_cols + 1):
            cell = ws2.cell(row=s2_row, column=c_i)
            cell.font = bold_font
            cell.fill = soft_blue_fill
            cell.border = border_all

        s2_row += 1

    ws2.column_dimensions["A"].width = 10
    ws2.column_dimensions["B"].width = 30
    ws2.column_dimensions["C"].width = 24
    ws2.column_dimensions["D"].width = 12
    for alt_idx in range(len(payload.alternatives)):
        ws2.column_dimensions[get_column_letter(5 + alt_idx)].width = 18

    # =========================================================================
    # SHEET 3: Parameter Nilai 1-5
    # =========================================================================
    ws3 = wb.create_sheet(title="Parameter Nilai 1-5")
    ws3.merge_cells("A1:I1")
    ws3["A1"] = "STANDAR PARAMETER PEMBERIAN NILAI SKALA 1–5 (19 SUBKRITERIA MFEP)"
    ws3["A1"].font = title_font
    ws3["A1"].fill = navy_fill
    ws3["A1"].alignment = align_center
    ws3.row_dimensions[1].height = 26

    headers_s3 = [
        "Kode",
        "Kriteria",
        "Subkriteria",
        "Arah",
        "Nilai 1\n(Sangat Kurang)",
        "Nilai 2\n(Kurang)",
        "Nilai 3\n(Cukup)",
        "Nilai 4\n(Baik)",
        "Nilai 5\n(Sangat Baik)",
    ]
    for col_idx, text in enumerate(headers_s3, start=1):
        cell = ws3.cell(row=3, column=col_idx, value=text)
        cell.font = header_font
        cell.fill = teal_fill
        cell.alignment = align_center
        cell.border = border_all
    ws3.row_dimensions[3].height = 28

    for idx, item in enumerate(PARAMETER_RUBRIC, start=4):
        vals = [
            item.code,
            item.criterion_name,
            item.subcriterion_name,
            "Inversi" if item.direction == "inversi" else "Benefit",
            item.scale_1,
            item.scale_2,
            item.scale_3,
            item.scale_4,
            item.scale_5,
        ]
        fill = zebra_fill if idx % 2 == 1 else None
        for col_idx, val in enumerate(vals, start=1):
            cell = ws3.cell(row=idx, column=col_idx, value=val)
            cell.font = regular_font
            cell.alignment = align_center if col_idx in (1, 4) else align_left
            if fill is not None:
                cell.fill = fill
            cell.border = border_all

    col_widths_s3 = [9, 18, 20, 10, 28, 28, 28, 28, 28]
    for idx, width in enumerate(col_widths_s3, start=1):
        ws3.column_dimensions[get_column_letter(idx)].width = width

    output = BytesIO()
    wb.save(output)
    output.seek(0)
    return output
