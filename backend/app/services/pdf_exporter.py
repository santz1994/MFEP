from datetime import datetime
from io import BytesIO
import math
from xml.sax.saxutils import escape

from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, Rect, String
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

RADAR_PALETTE = [
    colors.HexColor("#15803D"),  # Rank 1 Emerald
    colors.HexColor("#1B365D"),  # Rank 2 Navy
    colors.HexColor("#D97706"),  # Rank 3 Amber
]


class _NumberedCanvas(canvas.Canvas):
    """Canvas khusus untuk menampilkan nomor halaman 'Halaman X dari Y' dan footer."""

    def __init__(self, *args, report_title: str = "", mode_label: str = "", **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict] = []
        self._report_title = report_title
        self._mode_label = mode_label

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
        y = 8 * mm
        self.setStrokeColor(BORDER_GRAY)
        self.setLineWidth(0.6)
        self.line(12 * mm, y + 3.5 * mm, page_w - 12 * mm, y + 3.5 * mm)

        self.setFont("Helvetica", 7.5)
        self.setFillColor(MUTED_TEXT)
        short_title = (
            self._report_title[:80] + "..."
            if len(self._report_title) > 83
            else self._report_title
        )
        self.drawString(12 * mm, y, f"{self._mode_label} — {short_title}")
        self.drawRightString(
            page_w - 12 * mm,
            y,
            f"Halaman {self._pageNumber} dari {page_count}",
        )
        self.restoreState()


def _esc(text: object) -> str:
    return escape(str(text))


def _truncate_label(text: str, max_len: int) -> str:
    return text if len(text) <= max_len else text[: max_len - 1] + "..."


# =============================================================================
# VECTOR CHART BUILDERS (REPORTLAB NATIVE)
# =============================================================================
def _build_twe_horizontal_chart(
    calculation: MfepCalculationResponse,
    width: float,
    max_items: int | None = None,
    title: str = "Perbandingan Skor Akhir TWE (Skala 0 - 5)",
) -> Drawing:
    """Horizontal Bar Chart Peringkat TWE (skala 0-5)."""
    items = (
        calculation.results[:max_items]
        if max_items is not None
        else calculation.results
    )
    n = len(items)
    row_h = 24
    top_pad = 24
    bottom_pad = 20
    height = top_pad + n * row_h + bottom_pad

    label_w = width * 0.34
    right_pad = width * 0.22
    plot_x = label_w
    plot_w = max(60.0, width - label_w - right_pad)

    d = Drawing(width, height)
    d.add(
        Rect(
            0,
            0,
            width,
            height,
            fillColor=colors.white,
            strokeColor=BORDER_GRAY,
            strokeWidth=0.6,
        )
    )
    d.add(
        String(
            9,
            height - 15,
            title,
            fontName="Helvetica-Bold",
            fontSize=8.2,
            fillColor=NAVY,
        )
    )

    plot_bottom = bottom_pad
    plot_top = height - top_pad
    for tick in range(0, 6):
        tx = plot_x + (tick / 5.0) * plot_w
        d.add(
            Line(
                tx,
                plot_bottom,
                tx,
                plot_top,
                strokeColor=colors.HexColor("#E2E8F0"),
                strokeWidth=0.6,
            )
        )
        d.add(
            String(
                tx,
                plot_bottom - 11,
                f"{tick}.0",
                fontName="Helvetica",
                fontSize=6.8,
                fillColor=MUTED_TEXT,
                textAnchor="middle",
            )
        )

    for idx, res in enumerate(items):
        y_center = plot_top - (idx + 0.5) * row_h
        bar_h = 14
        bar_y = y_center - bar_h / 2.0
        bar_w = max(2.0, min(plot_w, (res.twe / 5.0) * plot_w))
        bar_color = (
            colors.HexColor("#15803D")
            if res.rank == 1
            else (NAVY if res.rank <= 3 else colors.HexColor("#64748B"))
        )

        left_text = _truncate_label(f"#{res.rank} {res.code} - {res.name}", 28)
        d.add(
            String(
                plot_x - 5,
                y_center - 2.8,
                left_text,
                fontName="Helvetica-Bold" if res.rank == 1 else "Helvetica",
                fontSize=7.2,
                fillColor=WINNER_TEXT if res.rank == 1 else SLATE_TEXT,
                textAnchor="end",
            )
        )
        d.add(Rect(plot_x, bar_y, bar_w, bar_h, fillColor=bar_color, strokeColor=None))
        d.add(
            String(
                plot_x + bar_w + 4,
                y_center - 2.8,
                f"{res.twe:.2f} ({res.twe:.4f})",
                fontName="Helvetica-Bold" if res.rank == 1 else "Helvetica",
                fontSize=7.0,
                fillColor=WINNER_TEXT if res.rank == 1 else SLATE_TEXT,
                textAnchor="start",
            )
        )

    return d


