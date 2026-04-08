import io
import datetime
import streamlit as st
import pandas as pd

# ── Optional deps ──────────────────────────────────────────────────────────────
try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                    Paragraph, Spacer, HRFlowable)
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    import openpyxl
    from openpyxl.styles import (Font, PatternFill, Alignment,
                                  Border, Side, GradientFill)
    from openpyxl.utils import get_column_letter
    from openpyxl.chart import BarChart, Reference
    XLSX_AVAILABLE = True
except ImportError:
    XLSX_AVAILABLE = False


# ── Helper ─────────────────────────────────────────────────────────────────────

def _now_str():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

def _today_str():
    return datetime.datetime.now().strftime("%d %b %Y")


# ══════════════════════════════════════════════════════════════════════════════
# PDF EXPORT
# ══════════════════════════════════════════════════════════════════════════════

def generate_pdf_report(data: dict, opt_df: pd.DataFrame = None) -> bytes:
    """
    Builds a multi-section PDF inventory report.
    Returns raw bytes suitable for st.download_button.
    """
    if not PDF_AVAILABLE:
        raise ImportError("reportlab not installed. Run: pip install reportlab")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )

    styles = getSampleStyleSheet()
    accent = colors.HexColor("#4CAF50")
    dark    = colors.HexColor("#212529")
    muted   = colors.HexColor("#6c757d")

    h1 = ParagraphStyle("h1", parent=styles["Heading1"],
                         fontSize=20, textColor=dark, spaceAfter=4)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"],
                         fontSize=13, textColor=accent, spaceBefore=14, spaceAfter=6)
    body = ParagraphStyle("body", parent=styles["Normal"],
                           fontSize=9, textColor=dark, leading=14)
    sub  = ParagraphStyle("sub", parent=styles["Normal"],
                           fontSize=8, textColor=muted)

    def _table_style(header_color=None):
        hc = header_color or accent
        return TableStyle([
            ("BACKGROUND",   (0,0), (-1,0), hc),
            ("TEXTCOLOR",    (0,0), (-1,0), colors.white),
            ("FONTNAME",     (0,0), (-1,0), "Helvetica-Bold"),
            ("FONTSIZE",     (0,0), (-1,0), 8),
            ("ALIGN",        (0,0), (-1,-1), "CENTER"),
            ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
            ("ROWBACKGROUNDS",(0,1),(-1,-1), [colors.white, colors.HexColor("#f8f9fa")]),
            ("FONTSIZE",     (0,1), (-1,-1), 8),
            ("GRID",         (0,0), (-1,-1), 0.4, colors.HexColor("#dee2e6")),
            ("ROWHEIGHT",    (0,0), (-1,-1), 18),
            ("LEFTPADDING",  (0,0), (-1,-1), 6),
            ("RIGHTPADDING", (0,0), (-1,-1), 6),
        ])

    story = []

    # ── Cover block ────────────────────────────────────────────────────────
    story.append(Paragraph("🥐 BakeryIQ", h1))
    story.append(Paragraph("Inventory & Supply Chain Report", h2))
    story.append(Paragraph(f"Generated: {_now_str()}", sub))
    story.append(HRFlowable(width="100%", thickness=1, color=accent, spaceAfter=14))

    # ── KPI Summary ────────────────────────────────────────────────────────
    sales_df = data.get("sales")
    inv_df   = data.get("inventory")

    if sales_df is not None:
        total_rev    = sales_df["Total Sale Value (INR)"].sum()
        total_orders = len(sales_df)
        avg_order    = total_rev / total_orders if total_orders else 0
    else:
        total_rev = total_orders = avg_order = 0

    reorder_count = 0
    if inv_df is not None:
        reorder_count = (inv_df["Status"] == "Reorder").sum()

    story.append(Paragraph("Executive Summary", h2))
    kpi_data = [
        ["Metric", "Value"],
        ["Total Revenue (INR)", f"₹{total_rev:,.0f}"],
        ["Total Orders",        f"{total_orders:,}"],
        ["Avg Order Value",     f"₹{avg_order:,.2f}"],
        ["Products Needing Reorder", str(reorder_count)],
        ["Report Date",         _today_str()],
    ]
    kpi_table = Table(kpi_data, colWidths=[9*cm, 8*cm])
    kpi_table.setStyle(_table_style())
    story.append(kpi_table)
    story.append(Spacer(1, 12))

    # ── Inventory Status ───────────────────────────────────────────────────
    if inv_df is not None:
        story.append(Paragraph("Inventory Status", h2))
        cols = ["Product Name", "Category", "Current Stock Level",
                "Reorder Level", "Lead Time (Days)", "Status"]
        available = [c for c in cols if c in inv_df.columns]
        rows = [available] + inv_df[available].values.tolist()
        t = Table(rows, colWidths=[4.5*cm, 2.5*cm, 2.5*cm, 2.5*cm, 2.5*cm, 2.5*cm])
        ts = _table_style()
        # Highlight reorder rows
        for i, row in enumerate(inv_df.itertuples(), start=1):
            if getattr(row, "Status", "") == "Reorder":
                ts.add("BACKGROUND", (0,i), (-1,i), colors.HexColor("#fff3cd"))
                ts.add("TEXTCOLOR",  (5,i), (5,i),  colors.HexColor("#e74c3c"))
        t.setStyle(ts)
        story.append(t)
        story.append(Spacer(1, 12))

    # ── Replenishment Plan ─────────────────────────────────────────────────
    if opt_df is not None and len(opt_df):
        story.append(Paragraph("Smart Replenishment Plan", h2))
        story.append(Paragraph(
            "EOQ and Safety Stock calculated using Z·σ·√L formula (95% service level).", body))
        story.append(Spacer(1, 6))
        cols = opt_df.columns.tolist()
        rows = [cols] + opt_df.values.tolist()
        t = Table(rows)
        ts = _table_style(colors.HexColor("#2c3e50"))
        for i, row in opt_df.iterrows():
            if row.get("Status") == "REORDER":
                ts.add("BACKGROUND", (0,i+1), (-1,i+1), colors.HexColor("#ffeaa7"))
        t.setStyle(ts)
        story.append(t)
        story.append(Spacer(1, 12))

    # ── Top Products ───────────────────────────────────────────────────────
    if sales_df is not None:
        story.append(Paragraph("Top 10 Products by Revenue", h2))
        top10 = (sales_df.groupby("Product Name")["Total Sale Value (INR)"]
                         .sum().nlargest(10).reset_index())
        top10.columns = ["Product", "Revenue (INR)"]
        top10["Revenue (INR)"] = top10["Revenue (INR)"].apply(lambda x: f"₹{x:,.0f}")
        rows = [top10.columns.tolist()] + top10.values.tolist()
        t = Table(rows, colWidths=[11*cm, 6*cm])
        t.setStyle(_table_style())
        story.append(t)

    doc.build(story)
    return buf.getvalue()


