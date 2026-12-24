from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.data.preset_kafe import PARAMETER_RUBRIC
from app.schemas.mfep_schema import (
    MfepCalculationRequest,
    MfepCalculationResponse,
    SubcriterionSchema,
)

NAVY = colors.HexColor("#1B365D")
TEAL = colors.HexColor("#335C67")
SOFT_BLUE = colors.HexColor("#EEF4FA")
SUMMARY_BG = colors.HexColor("#E8EEF5")
WINNER_BG = colors.HexColor("#E6F4EA")
WINNER_TEXT = colors.HexColor("#14532D")
ZEBRA_BG = colors.HexColor("#F8FAFC")
CREAM_BG = colors.HexColor("#FFF9E6")
BORDER_GRAY = colors.HexColor("#CBD5E1")
SLATE_TEXT = colors.HexColor("#1E293B")
MUTED_TEXT = colors.HexColor("#475569")

CRITERIA_PALETTE = [
    colors.HexColor("#1B365D"),  # Navy
    colors.HexColor("#0D9488"),  # Teal
    colors.HexColor("#D97706"),  # Amber
    colors.HexColor("#4F46E5"),  # Indigo
    colors.HexColor("#E11D48"),  # Rose
    colors.HexColor("#0284C7"),  # Sky
    colors.HexColor("#7C3AED"),  # Violet
    colors.HexColor("#16A34A"),  # Green
]


def _truncate_label(text: str, max_len: int) -> str:
    return text if len(text) <= max_len else text[: max_len - 1] + "…"


def _build_twe_horizontal_chart(
    calculation: MfepCalculationResponse,
    width: float,
) -> Drawing:
    """Grafik Batang Horizontal Skor Akhir TWE (skala 0-5) mudah dibaca user awam."""
    n = len(calculation.results)
    row_h = 24
    top_pad = 26
    bottom_pad = 24
    height = top_pad + n * row_h + bottom_pad

    label_w = width * 0.30
    right_pad = width * 0.19
    plot_x = label_w
    plot_w = width - label_w - right_pad

    d = Drawing(width, height)
    # Latar belakang & bingkai
    d.add(Rect(0, 0, width, height, fillColor=colors.white, strokeColor=BORDER_GRAY, strokeWidth=0.6))
    d.add(
        String(
            10,
            height - 16,
            "Grafik 1 — Perbandingan Skor Akhir TWE (Skala 0 – 5, Semakin Panjang = Semakin Baik)",
            fontName="Helvetica-Bold",
            fontSize=8.5,
            fillColor=NAVY,
        )
    )

    # Grid vertikal 0..5
    plot_bottom = bottom_pad
    plot_top = height - top_pad
    for tick in range(0, 6):
        tx = plot_x + (tick / 5.0) * plot_w
        d.add(Line(tx, plot_bottom, tx, plot_top, strokeColor=colors.HexColor("#E2E8F0"), strokeWidth=0.6))
        d.add(
            String(
                tx,
                plot_bottom - 12,
                f"{tick}.0",
                fontName="Helvetica",
                fontSize=7,
                fillColor=MUTED_TEXT,
                textAnchor="middle",
            )
        )

    # Batang tiap alternatif (Rank 1 di paling atas)
    for idx, res in enumerate(calculation.results):
        y_center = plot_top - (idx + 0.5) * row_h
        bar_h = 14
        bar_y = y_center - bar_h / 2.0
        bar_w = max(2.0, min(plot_w, (res.twe / 5.0) * plot_w))

        bar_color = (
            colors.HexColor("#15803D")
            if res.rank == 1
            else (NAVY if res.rank <= 3 else colors.HexColor("#64748B"))
        )

        left_text = _truncate_label(f"#{res.rank}  {res.code} — {res.name}", 34)
        d.add(
            String(
                plot_x - 6,
                y_center - 3,
                left_text,
                fontName="Helvetica-Bold" if res.rank == 1 else "Helvetica",
                fontSize=7.5,
                fillColor=WINNER_TEXT if res.rank == 1 else SLATE_TEXT,
                textAnchor="end",
            )
        )

        d.add(Rect(plot_x, bar_y, bar_w, bar_h, fillColor=bar_color, strokeColor=None))
        d.add(
            String(
                plot_x + bar_w + 5,
                y_center - 3,
                f"{res.twe:.4f} ({res.status})",
                fontName="Helvetica-Bold" if res.rank == 1 else "Helvetica",
                fontSize=7.2,
                fillColor=WINNER_TEXT if res.rank == 1 else SLATE_TEXT,
                textAnchor="start",
            )
        )

    return d