def _build_donut_decision_chart(
    calculation: MfepCalculationResponse,
    width: float,
    height: float,
) -> Drawing:
    """Donut Chart Proporsi Keputusan (Rekomendasi Terbaik / Baik / Cadangan)."""
    counts = {
        "Rekomendasi Terbaik": 0,
        "Alternatif Baik": 0,
        "Alternatif Cadangan": 0,
    }
    for res in calculation.results:
        counts[res.status] = counts.get(res.status, 0) + 1

    status_colors = {
        "Rekomendasi Terbaik": colors.HexColor("#15803D"),
        "Alternatif Baik": colors.HexColor("#0284C7"),
        "Alternatif Cadangan": colors.HexColor("#94A3B8"),
    }

    active_entries = [(k, v) for k, v in counts.items() if v > 0]
    total = max(len(calculation.results), 1)

    d = Drawing(width, height)
    d.add(
        Rect(
            0,
            0,
            width,
            height,
            fillColor=colors.white,
            strokeColor=BORDER_GRAY,
            strokeWidth=0.6,
        )
    )
    d.add(
        String(
            9,
            height - 15,
            "Proporsi Keputusan (Donut Chart)",
            fontName="Helvetica-Bold",
            fontSize=8.2,
            fillColor=NAVY,
        )
    )

    pie_size = min(height - 38, width * 0.42)
    pie_x = 16
    pie_y = (height - 20 - pie_size) / 2.0 + 4

    pie = Pie()
    pie.x = pie_x
    pie.y = pie_y
    pie.width = pie_size
    pie.height = pie_size
    pie.data = [v for _, v in active_entries]
    pie.labels = [""] * len(active_entries)
    pie.innerRadiusFraction = 0.54
    pie.slices.strokeWidth = 1.0
    pie.slices.strokeColor = colors.white

    for idx, (label, _) in enumerate(active_entries):
        pie.slices[idx].fillColor = status_colors.get(label, NAVY)

    d.add(pie)

    # Angka total di tengah donut
    cx = pie_x + pie_size / 2.0
    cy = pie_y + pie_size / 2.0
    d.add(
        String(
            cx,
            cy + 2,
            str(total),
            fontName="Helvetica-Bold",
            fontSize=12,
            fillColor=NAVY,
            textAnchor="middle",
        )
    )
    d.add(
        String(
            cx,
            cy - 8,
            "Alternatif",
            fontName="Helvetica",
            fontSize=6.5,
            fillColor=MUTED_TEXT,
            textAnchor="middle",
        )
    )

    # Legenda di sebelah kanan donut
    legend_x = pie_x + pie_size + 14
    legend_top = height - 42
    for idx, (label, count) in enumerate(active_entries):
        ly = legend_top - idx * 28
        pct = (count / total) * 100.0
        col = status_colors.get(label, NAVY)
        d.add(Rect(legend_x, ly + 2, 9, 9, fillColor=col, strokeColor=None))
        d.add(
            String(
                legend_x + 13,
                ly + 4,
                label,
                fontName="Helvetica-Bold",
                fontSize=7.4,
                fillColor=SLATE_TEXT,
            )
        )
        d.add(
            String(
                legend_x + 13,
                ly - 6,
                f"{count} alternatif ({pct:.0f}%)",
                fontName="Helvetica",
                fontSize=7.0,
                fillColor=MUTED_TEXT,
            )
        )

    return d