# ══════════════════════════════════════════════════════════════════════════════
# EXCEL EXPORT
# ══════════════════════════════════════════════════════════════════════════════

def generate_excel_report(data: dict, opt_df: pd.DataFrame = None) -> bytes:
    """
    Builds a styled multi-sheet Excel workbook.
    Returns raw bytes suitable for st.download_button.
    """
    if not XLSX_AVAILABLE:
        raise ImportError("openpyxl not installed. Run: pip install openpyxl")

    buf = io.BytesIO()
    wb  = openpyxl.Workbook()

    green  = "FF4CAF50"
    dark   = "FF212529"
    light  = "FFF8F9FA"
    yellow = "FFFFF3CD"
    red    = "FFFFE0E0"

    header_font  = Font(bold=True, color="FFFFFFFF", size=10)
    header_fill  = PatternFill("solid", fgColor=green)
    alt_fill     = PatternFill("solid", fgColor=light)
    center_align = Alignment(horizontal="center", vertical="center")
    thin_border  = Border(
        left=Side(style="thin", color="FFDEE2E6"),
        right=Side(style="thin", color="FFDEE2E6"),
        top=Side(style="thin", color="FFDEE2E6"),
        bottom=Side(style="thin", color="FFDEE2E6"),
    )

    def _write_sheet(ws, df: pd.DataFrame, title: str):
        """Write a DataFrame to a worksheet with formatting."""
        # Sheet title row
        ws.append([title])
        ws.append([f"Generated: {_now_str()}"])
        ws.append([])

        # Header
        ws.append(df.columns.tolist())
        header_row = ws.max_row
        for cell in ws[header_row]:
            cell.font  = header_font
            cell.fill  = header_fill
            cell.alignment = center_align
            cell.border = thin_border

        # Data rows
        for r_idx, row in enumerate(df.itertuples(index=False), start=header_row+1):
            ws.append(list(row))
            fill = alt_fill if r_idx % 2 == 0 else None
            for cell in ws[r_idx]:
                cell.alignment = center_align
                cell.border    = thin_border
                if fill:
                    cell.fill = fill

        # Auto-width
        for col in ws.columns:
            max_len = max((len(str(c.value or "")) for c in col), default=10)
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + 4, 40)

        # Freeze header
        ws.freeze_panes = ws.cell(row=header_row+1, column=1)

    # ── Sheet 1: Inventory ─────────────────────────────────────────────────
    ws1 = wb.active
    ws1.title = "Inventory"
    if data.get("inventory") is not None:
        _write_sheet(ws1, data["inventory"], "Inventory Status Report")
        # Highlight reorder rows
        inv_df = data["inventory"]
        for i, row in enumerate(inv_df.itertuples(), start=5):
            if getattr(row, "Status", "") == "Reorder":
                for cell in ws1[i]:
                    cell.fill = PatternFill("solid", fgColor="FFFFF3CD")

    # ── Sheet 2: Sales Summary ─────────────────────────────────────────────
    ws2 = wb.create_sheet("Sales Summary")
    if data.get("sales") is not None:
        sales_df = data["sales"]
        top_products = (sales_df.groupby("Product Name")
                                .agg({"Quantity Sold": "sum",
                                      "Total Sale Value (INR)": "sum"})
                                .reset_index()
                                .sort_values("Total Sale Value (INR)", ascending=False))
        _write_sheet(ws2, top_products, "Sales Summary by Product")

        # Bar chart
        chart = BarChart()
        chart.type = "col"
        chart.title = "Revenue by Product"
        chart.y_axis.title = "Revenue (INR)"
        chart.x_axis.title = "Product"
        chart.height = 12
        chart.width  = 20
        n = len(top_products)
        data_ref   = Reference(ws2, min_col=3, min_row=4, max_row=4+n)
        labels_ref = Reference(ws2, min_col=1, min_row=5, max_row=4+n)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(labels_ref)
        ws2.add_chart(chart, "F5")

    # ── Sheet 3: Replenishment ─────────────────────────────────────────────
    ws3 = wb.create_sheet("Replenishment Plan")
    if opt_df is not None and len(opt_df):
        _write_sheet(ws3, opt_df, "Smart Replenishment Plan")
        for i, row in enumerate(opt_df.itertuples(), start=5):
            status = getattr(row, "Status", "")
            fill_color = "FFFFF3CD" if status == "REORDER" else ("FFE0F0E0" if status == "OK" else "FFFFE0E0")
            for cell in ws3[i]:
                cell.fill = PatternFill("solid", fgColor=fill_color)

    # ── Sheet 4: Suppliers ─────────────────────────────────────────────────
    ws4 = wb.create_sheet("Suppliers")
    if data.get("suppliers") is not None:
        _write_sheet(ws4, data["suppliers"], "Supplier Master Data")

    # ── Sheet 5: Manufacturing ─────────────────────────────────────────────
    ws5 = wb.create_sheet("Manufacturing")
    if data.get("manufacturing") is not None:
        mfg = data["manufacturing"].copy()
        # Only most recent 500 batches to keep file size sane
        mfg = mfg.tail(500)
        _write_sheet(ws5, mfg, "Manufacturing Batches (Recent 500)")

    wb.save(buf)
    return buf.getvalue()