def _build_we_stacked_pivot_chart(
    payload: MfepCalculationRequest,
    calculation: MfepCalculationResponse,
    width: float,
) -> Drawing:
    """Grafik Pivot Stacked Bar: Komposisi kontribusi tiap kriteria (WE) terhadap skor TWE."""
    n = len(calculation.results)
    n_crit = len(payload.criteria)
    legend_rows = (n_crit + 2) // 3
    row_h = 24
    top_pad = 24 + legend_rows * 14 + 8
    bottom_pad = 22
    height = top_pad + n * row_h + bottom_pad

    label_w = width * 0.30
    right_pad = width * 0.11
    plot_x = label_w
    plot_w = width - label_w - right_pad

    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=colors.white, strokeColor=BORDER_GRAY, strokeWidth=0.6))
    d.add(
        String(
            10,
            height - 16,
            "Grafik 2 — Pivot Kontribusi Kriteria (WE) terhadap Skor Akhir TWE (Mengapa Peringkat #1 Menang?)",
            fontName="Helvetica-Bold",
            fontSize=8.5,
            fillColor=NAVY,
        )
    )

    # Legenda kriteria (3 kolom per baris)
    legend_col_w = (width - 20) / 3.0
    for idx, c in enumerate(payload.criteria):
        col_i = idx % 3
        row_i = idx // 3
        lx = 10 + col_i * legend_col_w
        ly = height - 30 - row_i * 13
        seg_color = CRITERIA_PALETTE[idx % len(CRITERIA_PALETTE)]
        d.add(Rect(lx, ly, 8, 8, fillColor=seg_color, strokeColor=None))
        legend_lbl = _truncate_label(f"{c.code}: {c.name} ({c.weight * 100:.0f}%)", 34)
        d.add(
            String(
                lx + 11,
                ly + 1,
                legend_lbl,
                fontName="Helvetica",
                fontSize=7,
                fillColor=SLATE_TEXT,
            )
        )

    # Grid vertikal 0..5
    plot_bottom = bottom_pad
    plot_top = height - top_pad
    for tick in range(0, 6):
        tx = plot_x + (tick / 5.0) * plot_w
        d.add(Line(tx, plot_bottom, tx, plot_top, strokeColor=colors.HexColor("#E2E8F0"), strokeWidth=0.6))
        d.add(
            String(
                tx,
                plot_bottom - 12,
                f"{tick}.0",
                fontName="Helvetica",
                fontSize=7,
                fillColor=MUTED_TEXT,
                textAnchor="middle",
            )
        )

    # Stacked bar per alternatif
    for idx, res in enumerate(calculation.results):
        y_center = plot_top - (idx + 0.5) * row_h
        bar_h = 15
        bar_y = y_center - bar_h / 2.0

        left_text = _truncate_label(f"#{res.rank}  {res.code} — {res.name}", 34)
        d.add(
            String(
                plot_x - 6,
                y_center - 3,
                left_text,
                fontName="Helvetica-Bold" if res.rank == 1 else "Helvetica",
                fontSize=7.5,
                fillColor=WINNER_TEXT if res.rank == 1 else SLATE_TEXT,
                textAnchor="end",
            )
        )

        cursor_x = plot_x
        for c_idx, c in enumerate(payload.criteria):
            we_val = res.weighted_evaluation[c.code]
            seg_w = max(0.0, (we_val / 5.0) * plot_w)
            seg_color = CRITERIA_PALETTE[c_idx % len(CRITERIA_PALETTE)]
            if seg_w > 0:
                d.add(Rect(cursor_x, bar_y, seg_w, bar_h, fillColor=seg_color, strokeColor=colors.white, strokeWidth=0.4))
                if seg_w >= 28:
                    d.add(
                        String(
                            cursor_x + seg_w / 2.0,
                            y_center - 2.5,
                            f"{we_val:.2f}",
                            fontName="Helvetica-Bold",
                            fontSize=6.5,
                            fillColor=colors.white,
                            textAnchor="middle",
                        )
                    )
            cursor_x += seg_w

        d.add(
            String(
                cursor_x + 5,
                y_center - 3,
                f"TWE {res.twe:.2f}",
                fontName="Helvetica-Bold",
                fontSize=7.2,
                fillColor=NAVY,
                textAnchor="start",
            )
        )

    return d


class _NumberedCanvas(canvas.Canvas):
    """Canvas khusus untuk menampilkan nomor halaman 'Halaman X dari Y' dan footer."""

    def __init__(self, *args, report_title: str = "", **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict] = []
        self._report_title = report_title

    def showPage(self) -> None:
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_footer(num_pages)
            super().showPage()
        super().save()

    def _draw_footer(self, page_count: int) -> None:
        self.saveState()
        page_w, _ = self._pagesize
        y = 10 * mm
        self.setStrokeColor(BORDER_GRAY)
        self.setLineWidth(0.6)
        self.line(14 * mm, y + 4 * mm, page_w - 14 * mm, y + 4 * mm)

        self.setFont("Helvetica", 8)
        self.setFillColor(MUTED_TEXT)
        short_title = (
            self._report_title[:90] + "..."
            if len(self._report_title) > 93
            else self._report_title
        )
        self.drawString(14 * mm, y, f"Laporan SPK MFEP Murni — {short_title}")
        self.drawRightString(
            page_w - 14 * mm,
            y,
            f"Halaman {self._pageNumber} dari {page_count}",
        )
        self.restoreState()


def _esc(text: object) -> str:
    return escape(str(text))


