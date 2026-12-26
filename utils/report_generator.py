"""Export and executive PDF report generation utilities for MediInsights."""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
import json
import re
from typing import Any

from fpdf import FPDF
import matplotlib.pyplot as plt
import pandas as pd

from utils.analytics import (
    analyze_admissions,
    analyze_medical_conditions,
    calculate_all_numeric_stats,
    calculate_correlation_matrix,
    calculate_dashboard_kpis,
)
from utils.data_loader import get_dataset_profile
from utils.insights import generate_automated_insights
from utils.visualizations import (
    fig_to_png_bytes,
    mpl_admission_trend,
    mpl_condition_bar,
    mpl_correlation_heatmap,
)


def _pdf_safe(text: Any) -> str:
    """Sanitize text to Latin-1 safe characters for built-in fpdf2 core fonts."""
    s = str(text)
    replacements = {
        "—": "-",
        "–": "-",
        "•": "-",
        "×": "x",
        "≥": ">=",
        "≤": "<=",
        "≠": "!=",
        "→": "->",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "\u00a0": " ",
    }
    for src, dst in replacements.items():
        s = s.replace(src, dst)
    # Remove simple markdown bold/code markers
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = s.replace("`", "")
    return s.encode("latin-1", errors="replace").decode("latin-1")


class MediInsightsPDF(FPDF):
    """Custom styled PDF template with navy healthcare header & footer."""

    def header(self) -> None:
        if self.page_no() == 1:
            return
        self.set_fill_color(11, 60, 111)
        self.rect(0, 0, 210, 12, "F")
        self.set_xy(12, 2.5)
        self.set_font("Helvetica", "B", 8.5)
        self.set_text_color(255, 255, 255)
        self.cell(0, 6, "MediInsights  |  Hospital Patient Data Analytics Report", align="L")
        self.ln(14)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("Helvetica", "I", 7.5)
        self.set_text_color(100, 116, 139)
        self.cell(
            0,
            6,
            _pdf_safe(
                f"Educational & analytical use only (not for medical diagnosis)  |  Page {self.page_no()}"
            ),
            align="C",
        )


def build_summary_dict(
    df: pd.DataFrame,
    col_map: dict[str, str | None] | None,
    dataset_name: str,
    mode_label: str,
    cleaning_log: list[str] | None = None,
) -> dict[str, Any]:
    """Assemble a JSON-serializable analytical summary dictionary."""
    profile = get_dataset_profile(df)
    kpis = calculate_dashboard_kpis(df, col_map)
    insights = generate_automated_insights(df, col_map)

    return {
        "project": "MediInsights - Hospital Patient Data Analytics Platform",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "dataset": {
            "name": dataset_name,
            "mode": mode_label,
            "rows": profile["rows"],
            "columns": profile["columns"],
            "missing_cells": profile["total_missing"],
            "missing_pct": profile["missing_pct"],
            "duplicate_rows": profile["duplicate_rows"],
            "memory_kb": profile["memory_kb"],
        },
        "kpis": kpis,
        "cleaning_log": cleaning_log or [],
        "observations": insights["observations"],
        "considerations": insights["considerations"],
    }


def generate_summary_json_bytes(
    df: pd.DataFrame,
    col_map: dict[str, str | None] | None,
    dataset_name: str,
    mode_label: str,
    cleaning_log: list[str] | None = None,
) -> bytes:
    """Export analytical summary as UTF-8 JSON bytes."""
    summary = build_summary_dict(df, col_map, dataset_name, mode_label, cleaning_log)
    return json.dumps(summary, indent=2, default=str).encode("utf-8")


def generate_summary_text(
    df: pd.DataFrame,
    col_map: dict[str, str | None] | None,
    dataset_name: str,
    mode_label: str,
    cleaning_log: list[str] | None = None,
) -> str:
    """Generate a readable Markdown/text executive summary."""
    summary = build_summary_dict(df, col_map, dataset_name, mode_label, cleaning_log)
    ds = summary["dataset"]
    k = summary["kpis"]
    lines = [
        "# MediInsights — Analytical Summary Report",
        f"Generated: {summary['generated_at']}",
        f"Dataset: {ds['name']} ({ds['mode']})",
        "",
        "## Dataset Overview",
        f"- Rows: {ds['rows']:,}",
        f"- Columns: {ds['columns']}",
        f"- Missing Cells: {ds['missing_cells']:,} ({ds['missing_pct']:.2f}%)",
        f"- Exact Duplicates: {ds['duplicate_rows']:,}",
        "",
        "## Key Performance Indicators (KPIs)",
        f"- Total Records: {k['total_records']:,}",
        f"- Unique Patients: {k['unique_patients'] if k['unique_patients'] is not None else 'N/A'}",
        f"- Total Admissions: {k['total_admissions']:,}",
        f"- Average Age: {k['avg_age'] if k['avg_age'] is not None else 'N/A'}",
        f"- Male / Female Count: {k['male_count']} / {k['female_count']}",
        f"- Distinct Medical Conditions: {k['num_conditions']}",
        f"- Avg Length of Stay (Days): {k['avg_los'] if k['avg_los'] is not None else 'N/A'}",
        f"- 30-Day Readmission Rate (%): {k['readmission_rate'] if k['readmission_rate'] is not None else 'N/A'}",
        "",
        "## Automated Observations",
    ]
    for obs in summary["observations"]:
        lines.append(f"- [{obs['category']}] {obs['title']}: {obs['detail']}")

    if summary["cleaning_log"]:
        lines.extend(["", "## Data Cleaning Log"])
        for step in summary["cleaning_log"]:
            lines.append(f"- {step}")

    lines.extend(["", "## Analytical Considerations"])
    for note in summary["considerations"]:
        lines.append(f"- [{note['category']}] {note['title']}: {note['detail']}")

    return "\n".join(lines)