# ══════════════════════════════════════════════════════════════════════════════
# STREAMLIT EXPORT UI
# ══════════════════════════════════════════════════════════════════════════════

def render_export_page(data: dict, opt_df: pd.DataFrame = None):
    """Renders the full Export Reports page."""
    st.title("📤 Export Reports")
    st.markdown("Download your inventory data as a formatted PDF or Excel workbook.")

    col1, col2 = st.columns(2)

    # ── PDF ────────────────────────────────────────────────────────────────
    with col1:
        st.markdown("""
            <div style="border:1px solid #e0e0e0; border-radius:12px; padding:24px; text-align:center;">
                <div style="font-size:2.5rem;">📄</div>
                <div style="font-size:1.1rem; font-weight:600; margin:8px 0;">PDF Report</div>
                <div style="color:#888; font-size:0.85rem; margin-bottom:16px;">
                    Executive summary · Inventory table · Replenishment plan · Top products
                </div>
            </div>
        """, unsafe_allow_html=True)
        st.markdown("")

        if not PDF_AVAILABLE:
            st.warning("Install reportlab: `pip install reportlab`")
        else:
            if st.button("Generate PDF", use_container_width=True, key="gen_pdf"):
                with st.spinner("Building PDF report..."):
                    try:
                        pdf_bytes = generate_pdf_report(data, opt_df)
                        fname = f"BakeryIQ_Report_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
                        st.download_button(
                            label="⬇️ Download PDF",
                            data=pdf_bytes,
                            file_name=fname,
                            mime="application/pdf",
                            use_container_width=True
                        )
                        st.success("PDF ready!")
                    except Exception as e:
                        st.error(f"PDF generation failed: {e}")

    # ── Excel ──────────────────────────────────────────────────────────────
    with col2:
        st.markdown("""
            <div style="border:1px solid #e0e0e0; border-radius:12px; padding:24px; text-align:center;">
                <div style="font-size:2.5rem;">📊</div>
                <div style="font-size:1.1rem; font-weight:600; margin:8px 0;">Excel Workbook</div>
                <div style="color:#888; font-size:0.85rem; margin-bottom:16px;">
                    5 sheets · Inventory · Sales · Replenishment · Suppliers · Manufacturing
                </div>
            </div>
        """, unsafe_allow_html=True)
        st.markdown("")

        if not XLSX_AVAILABLE:
            st.warning("Install openpyxl: `pip install openpyxl`")
        else:
            if st.button("Generate Excel", use_container_width=True, key="gen_xlsx"):
                with st.spinner("Building Excel workbook..."):
                    try:
                        xlsx_bytes = generate_excel_report(data, opt_df)
                        fname = f"BakeryIQ_Report_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
                        st.download_button(
                            label="⬇️ Download Excel",
                            data=xlsx_bytes,
                            file_name=fname,
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            use_container_width=True
                        )
                        st.success("Excel workbook ready!")
                    except Exception as e:
                        st.error(f"Excel generation failed: {e}")

    # ── What's included ────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("#### What's included in each export")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("""
        **PDF Report**
        - Executive KPI summary (revenue, orders, reorder count)
        - Full inventory status table (reorder rows highlighted)
        - Smart replenishment plan with EOQ & safety stock
        - Top 10 products by revenue
        """)
    with c2:
        st.markdown("""
        **Excel Workbook (5 sheets)**
        - `Inventory` — all products with status highlights
        - `Sales Summary` — revenue by product + bar chart
        - `Replenishment Plan` — EOQ, safety stock, reorder points
        - `Suppliers` — full supplier master data
        - `Manufacturing` — recent production batches
        """)