def _build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "banner_title": ParagraphStyle(
            "banner_title",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=19,
            textColor=colors.white,
            alignment=TA_LEFT,
        ),
        "banner_sub": ParagraphStyle(
            "banner_sub",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#E2E8F0"),
            alignment=TA_LEFT,
        ),
        "section": ParagraphStyle(
            "section",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=15,
            textColor=NAVY,
            spaceBefore=10,
            spaceAfter=5,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12.5,
            textColor=SLATE_TEXT,
            alignment=TA_JUSTIFY,
        ),
        "body_left": ParagraphStyle(
            "body_left",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12,
            textColor=SLATE_TEXT,
            alignment=TA_LEFT,
        ),
        "small": ParagraphStyle(
            "small",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=10.5,
            textColor=MUTED_TEXT,
            alignment=TA_LEFT,
        ),
        "cell": ParagraphStyle(
            "cell",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=10,
            textColor=SLATE_TEXT,
            alignment=TA_LEFT,
        ),
        "cell_center": ParagraphStyle(
            "cell_center",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=10,
            textColor=SLATE_TEXT,
            alignment=TA_CENTER,
        ),
        "cell_right": ParagraphStyle(
            "cell_right",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=10,
            textColor=SLATE_TEXT,
            alignment=TA_RIGHT,
        ),
        "cell_bold": ParagraphStyle(
            "cell_bold",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=10,
            textColor=SLATE_TEXT,
            alignment=TA_LEFT,
        ),
        "cell_bold_center": ParagraphStyle(
            "cell_bold_center",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=10,
            textColor=SLATE_TEXT,
            alignment=TA_CENTER,
        ),
        "cell_bold_right": ParagraphStyle(
            "cell_bold_right",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=10,
            textColor=SLATE_TEXT,
            alignment=TA_RIGHT,
        ),
        "th": ParagraphStyle(
            "th",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=9.5,
            textColor=colors.white,
            alignment=TA_CENTER,
        ),
        "th_left": ParagraphStyle(
            "th_left",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=9.5,
            textColor=colors.white,
            alignment=TA_LEFT,
        ),
    }