def _build_we_stacked_pivot_chart(
    payload: MfepCalculationRequest,
    calculation: MfepCalculationResponse,
    width: float,
) -> Drawing:
    """Stacked Bar Chart: Rincian kontribusi tiap kriteria (WE) terhadap skor akhir TWE."""
    n = len(calculation.results)
    n_crit = len(payload.criteria)
    legend_rows = (n_crit + 2) // 3
    row_h = 22
    top_pad = 22 + legend_rows * 13 + 6
    bottom_pad = 20
    height = top_pad + n * row_h + bottom_pad

    label_w = width * 0.29
    right_pad = width * 0.11
    plot_x = label_w
    plot_w = width - label_w - right_pad

    d = Drawing(width, height)
    d.add(
        Rect(
            0,
            0,
            width,
            height,
            fillColor=colors.white,
            strokeColor=BORDER_GRAY,
            strokeWidth=0.6,
        )
    )
    d.add(
        String(
            10,
            height - 15,
            "Grafik A - Stacked Bar Chart: Rincian Kontribusi Kriteria (WE) terhadap Skor Akhir TWE",
            fontName="Helvetica-Bold",
            fontSize=8.3,
            fillColor=NAVY,
        )
    )

    legend_col_w = (width - 20) / 3.0
    for idx, c in enumerate(payload.criteria):
        col_i = idx % 3
        row_i = idx // 3
        lx = 10 + col_i * legend_col_w
        ly = height - 29 - row_i * 12.5
        seg_color = CRITERIA_PALETTE[idx % len(CRITERIA_PALETTE)]
        d.add(Rect(lx, ly, 8, 8, fillColor=seg_color, strokeColor=None))
        legend_lbl = _truncate_label(f"{c.code}: {c.name} ({c.weight * 100:.0f}%)", 34)
        d.add(
            String(
                lx + 11,
                ly + 1,
                legend_lbl,
                fontName="Helvetica",
                fontSize=6.9,
                fillColor=SLATE_TEXT,
            )
        )

    plot_bottom = bottom_pad
    plot_top = height - top_pad
    for tick in range(0, 6):
        tx = plot_x + (tick / 5.0) * plot_w
        d.add(
            Line(
                tx,
                plot_bottom,
                tx,
                plot_top,
                strokeColor=colors.HexColor("#E2E8F0"),
                strokeWidth=0.6,
            )
        )
        d.add(
            String(
                tx,
                plot_bottom - 11,
                f"{tick}.0",
                fontName="Helvetica",
                fontSize=6.8,
                fillColor=MUTED_TEXT,
                textAnchor="middle",
            )
        )

    for idx, res in enumerate(calculation.results):
        y_center = plot_top - (idx + 0.5) * row_h
        bar_h = 14
        bar_y = y_center - bar_h / 2.0

        left_text = _truncate_label(f"#{res.rank} {res.code} - {res.name}", 32)
        d.add(
            String(
                plot_x - 6,
                y_center - 2.8,
                left_text,
                fontName="Helvetica-Bold" if res.rank == 1 else "Helvetica",
                fontSize=7.3,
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
                d.add(
                    Rect(
                        cursor_x,
                        bar_y,
                        seg_w,
                        bar_h,
                        fillColor=seg_color,
                        strokeColor=colors.white,
                        strokeWidth=0.4,
                    )
                )
                if seg_w >= 26:
                    d.add(
                        String(
                            cursor_x + seg_w / 2.0,
                            y_center - 2.4,
                            f"{we_val:.2f}",
                            fontName="Helvetica-Bold",
                            fontSize=6.4,
                            fillColor=colors.white,
                            textAnchor="middle",
                        )
                    )
            cursor_x += seg_w

        d.add(
            String(
                cursor_x + 5,
                y_center - 2.8,
                f"TWE {res.twe:.2f}",
                fontName="Helvetica-Bold",
                fontSize=7.0,
                fillColor=NAVY,
                textAnchor="start",
            )
        )

    return d


def _build_radar_head_to_head_chart(
    payload: MfepCalculationRequest,
    calculation: MfepCalculationResponse,
    width: float,
    height: float,
) -> Drawing:
    """Radar / Spider Chart perbandingan Head-to-Head Top 3 Alternatif per Kriteria (skala 0-5)."""
    top_alts = calculation.results[:3]
    criteria = payload.criteria
    n_axes = len(criteria)

    d = Drawing(width, height)
    d.add(
        Rect(
            0,
            0,
            width,
            height,
            fillColor=colors.white,
            strokeColor=BORDER_GRAY,
            strokeWidth=0.6,
        )
    )
    d.add(
        String(
            9,
            height - 15,
            "Grafik B - Radar Chart: Perbandingan Head-to-Head Top 3 Alternatif (Skala 1-5)",
            fontName="Helvetica-Bold",
            fontSize=8.0,
            fillColor=NAVY,
        )
    )

    # Legenda Top 3 di bagian bawah
    legend_y = 10
    step_x = (width - 18) / max(len(top_alts), 1)
    for idx, alt in enumerate(top_alts):
        lx = 10 + idx * step_x
        col = RADAR_PALETTE[idx % len(RADAR_PALETTE)]
        d.add(Rect(lx, legend_y, 8, 8, fillColor=col, strokeColor=None))
        d.add(
            String(
                lx + 11,
                legend_y + 1,
                _truncate_label(f"#{alt.rank} {alt.code} - {alt.name}", 22),
                fontName="Helvetica-Bold" if idx == 0 else "Helvetica",
                fontSize=6.8,
                fillColor=SLATE_TEXT,
            )
        )

    cx = width / 2.0
    cy = (height - 22 + 24) / 2.0 - 2
    max_r = min((width - 96) / 2.0, (height - 74) / 2.0)

    # Jika kriteria < 3, tampilkan catatan singkat
    if n_axes < 3:
        d.add(
            String(
                cx,
                cy,
                "Radar Chart memerlukan minimal 3 kriteria utama.",
                fontName="Helvetica",
                fontSize=8,
                fillColor=MUTED_TEXT,
                textAnchor="middle",
            )
        )
        return d

    # Grid jaring poligon 1..5
    for level in range(1, 6):
        r = max_r * (level / 5.0)
        pts: list[float] = []
        for i in range(n_axes):
            angle = math.pi / 2.0 - (2.0 * math.pi * i / n_axes)
            pts.extend([cx + r * math.cos(angle), cy + r * math.sin(angle)])
        d.add(
            Polygon(
                pts,
                fillColor=None,
                strokeColor=colors.HexColor("#E2E8F0"),
                strokeWidth=0.6,
            )
        )
        d.add(
            String(
                cx + 3,
                cy + r - 2,
                str(level),
                fontName="Helvetica",
                fontSize=6.0,
                fillColor=MUTED_TEXT,
            )
        )

    # Sumbu jari-jari + label kriteria
    for i, crit in enumerate(criteria):
        angle = math.pi / 2.0 - (2.0 * math.pi * i / n_axes)
        ex = cx + max_r * math.cos(angle)
        ey = cy + max_r * math.sin(angle)
        d.add(Line(cx, cy, ex, ey, strokeColor=colors.HexColor("#CBD5E1"), strokeWidth=0.6))

        lx = cx + (max_r + 14) * math.cos(angle)
        ly = cy + (max_r + 12) * math.sin(angle) - 2
        anchor = "middle"
        if math.cos(angle) > 0.25:
            anchor = "start"
        elif math.cos(angle) < -0.25:
            anchor = "end"
        d.add(
            String(
                lx,
                ly,
                f"{crit.code} ({crit.weight * 100:.0f}%)",
                fontName="Helvetica-Bold",
                fontSize=7.0,
                fillColor=NAVY,
                textAnchor=anchor,
            )
        )

    # Poligon Top 3 alternatif (gambar dari Rank 3 -> Rank 1 agar Rank 1 di paling depan)
    for idx in range(len(top_alts) - 1, -1, -1):
        alt = top_alts[idx]
        col = RADAR_PALETTE[idx % len(RADAR_PALETTE)]
        pts = []
        for i, crit in enumerate(criteria):
            val = alt.factor_evaluation.get(crit.code, 0.0)
            r = max_r * max(0.0, min(1.0, val / 5.0))
            angle = math.pi / 2.0 - (2.0 * math.pi * i / n_axes)
            pts.extend([cx + r * math.cos(angle), cy + r * math.sin(angle)])

        d.add(
            Polygon(
                pts,
                fillColor=None,
                strokeColor=col,
                strokeWidth=1.8 if idx == 0 else 1.2,
            )
        )
        for p_i in range(0, len(pts), 2):
            d.add(Circle(pts[p_i], pts[p_i + 1], 2.2, fillColor=col, strokeColor=colors.white, strokeWidth=0.4))

    return d


def _build_weight_column_chart(
    payload: MfepCalculationRequest,
    width: float,
    height: float,
) -> Drawing:
    """Column Chart Bobot Prioritas Kriteria (%)."""
    criteria = payload.criteria
    n = len(criteria)
    d = Drawing(width, height)
    d.add(
        Rect(
            0,
            0,
            width,
            height,
            fillColor=colors.white,
            strokeColor=BORDER_GRAY,
            strokeWidth=0.6,
        )
    )
    d.add(
        String(
            9,
            height - 15,
            "Grafik C - Column Chart: Bobot Prioritas Kriteria (%)",
            fontName="Helvetica-Bold",
            fontSize=8.0,
            fillColor=NAVY,
        )
    )

    left_pad = 30
    right_pad = 12
    bottom_pad = 34
    top_pad = 28
    plot_x = left_pad
    plot_y = bottom_pad
    plot_w = width - left_pad - right_pad
    plot_h = height - top_pad - bottom_pad

    max_w = max((c.weight for c in criteria), default=0.5)
    y_max = max(0.30, math.ceil((max_w + 0.05) * 10) / 10.0)

    # Garis horizontal grid
    for step in range(0, 5):
        frac = step / 4.0
        gy = plot_y + frac * plot_h
        d.add(Line(plot_x, gy, plot_x + plot_w, gy, strokeColor=colors.HexColor("#E2E8F0"), strokeWidth=0.6))
        d.add(
            String(
                plot_x - 4,
                gy - 2.5,
                f"{y_max * frac * 100:.0f}%",
                fontName="Helvetica",
                fontSize=6.5,
                fillColor=MUTED_TEXT,
                textAnchor="end",
            )
        )

    slot_w = plot_w / max(n, 1)
    bar_w = min(36.0, slot_w * 0.56)

    for idx, c in enumerate(criteria):
        cx = plot_x + (idx + 0.5) * slot_w
        bx = cx - bar_w / 2.0
        bh = (c.weight / y_max) * plot_h
        col = CRITERIA_PALETTE[idx % len(CRITERIA_PALETTE)]

        d.add(Rect(bx, plot_y, bar_w, bh, fillColor=col, strokeColor=None))
        d.add(
            String(
                cx,
                plot_y + bh + 3,
                f"{c.weight * 100:.0f}%",
                fontName="Helvetica-Bold",
                fontSize=7.2,
                fillColor=NAVY,
                textAnchor="middle",
            )
        )
        d.add(
            String(
                cx,
                plot_y - 11,
                c.code,
                fontName="Helvetica-Bold",
                fontSize=7.3,
                fillColor=SLATE_TEXT,
                textAnchor="middle",
            )
        )
        d.add(
            String(
                cx,
                plot_y - 20,
                _truncate_label(c.name.split(",")[0], 12),
                fontName="Helvetica",
                fontSize=6.2,
                fillColor=MUTED_TEXT,
                textAnchor="middle",
            )
        )

    return d


# =============================================================================
# STYLES
# =============================================================================
def _build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "banner_title": ParagraphStyle(
            "banner_title",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=18,
            textColor=colors.white,
            alignment=TA_LEFT,
        ),
        "banner_sub": ParagraphStyle(
            "banner_sub",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11.5,
            textColor=colors.HexColor("#E2E8F0"),
            alignment=TA_LEFT,
        ),
        "section": ParagraphStyle(
            "section",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=14,
            textColor=NAVY,
            spaceBefore=7,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.2,
            leading=11.8,
            textColor=SLATE_TEXT,
            alignment=TA_JUSTIFY,
        ),
        "body_left": ParagraphStyle(
            "body_left",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.2,
            leading=11.5,
            textColor=SLATE_TEXT,
            alignment=TA_LEFT,
        ),
        "cell": ParagraphStyle(
            "cell",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.4,
            leading=9.6,
            textColor=SLATE_TEXT,
            alignment=TA_LEFT,
        ),
        "cell_center": ParagraphStyle(
            "cell_center",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.4,
            leading=9.6,
            textColor=SLATE_TEXT,
            alignment=TA_CENTER,
        ),
        "cell_right": ParagraphStyle(
            "cell_right",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.4,
            leading=9.6,
            textColor=SLATE_TEXT,
            alignment=TA_RIGHT,
        ),
        "cell_bold": ParagraphStyle(
            "cell_bold",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.4,
            leading=9.6,
            textColor=SLATE_TEXT,
            alignment=TA_LEFT,
        ),
        "cell_bold_center": ParagraphStyle(
            "cell_bold_center",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.4,
            leading=9.6,
            textColor=SLATE_TEXT,
            alignment=TA_CENTER,
        ),
        "cell_bold_right": ParagraphStyle(
            "cell_bold_right",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.4,
            leading=9.6,
            textColor=SLATE_TEXT,
            alignment=TA_RIGHT,
        ),
        "th": ParagraphStyle(
            "th",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.4,
            leading=9.4,
            textColor=colors.white,
            alignment=TA_CENTER,
        ),
        "th_left": ParagraphStyle(
            "th_left",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.4,
            leading=9.4,
            textColor=colors.white,
            alignment=TA_LEFT,
        ),
    }


# =============================================================================
# MODE 1: LAPORAN EKSEKUTIF (RINGKAS 1 HALAMAN — EXECUTIVE SUMMARY)
# =============================================================================
def _build_executive_story(
    payload: MfepCalculationRequest,
    calculation: MfepCalculationResponse,
    styles: dict[str, ParagraphStyle],
    usable_w: float,
    report_title: str,
    generated_at: str,
) -> list:
    story: list = []
    winner = calculation.results[0]
    runner_up = calculation.results[1] if len(calculation.results) > 1 else None
    crit_name_map = {c.code: c.name for c in payload.criteria}
    total_sub = sum(len(c.subcriterion_codes()) for c in payload.criteria)

    # Banner
    banner = Table(
        [
            [Paragraph(f"EXECUTIVE SUMMARY — {_esc(report_title.upper())}", styles["banner_title"])],
            [
                Paragraph(
                    f"Laporan Ringkas Pengambilan Keputusan (Metode MFEP Murni) &nbsp;|&nbsp; Tanggal: {_esc(generated_at)}",
                    styles["banner_sub"],
                )
            ],
        ],
        colWidths=[usable_w],
    )
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (0, 0), 8),
                ("BOTTOMPADDING", (0, 0), (0, 0), 2),
                ("TOPPADDING", (0, 1), (0, 1), 0),
                ("BOTTOMPADDING", (0, 1), (0, 1), 8),
            ]
        )
    )
    story.append(banner)
    story.append(Spacer(1, 3.5 * mm))

    # 3 KPI Cards (Rekomendasi #1 | Validitas Sistem | Ringkasan Evaluasi)
    margin_txt = (
        f"Unggul <b>+{(winner.twe - runner_up.twe):.2f}</b> poin vs #2 ({_esc(runner_up.name)})"
        if runner_up
        else "Alternatif tunggal"
    )
    kpi_table = Table(
        [
            [
                Paragraph(
                    f"<font size='7' color='#14532D'><b>REKOMENDASI TERBAIK (#1)</b></font><br/>"
                    f"<font size='11' color='#14532D'><b>{_esc(winner.code)} — {_esc(winner.name)}</b></font><br/>"
                    f"Skor Akhir TWE: <b>{winner.twe:.2f} / 5.00</b> ({winner.twe:.4f}) &bull; {margin_txt}",
                    styles["body_left"],
                ),
                Paragraph(
                    f"<font size='7' color='#1B365D'><b>VALIDITAS SISTEM MFEP</b></font><br/>"
                    f"<font size='11' color='#15803D'><b>&Sigma;W = {calculation.total_weight:.2f} (VALID 100%)</b></font><br/>"
                    f"{len(payload.criteria)} Kriteria Utama &bull; {total_sub} Subkriteria (Skala 1–5)",
                    styles["body_left"],
                ),
                Paragraph(
                    f"<font size='7' color='#1B365D'><b>RINGKASAN POPULASI</b></font><br/>"
                    f"<font size='11' color='#1B365D'><b>{len(calculation.results)} Alternatif Dinilai</b></font><br/>"
                    f"Rata-rata TWE: <b>{calculation.averages.twe:.2f}</b> &bull; Tertinggi: <b>{winner.twe:.2f}</b>",
                    styles["body_left"],
                ),
            ]
        ],
        colWidths=[usable_w * 0.44, usable_w * 0.29, usable_w * 0.27],
    )
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), WINNER_BG),
                ("BACKGROUND", (1, 0), (2, 0), SOFT_BLUE),
                ("BOX", (0, 0), (0, 0), 0.8, colors.HexColor("#86EFAC")),
                ("BOX", (1, 0), (1, 0), 0.7, BORDER_GRAY),
                ("BOX", (2, 0), (2, 0), 0.7, BORDER_GRAY),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(kpi_table)
    story.append(Spacer(1, 3.5 * mm))

    # Grafik Berdampingan: Horizontal Bar Chart (Top 5) + Donut Chart Proporsi Keputusan
    left_chart_w = usable_w * 0.59
    right_chart_w = usable_w * 0.39
    bar_chart = _build_twe_horizontal_chart(
        calculation,
        width=left_chart_w,
        max_items=5,
        title="Peringkat Skor Akhir TWE — Top 5 Alternatif (Skala 0 - 5)",
    )
    donut_chart = _build_donut_decision_chart(
        calculation,
        width=right_chart_w,
        height=bar_chart.height,
    )

    charts_row = Table(
        [[bar_chart, "", donut_chart]],
        colWidths=[left_chart_w, usable_w * 0.02, right_chart_w],
    )
    charts_row.setStyle(
        TableStyle(
            [
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(charts_row)
    story.append(Spacer(1, 3.5 * mm))

    # Tabel Ringkasan Top 5 (Ringkas untuk Eksekutif)
    top_rows = [
        [
            Paragraph("Rank", styles["th"]),
            Paragraph("Kode", styles["th"]),
            Paragraph("Nama Alternatif", styles["th_left"]),
            Paragraph("Skor TWE", styles["th"]),
            Paragraph("Status Keputusan", styles["th"]),
            Paragraph("Keunggulan Utama (Kriteria Tertinggi)", styles["th_left"]),
        ]
    ]
    for res in calculation.results[:5]:
        best_c, best_e = max(res.factor_evaluation.items(), key=lambda kv: kv[1])
        is_w = res.rank == 1
        top_rows.append(
            [
                Paragraph(f"#{res.rank}", styles["cell_bold_center"]),
                Paragraph(_esc(res.code), styles["cell_bold_center"]),
                Paragraph(_esc(res.name), styles["cell_bold"] if is_w else styles["cell"]),
                Paragraph(f"{res.twe:.4f} ({res.twe:.2f})", styles["cell_bold_center"]),
                Paragraph(_esc(res.status), styles["cell_bold_center"] if is_w else styles["cell_center"]),
                Paragraph(
                    f"{_esc(best_c)}: {_esc(crit_name_map[best_c])} (Rata-rata E = {best_e:.2f} / 5.00)",
                    styles["cell"],
                ),
            ]
        )

    top_table = Table(
        top_rows,
        colWidths=[
            usable_w * 0.06,
            usable_w * 0.07,
            usable_w * 0.25,
            usable_w * 0.14,
            usable_w * 0.17,
            usable_w * 0.31,
        ],
    )
    top_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("BACKGROUND", (0, 1), (-1, 1), WINNER_BG),
                ("ROWBACKGROUNDS", (0, 2), (-1, -1), [colors.white, ZEBRA_BG]),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]
        )
    )
    story.append(top_table)
    story.append(Spacer(1, 3 * mm))

    # Rekomendasi Tindakan Singkat
    best_win_c, best_win_e = max(winner.factor_evaluation.items(), key=lambda kv: kv[1])
    rec_text = (
        f"<b>Rekomendasi Keputusan:</b> Sistem merekomendasikan <b>{_esc(winner.code)} — {_esc(winner.name)}</b> "
        f"sebagai pilihan prioritas utama (<b>TWE = {winner.twe:.2f} / 5.00</b>), dengan kekuatan tertinggi pada "
        f"<b>{_esc(crit_name_map[best_win_c])}</b> (E = {best_win_e:.2f})."
    )
    if runner_up:
        rec_text += (
            f" Alternatif cadangan prioritas kedua adalah <b>{_esc(runner_up.code)} — {_esc(runner_up.name)}</b> "
            f"(TWE = {runner_up.twe:.2f})."
        )
    rec_box = Table([[Paragraph(rec_text, styles["body"])]], colWidths=[usable_w])
    rec_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SOFT_BLUE),
                ("BOX", (0, 0), (-1, -1), 0.7, NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(rec_box)
    return story


# =============================================================================
# MODE 2: LAPORAN USER / OPERASIONAL (LENGKAP, GRAFIK ANALITIS & AUDIT)
# =============================================================================
def _build_operational_story(
    payload: MfepCalculationRequest,
    calculation: MfepCalculationResponse,
    styles: dict[str, ParagraphStyle],
    usable_w: float,
    report_title: str,
    generated_at: str,
) -> list:
    story: list = []
    rubric_lookup = {item.code: item for item in PARAMETER_RUBRIC}
    total_subcriteria = sum(len(c.subcriterion_codes()) for c in payload.criteria)
    winner = calculation.results[0]
    runner_up = calculation.results[1] if len(calculation.results) > 1 else None
    crit_name_map = {c.code: c.name for c in payload.criteria}
    crit_weight_map = {c.code: c.weight for c in payload.criteria}

    # Banner
    banner_table = Table(
        [
            [
                Paragraph(
                    f"LAPORAN OPERASIONAL &amp; AUDIT SPK — {_esc(report_title.upper())}",
                    styles["banner_title"],
                )
            ],
            [
                Paragraph(
                    f"Metode: Multi-Factor Evaluation Process (MFEP) Murni &nbsp;|&nbsp; "
                    f"Grafik Analitis (Stacked Bar, Radar Top 3, Bobot Kriteria) &amp; Rincian Audit &nbsp;|&nbsp; "
                    f"Dicetak: {_esc(generated_at)}",
                    styles["banner_sub"],
                )
            ],
        ],
        colWidths=[usable_w],
    )
    banner_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (0, 0), 8),
                ("BOTTOMPADDING", (0, 0), (0, 0), 2),
                ("TOPPADDING", (0, 1), (0, 1), 0),
                ("BOTTOMPADDING", (0, 1), (0, 1), 8),
            ]
        )
    )
    story.append(banner_table)
    story.append(Spacer(1, 3.5 * mm))

    # HALAMAN 1: GRAFIK ANALITIS OPERASIONAL (STACKED BAR + RADAR TOP 3 + COLUMN BOBOT)
    story.append(
        Paragraph("1. Visualisasi Analitis Operasional (Kontribusi Kriteria, Head-to-Head Top 3 &amp; Bobot)", styles["section"])
    )
    story.append(_build_we_stacked_pivot_chart(payload, calculation, usable_w))
    story.append(Spacer(1, 3.5 * mm))

    radar_w = usable_w * 0.56
    col_w = usable_w * 0.42
    bottom_chart_h = 175
    radar_chart = _build_radar_head_to_head_chart(payload, calculation, radar_w, bottom_chart_h)
    weight_chart = _build_weight_column_chart(payload, col_w, bottom_chart_h)

    dual_charts = Table(
        [[radar_chart, "", weight_chart]],
        colWidths=[radar_w, usable_w * 0.02, col_w],
    )
    dual_charts.setStyle(
        TableStyle(
            [
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(dual_charts)

    # HALAMAN 2: METODOLOGI, SKALA 1-5 & STRUKTUR KRITERIA
    story.append(PageBreak())
    story.append(
        Paragraph("2. Metodologi MFEP Murni, Keterangan Skala (1–5), &amp; Struktur Kriteria", styles["section"])
    )
    story.append(
        Paragraph(
            "<b>Rumus MFEP Murni (Tanpa Normalisasi SAW):</b> "
            "(1) Total bobot kriteria utama <b>&Sigma;W = 1.00</b>; "
            "(2) Nilai Evaluasi Faktor <b>E<sub>ij</sub> = rata-rata skor subkriteria (skala 1–5)</b>; "
            "(3) Weighted Evaluation <b>WE<sub>ij</sub> = W<sub>j</sub> &times; E<sub>ij</sub></b>; "
            "(4) Total Weighted Evaluation <b>TWE<sub>i</sub> = &Sigma; WE<sub>ij</sub></b>, lalu diurutkan menurun "
            "(Rank 1 = <i>Rekomendasi Terbaik</i>, Rank 2–3 = <i>Alternatif Baik</i>, Rank &gt;3 = <i>Alternatif Cadangan</i>). "
            "<b>Arti Skala:</b> 1 = Sangat Kurang, 2 = Kurang, 3 = Cukup, 4 = Baik, 5 = Sangat Baik "
            "(pada indikator bertipe <i>Inversi/Cost</i> seperti harga/jarak/waktu tunggu, skala dibalik sehingga 5 selalu terbaik).",
            styles["body"],
        )
    )
    story.append(Spacer(1, 3 * mm))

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
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]
        )
    )
    story.append(crit_table)
    story.append(Spacer(1, 4 * mm))

    # MATRIKS PERHITUNGAN MFEP LENGKAP (E, WE, TWE, RANK, STATUS)
    story.append(
        Paragraph("3. Matriks Perhitungan MFEP Lengkap (E, WE, TWE, Peringkat, &amp; Status)", styles["section"])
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

    row_w = [Paragraph("Bobot (W)", styles["cell_bold_center"]), ""]
    for c in payload.criteria:
        row_w.extend([Paragraph(f"{c.weight:.2f}", styles["cell_bold_center"]), ""])
    row_w.extend([Paragraph(f"Total W = {calculation.total_weight:.2f}", styles["cell_bold_center"]), "", ""])

    row_h1 = [Paragraph("Kode", styles["th"]), Paragraph("Alternatif", styles["th_left"])]
    for c in payload.criteria:
        row_h1.extend([Paragraph(f"{_esc(c.code)}<br/>{_esc(c.name[:16])}", styles["th"]), ""])
    row_h1.extend([Paragraph("TWE", styles["th"]), Paragraph("Rank", styles["th"]), Paragraph("Status", styles["th"])])

    row_h2 = ["", ""]
    for _ in payload.criteria:
        row_h2.extend([Paragraph("E", styles["th"]), Paragraph("WE", styles["th"])])
    row_h2.extend(["", "", ""])

    matrix_rows = [row_w, row_h1, row_h2]
    for res in calculation.results:
        is_win = res.rank == 1
        st_l = styles["cell_bold"] if is_win else styles["cell"]
        st_c = styles["cell_bold_center"] if is_win else styles["cell_center"]
        st_r = styles["cell_bold_right"] if is_win else styles["cell_right"]
        row = [Paragraph(_esc(res.code), styles["cell_bold_center"]), Paragraph(_esc(res.name), st_l)]
        for c in payload.criteria:
            row.append(Paragraph(f"{res.factor_evaluation[c.code]:.2f}", st_r))
            row.append(Paragraph(f"{res.weighted_evaluation[c.code]:.4f}", st_r))
        row.append(Paragraph(f"{res.twe:.4f}", styles["cell_bold_right"]))
        row.append(Paragraph(str(res.rank), styles["cell_bold_center"]))
        row.append(Paragraph(_esc(res.status), st_c))
        matrix_rows.append(row)

    avg_matrix_row = [Paragraph(f"Rata-rata {len(calculation.results)} Alternatif", styles["cell_bold_center"]), ""]
    for c in payload.criteria:
        avg_matrix_row.append(Paragraph(f"{calculation.averages.factor_evaluation[c.code]:.2f}", styles["cell_bold_right"]))
        avg_matrix_row.append(Paragraph(f"{calculation.averages.weighted_evaluation[c.code]:.4f}", styles["cell_bold_right"]))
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
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("SPAN", (0, 0), (1, 0)),
        ("SPAN", (last_col_idx - 2, 0), (last_col_idx, 0)),
        ("SPAN", (0, 1), (0, 2)),
        ("SPAN", (1, 1), (1, 2)),
        ("SPAN", (last_col_idx - 2, 1), (last_col_idx - 2, 2)),
        ("SPAN", (last_col_idx - 1, 1), (last_col_idx - 1, 2)),
        ("SPAN", (last_col_idx, 1), (last_col_idx, 2)),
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

    # HALAMAN 3: RINCIAN PERHITUNGAN PER ALTERNATIF & MATRIKS SUBKRITERIA
    story.append(PageBreak())
    story.append(
        Paragraph("4. Rincian Audit Perhitungan per Alternatif &amp; Kesimpulan", styles["section"])
    )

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
        sorted_e = sorted(res.factor_evaluation.items(), key=lambda kv: (-kv[1], kv[0]))
        best_code, best_e = sorted_e[0]
        worst_code, worst_e = sorted_e[-1]
        analysis_html = (
            f"<b>Unggul di:</b> {_esc(best_code)} ({_esc(crit_name_map[best_code])}, E={best_e:.2f})<br/>"
            f"<b>Terendah di:</b> {_esc(worst_code)} ({_esc(crit_name_map[worst_code])}, E={worst_e:.2f})"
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
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]
        )
    )
    story.append(detail_table)
    story.append(Spacer(1, 3.5 * mm))

    top_e_code, top_e_val = max(winner.factor_evaluation.items(), key=lambda kv: kv[1])
    conclusion_text = (
        f"<b>Kesimpulan Audit:</b> Alternatif <b>{_esc(winner.code)} — {_esc(winner.name)}</b> memperoleh skor tertinggi "
        f"<b>TWE = {winner.twe:.4f}</b> ({winner.twe:.2f} / 5.00, <b>{_esc(winner.status)}</b>) dengan keunggulan utama pada "
        f"<b>{_esc(top_e_code)} ({_esc(crit_name_map[top_e_code])}, E = {top_e_val:.2f})</b>."
    )
    if runner_up is not None:
        conclusion_text += (
            f" Selisih terhadap Peringkat #2 ({_esc(runner_up.code)} — {_esc(runner_up.name)}, TWE = {runner_up.twe:.4f}) "
            f"adalah <b>+{(winner.twe - runner_up.twe):.4f}</b> poin."
        )
    c_box = Table([[Paragraph(conclusion_text, styles["body"])]], colWidths=[usable_w])
    c_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SOFT_BLUE),
                ("BOX", (0, 0), (-1, -1), 0.7, NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(c_box)

    # HALAMAN 4: MATRIKS PENILAIAN SUBKRITERIA (SKALA 1-5)
    story.append(PageBreak())
    story.append(
        Paragraph("5. Matriks Penilaian Subkriteria (Skala 1–5) &amp; Rata-rata Nilai Evaluasi (E)", styles["section"])
    )

    n_alts = len(payload.alternatives)
    fixed_w = usable_w * 0.46
    alt_col_w = (usable_w - fixed_w) / max(n_alts, 1)
    sub_col_widths = [fixed_w * 0.14, fixed_w * 0.34, fixed_w * 0.34, fixed_w * 0.18] + [alt_col_w] * n_alts

    sub_rows = [
        [
            Paragraph("Kode", styles["th"]),
            Paragraph("Kriteria Utama", styles["th_left"]),
            Paragraph("Subkriteria", styles["th_left"]),
            Paragraph("Arah", styles["th"]),
        ]
        + [Paragraph(f"{_esc(alt.code)}<br/>{_esc(alt.name)}", styles["th"]) for alt in payload.alternatives]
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
            sub_rows.append(
                [
                    Paragraph(_esc(s_code), styles["cell_center"]),
                    Paragraph(f"{_esc(criterion.code)}. {_esc(criterion.name)}", styles["cell"]),
                    Paragraph(_esc(s_name), styles["cell"]),
                    Paragraph(s_dir, styles["cell_center"]),
                ]
                + [Paragraph(str(alt.scores[s_code]), styles["cell_center"]) for alt in payload.alternatives]
            )

        subtotal_row_indices.append(len(sub_rows))
        sub_rows.append(
            [
                Paragraph(_esc(criterion.code), styles["cell_bold_center"]),
                Paragraph(f"Rata-rata {_esc(criterion.code)} (Nilai E)", styles["cell_bold"]),
                Paragraph(f"Bobot W = {criterion.weight:.2f}", styles["cell_bold"]),
                Paragraph("AUTO", styles["cell_bold_center"]),
            ]
            + [
                Paragraph(f"{(sum(alt.scores[sc] for sc in sub_codes) / len(sub_codes)):.2f}", styles["cell_bold_center"])
                for alt in payload.alternatives
            ]
        )

    sub_table_style = [
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER_GRAY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2.8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.8),
    ]
    for r_idx in range(1, len(sub_rows)):
        if r_idx in subtotal_row_indices:
            sub_table_style.append(("BACKGROUND", (0, r_idx), (-1, r_idx), SOFT_BLUE))
        else:
            sub_table_style.append(("BACKGROUND", (4, r_idx), (-1, r_idx), CREAM_BG))

    sub_table = Table(sub_rows, colWidths=sub_col_widths, repeatRows=1)
    sub_table.setStyle(TableStyle(sub_table_style))
    story.append(sub_table)

    # LAMPIRAN RUBRIK (JIKA RELEVAN)
    active_sub_codes = {sc for c in payload.criteria for sc in c.subcriterion_codes()}
    matched_rubric = [item for item in PARAMETER_RUBRIC if item.code in active_sub_codes]
    if matched_rubric:
        story.append(PageBreak())
        story.append(
            Paragraph("6. Lampiran: Standar Parameter Pemberian Nilai Skala 1–5", styles["section"])
        )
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
                    Paragraph("Inversi" if item.direction == "inversi" else "Benefit", styles["cell_center"]),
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
                    ("TOPPADDING", (0, 0), (-1, -1), 2.8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2.8),
                ]
            )
        )
        story.append(rubric_table)

    return story