def generate_pdf_report_bytes(
    df: pd.DataFrame,
    col_map: dict[str, str | None] | None,
    dataset_name: str,
    mode_label: str,
    cleaning_log: list[str] | None = None,
    is_synthetic: bool = True,
) -> bytes:
    """Build a polished multi-page PDF report with KPIs, tables, insights, and charts."""
    summary = build_summary_dict(df, col_map, dataset_name, mode_label, cleaning_log)
    ds = summary["dataset"]
    k = summary["kpis"]
    stats_df = calculate_all_numeric_stats(df)
    adm = analyze_admissions(df, col_map)
    cond = analyze_medical_conditions(df, col_map)
    corr = calculate_correlation_matrix(df)

    pdf = MediInsightsPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    # Cover header banner
    pdf.set_fill_color(11, 60, 111)
    pdf.rect(0, 0, 210, 44, "F")
    pdf.set_fill_color(77, 163, 255)
    pdf.rect(0, 44, 210, 2.5, "F")

    pdf.set_xy(14, 11)
    pdf.set_font("Helvetica", "B", 23)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 10, "MediInsights Analytics Report", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(14)
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(219, 234, 254)
    pdf.cell(0, 7, "Hospital Patient Data Analytics, Quality Summary & Visual Insights", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(14)
    pdf.set_font("Helvetica", "", 8.8)
    label_type = "SYNTHETIC DEMO DATA" if is_synthetic else "UPLOADED DATA"
    pdf.cell(
        0,
        6,
        _pdf_safe(f"Generated: {summary['generated_at']}  |  Source: {dataset_name} ({mode_label})  |  {label_type}"),
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.set_y(54)

    def section_heading(title: str) -> None:
        pdf.set_font("Helvetica", "B", 12.5)
        pdf.set_text_color(11, 60, 111)
        pdf.cell(0, 8, _pdf_safe(title), new_x="LMARGIN", new_y="NEXT")
        pdf.set_draw_color(21, 101, 192)
        pdf.set_line_width(0.5)
        pdf.line(pdf.get_x(), pdf.get_y(), 196, pdf.get_y())
        pdf.ln(3.5)

    # 1. Dataset overview & KPI grid
    section_heading("1. Dataset Overview & Executive KPIs")
    kpi_items = [
        ("Total Records", f"{k['total_records']:,}"),
        ("Unique Patients", f"{k['unique_patients']:,}" if k["unique_patients"] is not None else "N/A"),
        ("Avg Patient Age", f"{k['avg_age']:.1f} yrs" if k["avg_age"] is not None else "N/A"),
        ("Median Age", f"{k['median_age']:.1f} yrs" if k["median_age"] is not None else "N/A"),
        ("Male Patients", f"{k['male_count']:,}" if k["male_count"] is not None else "N/A"),
        ("Female Patients", f"{k['female_count']:,}" if k["female_count"] is not None else "N/A"),
        ("Conditions", f"{k['num_conditions']:,}" if k["num_conditions"] is not None else "N/A"),
        ("Avg Stay (LOS)", f"{k['avg_los']:.1f} days" if k["avg_los"] is not None else "N/A"),
    ]
    start_x = 14
    card_w = 44
    card_h = 17
    gap = 2.6
    for i, (lbl, val) in enumerate(kpi_items):
        row = i // 4
        col = i % 4
        x = start_x + col * (card_w + gap)
        y = 66 + row * (card_h + 3.5)
        pdf.set_fill_color(244, 247, 251)
        pdf.set_draw_color(203, 213, 225)
        pdf.rect(x, y, card_w, card_h, "DF")
        pdf.set_fill_color(21, 101, 192)
        pdf.rect(x, y, card_w, 1.5, "F")
        pdf.set_xy(x + 2.5, y + 3)
        pdf.set_font("Helvetica", "B", 7.2)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(card_w - 5, 4, _pdf_safe(lbl.upper()))
        pdf.set_xy(x + 2.5, y + 8)
        pdf.set_font("Helvetica", "B", 11.5)
        pdf.set_text_color(11, 60, 111)
        pdf.cell(card_w - 5, 6, _pdf_safe(val))

    pdf.set_y(108)
    pdf.set_font("Helvetica", "", 9.2)
    pdf.set_text_color(51, 65, 85)
    pdf.multi_cell(
        0,
        5,
        _pdf_safe(
            f"Active table shape: {ds['rows']:,} rows x {ds['columns']} columns  |  "
            f"Missing cells: {ds['missing_cells']:,} ({ds['missing_pct']:.2f}%)  |  "
            f"Exact duplicates: {ds['duplicate_rows']:,}  |  Memory: {ds['memory_kb']:.1f} KB"
        ),
    )
    pdf.ln(3)

    # 2. Data Cleaning Summary
    if cleaning_log:
        section_heading("2. Data Cleaning Summary")
        pdf.set_font("Helvetica", "", 8.8)
        pdf.set_text_color(51, 65, 85)
        for step in cleaning_log[:10]:
            pdf.multi_cell(0, 4.6, _pdf_safe(f"- {step}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

    # 3. Key Automated Observations
    section_heading("3. Key Analytical Observations")
    pdf.set_font("Helvetica", "", 8.8)
    for obs in summary["observations"][:8]:
        pdf.set_font("Helvetica", "B", 8.8)
        pdf.set_text_color(11, 60, 111)
        pdf.multi_cell(0, 4.6, _pdf_safe(f"- [{obs['category']}] {obs['title']}"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 8.4)
        pdf.set_text_color(51, 65, 85)
        pdf.set_x(16)
        pdf.multi_cell(0, 4.3, _pdf_safe(obs["detail"]), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

    # Page 2: Statistical Table & Charts
    pdf.add_page()
    if not stats_df.empty:
        section_heading("4. Numeric Statistical Summary")
        display_cols = ["Column", "count", "mean", "median", "std", "min", "max"]
        col_widths = [50, 16, 23, 23, 23, 23, 23]
        pdf.set_fill_color(11, 60, 111)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 8.0)
        for col_name, w in zip(display_cols, col_widths):
            pdf.cell(w, 6.5, _pdf_safe(col_name.title()), border=1, align="C", fill=True)
        pdf.ln()

        pdf.set_font("Helvetica", "", 7.8)
        pdf.set_text_color(30, 41, 59)
        for r_idx, row in stats_df.head(10).iterrows():
            fill = r_idx % 2 == 1
            pdf.set_fill_color(244, 247, 251)
            for col_name, w in zip(display_cols, col_widths):
                val = row[col_name]
                txt = str(val)[:26] if col_name == "Column" else (f"{val:,.2f}" if pd.notna(val) and isinstance(val, (int, float)) else str(val))
                pdf.cell(w, 6, _pdf_safe(txt), border=1, align="L" if col_name == "Column" else "R", fill=fill)
            pdf.ln()
        pdf.ln(5)

    # Embed visual charts safely
    section_heading("5. Visual Analytics Highlights")
    if not cond["condition_df"].empty:
        fig_c = mpl_condition_bar(cond["condition_df"], top_n=10)
        img_bytes = fig_to_png_bytes(fig_c, close_after=True)
        pdf.image(BytesIO(img_bytes), x=14, w=182)
        pdf.ln(4)

    if not adm["monthly_trend"].empty:
        fig_a = mpl_admission_trend(adm["monthly_trend"])
        img_bytes = fig_to_png_bytes(fig_a, close_after=True)
        if pdf.get_y() > 195:
            pdf.add_page()
        pdf.image(BytesIO(img_bytes), x=14, w=182)
        pdf.ln(4)

    if not corr.empty and corr.shape[0] >= 2:
        pdf.add_page()
        section_heading("6. Correlation Matrix & Considerations")
        fig_h = mpl_correlation_heatmap(corr)
        img_bytes = fig_to_png_bytes(fig_h, close_after=True)
        pdf.image(BytesIO(img_bytes), x=20, w=170)
        pdf.ln(6)

        pdf.set_font("Helvetica", "B", 9.5)
        pdf.set_text_color(11, 60, 111)
        pdf.cell(0, 6, "Analytical Scope & Considerations", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 8.6)
        pdf.set_text_color(51, 65, 85)
        for note in summary["considerations"]:
            pdf.multi_cell(0, 4.6, _pdf_safe(f"- {note['title']}: {note['detail']}"), new_x="LMARGIN", new_y="NEXT")

    plt.close("all")
    return bytes(pdf.output())