def export_mfep_to_pdf(
    payload: MfepCalculationRequest,
    calculation: MfepCalculationResponse,
) -> BytesIO:
    """Menghasilkan laporan PDF lengkap dan rinci untuk hasil perhitungan MFEP murni."""
    buffer = BytesIO()
    page_size = landscape(A4)
    margin = 14 * mm
    usable_w = page_size[0] - (2 * margin)

    report_title = payload.title.strip() or "SPK Metode MFEP (Multi-Factor Evaluation Process)"
    generated_at = datetime.now().strftime("%d %B %Y, %H:%M WIB")

    doc = SimpleDocTemplate(
        buffer,
        pagesize=page_size,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=14 * mm,
        bottomMargin=18 * mm,
        title=f"Laporan Lengkap {report_title}",
        author="SPK MFEP",
    )

    styles = _build_styles()
    story: list = []

    rubric_lookup = {item.code: item for item in PARAMETER_RUBRIC}
    total_subcriteria = sum(len(c.subcriterion_codes()) for c in payload.criteria)
    winner = calculation.results[0]
    runner_up = calculation.results[1] if len(calculation.results) > 1 else None
    lowest = calculation.results[-1]

    # =========================================================================
    # HEADER BANNER
    # =========================================================================
    banner_table = Table(
        [
            [
                Paragraph(f"LAPORAN LENGKAP HASIL SPK — {_esc(report_title.upper())}", styles["banner_title"]),
            ],
            [
                Paragraph(
                    f"Metode: Multi-Factor Evaluation Process (MFEP) Murni (Tanpa Normalisasi SAW) &nbsp;|&nbsp; "
                    f"Dicetak pada: {_esc(generated_at)}",
                    styles["banner_sub"],
                ),
            ],
        ],
        colWidths=[usable_w],
    )
    banner_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (0, 0), 10),
                ("BOTTOMPADDING", (0, 0), (0, 0), 3),
                ("TOPPADDING", (0, 1), (0, 1), 0),
                ("BOTTOMPADDING", (0, 1), (0, 1), 10),
            ]
        )
    )
    story.append(banner_table)
    story.append(Spacer(1, 5 * mm))

    # =========================================================================
    # BAGIAN 1: RINGKASAN EKSEKUTIF & REKOMENDASI TERBAIK
    # =========================================================================
    story.append(Paragraph("1. Ringkasan Eksekutif &amp; Rekomendasi Terbaik", styles["section"]))

    margin_note = ""
    if runner_up is not None:
        gap = winner.twe - runner_up.twe
        margin_note = (
            f"Unggul <b>+{gap:.4f}</b> poin dari Peringkat #2 "
            f"({_esc(runner_up.code)} — {_esc(runner_up.name)}, TWE = {runner_up.twe:.4f})."
        )
    else:
        margin_note = "Hanya terdapat 1 alternatif yang dievaluasi."

    exec_cards = Table(
        [
            [
                Paragraph(
                    f"<b>REKOMENDASI TERBAIK (PERINGKAT #1)</b><br/>"
                    f"<font size='11' color='#14532D'><b>{_esc(winner.code)} — {_esc(winner.name)}</b></font><br/>"
                    f"Skor Akhir TWE: <b>{winner.twe:.4f}</b> ({winner.twe:.2f} / 5.00) &nbsp;|&nbsp; Status: <b>{_esc(winner.status)}</b><br/>"
                    f"{margin_note}",
                    styles["body_left"],
                ),
                Paragraph(
                    f"<b>STATISTIK EVALUASI</b><br/>"
                    f"&bull; Jumlah Kriteria Utama: <b>{len(payload.criteria)}</b> (Total Bobot &Sigma;W = <b>{calculation.total_weight:.2f}</b>)<br/>"
                    f"&bull; Jumlah Subkriteria: <b>{total_subcriteria}</b> indikator (skala 1–5)<br/>"
                    f"&bull; Jumlah Alternatif: <b>{len(calculation.results)}</b> alternatif<br/>"
                    f"&bull; Rata-rata TWE: <b>{calculation.averages.twe:.4f}</b> &nbsp;|&nbsp; Rentang: <b>{lowest.twe:.4f}</b> – <b>{winner.twe:.4f}</b>",
                    styles["body_left"],
                ),
            ]
        ],
        colWidths=[usable_w * 0.56, usable_w * 0.44],
    )
    exec_cards.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), WINNER_BG),
                ("BACKGROUND", (1, 0), (1, 0), SOFT_BLUE),
                ("BOX", (0, 0), (0, 0), 0.8, colors.HexColor("#86EFAC")),
                ("BOX", (1, 0), (1, 0), 0.8, BORDER_GRAY),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(exec_cards)
    story.append(Spacer(1, 4 * mm))

    # =========================================================================
    # VISUALISASI GRAFIK & PIVOT PERBANDINGAN (MUDAH DIBACA USER AWAM)
    # =========================================================================
    story.append(
        Paragraph("Visualisasi Grafik &amp; Pivot Kontribusi Kriteria (Ringkasan Mudah Dibaca)", styles["section"])
    )
    story.append(
        Paragraph(
            "Dua grafik berikut merangkum hasil MFEP secara visual agar langsung mudah dipahami: "
            "<b>Grafik 1</b> menunjukkan peringkat skor akhir TWE (skala 0–5), sedangkan <b>Grafik 2</b> "
            "memecah setiap batang berdasarkan kontribusi masing-masing kriteria (<i>Weighted Evaluation</i> / WE).",
            styles["body"],
        )
    )
    story.append(Spacer(1, 2.5 * mm))
    story.append(_build_twe_horizontal_chart(calculation, usable_w))
    story.append(Spacer(1, 4 * mm))
    story.append(_build_we_stacked_pivot_chart(payload, calculation, usable_w))
    story.append(PageBreak())

    # =========================================================================
    # BAGIAN 2: LANDASAN METODOLOGI, RUMUS MFEP & KETERANGAN SKALA 1-5
    # =========================================================================
    story.append(
        Paragraph("2. Metodologi Perhitungan MFEP Murni &amp; Keterangan Skala Nilai (1–5)", styles["section"])
    )
    story.append(
        Paragraph(
            "<b>Multi-Factor Evaluation Process (MFEP)</b> adalah metode pengambilan keputusan multikriteria "
            "yang menilai setiap alternatif berdasarkan bobot faktor (<i>Factor Weight</i>, <b>W</b>) dan "
            "nilai evaluasi faktor (<i>Factor Evaluation</i>, <b>E</b>) tanpa normalisasi min/max metode SAW. "
            "Tahapan matematis yang diterapkan pada laporan ini adalah:<br/>"
            "1) <b>Validasi Bobot Kriteria Utama (W):</b> Seluruh bobot kriteria utama wajib positif dan berjumlah tepat "
            "<b>&Sigma;W = 1.00</b> (100%).<br/>"
            "2) <b>Nilai Evaluasi Faktor (E<sub>ij</sub>):</b> Rata-rata aritmetika skor subkriteria (skala 1–5) pada kriteria j: "
            "<b>E<sub>ij</sub> = (1 / k<sub>j</sub>) &times; &Sigma; e<sub>ijt</sub></b>.<br/>"
            "3) <b>Weighted Evaluation (WE<sub>ij</sub>):</b> Perkalian langsung bobot dengan nilai evaluasi faktor: "
            "<b>WE<sub>ij</sub> = W<sub>j</sub> &times; E<sub>ij</sub></b>.<br/>"
            "4) <b>Total Weighted Evaluation (TWE<sub>i</sub>):</b> Penjumlahan seluruh nilai WE pada tiap alternatif: "
            "<b>TWE<sub>i</sub> = &Sigma; WE<sub>ij</sub></b> (rentang 1.00–5.00), lalu diurutkan menurun "
            "(Peringkat 1 = <i>Rekomendasi Terbaik</i>, Peringkat 2–3 = <i>Alternatif Baik</i>, Peringkat &gt;3 = <i>Alternatif Cadangan</i>).",
            styles["body"],
        )
    )
    story.append(Spacer(1, 3 * mm))

    scale_table = Table(
        [
            [
                Paragraph("Skor", styles["th"]),
                Paragraph("Kategori", styles["th"]),
                Paragraph("Keterangan Makna Penilaian (Benefit &amp; Inversi / Cost)", styles["th_left"]),
            ],
            [
                Paragraph("1", styles["cell_bold_center"]),
                Paragraph("Sangat Kurang", styles["cell_bold"]),
                Paragraph(
                    "Kinerja jauh di bawah standar. Untuk indikator Inversi (biaya/jarak/waktu tunggu): paling mahal, paling jauh, atau paling lama.",
                    styles["cell"],
                ),
            ],
            [
                Paragraph("2", styles["cell_bold_center"]),
                Paragraph("Kurang", styles["cell_bold"]),
                Paragraph("Di bawah standar atau memiliki kekurangan yang cukup terasa dibanding alternatif lain.", styles["cell"]),
            ],
            [
                Paragraph("3", styles["cell_bold_center"]),
                Paragraph("Cukup", styles["cell_bold"]),
                Paragraph("Standar / rata-rata, layak dipertimbangkan namun belum menonjol.", styles["cell"]),
            ],
            [
                Paragraph("4", styles["cell_bold_center"]),
                Paragraph("Baik", styles["cell_bold"]),
                Paragraph("Di atas rata-rata, memuaskan, dan memenuhi sebagian besar harapan pada indikator terkait.", styles["cell"]),
            ],
            [
                Paragraph("5", styles["cell_bold_center"]),
                Paragraph("Sangat Baik", styles["cell_bold"]),
                Paragraph(
                    "Terbaik / ideal / unggul. Untuk indikator Inversi (cost): paling murah, paling dekat, atau paling cepat sehingga seluruh skor searah benefit.",
                    styles["cell"],
                ),
            ],
        ],
        colWidths=[usable_w * 0.07, usable_w * 0.16, usable_w * 0.77],
        repeatRows=1,
    )
    scale_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), TEAL),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ZEBRA_BG]),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(scale_table)
    story.append(Spacer(1, 4 * mm))

    # =========================================================================
    # BAGIAN 3: STRUKTUR KRITERIA UTAMA, BOBOT (W), DAN SUBKRITERIA
    # =========================================================================
    story.append(
        Paragraph("3. Struktur Kriteria Utama, Bobot Faktor (W), dan Rincian Subkriteria", styles["section"])
    )

    crit_rows = [
        [
            Paragraph("Kode", styles["th"]),
            Paragraph("Kriteria Utama", styles["th_left"]),
            Paragraph("Subkriteria", styles["th"]),
            Paragraph("Bobot (W)", styles["th"]),
            Paragraph("Persentase", styles["th"]),
            Paragraph("Daftar Indikator Subkriteria &amp; Arah", styles["th_left"]),
        ]
    ]
    for c in payload.criteria:
        sub_labels: list[str] = []
        for sub_item in c.subcriteria:
            if isinstance(sub_item, SubcriterionSchema):
                s_code, s_name = sub_item.code, sub_item.name
                s_dir = "Inversi" if sub_item.direction == "inversi" else "Benefit"
            else:
                s_code = sub_item
                rub = rubric_lookup.get(s_code)
                s_name = rub.subcriterion_name if rub else s_code
                s_dir = "Inversi" if (rub and rub.direction == "inversi") else "Benefit"
            sub_labels.append(f"{s_code} {s_name} ({s_dir})")

        crit_rows.append(
            [
                Paragraph(_esc(c.code), styles["cell_bold_center"]),
                Paragraph(_esc(c.name), styles["cell_bold"]),
                Paragraph(str(len(c.subcriteria)), styles["cell_center"]),
                Paragraph(f"{c.weight:.2f}", styles["cell_bold_center"]),
                Paragraph(f"{c.weight * 100:.1f}%", styles["cell_center"]),
                Paragraph(_esc("; ".join(sub_labels)), styles["cell"]),
            ]
        )

    crit_rows.append(
        [
            Paragraph("TOTAL", styles["cell_bold_center"]),
            Paragraph("Total Bobot Faktor (&Sigma;W = 1.00)", styles["cell_bold"]),
            Paragraph(str(total_subcriteria), styles["cell_bold_center"]),
            Paragraph(f"{calculation.total_weight:.2f}", styles["cell_bold_center"]),
            Paragraph(f"{calculation.total_weight * 100:.1f}%", styles["cell_bold_center"]),
            Paragraph("Status Validasi: Valid (&Sigma;W = 1.00)", styles["cell_bold"]),
        ]
    )

    crit_table = Table(
        crit_rows,
        colWidths=[
            usable_w * 0.07,
            usable_w * 0.22,
            usable_w * 0.09,
            usable_w * 0.09,
            usable_w * 0.09,
            usable_w * 0.44,
        ],
        repeatRows=1,
    )
    crit_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, ZEBRA_BG]),
                ("BACKGROUND", (0, -1), (-1, -1), SUMMARY_BG),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(crit_table)

    # =========================================================================
    # BAGIAN 4: MATRIKS PENILAIAN SUBKRITERIA (SKALA 1-5) & RATA-RATA E
    # =========================================================================
    story.append(PageBreak())
    story.append(
        Paragraph("4. Matriks Penilaian Subkriteria (Skala 1–5) &amp; Rata-rata Nilai Evaluasi Faktor (E)", styles["section"])
    )
    story.append(
        Paragraph(
            "Tabel berikut menyajikan seluruh skor mentah (skala 1–5) per subkriteria untuk setiap alternatif beserta "
            "baris rata-rata <b>E</b> per kriteria utama yang digunakan pada perhitungan Weighted Evaluation.",
            styles["body"],
        )
    )
    story.append(Spacer(1, 2.5 * mm))

    n_alts = len(payload.alternatives)
    fixed_w = usable_w * 0.46
    alt_col_w = (usable_w - fixed_w) / max(n_alts, 1)
    sub_col_widths = [
        fixed_w * 0.14,
        fixed_w * 0.34,
        fixed_w * 0.34,
        fixed_w * 0.18,
    ] + [alt_col_w] * n_alts

    sub_rows = [
        [
            Paragraph("Kode", styles["th"]),
            Paragraph("Kriteria Utama", styles["th_left"]),
            Paragraph("Subkriteria", styles["th_left"]),
            Paragraph("Arah", styles["th"]),
        ]
        + [
            Paragraph(f"{_esc(alt.code)}<br/>{_esc(alt.name)}", styles["th"])
            for alt in payload.alternatives
        ]
    ]

    subtotal_row_indices: list[int] = []
    for criterion in payload.criteria:
        sub_codes = criterion.subcriterion_codes()
        for sub_item in criterion.subcriteria:
            if isinstance(sub_item, SubcriterionSchema):
                s_code, s_name = sub_item.code, sub_item.name
                s_dir = "Inversi" if sub_item.direction == "inversi" else "Benefit"
            else:
                s_code = sub_item
                rub = rubric_lookup.get(s_code)
                s_name = rub.subcriterion_name if rub else s_code
                s_dir = "Inversi" if (rub and rub.direction == "inversi") else "Benefit"

            row = [
                Paragraph(_esc(s_code), styles["cell_center"]),
                Paragraph(f"{_esc(criterion.code)}. {_esc(criterion.name)}", styles["cell"]),
                Paragraph(_esc(s_name), styles["cell"]),
                Paragraph(s_dir, styles["cell_center"]),
            ] + [
                Paragraph(str(alt.scores[s_code]), styles["cell_center"])
                for alt in payload.alternatives
            ]
            sub_rows.append(row)

        # Baris subtotal rata-rata E
        subtotal_idx = len(sub_rows)
        subtotal_row_indices.append(subtotal_idx)
        avg_row = [
            Paragraph(_esc(criterion.code), styles["cell_bold_center"]),
            Paragraph(f"Rata-rata {_esc(criterion.code)} (Nilai E)", styles["cell_bold"]),
            Paragraph(f"Bobot W = {criterion.weight:.2f}", styles["cell_bold"]),
            Paragraph("AUTO", styles["cell_bold_center"]),
        ] + [
            Paragraph(
                f"{(sum(alt.scores[sc] for sc in sub_codes) / len(sub_codes)):.2f}",
                styles["cell_bold_center"],
            )
            for alt in payload.alternatives
        ]
        sub_rows.append(avg_row)

    sub_table_style = [
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER_GRAY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    for r_idx in range(1, len(sub_rows)):
        if r_idx in subtotal_row_indices:
            sub_table_style.append(("BACKGROUND", (0, r_idx), (-1, r_idx), SOFT_BLUE))
        else:
            sub_table_style.append(("BACKGROUND", (4, r_idx), (-1, r_idx), CREAM_BG))

    sub_table = Table(sub_rows, colWidths=sub_col_widths, repeatRows=1)
    sub_table.setStyle(TableStyle(sub_table_style))
    story.append(sub_table)

    # =========================================================================
    # BAGIAN 5: MATRIKS PERHITUNGAN MFEP LENGKAP (E, WE, TWE, RANK, STATUS)
    # =========================================================================
    story.append(PageBreak())
    story.append(
        Paragraph("5. Matriks Perhitungan MFEP Lengkap (E, WE, TWE, Peringkat, &amp; Status)", styles["section"])
    )

    n_crit = len(payload.criteria)
    kode_w = usable_w * 0.05
    nama_w = usable_w * 0.19
    twe_w = usable_w * 0.075
    rank_w = usable_w * 0.055
    status_w = usable_w * 0.13
    remaining_w = usable_w - (kode_w + nama_w + twe_w + rank_w + status_w)
    ew_col_w = remaining_w / max(n_crit * 2, 1)

    matrix_col_widths = [kode_w, nama_w] + [ew_col_w] * (n_crit * 2) + [twe_w, rank_w, status_w]

    # Row 0: Bobot W
    row_w = [Paragraph("Bobot (W)", styles["cell_bold_center"]), ""]
    for c in payload.criteria:
        row_w.extend([Paragraph(f"{c.weight:.2f}", styles["cell_bold_center"]), ""])
    row_w.extend([Paragraph(f"Total W = {calculation.total_weight:.2f}", styles["cell_bold_center"]), "", ""])

    # Row 1: Header Kriteria
    row_h1 = [Paragraph("Kode", styles["th"]), Paragraph("Alternatif", styles["th_left"])]
    for c in payload.criteria:
        row_h1.extend([Paragraph(f"{_esc(c.code)}<br/>{_esc(c.name[:16])}", styles["th"]), ""])
    row_h1.extend(
        [
            Paragraph("TWE", styles["th"]),
            Paragraph("Rank", styles["th"]),
            Paragraph("Status", styles["th"]),
        ]
    )

    # Row 2: Subheader E / WE
    row_h2 = ["", ""]
    for _ in payload.criteria:
        row_h2.extend([Paragraph("E", styles["th"]), Paragraph("WE", styles["th"])])
    row_h2.extend(["", "", ""])

    matrix_rows = [row_w, row_h1, row_h2]

    for res in calculation.results:
        is_win = res.rank == 1
        st_left = styles["cell_bold"] if is_win else styles["cell"]
        st_center = styles["cell_bold_center"] if is_win else styles["cell_center"]
        st_right = styles["cell_bold_right"] if is_win else styles["cell_right"]

        row = [
            Paragraph(_esc(res.code), styles["cell_bold_center"]),
            Paragraph(_esc(res.name), st_left),
        ]
        for c in payload.criteria:
            row.append(Paragraph(f"{res.factor_evaluation[c.code]:.2f}", st_right))
            row.append(Paragraph(f"{res.weighted_evaluation[c.code]:.4f}", st_right))

        row.append(Paragraph(f"{res.twe:.4f}", styles["cell_bold_right"]))
        row.append(Paragraph(str(res.rank), styles["cell_bold_center"]))
        row.append(Paragraph(_esc(res.status), st_center))
        matrix_rows.append(row)

    # Baris Rata-rata
    avg_matrix_row = [
        Paragraph(f"Rata-rata {len(calculation.results)} Alternatif", styles["cell_bold_center"]),
        "",
    ]
    for c in payload.criteria:
        avg_matrix_row.append(
            Paragraph(f"{calculation.averages.factor_evaluation[c.code]:.2f}", styles["cell_bold_right"])
        )
        avg_matrix_row.append(
            Paragraph(f"{calculation.averages.weighted_evaluation[c.code]:.4f}", styles["cell_bold_right"])
        )
    avg_matrix_row.extend(
        [
            Paragraph(f"{calculation.averages.twe:.4f}", styles["cell_bold_right"]),
            Paragraph("-", styles["cell_bold_center"]),
            Paragraph("Metode MFEP", styles["cell_bold_center"]),
        ]
    )
    matrix_rows.append(avg_matrix_row)

    last_col_idx = len(matrix_col_widths) - 1
    matrix_style = [
        ("BACKGROUND", (0, 0), (-1, 0), SOFT_BLUE),
        ("BACKGROUND", (0, 1), (-1, 1), NAVY),
        ("BACKGROUND", (0, 2), (-1, 2), TEAL),
        ("BACKGROUND", (0, -1), (-1, -1), SUMMARY_BG),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        # Span untuk Row 0 (Bobot)
        ("SPAN", (0, 0), (1, 0)),
        ("SPAN", (last_col_idx - 2, 0), (last_col_idx, 0)),
        # Span vertikal Header
        ("SPAN", (0, 1), (0, 2)),
        ("SPAN", (1, 1), (1, 2)),
        ("SPAN", (last_col_idx - 2, 1), (last_col_idx - 2, 2)),
        ("SPAN", (last_col_idx - 1, 1), (last_col_idx - 1, 2)),
        ("SPAN", (last_col_idx, 1), (last_col_idx, 2)),
        # Span Rata-rata
        ("SPAN", (0, -1), (1, -1)),
    ]

    for c_idx in range(n_crit):
        col_e = 2 + c_idx * 2
        matrix_style.append(("SPAN", (col_e, 0), (col_e + 1, 0)))
        matrix_style.append(("SPAN", (col_e, 1), (col_e + 1, 1)))

    for idx, res in enumerate(calculation.results):
        r_idx = 3 + idx
        if res.rank == 1:
            matrix_style.append(("BACKGROUND", (0, r_idx), (-1, r_idx), WINNER_BG))
        elif idx % 2 == 1:
            matrix_style.append(("BACKGROUND", (0, r_idx), (-1, r_idx), ZEBRA_BG))

    matrix_table = Table(matrix_rows, colWidths=matrix_col_widths, repeatRows=3)
    matrix_table.setStyle(TableStyle(matrix_style))
    story.append(matrix_table)
    story.append(Spacer(1, 5 * mm))

    # =========================================================================
    # BAGIAN 6: RINCIAN PERHITUNGAN PER ALTERNATIF & KESIMPULAN ANALISIS
    # =========================================================================
    story.append(
        Paragraph("6. Rincian Perhitungan Langkah demi Langkah per Alternatif &amp; Kesimpulan", styles["section"])
    )

    crit_name_map = {c.code: c.name for c in payload.criteria}
    crit_weight_map = {c.code: c.weight for c in payload.criteria}

    detail_rows = [
        [
            Paragraph("Rank", styles["th"]),
            Paragraph("Alternatif", styles["th_left"]),
            Paragraph("Uraian Perhitungan TWE = &Sigma;(W &times; E)", styles["th_left"]),
            Paragraph("Analisis Kekuatan &amp; Catatan", styles["th_left"]),
        ]
    ]

    for res in calculation.results:
        terms = [
            f"({crit_weight_map[c.code]:.2f}&times;{res.factor_evaluation[c.code]:.2f})"
            for c in payload.criteria
        ]
        we_terms = [f"{res.weighted_evaluation[c.code]:.4f}" for c in payload.criteria]
        formula_html = (
            f"TWE = {' + '.join(terms)}<br/>"
            f"&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;= {' + '.join(we_terms)} = <b>{res.twe:.4f}</b>"
        )

        # Kriteria terbaik & terendah berdasarkan nilai E
        sorted_e = sorted(
            res.factor_evaluation.items(), key=lambda kv: (-kv[1], kv[0])
        )
        best_code, best_e = sorted_e[0]
        worst_code, worst_e = sorted_e[-1]
        analysis_html = (
            f"<b>Unggul di:</b> {_esc(best_code)} ({_esc(crit_name_map[best_code])}, E={best_e:.2f})<br/>"
            f"<b>Terendah di:</b> {_esc(worst_code)} ({_esc(crit_name_map[worst_code])}, E={worst_e:.2f})<br/>"
            f"<b>Status:</b> {_esc(res.status)}"
        )

        detail_rows.append(
            [
                Paragraph(f"#{res.rank}", styles["cell_bold_center"]),
                Paragraph(f"<b>{_esc(res.code)}</b><br/>{_esc(res.name)}", styles["cell"]),
                Paragraph(formula_html, styles["cell"]),
                Paragraph(analysis_html, styles["cell"]),
            ]
        )

    detail_table = Table(
        detail_rows,
        colWidths=[usable_w * 0.06, usable_w * 0.18, usable_w * 0.44, usable_w * 0.32],
        repeatRows=1,
    )
    detail_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("BACKGROUND", (0, 1), (-1, 1), WINNER_BG),
                ("ROWBACKGROUNDS", (0, 2), (-1, -1), [colors.white, ZEBRA_BG]),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(detail_table)
    story.append(Spacer(1, 4 * mm))

    # Kesimpulan Naratif Otomatis
    top_e_code, top_e_val = max(winner.factor_evaluation.items(), key=lambda kv: kv[1])
    conclusion_text = (
        f"<b>Kesimpulan &amp; Rekomendasi:</b> Berdasarkan hasil perhitungan metode "
        f"<i>Multi-Factor Evaluation Process (MFEP)</i> murni terhadap {len(calculation.results)} alternatif "
        f"menggunakan {len(payload.criteria)} kriteria utama ({total_subcriteria} subkriteria, &Sigma;W = {calculation.total_weight:.2f}), "
        f"alternatif <b>{_esc(winner.code)} — {_esc(winner.name)}</b> memperoleh skor akhir tertinggi sebesar "
        f"<b>TWE = {winner.twe:.4f}</b> ({winner.twe:.2f} dari skala maksimal 5.00) sehingga ditetapkan sebagai "
        f"<b>{_esc(winner.status)}</b>. Keunggulan utamanya terlihat pada kriteria "
        f"<b>{_esc(top_e_code)} ({_esc(crit_name_map[top_e_code])})</b> dengan nilai evaluasi faktor <b>E = {top_e_val:.2f}</b>."
    )
    if runner_up is not None:
        conclusion_text += (
            f" Sebagai pembanding, posisi kedua ditempati oleh <b>{_esc(runner_up.code)} — {_esc(runner_up.name)}</b> "
            f"(TWE = {runner_up.twe:.4f}) dengan selisih <b>{(winner.twe - runner_up.twe):.4f}</b> poin."
        )

    conclusion_box = Table([[Paragraph(conclusion_text, styles["body"])]], colWidths=[usable_w])
    conclusion_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SOFT_BLUE),
                ("BOX", (0, 0), (-1, -1), 0.8, NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(conclusion_box)

    # =========================================================================
    # BAGIAN 7 (LAMPIRAN): RUBRIK STANDAR PARAMETER NILAI 1-5 (JIKA RELEVAN)
    # =========================================================================
    active_sub_codes = {
        sc for c in payload.criteria for sc in c.subcriterion_codes()
    }
    matched_rubric = [
        item for item in PARAMETER_RUBRIC if item.code in active_sub_codes
    ]
    if matched_rubric:
        story.append(PageBreak())
        story.append(
            Paragraph(
                "7. Lampiran: Standar Parameter Pemberian Nilai Skala 1–5",
                styles["section"],
            )
        )
        story.append(
            Paragraph(
                "Tabel acuan objektif pemberian skor 1–5 pada setiap subkriteria yang digunakan dalam evaluasi ini. "
                "Indikator bertanda (*) bertipe Inversi (Cost) yang arah skalanya dibalik agar skor 5 selalu terbaik.",
                styles["body"],
            )
        )
        story.append(Spacer(1, 2.5 * mm))

        rubric_rows = [
            [
                Paragraph("Kode", styles["th"]),
                Paragraph("Subkriteria", styles["th_left"]),
                Paragraph("Arah", styles["th"]),
                Paragraph("1 (Sangat Kurang)", styles["th_left"]),
                Paragraph("2 (Kurang)", styles["th_left"]),
                Paragraph("3 (Cukup)", styles["th_left"]),
                Paragraph("4 (Baik)", styles["th_left"]),
                Paragraph("5 (Sangat Baik)", styles["th_left"]),
            ]
        ]
        for item in matched_rubric:
            rubric_rows.append(
                [
                    Paragraph(_esc(item.code), styles["cell_bold_center"]),
                    Paragraph(
                        f"<b>{_esc(item.subcriterion_name)}</b><br/><font color='#475569'>{_esc(item.criterion_name)}</font>",
                        styles["cell"],
                    ),
                    Paragraph(
                        "Inversi" if item.direction == "inversi" else "Benefit",
                        styles["cell_center"],
                    ),
                    Paragraph(_esc(item.scale_1), styles["cell"]),
                    Paragraph(_esc(item.scale_2), styles["cell"]),
                    Paragraph(_esc(item.scale_3), styles["cell"]),
                    Paragraph(_esc(item.scale_4), styles["cell"]),
                    Paragraph(_esc(item.scale_5), styles["cell"]),
                ]
            )

        rubric_table = Table(
            rubric_rows,
            colWidths=[
                usable_w * 0.055,
                usable_w * 0.145,
                usable_w * 0.06,
                usable_w * 0.148,
                usable_w * 0.148,
                usable_w * 0.148,
                usable_w * 0.148,
                usable_w * 0.148,
            ],
            repeatRows=1,
        )
        rubric_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), TEAL),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ZEBRA_BG]),
                    ("GRID", (0, 0), (-1, -1), 0.45, BORDER_GRAY),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        story.append(rubric_table)

    doc.build(
        story,
        canvasmaker=lambda *args, **kwargs: _NumberedCanvas(
            *args, report_title=report_title, **kwargs
        ),
    )
    buffer.seek(0)
    return buffer