def export_mfep_to_pdf(
    payload: MfepCalculationRequest,
    calculation: MfepCalculationResponse,
) -> BytesIO:
    """
    Menghasilkan laporan PDF SPK MFEP sesuai jenis laporan yang dipilih:
      - 'executive'  : Ringkas 1 halaman (KPI + Horizontal Bar Top 5 + Donut Proporsi + Ringkasan Top 5)
      - 'operational': Lengkap & audit (Stacked Bar WE + Radar Top 3 + Column Bobot + Tabel & Lampiran)
    """
    buffer = BytesIO()
    page_size = landscape(A4)
    margin = 12 * mm
    usable_w = page_size[0] - (2 * margin)

    report_title = payload.title.strip() or "SPK Metode MFEP (Multi-Factor Evaluation Process)"
    generated_at = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    is_executive = payload.report_type == "executive"
    mode_label = (
        "Laporan Eksekutif SPK MFEP"
        if is_executive
        else "Laporan Operasional & Audit SPK MFEP"
    )

    doc = SimpleDocTemplate(
        buffer,
        pagesize=page_size,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=11 * mm,
        bottomMargin=15 * mm,
        title=f"{mode_label} - {report_title}",
        author="SPK MFEP",
    )

    styles = _build_styles()
    story = (
        _build_executive_story(
            payload, calculation, styles, usable_w, report_title, generated_at
        )
        if is_executive
        else _build_operational_story(
            payload, calculation, styles, usable_w, report_title, generated_at
        )
    )

    doc.build(
        story,
        canvasmaker=lambda *args, **kwargs: _NumberedCanvas(
            *args,
            report_title=report_title,
            mode_label=mode_label,
            **kwargs,
        ),
    )
    buffer.seek(0)
    return buffer
