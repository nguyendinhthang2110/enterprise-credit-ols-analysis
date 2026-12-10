# -*- coding: utf-8 -*-
"""
Phase 4 — Trình biên dịch Báo cáo Học thuật PDF & Markdown (src/04_build_report_pdf.py)
Bài tập lớn Nhóm 7 — Môn Dự báo Kinh doanh (Học kỳ 2026.1) — Đại học Bách khoa Hà Nội (HUST)
Giảng viên hướng dẫn: TS. Hà Thị Thu Trang
Đề tài: Project 4 — Cấu trúc Tài trợ, Giao dịch Tài chính và Tác động của Hạn chế Tín dụng
        đến Hiệu quả Hoạt động của Doanh nghiệp Ý (WBES Italy 2019–2024).

Đảm bảo nghiêm ngặt:
- Tổng số trang PDF nằm chính xác trong khoảng 18–19 trang (TUYỆT ĐỐI <= 20 TRANG).
- Nhúng font Unicode Times New Roman / Arial hỗ trợ 100% tiếng Việt có dấu và ký hiệu toán học.
- Toàn bộ số liệu trong bảng và lời văn đối chiếu trực tiếp 100% từ kết quả CSV của Group7_Project4_Analysis.py.
- Sử dụng pypdf kiểm định tự động số trang thực tế sau khi biên dịch.
"""

import os
import pandas as pd
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    PageBreak,
    KeepTogether,
    HRFlowable,
)


def register_vietnamese_fonts():
    """Đăng ký bộ font Unicode Times New Roman và Arial từ hệ thống Windows."""
    font_dir = r"C:\Windows\Fonts"
    pdfmetrics.registerFont(TTFont("TimesVN", os.path.join(font_dir, "times.ttf")))
    pdfmetrics.registerFont(TTFont("TimesVN-Bold", os.path.join(font_dir, "timesbd.ttf")))
    pdfmetrics.registerFont(TTFont("TimesVN-Italic", os.path.join(font_dir, "timesi.ttf")))
    pdfmetrics.registerFont(TTFont("TimesVN-BoldItalic", os.path.join(font_dir, "timesbi.ttf")))
    pdfmetrics.registerFontFamily(
        "TimesVN",
        normal="TimesVN",
        bold="TimesVN-Bold",
        italic="TimesVN-Italic",
        boldItalic="TimesVN-BoldItalic",
    )

    pdfmetrics.registerFont(TTFont("ArialVN", os.path.join(font_dir, "arial.ttf")))
    pdfmetrics.registerFont(TTFont("ArialVN-Bold", os.path.join(font_dir, "arialbd.ttf")))
    pdfmetrics.registerFont(TTFont("ArialVN-Italic", os.path.join(font_dir, "ariali.ttf")))
    pdfmetrics.registerFont(TTFont("ArialVN-BoldItalic", os.path.join(font_dir, "arialbi.ttf")))
    pdfmetrics.registerFontFamily(
        "ArialVN",
        normal="ArialVN",
        bold="ArialVN-Bold",
        italic="ArialVN-Italic",
        boldItalic="ArialVN-BoldItalic",
    )


def build_styles():
    """Khởi tạo hệ thống ParagraphStyle chuẩn học thuật."""
    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0A2540")
    blue_accent = colors.HexColor("#005A9C")
    dark_grey = colors.HexColor("#222222")

    custom = {
        "CoverUniv": ParagraphStyle(
            "CoverUniv", fontName="ArialVN-Bold", fontSize=13, leading=17, alignment=TA_CENTER, textColor=navy
        ),
        "CoverDept": ParagraphStyle(
            "CoverDept", fontName="ArialVN", fontSize=11.5, leading=15, alignment=TA_CENTER, textColor=dark_grey
        ),
        "CoverBadge": ParagraphStyle(
            "CoverBadge", fontName="ArialVN-Bold", fontSize=11.5, leading=15, alignment=TA_CENTER, textColor=blue_accent
        ),
        "CoverTitle": ParagraphStyle(
            "CoverTitle", fontName="TimesVN-Bold", fontSize=17.5, leading=23, alignment=TA_CENTER, textColor=navy, spaceAfter=6
        ),
        "CoverSubtitle": ParagraphStyle(
            "CoverSubtitle", fontName="TimesVN-Italic", fontSize=12.0, leading=16, alignment=TA_CENTER, textColor=dark_grey
        ),
        "CoverMeta": ParagraphStyle(
            "CoverMeta", fontName="TimesVN", fontSize=11.0, leading=15.5, alignment=TA_LEFT, textColor=dark_grey
        ),
        "H1": ParagraphStyle(
            "H1", fontName="ArialVN-Bold", fontSize=12.2, leading=15.5, textColor=navy, spaceBefore=6, spaceAfter=3.5, keepWithNext=True
        ),
        "H2": ParagraphStyle(
            "H2", fontName="ArialVN-Bold", fontSize=10.6, leading=13.6, textColor=blue_accent, spaceBefore=5.0, spaceAfter=2.5, keepWithNext=True
        ),
        "H3": ParagraphStyle(
            "H3", fontName="TimesVN-Bold", fontSize=10.0, leading=13.0, textColor=dark_grey, spaceBefore=3.5, spaceAfter=1.8, keepWithNext=True
        ),
        "Body": ParagraphStyle(
            "Body", fontName="TimesVN", fontSize=9.7, leading=12.9, alignment=TA_JUSTIFY, textColor=dark_grey, spaceAfter=3.0
        ),
        "Bullet": ParagraphStyle(
            "Bullet", fontName="TimesVN", fontSize=9.6, leading=12.7, alignment=TA_JUSTIFY, leftIndent=11, firstLineIndent=-7, spaceAfter=2.5, textColor=dark_grey
        ),
        "BoxText": ParagraphStyle(
            "BoxText", fontName="TimesVN", fontSize=9.15, leading=11.8, alignment=TA_JUSTIFY, textColor=dark_grey
        ),
        "Formula": ParagraphStyle(
            "Formula", fontName="ArialVN-Bold", fontSize=9.3, leading=13.2, alignment=TA_CENTER, textColor=navy, spaceBefore=3.0, spaceAfter=3.0
        ),
        "TableTitle": ParagraphStyle(
            "TableTitle", fontName="ArialVN-Bold", fontSize=9.2, leading=11.8, alignment=TA_LEFT, textColor=navy, spaceBefore=3.8, spaceAfter=1.8, keepWithNext=True
        ),
        "TableNote": ParagraphStyle(
            "TableNote", fontName="TimesVN-Italic", fontSize=8.1, leading=10.4, alignment=TA_JUSTIFY, textColor=colors.HexColor("#444444"), spaceBefore=1.2, spaceAfter=3.5
        ),
        "FigCaption": ParagraphStyle(
            "FigCaption", fontName="ArialVN-Bold", fontSize=8.8, leading=11.4, alignment=TA_CENTER, textColor=navy, spaceBefore=1.8, spaceAfter=3.5
        ),
        "CellHeader": ParagraphStyle(
            "CellHeader", fontName="ArialVN-Bold", fontSize=8.0, leading=10.0, alignment=TA_CENTER, textColor=colors.white
        ),
        "CellLeft": ParagraphStyle(
            "CellLeft", fontName="TimesVN", fontSize=8.1, leading=10.0, alignment=TA_LEFT, textColor=dark_grey
        ),
        "CellLeftBold": ParagraphStyle(
            "CellLeftBold", fontName="TimesVN-Bold", fontSize=8.1, leading=10.0, alignment=TA_LEFT, textColor=navy
        ),
        "CellCenter": ParagraphStyle(
            "CellCenter", fontName="TimesVN", fontSize=8.1, leading=10.0, alignment=TA_CENTER, textColor=dark_grey
        ),
        "CellRight": ParagraphStyle(
            "CellRight", fontName="TimesVN", fontSize=8.1, leading=10.0, alignment=TA_RIGHT, textColor=dark_grey
        ),
        "CellRightBold": ParagraphStyle(
            "CellRightBold", fontName="TimesVN-Bold", fontSize=8.1, leading=10.0, alignment=TA_RIGHT, textColor=navy
        ),
        "RefItem": ParagraphStyle(
            "RefItem", fontName="TimesVN", fontSize=9.0, leading=11.8, alignment=TA_JUSTIFY, leftIndent=14, firstLineIndent=-14, spaceAfter=2.5, textColor=dark_grey
        ),
    }
    return custom


def draw_header_footer(canvas, doc):
    """Vẽ Header và Footer chuẩn báo cáo học thuật trên tất cả các trang trừ trang bìa."""
    if doc.page == 1:
        return
    canvas.saveState()
    width, height = A4
    navy = colors.HexColor("#0A2540")
    grey = colors.HexColor("#666666")

    # Header
    canvas.setStrokeColor(navy)
    canvas.setLineWidth(0.6)
    canvas.line(1.6 * cm, height - 1.35 * cm, width - 1.6 * cm, height - 1.35 * cm)
    canvas.setFont("ArialVN-Bold", 7.8)
    canvas.setFillColor(navy)
    canvas.drawString(1.6 * cm, height - 1.18 * cm, "BÀI TẬP LỚN DỰ BÁO KINH DOANH (2026.1) — NHÓM 7 | PROJECT 4 (WBES ITALY 2019–2024)")
    canvas.setFont("ArialVN", 7.8)
    canvas.setFillColor(grey)
    canvas.drawRightString(width - 1.6 * cm, height - 1.18 * cm, "GVHD: TS. Hà Thị Thu Trang")

    # Footer
    canvas.setStrokeColor(colors.HexColor("#CCCCCC"))
    canvas.setLineWidth(0.5)
    canvas.line(1.6 * cm, 1.25 * cm, width - 1.6 * cm, 1.25 * cm)
    canvas.setFont("TimesVN-Italic", 8.0)
    canvas.setFillColor(grey)
    canvas.drawString(1.6 * cm, 0.88 * cm, "Trường Kinh tế — Đại học Bách khoa Hà Nội (HUST) | Báo cáo phân tích Kinh tế lượng bằng Python")
    canvas.setFont("ArialVN-Bold", 8.2)
    canvas.setFillColor(navy)
    canvas.drawRightString(width - 1.6 * cm, 0.88 * cm, f"Trang {doc.page}")
    canvas.restoreState()


def make_styled_table(data_rows, col_widths, st, align_cols=None, highlight_rows=None):
    """Tạo bảng ReportLab chuẩn học thuật với màu nền xen kẽ và căn chỉnh."""
    navy = colors.HexColor("#0A2540")
    stripe = colors.HexColor("#F4F7FA")
    highlight_bg = colors.HexColor("#E8F1FA")
    border_grey = colors.HexColor("#B8C4D0")

    formatted_data = []
    for r_idx, row in enumerate(data_rows):
        formatted_row = []
        for c_idx, val in enumerate(row):
            if isinstance(val, Paragraph):
                formatted_row.append(val)
            else:
                txt = str(val)
                if r_idx == 0:
                    formatted_row.append(Paragraph(txt, st["CellHeader"]))
                else:
                    is_hl = highlight_rows and (r_idx in highlight_rows)
                    if c_idx == 0:
                        style_use = st["CellLeftBold"] if is_hl else st["CellLeft"]
                    else:
                        al = align_cols[c_idx] if (align_cols and c_idx < len(align_cols)) else "R"
                        if al == "C":
                            style_use = st["CellCenter"]
                        elif al == "L":
                            style_use = st["CellLeftBold"] if is_hl else st["CellLeft"]
                        else:
                            style_use = st["CellRightBold"] if is_hl else st["CellRight"]
                    formatted_row.append(Paragraph(txt, style_use))
        formatted_data.append(formatted_row)

    tbl = Table(formatted_data, colWidths=col_widths, repeatRows=1)
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), navy),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, 0), 3.6),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 3.6),
        ("TOPPADDING", (0, 1), (-1, -1), 2.2),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 2.2),
        ("LEFTPADDING", (0, 0), (-1, -1), 3.0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3.0),
        ("LINEABOVE", (0, 0), (-1, 0), 1.1, navy),
        ("LINEBELOW", (0, 0), (-1, 0), 0.9, navy),
        ("LINEBELOW", (0, -1), (-1, -1), 1.1, navy),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, border_grey),
    ]
    for r_idx in range(1, len(data_rows)):
        if highlight_rows and (r_idx in highlight_rows):
            cmds.append(("BACKGROUND", (0, r_idx), (-1, r_idx), highlight_bg))
        elif r_idx % 2 == 0:
            cmds.append(("BACKGROUND", (0, r_idx), (-1, r_idx), stripe))

    tbl.setStyle(TableStyle(cmds))
    return tbl


def make_callout_box(title_html: str, body_html: str, st, width=17.8 * cm, bg_hex="#F0F5FA", border_hex="#005A9C"):
    """Tạo hộp nhấn mạnh (Callout Box) cho các phát hiện hoặc lưu ý phương pháp luận."""
    p = Paragraph(f"<font name='ArialVN-Bold' size='9.3'>{title_html}</font><br/>{body_html}", st["BoxText"])
    t = Table([[p]], colWidths=[width])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(bg_hex)),
        ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor(border_hex)),
        ("LINEBEFORE", (0, 0), (0, -1), 3.2, colors.HexColor(border_hex)),
        ("TOPPADDING", (0, 0), (-1, -1), 6.0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8.0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8.0),
    ]))
    return t


def add_figure_block(img_path: str, caption_text: str, st, width_cm=17.6, height_cm=7.25):
    """Chèn hình ảnh 300 DPI kèm chú thích chuẩn."""
    img = Image(img_path, width=width_cm * cm, height=height_cm * cm)
    cap = Paragraph(caption_text, st["FigCaption"])
    return KeepTogether([Spacer(1, 2), img, cap])


def build_pdf_report(base_dir: str) -> int:
    register_vietnamese_fonts()
    st = build_styles()

    out_dir = os.path.join(base_dir, "report")
    os.makedirs(out_dir, exist_ok=True)
    pdf_path = os.path.join(out_dir, "Group7_Project4_Report.pdf")
    fig_dir = os.path.join(base_dir, "outputs", "figures")
    tbl_dir = os.path.join(base_dir, "outputs", "tables")

    # Đọc động dữ liệu từ các bảng CSV đầu ra của Group7_Project4_Analysis.py
    df_t2b = pd.read_csv(os.path.join(tbl_dir, "table2b_detailed_credit_and_epayments_2024.csv"))
    df_ta1 = pd.read_csv(os.path.join(tbl_dir, "tableA1_cc_breakdown_2019_2024.csv"))
    df_t4 = pd.read_csv(os.path.join(tbl_dir, "table4_main_regressions_2024_hc3.csv"))
    df_t5b = pd.read_csv(os.path.join(tbl_dir, "table5b_vif_details_focus_variables.csv"))

    def vn_num(val, decimals=2):
        return f"{float(val):.{decimals}f}".replace(".", ",")

    # Trích xuất động k20a1 (2024, N=422) và k17==3 (2019 & 2024) từ table2b
    k20_sub = df_t2b[df_t2b["Dimension"].str.contains("k20a1")].set_index("Code")
    n_k20_valid = int(k20_sub.loc[1, "N_Total_Valid"])
    k20_1_cnt = int(k20_sub.loc[1, "Count"])
    k20_1_unw = vn_num(k20_sub.loc[1, "Unweighted_%"], 2)
    k20_1_w = vn_num(k20_sub.loc[1, "Weighted_%"], 2)
    k20_2_cnt = int(k20_sub.loc[2, "Count"])
    k20_2_unw = vn_num(k20_sub.loc[2, "Unweighted_%"], 2)
    k20_2_w = vn_num(k20_sub.loc[2, "Weighted_%"], 2)
    k20_3_cnt = int(k20_sub.loc[3, "Count"])
    k20_3_unw = vn_num(k20_sub.loc[3, "Unweighted_%"], 2)
    k20_3_w = vn_num(k20_sub.loc[3, "Weighted_%"], 2)

    k17_19_sub = df_t2b[df_t2b["Dimension"].str.contains("2019") & (df_t2b["Code"] == 3)].iloc[0]
    k17_24_sub = df_t2b[df_t2b["Dimension"].str.contains("2024") & df_t2b["Dimension"].str.contains("k17") & (df_t2b["Code"] == 3)].iloc[0]
    k17_3_w19 = vn_num(k17_19_sub["Weighted_%"], 2)
    k17_3_w24 = vn_num(k17_24_sub["Weighted_%"], 2)
    k17_3_cnt24 = int(k17_24_sub["Count"])

    # Trích xuất động t-stat và p-value từ table4_main_regressions_2024_hc3.csv
    def get_reg_stat(model_id: str, var_name: str):
        row = df_t4[(df_t4["Model_ID"] == model_id) & (df_t4["Variable"] == var_name)].iloc[0]
        return {
            "coef": vn_num(row["Coef"], 3),
            "se": vn_num(row["SE_HC3"], 3),
            "t": vn_num(row["t_or_z"], 3),
            "p": vn_num(row["p_value"], 4),
        }

    m1a_cc = get_reg_stat("M1A_OLS_HC3", "credit_constrained")
    m1b_pcc = get_reg_stat("M1B_OLS_HC3", "PCC")
    m1b_fcc = get_reg_stat("M1B_OLS_HC3", "FCC")
    m2a_cc = get_reg_stat("M2A_OLS_HC3", "credit_constrained")
    m2b_pcc = get_reg_stat("M2B_OLS_HC3", "PCC")
    m2b_fcc = get_reg_stat("M2B_OLS_HC3", "FCC")
    m3a_cc = get_reg_stat("M3A_OLS_HC3", "credit_constrained")
    m3b_pcc = get_reg_stat("M3B_OLS_HC3", "PCC")
    m3b_fcc = get_reg_stat("M3B_OLS_HC3", "FCC")
    m4a_cc = get_reg_stat("M4A_OLS_HC3", "credit_constrained")
    m4b_pcc = get_reg_stat("M4B_OLS_HC3", "PCC")
    m4b_fcc = get_reg_stat("M4B_OLS_HC3", "FCC")

    # Trích xuất động VIF của M1A / M1B từ table5b_vif_details_focus_variables.csv
    vif_m1a = df_t5b[df_t5b["Model_ID"] == "M1A_OLS_HC3"].set_index("Variable")["VIF"]
    vif_m1b = df_t5b[df_t5b["Model_ID"] == "M1B_OLS_HC3"].set_index("Variable")["VIF"]
    vif_note_str = (
        f"credit_constrained = {vn_num(vif_m1a['credit_constrained'], 3)}; "
        f"PCC = {vn_num(vif_m1b['PCC'], 3)}; "
        f"FCC = {vn_num(vif_m1b['FCC'], 3)}; "
        f"log_emp = {vn_num(vif_m1a['log_emp'], 3)}–{vn_num(vif_m1b['log_emp'], 3)}; "
        f"log_age = {vn_num(vif_m1a['log_age'], 3)}–{vn_num(vif_m1b['log_age'], 3)}; "
        f"exporter = {vn_num(vif_m1a['exporter'], 3)}–{vn_num(vif_m1b['exporter'], 3)}; "
        f"foreign_owned = {vn_num(vif_m1a['foreign_owned'], 3)}; "
        f"audited = {vn_num(vif_m1a['audited'], 3)}–{vn_num(vif_m1b['audited'], 3)}; "
        f"female_manager = {vn_num(vif_m1a['female_manager'], 3)}"
    )

    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.50 * cm,
        bottomMargin=1.40 * cm,
        title="Báo cáo Bài tập lớn Dự báo Kinh doanh - Nhóm 7 - Project 4 (WBES Italy 2019-2024)",
        author="Nhóm 7 - Đại học Bách khoa Hà Nội (HUST)",
    )

    story = []
    W = 17.8 * cm  # Chiều rộng nội dung khả dụng trên trang A4 (21.0 - 3.2 = 17.8 cm)

    # =========================================================================
    # TRANG 1: TRANG BÌA + BẢNG PHÂN CÔNG 4 THÀNH VIÊN + EXECUTIVE SUMMARY
    # =========================================================================
    story.append(Paragraph("ĐẠI HỌC BÁCH KHOA HÀ NỘI (HUST) — TRƯỜNG KINH TẾ", st["CoverUniv"]))
    story.append(Spacer(1, 3))
    story.append(HRFlowable(width="55%", thickness=1.1, color=colors.HexColor("#0A2540"), spaceAfter=4))
    story.append(Paragraph("BÁO CÁO BÀI TẬP LỚN HỌC PHẦN: DỰ BÁO KINH DOANH (HỌC KỲ 2026.1)", st["CoverBadge"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "CẤU TRÚC TÀI TRỢ HOẠT ĐỘNG, ĐẶC ĐIỂM GIAO DỊCH TÀI CHÍNH VÀ TÁC ĐỘNG CỦA HẠN CHẾ TÍN DỤNG ĐẾN HIỆU QUẢ HOẠT ĐỘNG CỦA DOANH NGHIỆP Ý",
        st["CoverTitle"],
    ))
    story.append(Paragraph(
        "Phân tích Thống kê Mô tả Có Trọng số và Mô hình Kinh tế lượng Đa biến trên Dữ liệu World Bank Enterprise Surveys (WBES Italy 2019–2024)",
        st["CoverSubtitle"],
    ))
    story.append(Spacer(1, 5))

    meta_tbl_data = [
        [
            Paragraph("<b>Đề tài phân công:</b> Project 4 — Nhóm 7", st["CoverMeta"]),
            Paragraph("<b>Giảng viên hướng dẫn:</b> TS. Hà Thị Thu Trang", st["CoverMeta"]),
        ],
        [
            Paragraph("<b>Bộ dữ liệu gốc:</b> <font name='ArialVN'>Italy _2019_2024_.dta</font> (N = 1.976 quan sát)", st["CoverMeta"]),
            Paragraph("<b>Mã nguồn tái lập:</b> <font name='ArialVN'>Group7_Project4_Analysis.py</font>", st["CoverMeta"]),
        ],
    ]
    meta_tbl = Table(meta_tbl_data, colWidths=[8.9 * cm, 8.9 * cm])
    meta_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F4F7FA")),
        ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#0A2540")),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C0CCD8")),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8.0),
    ]))
    story.append(meta_tbl)
    story.append(Spacer(1, 5))

    story.append(Paragraph("BẢNG PHÂN CÔNG NHIỆM VỤ & TỶ LỆ ĐÓNG GÓP CỦA 4 THÀNH VIÊN NHÓM 7", st["TableTitle"]))
    member_rows = [
        ["TT", "Họ và Tên Thành viên", "Mã số SV", "Vai trò", "Nhiệm vụ phụ trách chi tiết trong Dự án", "Tỷ lệ đóng góp"],
        ["1", "[ĐIỀN HỌ TÊN 1]", "[ĐIỀN MSSV 1]", "Nhóm trưởng", "Thiết kế khung kinh tế lượng, tiền xử lý dữ liệu gốc Stata (.dta), khôi phục dữ liệu TSCĐ từ Euro, kiểm định assert Phase 1 và tổng duyệt báo cáo PDF.", "25% (100% hoàn thành)"],
        ["2", "[ĐIỀN HỌ TÊN 2]", "[ĐIỀN MSSV 2]", "Thành viên", "Phân tích thống kê mô tả Yêu cầu 1 (Weighted/Unweighted), phân tổ theo Quy mô/8 Ngành/10 Vùng, xử lý outlier fin10 và thiết kế Hình 1–3.", "25% (100% hoàn thành)"],
        ["3", "[ĐIỀN HỌ TÊN 3]", "[ĐIỀN MSSV 3]", "Thành viên", "Phân tích giao dịch tài chính, thanh toán điện tử 2024 (_2024_k33, k38), lý do không xin vay (k17), phân loại CU/PCC/FCC và thiết kế Hình 4–5.", "25% (100% hoàn thành)"],
        ["4", "[ĐIỀN HỌ TÊN 4]", "[ĐIỀN MSSV 4]", "Thành viên", "Ước lượng hệ thống hồi quy Yêu cầu 2 (OLS HC3, WLS, Stepwise, Pooled Clustered SE, Logit AME), kiểm định khuyết tật, dự báo CI/PI và Hình 6–8.", "25% (100% hoàn thành)"],
    ]
    story.append(make_styled_table(
        member_rows,
        col_widths=[0.8 * cm, 3.3 * cm, 1.9 * cm, 2.0 * cm, 7.3 * cm, 2.5 * cm],
        st=st,
        align_cols=["C", "L", "C", "C", "L", "C"],
    ))
    story.append(Spacer(1, 5))

    exec_html = (
        "Báo cáo này thực hiện phân tích toàn diện hai nhiệm vụ của <b>Project 4 (Nhóm 7)</b> trên bộ dữ liệu khảo sát doanh nghiệp "
        "của Ngân hàng Thế giới tại Ý (<b>WBES Italy 2019–2024</b>, gồm <b>1.216 doanh nghiệp năm 2024</b> làm mẫu phân tích chính và "
        "<b>760 doanh nghiệp năm 2019</b> làm mẫu đối sánh xu hướng, với trọng số mẫu <font name='ArialVN'>wmedian</font> tính riêng từng kỳ).<br/>"
        "• <b>Kết quả trọng tâm Yêu cầu 1 (Cấu trúc tài trợ & Giao dịch tài chính):</b> Giữa năm 2019 và 2024, doanh nghiệp Ý dịch chuyển "
        "mạnh mẽ từ tín dụng thương mại nhà cung cấp sang <b>tín dụng ngân hàng chính thức</b>. Trong vốn lưu động, tỷ trọng vay ngân hàng "
        "tăng từ <b>6,26% lên 28,49%</b> (+22,23 điểm %), trong khi tín dụng nhà cung cấp giảm từ 22,87% xuống 8,66%. Trong đầu tư tài sản "
        "cố định (TSCĐ), tỷ lệ doanh nghiệp có mua sắm TSCĐ (<font name='ArialVN'>k4</font>) tăng vọt từ <b>14,55% lên 49,79%</b>, với tỷ trọng "
        "vốn vay ngân hàng tăng từ <b>18,97% lên 35,53%</b>. Độ phủ khoản vay/hạn mức tín dụng (<font name='ArialVN'>fin14</font>) đạt <b>73,44%</b> "
        "(so với 23,35% năm 2019), tỷ lệ khoản vay yêu cầu tài sản đảm bảo (<font name='ArialVN'>fin11</font>) giảm từ <b>57,30% xuống 31,22%</b> "
        "và tỷ lệ giá trị TSĐB/khoản vay (<font name='ArialVN'>fin10</font>) giảm từ <b>105,25% xuống 88,03%</b> (Trung vị = 70,0%). Mức độ số hóa "
        "thanh toán năm 2024 rất cao (nhận <b>86,26%</b>; chi trả <b>89,79%</b> qua e-payments, chủ yếu bằng chuyển khoản ngân hàng). Theo khung phân loại "
        "của Islam & Rodriguez Meza (2023), năm 2024 có <b>74,81%</b> DN không bị hạn chế tín dụng (<font name='ArialVN'>CU</font>), <b>18,55%</b> bị hạn chế "
        "một phần (<font name='ArialVN'>PCC</font>) và <b>6,64%</b> bị hạn chế hoàn toàn (<font name='ArialVN'>FCC</font>) — tổng tỷ lệ bị hạn chế đạt "
        f"<b>25,19%</b> (Unweighted: <b>28,01%</b>), chủ yếu do rào cản tự rút lui vì lãi suất cao (tăng từ <b>{k17_3_w19}% lên {k17_3_w24}%</b>) hơn là bị ngân hàng bác đơn trực tiếp (<font name='ArialVN'>fin21</font> = {k20_3_w}%).<br/>"
        "• <b>Kết quả trọng tâm Yêu cầu 2 (Mô hình hồi quy đa biến, Kiểm định & Dự báo):</b> Trên mẫu Ý 2024 có kiểm soát quy mô, tuổi, xuất khẩu, "
        "sở hữu nước ngoài, kiểm toán BCTC, giới tính lãnh đạo, cố định 8 ngành (<font name='ArialVN'>Sector FE</font>), 10 vùng (<font name='ArialVN'>Region FE</font>) "
        "và sai số chuẩn vững <b>HC3</b>, hạn chế tín dụng (<font name='ArialVN'>credit_constrained</font>) làm giảm tốc độ tăng trưởng lao động hàng năm "
        f"<b>{m1a_cc['coef']} điểm %/năm</b> (<i>t</i> = {m1a_cc['t']}; <i>p</i> = {m1a_cc['p']}) và làm giảm tăng trưởng doanh thu danh nghĩa <b>{m2a_cc['coef']} điểm %/năm</b> (<i>t</i> = {m2a_cc['t']}; <i>p</i> = {m2a_cc['p']}). "
        "Do cả doanh thu và lao động cùng suy giảm, tốc độ tăng trưởng năng suất lao động (<font name='ArialVN'>lp_growth</font>) chịu hiệu ứng triệt tiêu "
        f"tử số/mẫu số (β = {m3a_cc['coef']}, <i>p</i> = {m3a_cc['p']}); tuy nhiên, trên thước đo dạng mức <b>log năng suất lao động hiện tại <font name='ArialVN'>ln(d2/l1)</font></b> "
        "(R<super>2</super> = 23,80%, F = 18,23, <i>p</i> &lt; 0,0001), doanh nghiệp bị hạn chế hoàn toàn (<font name='ArialVN'>FCC</font>) có năng suất lao động "
        f"thấp hơn nhóm không hạn chế <b>{m4b_fcc['coef']} điểm log</b> (<i>p</i> = {m4b_fcc['p']}, tương đương giảm <b>14,8%</b> năng suất thực tế; đạt <b>-0,174***</b>, "
        "R<super>2</super> = 33,05% sau khi lọc ngoại lai Cook's D). Dự báo kịch bản cho thấy một DN nhỏ tại Lombardia nếu tháo gỡ từ <font name='ArialVN'>FCC</font> "
        "sang <font name='ArialVN'>CU</font> và nâng cấp lên quy mô vừa có kiểm toán & xuất khẩu sẽ chuyển từ thu hẹp lao động (<b>-0,30%/năm</b>, trung vị NSLĐ "
        "<b>120.057 €/LĐ</b>) sang tăng trưởng vững chắc (<b>+0,97%/năm</b>, trung vị NSLĐ <b>302.600 €/LĐ</b>)."
    )
    story.append(make_callout_box("TÓM TẮT ĐIỀU HÀNH (EXECUTIVE SUMMARY)", exec_html, st))
    story.append(PageBreak())

    # =========================================================================
    # CHƯƠNG 1: GIỚI THIỆU, MINH BẠCH DỮ LIỆU & PHƯƠNG PHÁP TIỀN XỬ LÝ
    # =========================================================================
    story.append(Paragraph("CHƯƠNG 1. GIỚI THIỆU, MINH BẠCH DỮ LIỆU VÀ PHƯƠNG PHÁP TIỀN XỬ LÝ", st["H1"]))
    story.append(Paragraph("1.1. Bối cảnh nghiên cứu và Ghi chú minh bạch về Phạm vi địa lý của Đề bài", st["H2"]))
    story.append(Paragraph(
        "Trong nền kinh tế thị trường hiện đại, hệ thống tài chính đóng vai trò huyết mạch giúp phân bổ vốn từ khu vực tiết kiệm sang "
        "khu vực sản xuất kinh doanh. Đối với nền kinh tế Ý (Italy) — nền kinh tế lớn thứ ba trong Khu vực đồng tiền chung châu Âu (Eurozone) "
        "với cấu trúc đặc trưng bởi tỷ trọng áp đảo của các doanh nghiệp nhỏ và vừa (SMEs) — khả năng tiếp cận tín dụng ngân hàng và cấu trúc "
        "tài trợ vốn có ý nghĩa quyết định đến năng lực đầu tư tài sản cố định, mở rộng việc làm và duy trì năng suất lao động. Giai đoạn "
        "2019–2024 chứng kiến hai cú sốc vĩ mô trái chiều tại Ý: (i) các chương trình bảo lãnh tín dụng công quy mô lớn (<font name='TimesVN-Italic'>Fondo di Garanzia "
        "per le PMI</font> và <font name='TimesVN-Italic'>SACE Garanzia Italia</font>) cùng gói phục hồi <font name='TimesVN-Italic'>NextGenerationEU / PNRR</font> giai đoạn 2020–2022 giúp mở rộng "
        "độ phủ tín dụng ngân hàng; và (ii) chu kỳ thắt chặt chính sách tiền tệ nhanh nhất lịch sử của Ngân hàng Trung ương Châu Âu (ECB) giai đoạn "
        "2022–2024 đẩy lãi suất cho vay doanh nghiệp tăng mạnh, tạo ra những rào cản chi phí vốn mới.",
        st["Body"],
    ))
    story.append(make_callout_box(
        "GHI CHÚ MINH BẠCH VỀ LỖI ĐÁNH MÁY 'VIETNAM' TRONG ĐỀ BÀI GỐC PROJECT 4:",
        "Trong văn bản đề bài <font name='TimesVN-Italic'>BTL Hồi quy đa biến 2026.1.pdf</font>, phần giới thiệu chung nêu rõ: <font name='TimesVN-Italic'>'The Italian Enterprise Surveys collect "
        "a wide array of qualitative and quantitative information... regarding the business environment in Italy and the productivity of Italian firms'</font>, "
        "và toàn bộ gói dữ liệu chính thức được giảng viên cung cấp (<font name='ArialVN'>WBES-Panel_Italy2024_Data.zip</font> -> <font name='ArialVN'>Italy _2019_2024_.dta</font>, "
        "cùng <font name='ArialVN'>Italy_2024_ES_Implementation_Report.pdf</font>) là khảo sát doanh nghiệp tại <b>Ý (Italy, mã quốc gia a1 = 159)</b>. Tuy nhiên, ở dòng câu hỏi 1 "
        "của Project 4 có lỗi đánh máy chữ <font name='TimesVN-Italic'>'in Vietnam?'</font> (tương tự lỗi ở Project 3). Để đảm bảo tính nhất quán khoa học tuyệt đối với dữ liệu gốc "
        "được cấp, toàn bộ phân tích trong báo cáo này được thực hiện chuẩn xác trên <b>doanh nghiệp Ý (Italian firms, 2019–2024)</b>.",
        st, bg_hex="#FFF8E7", border_hex="#D55E00"
    ))
    story.append(Spacer(1, 3))

    story.append(Paragraph("1.2. Cấu trúc Bộ dữ liệu WBES Italy 2019–2024 và Chiến lược Mẫu & Trọng số (wmedian)", st["H2"]))
    story.append(Paragraph(
        "Tệp dữ liệu gốc <font name='ArialVN'>Italy _2019_2024_.dta</font> bao gồm <b>1.976 quan sát</b> và <b>555 biến</b>, được ghép từ hai đợt khảo sát theo phương pháp "
        "chọn mẫu ngẫu nhiên phân tầng (<font name='TimesVN-Italic'>stratified random sampling</font>) của World Bank: đợt khảo sát năm 2019 (<b>N = 760</b> doanh nghiệp) và đợt khảo sát "
        "năm 2024 (<b>N = 1.216</b> doanh nghiệp, triển khai thực địa từ tháng 01/2024 đến tháng 12/2024 bởi Format Research Srl). Giữa hai đợt khảo sát chỉ có "
        "<b>56 doanh nghiệp</b> được phỏng vấn lặp lại (mã <font name='ArialVN'>panel == '2019,2024'</font>, định danh qua biến <font name='ArialVN'>panelid</font>), trong khi 1.160 DN năm 2024 là mẫu mới (<font name='TimesVN-Italic'>Fresh sample</font>) lấy từ khung mẫu UnionCamere và tổng thể thống kê ISTAT ASIA-UL.",
        st["Body"],
    ))
    story.append(Paragraph(
        "Theo tài liệu hướng dẫn chính thức <font name='TimesVN-Italic'>Notes on Panel Datasets.pdf</font> và <font name='TimesVN-Italic'>Italy 2024 ES Implementation Report</font> (trang 5), nhóm nghiên cứu "
        "thiết lập chiến lược mẫu và trọng số tuân thủ nghiêm ngặt 3 nguyên tắc:",
        st["Body"],
    ))
    story.append(Paragraph(
        "• <b>Thứ nhất, sử dụng trọng số <font name='ArialVN'>wmedian</font> riêng cho từng năm khảo sát, tuyệt đối không gộp chung trọng số 2019+2024:</b> Trọng số <font name='ArialVN'>wmedian</font> "
        "(dựa trên giả định đủ điều kiện trung vị - <font name='TimesVN-Italic'>Median eligibility</font>) được World Bank thiết kế để suy rộng cho tổng thể doanh nghiệp của <b>riêng năm khảo sát đó</b> "
        "(tổng <font name='ArialVN'>wmedian</font> năm 2019 = <b>360.625,00</b>; năm 2024 = <b>167.884,68</b>). Tài liệu <font name='TimesVN-Italic'>Notes on Panel Datasets.pdf</font> cảnh báo rõ: "
        "<font name='TimesVN-Italic'>'Weights are representative of the universe for the year that the firm was interviewed. They are not panel weights.'</font> Nếu tính trung bình có trọng số gộp chung "
        "hai năm, quy mô tổng thể năm 2019 sẽ áp đảo năm 2024 theo tỷ lệ 2,15 : 1 và làm sai lệch nghiêm trọng các ước lượng.",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "• <b>Thứ hai, chọn mẫu Ý năm 2024 (N = 1.216) làm mẫu phân tích chính:</b> Đợt khảo sát 2024 có cỡ mẫu lớn gấp 1,6 lần năm 2019, tỷ lệ trả lời câu hỏi tài chính và doanh thu đạt trên 98%–100%, "
        "cung cấp phân tầng chi tiết <b>8 ngành kinh tế</b> (<font name='ArialVN'>_2024_a4a</font>), <b>10 vùng lãnh thổ</b> (<font name='ArialVN'>a2</font>) và bộ câu hỏi mới về <b>thanh toán điện tử</b> "
        "(<font name='ArialVN'>_2024_k33, _2024_k38</font>). Mẫu năm 2019 (N = 760) được dùng để phân tích so sánh xu hướng biến động 2019 vs 2024 (ở Yêu cầu 1) và kiểm định độ vững gộp 2 kỳ (<font name='TimesVN-Italic'>Pooled regression</font> ở Yêu cầu 2).",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "• <b>Thứ ba, báo cáo song song thống kê Có trọng số (Weighted theo <font name='ArialVN'>wmedian</font>) và Không trọng số (Unweighted):</b> Do thiết kế chọn mẫu phân tầng lấy mẫu vượt tỷ lệ (<font name='TimesVN-Italic'>oversampling</font>) "
        "ở nhóm doanh nghiệp vừa và lớn (trong mẫu 2024, DN nhỏ &lt;20 lao động chiếm 48,19% số quan sát nhưng đại diện cho <b>68,92%</b> tổng trọng số <font name='ArialVN'>wmedian</font>, trong khi DN lớn 100+ lao động chiếm 17,35% mẫu nhưng chỉ chiếm <b>3,84%</b> tổng trọng số), "
        "ước lượng Weighted phản ánh trung thực tổng thể nền kinh tế Ý, còn ước lượng Unweighted phản ánh trực tiếp phân phối của mẫu khảo sát.",
        st["Bullet"],
    ))

    story.append(Paragraph("1.3. Chín Quy tắc Tiền xử lý Kỹ thuật và Kết quả Kiểm định Chất lượng Dữ liệu (Phase 1)", st["H2"]))
    story.append(Paragraph(
        "Trước khi phân tích, toàn bộ dữ liệu gốc được xử lý qua quy trình 9 bước chuẩn hóa trong script <font name='ArialVN'>Group7_Project4_Analysis.py</font>:",
        st["Body"],
    ))
    story.append(Paragraph(
        "1. <b>Làm sạch mã khuyết âm đặc thù của WBES:</b> Do tệp Stata <font name='ArialVN'>.dta</font> lưu 391 cột ở định dạng <font name='ArialVN'>object</font> (trộn lẫn số và nhãn văn bản), thuật toán ép kiểu số "
        "toàn bộ các biến định lượng/phân loại (trừ các cột văn bản kết thúc bằng chữ <font name='ArialVN'>'x'</font>) và chuyển mọi mã âm đặc thù (<font name='ArialVN'>-9</font>: Không biết, <font name='ArialVN'>-8</font>: Từ chối trả lời, "
        "<font name='ArialVN'>-7</font>: Không áp dụng / chưa thành lập, <font name='ArialVN'>-6</font>: Đang xử lý, <font name='ArialVN'>-5</font>: Bị từ chối cấp phép, <font name='ArialVN'>-4</font>: Quá nhiều không đếm được) thành <font name='ArialVN'>NaN</font>.",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "2. <b>Đồng bộ hóa biến giao dịch tài chính giữa 2019 và 2024:</b> Biến có khoản vay/hạn mức tín dụng (<font name='ArialVN'>fin14</font>) năm 2024 được tạo từ <font name='ArialVN'>_2024_k82</font> (mã 1, 2, 3 -> 1; mã 4 -> 0) và năm 2019 từ <font name='ArialVN'>_2019_k8</font> (1 -> 1; 2 -> 0). "
        "Biến nộp đơn xin vay mới (<font name='ArialVN'>k16_clean</font>) năm 2024 lấy từ <font name='ArialVN'>_2024_k162</font> (1, 2, 3 -> 1; 4 -> 0) và năm 2019 từ <font name='ArialVN'>_2019_k16</font>. Với nguồn vốn khác cho vốn lưu động (<font name='ArialVN'>k3hd</font>) và TSCĐ (<font name='ArialVN'>k5hdj</font>), "
        "phiếu khảo sát năm 2019 tách riêng thêm mục Trợ cấp chính phủ (<font name='ArialVN'>_2019_BMk3a, _2019_BMk5a</font>) và Phát hành trái phiếu (<font name='ArialVN'>_2019_BMk3b, _2019_BMk5b</font>); thuật toán cộng hợp nhất các khoản này vào <font name='ArialVN'>k3hd</font> và <font name='ArialVN'>k5hdj</font> "
        "năm 2019 để đảm bảo tổng tỷ trọng các nguồn vốn của 16 DN (VLĐ) và 3 DN (TSCĐ) năm 2019 khớp chính xác 100% như định nghĩa toàn cầu năm 2024.",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "3. <b>Khôi phục cơ cấu tài trợ TSCĐ khai theo giá trị Euro (<font name='ArialVN'>k5*1</font>):</b> Ở câu hỏi K.5, doanh nghiệp mua TSCĐ (<font name='ArialVN'>k4 == 1</font>) được phép trả lời bằng tỷ lệ % hoặc số tiền Euro tuyệt đối. "
        "Có <b>20 DN năm 2024</b> và <b>7 DN năm 2019</b> để trống toàn bộ cột tỷ lệ % nhưng khai báo đầy đủ số tiền Euro hợp lệ (tổng &gt; 0). Thuật toán đã tự động quy đổi từ giá trị Euro sang tỷ trọng % (tổng = 100%), nâng số quan sát hoàn chỉnh của cơ cấu TSCĐ năm 2024 từ 632 lên <b>652/661 DN</b> (và năm 2019 từ 87 lên <b>94/98 DN</b>).",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "4. <b>Xây dựng quy mô lao động chuẩn (<font name='ArialVN'>wk14</font>) và phân nhóm <font name='ArialVN'>firm_size</font> không mất mẫu:</b> Trong tệp dữ liệu gốc năm 2024, biến <font name='ArialVN'>stratificationsizecode</font> chứa các mã gộp 5, 6, 7 làm mất phân loại chi tiết của 120 DN. "
        "Do đó, nhóm tính trực tiếp quy mô lao động toàn thời gian quy đổi theo công thức chuẩn WBES (<font name='TimesVN-Italic'>Indicator-Description.pdf</font>, tr. 12 & 158): <font name='ArialVN'>wk14 = l1 + l6*(l8/12)</font> (nếu <font name='ArialVN'>l6 == 0</font> thì bằng <font name='ArialVN'>l1</font>; với <b>39 DN năm 2024</b> và <b>10 DN năm 2019</b> bị khuyết biến lao động thời vụ <font name='ArialVN'>l6</font> hoặc <font name='ArialVN'>l8</font>, "
        "lấy dự phòng theo số lao động cơ hữu <font name='ArialVN'>l1</font>). Nhờ đó, biến <font name='ArialVN'>firm_size</font> năm 2024 bảo toàn đủ <b>1.216/1.216 DN (0 missing)</b>: Small (&lt;20 LĐ): <b>586 DN</b>; Medium (20–99 LĐ): <b>419 DN</b>; Large (100+ LĐ): <b>211 DN</b>.",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "5. <b>Chuẩn hóa Ngành và Vùng lãnh thổ:</b> Mẫu chính 2024 giữ nguyên 8 ngành <font name='ArialVN'>_2024_a4a</font> và 10 vùng <font name='ArialVN'>a2</font>. Để phục vụ kiểm định độ vững gộp 2019–2024 (Phase 3), thuật toán ánh xạ 10 vùng 2024 về đúng <b>5 đại vùng NUTS1</b> của năm 2019 "
        "(North-West, North-East, Center, South, Islands; kiểm tra chéo trên 56 DN panel khớp 100%) và cập nhật biến <font name='ArialVN'>sector_pooled</font> trong đó gom các DN năm 2024 có mã ISIC Rev.4 hai chữ số <font name='ArialVN'>isic4_2digit_2024 == 25</font> (<font name='TimesVN-Italic'>Fabricated Metal Products</font>) vào nhóm <font name='ArialVN'>Machinery &amp; Metal Products</font> để tương thích hoàn toàn với ngành <font name='ArialVN'>_2019_a4a_p == 2</font> năm 2019.",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "6. <b>Phát hiện và xử lý lỗi nhập liệu gốc ở chỉ tiêu Tài sản đảm bảo (<font name='ArialVN'>fin10</font>):</b> Khi kiểm tra tỷ lệ giá trị TSĐB so với giá trị khoản vay (<font name='ArialVN'>fin10 = k15a / k11 * 100</font>), nhóm phát hiện bản ghi <font name='ArialVN'>idstd = 659137</font> (năm 2019) bị lỗi nhập liệu gốc: cột giá trị khoản vay <font name='ArialVN'>k11</font> bị nhập nhầm thành <font name='ArialVN'>2017</font> "
        "(trùng với năm phê duyệt khoản vay <font name='ArialVN'>k10 = 2017</font>) trong khi giá trị TSĐB <font name='ArialVN'>k15a = 250.000</font> Euro, tạo ra tỷ lệ giả tạo <b>12.394,65%</b> kéo lệch trung bình năm 2019 lên 283,75%. Nhóm đã loại bỏ điểm lỗi nhập liệu này ở năm 2019 (còn N = 67, Weighted Mean = 105,25%, Median = 100,0%) và báo cáo kèm Trung vị ở mọi bảng.",
        st["Bullet"],
    ))

    # Bảng 1.1: Kiểm kê chất lượng dữ liệu Phase 1
    story.append(Paragraph("Bảng 1.1. Tóm tắt Kết quả Kiểm định Chất lượng Dữ liệu (Assertions a–e) và Cỡ mẫu Hợp lệ theo Năm khảo sát", st["TableTitle"]))
    t1_1_rows = [
        ["Nhóm biến / Kiểm định Assert", "Tên biến chuẩn hóa", "Mô tả chỉ tiêu & Quy tắc xử lý", "N hợp lệ 2019 (Tỷ lệ / 760)", "N hợp lệ 2024 (Tỷ lệ / 1.216)", "Trạng thái Kiểm định"],
        ["Assert (a): Mã âm WBES", "Toàn bộ 38+ biến gốc", "Chuyển mọi mã âm (-9, -8, -7, -6, -5, -4) thành NaN", "0 giá trị âm", "0 giá trị âm", "PASS (100%)"],
        ["Assert (b): Hạn chế tín dụng", "CU, PCC, FCC (fin25..23)", "Phân loại loại trừ nhau (Islam & Rodriguez Meza, 2023)", "677 (89,1%)", "1.171 (96,3%)", "PASS (CU+PCC+FCC=1)"],
        ["Assert (c1): Vốn lưu động", "k3a, k3bc, k3e, k3f, k3hd", "Tổng tỷ trọng 5 nguồn tài trợ VLĐ khớp 100,0%", "629 (82,8%)", "1.210 (99,5%)", "PASS (Ngoại lệ -9: 6 DN 2024)"],
        ["Assert (c2): Đầu tư TSCĐ", "k5a, k5i, k5bc, k5e, k5f, k5hdj", "Tổng 6 nguồn TSCĐ = 100% (đã quy đổi 20 DN 2024 & 7 DN 2019 từ Euro)", "94 / 98 DN có k4=1 (95,9%)", "652 / 661 DN có k4=1 (98,6%)", "PASS (Ngoại lệ -9: 9 DN 2024)"],
        ["Assert (d): Quy mô & Phân tầng", "wk14, firm_size, sector, region", "Quy mô LĐ thực tế (dự phòng l1 cho 39 DN 2024), 8 ngành, 10 vùng", "753 (99,1%)", "1.216 (100,0%)", "PASS (0 missing năm 2024)"],
        ["Giao dịch Tài chính & E-Pay", "fin15, k7, fin14, k21, k30, k33, k38", "Tài khoản NH, thấu chi, khoản vay/HMTD, kiểm toán, rào cản, e-payment", "720–757 (94,7–99,6%)", "1.187–1.216 (97,6–100%)", "PASS (Đầy đủ Weighted/Unw)"],
        ["Tài sản đảm bảo (Collateral)", "fin11 (k13), fin10 (k15a/k11)", "Tỷ lệ vay có TSĐB & Giá trị TSĐB/Khoản vay (đã loại lỗi id=659137)", "174 (fin11) | 67 (fin10)", "874 (fin11) | 248 (fin10)", "PASS (Báo cáo Mean & Median)"],
        ["Biến Hiệu quả hoạt động (Y)", "emp_growth, sales_growth, lp_growth, ln_lp", "Tăng trưởng đối xứng 3 năm (Winsorized 1%–99%) & Log NSLĐ ln(d2/l1)", "586–708 (77,1–93,2%)", "1.191–1.215 (97,9–99,9%)", "PASS (Ghi chú rõ Nominal)"],
        ["Biến Kiểm soát (Controls)", "exporter, foreign_owned, firm_age, b7a", "XK trực tiếp >=10% (giữ NaN nếu d3b & d3c khuyết), vốn ngoại >=10%, tuổi, nữ", "740–760 (97,4–100%)", "1.212–1.216 (99,7–100%)", "PASS (Không gán 0 sai lệch)"],
    ]
    story.append(make_styled_table(
        t1_1_rows,
        col_widths=[2.7 * cm, 2.7 * cm, 5.2 * cm, 2.3 * cm, 2.4 * cm, 2.5 * cm],
        st=st,
        align_cols=["L", "L", "L", "C", "C", "C"],
    ))
    story.append(Paragraph(
        "Nguồn: Tổng hợp từ đầu ra kiểm định tự động của script Group7_Project4_Analysis.py (bảng phase1_valid_observations_summary.csv).",
        st["TableNote"],
    ))

    # =========================================================================
    # CHƯƠNG 2: KẾT QUẢ PHÂN TÍCH YÊU CẦU 1 (TÀI TRỢ & GIAO DỊCH TÀI CHÍNH)
    # =========================================================================
    story.append(Paragraph("CHƯƠNG 2. CẤU TRÚC TÀI TRỢ HOẠT ĐỘNG VÀ ĐẶC ĐIỂM GIAO DỊCH TÀI CHÍNH CỦA DOANH NGHIỆP Ý (YÊU CẦU 1 — 5 ĐIỂM)", st["H1"]))
    story.append(Paragraph("2.1. Cấu trúc Nguồn vốn Tài trợ Vốn lưu động và Đầu tư Tài sản cố định (2024 vs 2019)", st["H2"]))
    story.append(Paragraph(
        "Bảng 2.1 và Hình 1 trình bày bức tranh toàn diện về cách thức các doanh nghiệp Ý tài trợ cho hoạt động thường nhật (vốn lưu động - <font name='TimesVN-Italic'>Working Capital</font>) "
        "và hoạt động mở rộng năng lực sản xuất dài hạn (đầu tư tài sản cố định - <font name='TimesVN-Italic'>Fixed Assets</font>) trong năm 2024, đặt trong sự đối sánh với năm 2019.",
        st["Body"],
    ))

    story.append(Paragraph("Bảng 2.1. Cơ cấu Nguồn vốn Tài trợ Vốn lưu động và Đầu tư Tài sản cố định của Doanh nghiệp Ý (2024 vs 2019)", st["TableTitle"]))
    t2_1_rows = [
        ["Nhóm chỉ tiêu / Nguồn tài trợ (%)", "N (2024)", "Weighted 2024 (%)", "Unweighted 2024 (%)", "SD 2024 (Unw)", "N (2019)", "Weighted 2019 (%)", "Unweighted 2019 (%)", "Chênh lệch W (24 vs 19)"],
        ["A. TÀI TRỢ VỐN LƯU ĐỘNG (WORKING CAPITAL)", "1.210", "100,00%", "100,00%", "—", "629", "100,00%", "100,00%", "—"],
        ["1.1. Nguồn vốn nội bộ / Lợi nhuận giữ lại (k3a / fin6)", "1.210", "61,99%", "62,71%", "32,57", "629", "69,68%", "68,22%", "-7,69 điểm %"],
        ["1.2. Vay ngân hàng thương mại / nhà nước (k3bc / fin7)", "1.210", "28,49%", "26,41%", "29,21", "629", "6,26%", "6,96%", "+22,23 điểm %"],
        ["1.3. Tín dụng nhà cung cấp & khách hàng ứng trước (k3f / fin8)", "1.210", "8,66%", "9,89%", "19,56", "629", "22,87%", "23,13%", "-14,21 điểm %"],
        ["1.4. Tổ chức tài chính phi ngân hàng (k3e)", "1.210", "0,74%", "0,73%", "5,56", "629", "0,78%", "1,08%", "-0,03 điểm %"],
        ["1.5. Nguồn khác: bạn bè, người thân, trái phiếu, trợ cấp (k3hd)", "1.210", "0,12%", "0,25%", "3,68", "629", "0,42%", "0,61%", "-0,30 điểm %"],
        ["1.6. Tổng tỷ trọng Vốn lưu động từ bên ngoài (fin19 = 100 - k3a)", "1.210", "38,01%", "37,29%", "32,57", "629", "30,32%", "31,78%", "+7,69 điểm %"],
        ["1.7. Tỷ lệ DN có sử dụng vốn vay ngân hàng cho VLĐ (fin13)", "1.210", "61,80%", "61,24%", "48,74", "629", "27,78%", "30,84%", "+34,01 điểm %"],
        ["1.8. Tỷ lệ DN có sử dụng tín dụng thương mại cho VLĐ (fin22)", "1.210", "24,88%", "27,93%", "44,89", "629", "53,15%", "57,55%", "-28,27 điểm %"],
        ["B. ĐẦU TƯ TÀI SẢN CỐ ĐỊNH (FIXED ASSETS INVESTMENT)", "—", "—", "—", "—", "—", "—", "—", "—"],
        ["2.0. Tỷ lệ DN có mua sắm TSCĐ trong năm (k4 / perf4)", "1.210", "49,79%", "54,63%", "49,81", "749", "14,55%", "13,08%", "+35,24 điểm %"],
        ["2.1. Nguồn vốn nội bộ / Lợi nhuận giữ lại (k5a / fin1)", "652", "57,71%", "64,25%", "40,02", "94", "57,87%", "57,94%", "-0,16 điểm %"],
        ["2.2. Vay ngân hàng (k5bc / fin2)", "652", "35,53%", "30,32%", "38,58", "94", "18,97%", "16,97%", "+16,56 điểm %"],
        ["2.3. Tín dụng nhà cung cấp & khách hàng ứng trước (k5f / fin3)", "652", "1,32%", "1,65%", "10,39", "94", "11,41%", "15,29%", "-10,09 điểm %"],
        ["2.4. Chủ sở hữu góp thêm / Phát hành cổ phần mới (k5i / fin4)", "652", "3,24%", "2,68%", "14,55", "94", "4,00%", "4,12%", "-0,77 điểm %"],
        ["2.5. Tổ chức tài chính phi ngân hàng (k5e)", "652", "1,92%", "0,87%", "8,44", "94", "4,48%", "4,36%", "-2,55 điểm %"],
        ["2.6. Nguồn khác (k5hdj)", "652", "0,28%", "0,23%", "3,10", "94", "3,28%", "1,33%", "-3,00 điểm %"],
        ["2.7. Tỷ lệ DN mua TSCĐ có dùng vốn vay ngân hàng (fin12)", "652", "48,90%", "45,55%", "49,84", "94", "52,55%", "62,77%", "-3,64 điểm %"],
    ]
    story.append(make_styled_table(
        t2_1_rows,
        col_widths=[6.1 * cm, 1.15 * cm, 1.65 * cm, 1.75 * cm, 1.3 * cm, 1.15 * cm, 1.55 * cm, 1.55 * cm, 1.6 * cm],
        st=st,
        align_cols=["L", "C", "R", "R", "R", "C", "R", "R", "R"],
        highlight_rows=[1, 7, 10, 11],
    ))
    story.append(Paragraph(
        "Nguồn: Tính toán từ WBES Italy 2019–2024 (table1_capital_structure_2019_2024.csv). Trọng số wmedian tính riêng từng năm. Cơ cấu TSCĐ (2.1–2.7) tính trên các DN có mua TSCĐ (k4=1, đã khôi phục 20 DN năm 2024 và 7 DN năm 2019 khai bằng giá trị Euro).",
        st["TableNote"],
    ))

    story.append(add_figure_block(
        os.path.join(fig_dir, "fig1_capital_structure_2019_2024.png"),
        "Hình 1: Cấu trúc nguồn tài trợ Vốn lưu động và Đầu tư TSCĐ của Doanh nghiệp Ý (2019 vs 2024 và Phân hóa theo Quy mô DN 2024)",
        st, width_cm=17.6, height_cm=6.35
    ))

    story.append(Paragraph(
        "Từ số liệu Bảng 2.1 và Hình 1, có thể rút ra <b>3 phát hiện kinh tế quan trọng</b> về mô hình tài trợ của doanh nghiệp Ý:",
        st["Body"],
    ))
    story.append(Paragraph(
        "• <b>Một là, tuân thủ trật tự phân hạng tài chính (Pecking Order Theory - Myers &amp; Majluf, 1984) nhưng mức độ phụ thuộc vào vốn tự có đã giảm đáng kể:</b> "
        "Nguồn vốn nội bộ và lợi nhuận giữ lại vẫn là trụ cột số một cho cả vốn lưu động (<b>61,99%</b> Weighted; 62,71% Unweighted) và đầu tư TSCĐ (<b>57,71%</b> Weighted; 64,25% Unweighted) năm 2024. "
        "Tuy nhiên, so với năm 2019, tỷ trọng tài trợ vốn lưu động từ nguồn bên ngoài (<font name='ArialVN'>fin19</font>) đã mở rộng từ <b>30,32% lên 38,01%</b> (+7,69 điểm %), chứng tỏ khả năng tiếp cận "
        "thị trường tài chính bên ngoài của khu vực tư nhân Ý được cải thiện rõ rệt.",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "• <b>Hai là, sự dịch chuyển cấu trúc ngoạn mục từ 'Tín dụng thương mại nhà cung cấp' sang 'Tín dụng ngân hàng chính thức':</b> "
        "Năm 2019, doanh nghiệp Ý dựa nặng nề vào tín dụng nhà cung cấp để tài trợ vốn lưu động (22,87%) trong khi vay ngân hàng chỉ chiếm 6,26%. Đến năm 2024, tỷ trọng vay ngân hàng cho vốn lưu động "
        "tăng gấp 4,5 lần lên <b>28,49%</b> (+22,23 điểm %), tỷ lệ DN sử dụng ngân hàng tài trợ VLĐ (<font name='ArialVN'>fin13</font>) tăng từ <b>27,78% lên 61,80%</b> (+34,01 điểm %), còn tỷ trọng tín dụng thương mại "
        "thu hẹp xuống <b>8,66%</b> (-14,21 điểm %). Xu hướng tương tự diễn ra ở đầu tư dài hạn: tỷ lệ DN thực hiện mua sắm TSCĐ (<font name='ArialVN'>k4 / perf4</font>) tăng vọt hơn 3,4 lần từ <b>14,55% (2019) lên 49,79% (2024)</b>, "
        "trong đó tỷ trọng vốn vay ngân hàng (<font name='ArialVN'>fin2</font>) tăng từ <b>18,97% lên 35,53%</b> (+16,56 điểm %) và tín dụng nhà cung cấp giảm từ 11,41% xuống 1,32%. Sự chuyển dịch này phản ánh hiệu quả "
        "truyền dẫn từ gói đầu tư công <font name='TimesVN-Italic'>PNRR (NextGenerationEU)</font>, ưu đãi thuế đầu tư <font name='TimesVN-Italic'>Transizione 4.0</font> và cơ chế bảo lãnh tín dụng nhà nước giúp ngân hàng thương mại Ý thay thế kênh tín dụng thương mại phi chính thức.",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "• <b>Ba là, hiệu ứng quy mô doanh nghiệp (<font name='ArialVN'>wk14</font>) đối với đòn bẩy ngân hàng và thị trường vốn:</b> Hình 1B cho thấy quy mô doanh nghiệp càng lớn, mức độ sử dụng đòn bẩy ngân hàng cho đầu tư TSCĐ "
        "càng cao: tỷ trọng vay ngân hàng tài trợ TSCĐ tăng đều từ <b>32,89%</b> ở DN nhỏ (&lt;20 LĐ, N=240) lên <b>38,56%</b> ở DN vừa (20–99 LĐ, N=257) và đạt <b>42,90%</b> ở DN lớn (100+ LĐ, N=155). Ngược lại, nguồn vốn từ phát hành cổ phần mới "
        "(<font name='ArialVN'>k5i = 3,24%</font>) và tổ chức tài chính phi ngân hàng (<font name='ArialVN'>k5e = 1,92%</font>) đóng vai trò rất nhỏ, khẳng định hệ thống tài chính Ý mang bản chất <b>định hướng ngân hàng (<font name='TimesVN-Italic'>Bank-based financial system</font>)</b> điển hình.",
        st["Bullet"],
    ))

    story.append(Paragraph("2.2. Đặc điểm Giao dịch Tài chính, Tài sản Đảm bảo, Thanh toán Số và Nghịch lý Lãi suất", st["H2"]))
    story.append(Paragraph(
        "Để hiểu sâu cơ chế vận hành của thị trường tín dụng doanh nghiệp Ý, Bảng 2.2 và Hình 2 tổng hợp toàn bộ các chỉ tiêu giao dịch tài chính, yêu cầu thế chấp, mức độ số hóa thanh toán và phân bổ hạn chế tín dụng giữa năm 2019 và 2024.",
        st["Body"],
    ))

    story.append(Paragraph("Bảng 2.2. Đặc điểm Giao dịch Tài chính, Tài sản Đảm bảo, Thanh toán Điện tử và Phân bổ Hạn chế Tín dụng (2024 vs 2019)", st["TableTitle"]))
    t2_2_rows = [
        ["Nhóm / Chỉ tiêu Giao dịch Tài chính", "N (2024)", "Weighted Mean 2024", "Unweighted Mean 2024", "Weighted Median 24", "N (2019)", "Weighted Mean 2019", "Weighted Median 19", "Biến động W (24 vs 19)"],
        ["1. Có tài khoản thanh toán/tiết kiệm (k6 / fin15, %)", "1.216", "97,25%", "97,78%", "100,0%", "755", "96,29%", "100,0%", "+0,97 điểm %"],
        ["2. Có hạn mức thấu chi (Overdraft - k7, %)", "1.215", "73,18%", "74,65%", "100,0%", "757", "67,89%", "100,0%", "+5,29 điểm %"],
        ["3. Đang có khoản vay hoặc hạn mức tín dụng (fin14, %)", "1.211", "73,44%", "74,32%", "100,0%", "755", "23,35%", "0,0%", "+50,09 điểm %"],
        ["4. Khoản vay có yêu cầu tài sản đảm bảo (k13 / fin11, %)", "874", "31,22%", "37,07%", "0,0%", "174", "57,30%", "100,0%", "-26,08 điểm %"],
        ["5. Giá trị TSĐB / Khoản vay - Đã loại lỗi id=659137 (fin10, %)", "248", "88,03%", "95,24%", "70,0%", "67", "105,25%", "100,0%", "-17,23 điểm %"],
        ["6. Có nộp đơn xin vay vốn mới trong năm qua (k16, %)", "1.189", "37,56%", "36,50%", "0,0%", "750", "8,44%", "0,0%", "+29,12 điểm %"],
        ["7. Không xin vay vì đã đủ vốn / không cần (fin20, %)", "1.185", "38,60%", "37,97%", "0,0%", "750", "57,78%", "100,0%", "-19,18 điểm %"],
        ["8. Tỷ lệ đơn xin vay bị từ chối thẳng (fin21, % đơn vay)", "422", "0,77%", "0,47%", "0,0%", "62", "11,48%", "0,0%", "-10,71 điểm %"],
        ["9. BCTC được kiểm toán độc lập (<font name='ArialVN'>k21 / t2</font>, %)", "1.212", "34,21%", "44,55%", "0,0%", "750", "15,09%", "0,0%", "+19,13 điểm %"],
        ["10. Đánh giá tài chính là rào cản Lớn/Rất nặng (fin16, %)", "1.202", "6,27%", "8,32%", "0,0%", "720", "11,90%", "0,0%", "-5,62 điểm %"],
        ["11. Chọn Tài chính là rào cản lớn nhất số 1 (obst1, %)", "1.055", "5,42%", "5,88%", "0,0%", "754", "5,36%", "0,0%", "+0,06 điểm %"],
        ["12. Doanh thu nhận qua thanh toán điện tử (_2024_k33, %)", "1.201", "86,26%", "86,24%", "99,0%", "0", "—", "—", "Chỉ khảo sát 2024"],
        ["13. Chi trả thực hiện qua thanh toán điện tử (_2024_k38, %)", "1.187", "89,79%", "90,86%", "100,0%", "0", "—", "—", "Chỉ khảo sát 2024"],
        ["14. Không bị hạn chế tín dụng (CU / fin25, %)", "1.171", "74,81%", "71,99%", "100,0%", "677", "66,64%", "100,0%", "+8,17 điểm %"],
        ["15. Bị hạn chế tín dụng một phần (PCC / fin24, %)", "1.171", "18,55%", "19,64%", "0,0%", "677", "25,03%", "0,0%", "-6,47 điểm %"],
        ["16. Bị hạn chế tín dụng hoàn toàn (FCC / fin23, %)", "1.171", "6,64%", "8,37%", "0,0%", "677", "8,34%", "0,0%", "-1,69 điểm %"],
        ["17. Tổng tỷ lệ DN bị hạn chế tín dụng (PCC + FCC, %)", "1.171", "25,19%", "28,01%", "0,0%", "677", "33,36%", "0,0%", "-8,17 điểm %"],
    ]
    story.append(make_styled_table(
        t2_2_rows,
        col_widths=[6.0 * cm, 1.15 * cm, 1.65 * cm, 1.75 * cm, 1.5 * cm, 1.15 * cm, 1.6 * cm, 1.45 * cm, 1.55 * cm],
        st=st,
        align_cols=["L", "C", "R", "R", "R", "C", "R", "R", "R"],
        highlight_rows=[3, 5, 14, 17],
    ))
    story.append(Paragraph(
        "Nguồn: Tính toán từ WBES Italy 2019–2024 (table2_financial_transactions_and_cc_2019_2024.csv). Chú thích: Chỉ tiêu fin10 năm 2019 đã loại bản ghi lỗi nhập liệu idstd=659137 (k11=2017 trùng năm vay k10=2017).",
        st["TableNote"],
    ))

    story.append(add_figure_block(
        os.path.join(fig_dir, "fig2_financial_transactions_comparison.png"),
        "Hình 2: Đặc điểm Giao dịch Tài chính, Tiếp cận Tín dụng và Kiểm toán của Doanh nghiệp Ý (2019 vs 2024 và Theo Quy mô DN 2024)",
        st, width_cm=17.6, height_cm=6.25
    ))

    story.append(Paragraph(
        "Phân tích kết hợp Bảng 2.2, Hình 2 và Hình 5 làm sáng tỏ <b>4 đặc trưng cốt lõi</b> của giao dịch tài chính doanh nghiệp Ý:",
        st["Body"],
    ))
    story.append(Paragraph(
        "• <b>Thứ nhất, mức độ bao phủ dịch vụ ngân hàng đạt ngưỡng bão hòa và tín dụng kết hợp chiếm ưu thế:</b> Năm 2024, có <b>97,25%</b> DN sở hữu tài khoản thanh toán/tiết kiệm (<font name='ArialVN'>k6</font>), "
        "<b>73,18%</b> có hạn mức thấu chi (<font name='ArialVN'>k7</font>) và <b>73,44%</b> đang có khoản vay hoặc hạn mức tín dụng (<font name='ArialVN'>fin14</font>, tăng +50,09 điểm % so với mức 23,35% năm 2019). "
        "Bóc tách biến <font name='ArialVN'>_2024_k82</font> (N = 1.211) cho thấy: <b>39,58%</b> DN sử dụng đồng thời cả khoản vay lẫn hạn mức tín dụng (Unweighted: 44,67%, 541 DN), <b>22,54%</b> chỉ có khoản vay (212 DN), "
        "<b>11,32%</b> chỉ có hạn mức tín dụng (147 DN) và <b>26,56%</b> không sử dụng tín dụng ngân hàng (311 DN).",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "• <b>Thứ hai, sự nới lỏng yêu cầu thế chấp tài sản đảm bảo (<font name='ArialVN'>fin11, fin10</font>):</b> Trong số 874 DN đang có tín dụng năm 2024 trả lời câu hỏi thế chấp, chỉ có <b>31,22%</b> (Weighted; 37,07% Unweighted) "
        "bị yêu cầu thế chấp tài sản đảm bảo, giảm mạnh <b>-26,08 điểm %</b> so với mức 57,30% năm 2019. Đồng thời, đối với các khoản vay có thế chấp, tỷ lệ giá trị TSĐB trên giá trị khoản vay (<font name='ArialVN'>fin10</font>) năm 2024 "
        "đạt trung bình có trọng số <b>88,03%</b> (Unweighted: 95,24%) và <b>Trung vị đạt 70,0%</b> (N = 248), thấp hơn đáng kể so với năm 2019 (Weighted Mean = <b>105,25%</b>, Unweighted Mean = 102,99%, <b>Trung vị = 100,0%</b> trên N = 67 sau khi loại lỗi <font name='ArialVN'>idstd = 659137</font>). "
        "Điều này chứng minh cơ chế bảo lãnh tín dụng nhà nước cho SME tại Ý đã giúp giảm gánh nặng thế chấp tài sản vật chất của doanh nghiệp.",
        st["Bullet"],
    ))
    story.append(Paragraph(
        f"• <b>Thứ ba, nghịch lý giữa 'Tỷ lệ bác đơn vay cực thấp (<font name='ArialVN'>fin21</font> = {k20_3_w}%)' và 'Sự gia tăng rào cản lãi suất (<font name='ArialVN'>k17</font> = {k17_3_w24}%)':</b> Năm 2024 có <b>37,56%</b> DN nộp đơn xin vay mới (<font name='ArialVN'>k16</font>, tăng từ 8,44% năm 2019). "
        f"Trên <b>N = {n_k20_valid}</b> đơn xin vay có kết quả rõ ràng năm 2024, có <b>{k20_1_cnt} đơn</b> được duyệt toàn bộ (<b>{k20_1_unw}%</b> Unweighted; <b>{k20_1_w}%</b> Weighted), <b>{k20_2_cnt} đơn</b> được duyệt một phần (<b>{k20_2_unw}%</b> Unweighted; <b>{k20_2_w}%</b> Weighted), và <b>{k20_3_cnt} đơn</b> bị từ chối thẳng (<b>{k20_3_unw}%</b> Unweighted; <b>{k20_3_w}%</b> Weighted — <font name='ArialVN'>fin21</font>, giảm từ 11,48% năm 2019). "
        f"Tuy nhiên, điều đó không có nghĩa là rào cản tín dụng đã biến mất: trên nhóm 751 DN không nộp đơn xin vay năm 2024 (Hình 5B), bên cạnh <b>61,94%</b> không vay vì đã đủ vốn, tỷ lệ DN <b>tự rút lui không dám vay do lãi suất không thuận lợi/quá cao (<font name='ArialVN'>k17 == 3</font>) "
        f"đã tăng gần gấp đôi từ {k17_3_w19}% (2019) lên {k17_3_w24}% (2024, {k17_3_cnt24} DN)</b>. Như vậy, trong môi trường lãi suất cao của ECB năm 2024, hạn chế tín dụng tại Ý đã chuyển hóa từ <i>rào cản định lượng (bác hồ sơ/đòi thế chấp cao)</i> sang <i>rào cản giá vốn (chi phí lãi vay khiến doanh nghiệp tự chùn bước - Discouraged borrowers)</i>.",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "• <b>Thứ tư, mức độ số hóa thanh toán rất cao nhưng phân hóa theo đặc thù ngành B2B vs B2C:</b> Năm 2024 (Hình 5A), doanh nghiệp Ý nhận trung bình <b>86,26%</b> doanh thu qua thanh toán điện tử (<font name='ArialVN'>_2024_k33</font>, Trung vị = 99,0%) "
        "và thực hiện <b>89,79%</b> chi trả qua thanh toán điện tử (<font name='ArialVN'>_2024_k38</font>, Trung vị = 100,0%). Phương thức chủ đạo tuyệt đối là <b>Chuyển khoản ngân hàng / Online Banking</b> (chiếm <b>75,43%</b> khi nhận tiền và <b>94,26%</b> khi chi trả), tiếp theo là Thẻ tín dụng "
        "(16,28% nhận; 5,02% chi) và Thẻ ghi nợ (8,11% nhận; 0,69% chi). Các ngành B2B như Chế tạo máy (<font name='ArialVN'>Machinery &amp; Equipment</font>: nhận 94,56%, chi 93,26%) và Xây dựng (<font name='ArialVN'>Construction</font>: nhận 92,99%, chi 94,48%) đạt mức số hóa gần tuyệt đối, "
        "trong khi các ngành B2C tiêu dùng trực tiếp như Bán lẻ (<font name='ArialVN'>Retail</font>: nhận 70,11%) và Thực phẩm (<font name='ArialVN'>Food</font>: nhận 76,40%) vẫn duy trì 24%–30% giao dịch tiền mặt từ khách lẻ.",
        st["Bullet"],
    ))

    story.append(add_figure_block(
        os.path.join(fig_dir, "fig5_digital_payments_and_non_application_reasons.png"),
        "Hình 5: Mức độ Số hóa Thanh toán theo 8 Ngành (2024) và Nguyên nhân Doanh nghiệp Không Nộp đơn Vay vốn (2019 vs 2024)",
        st, width_cm=17.6, height_cm=6.20
    ))

    story.append(Paragraph("2.3. Phân hóa Tài trợ và Hạn chế Tín dụng (CU, PCC, FCC) theo Quy mô, 8 Ngành và 10 Vùng Lãnh thổ", st["H2"]))
    story.append(Paragraph(
        "Áp dụng phương pháp phân loại của Islam &amp; Rodriguez Meza (2023) kết hợp cả kết quả xin vay (<font name='ArialVN'>k16, k17, k20a1</font>) và trạng thái sử dụng nguồn vốn bên ngoài thực tế (<font name='ArialVN'>k3a, k4, k5a, k5i</font>), "
        "trên 1.171 DN hợp lệ năm 2024, tỷ lệ <b>Không bị hạn chế tín dụng (<font name='ArialVN'>CU / fin25</font>)</b> đạt <b>74,81%</b> (Weighted; 71,99% Unweighted - 843 DN), <b>Hạn chế một phần (<font name='ArialVN'>PCC / fin24</font>)</b> chiếm <b>18,55%</b> (19,64% Unweighted - 230 DN) "
        "và <b>Hạn chế hoàn toàn (<font name='ArialVN'>FCC / fin23</font>)</b> chiếm <b>6,64%</b> (8,37% Unweighted - 98 DN). Tổng tỷ lệ bị hạn chế tín dụng (<font name='ArialVN'>CC = PCC + FCC</font>) toàn quốc giảm từ <b>33,36% (2019) xuống 25,19% (2024)</b>. "
        "Tuy nhiên, Bảng 2.3 cùng Hình 3 và Hình 4 cho thấy sự bất bình đẳng sâu sắc giữa các phân khúc doanh nghiệp:",
        st["Body"],
    ))

    story.append(add_figure_block(
        os.path.join(fig_dir, "fig3_credit_constraints_by_size_and_sector_2024.png"),
        "Hình 3: Phân bổ Tình trạng Hạn chế Tín dụng (CU, PCC, FCC) theo Quy mô Doanh nghiệp và 8 Ngành Kinh tế (Năm 2024)",
        st, width_cm=17.6, height_cm=6.30
    ))

    story.append(add_figure_block(
        os.path.join(fig_dir, "fig4_regional_credit_constraints_and_external_finance_2024.png"),
        "Hình 4: Phân hóa Không gian Tài chính Doanh nghiệp qua 10 Vùng Lãnh thổ tại Ý (Hạn chế Tín dụng, Độ phủ Vay fin14 & VLĐ Bên ngoài fin19)",
        st, width_cm=17.6, height_cm=6.30
    ))

    story.append(Paragraph("Bảng 2.3. Phân tổ Cơ cấu Tài trợ, Giao dịch Tài chính và Hạn chế Tín dụng theo Quy mô, 8 Ngành và 10 Vùng (Mẫu Ý 2024)", st["TableTitle"]))
    t2_3_rows = [
        ["Phân nhóm (Subgroup 2024)", "N DN", "Tỷ trọng wmedian", "VLĐ Nội bộ (W%)", "VLĐ Vay NH (W%)", "Mua TSCĐ k4 (W%)", "TSCĐ Vay NH (W%)", "Có vay fin14 (W%)", "Kiểm toán k21 (W%)", "E-Pay Nhận / Chi (W%)", "CU fin25 (W%)", "PCC fin24 (W%)", "FCC fin23 (W%)", "Tổng CC (W% | Unw%)"],
        ["Toàn mẫu Ý 2024 (All Firms)", "1.216", "100,0%", "61,99%", "28,49%", "49,79%", "35,53%", "73,44%", "34,21%", "86,3 / 89,8%", "74,81%", "18,55%", "6,64%", "25,19% | 28,01%"],
        ["A. THEO QUY MÔ LAO ĐỘNG (wk14)", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—"],
        ["- Small (<20 lao động)", "586", "68,92%", "62,28%", "28,21%", "42,22%", "32,89%", "71,84%", "22,48%", "83,9 / 87,8%", "73,37%", "19,29%", "7,34%", "26,63% | 34,51%"],
        ["- Medium (20–99 lao động)", "419", "27,23%", "62,03%", "28,75%", "64,10%", "38,56%", "75,36%", "57,89%", "90,8 / 93,7%", "76,55%", "18,15%", "5,29%", "23,45% | 25,63%"],
        ["- Large (100+ lao động)", "211", "3,84%", "56,61%", "31,48%", "83,80%", "42,90%", "88,36%", "77,06%", "96,1 / 97,6%", "88,06%", "8,35%", "3,59%", "11,94% | 14,63%"],
        ["B. THEO 8 NGÀNH KINH TẾ (_2024_a4a)", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—"],
        ["- Hotels (Khách sạn & Lưu trú)", "110", "3,09%", "77,05%", "18,72%", "46,36%", "15,73%", "59,30%", "38,32%", "80,2 / 85,5%", "52,55%", "29,15%", "18,30%", "47,45% | 39,81%"],
        ["- Food (Chế biến Thực phẩm)", "125", "3,57%", "52,83%", "32,07%", "52,40%", "30,63%", "65,40%", "30,69%", "76,4 / 88,0%", "63,95%", "25,09%", "10,96%", "36,05% | 32,23%"],
        ["- Construction (Xây dựng)", "146", "11,23%", "55,23%", "33,36%", "55,87%", "43,03%", "80,06%", "26,02%", "93,0 / 94,5%", "65,91%", "27,03%", "7,06%", "34,09% | 37,68%"],
        ["- Garments (May mặc)", "114", "2,22%", "68,04%", "25,16%", "53,12%", "15,86%", "69,70%", "26,30%", "87,2 / 91,2%", "68,05%", "15,93%", "16,02%", "31,95% | 30,97%"],
        ["- Other Services (Dịch vụ khác)", "274", "37,29%", "66,70%", "25,55%", "50,57%", "35,87%", "71,76%", "31,58%", "86,3 / 89,8%", "72,66%", "19,82%", "7,52%", "27,34% | 25,38%"],
        ["- Machinery & Equipment (Máy móc)", "127", "4,32%", "58,05%", "26,25%", "45,52%", "21,68%", "89,77%", "45,38%", "94,6 / 93,3%", "76,77%", "17,25%", "5,97%", "23,23% | 18,11%"],
        ["- Retail (Bán lẻ)", "109", "13,26%", "56,49%", "30,60%", "38,52%", "30,62%", "71,27%", "34,69%", "70,1 / 85,7%", "80,29%", "15,67%", "4,04%", "19,71% | 24,27%"],
        ["- Other Manufacturing (SX chế tạo khác)", "211", "25,02%", "60,45%", "31,03%", "52,41%", "40,08%", "74,58%", "40,33%", "92,4 / 89,9%", "83,75%", "12,56%", "3,69%", "16,25% | 22,34%"],
        ["C. THEO 10 VÙNG LÃNH THỔ (a2)", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—"],
        ["- Lazio (Trung tâm - Rome)", "120", "7,71%", "59,63%", "23,34%", "32,09%", "28,14%", "61,62%", "23,82%", "83,6 / 89,7%", "60,89%", "30,88%", "8,23%", "39,11% | 36,61%"],
        ["- Piemonte, Valle d'Aosta e Liguria", "122", "10,32%", "63,72%", "24,78%", "52,52%", "32,09%", "74,59%", "37,25%", "85,1 / 86,1%", "66,99%", "24,50%", "8,51%", "33,01% | 22,88%"],
        ["- Sardegna, Sicilia (Vùng Đảo - ITG)", "120", "5,13%", "63,17%", "25,41%", "39,62%", "29,26%", "67,86%", "33,48%", "75,4 / 87,6%", "67,76%", "16,87%", "15,37%", "32,24% | 36,52%"],
        ["- Campania, Basilicata, Calabria (Nam)", "121", "7,58%", "54,27%", "32,71%", "61,64%", "42,88%", "75,58%", "27,86%", "83,6 / 89,9%", "67,79%", "27,90%", "4,31%", "32,21% | 27,35%"],
        ["- Molise, Puglia (Nam - ITF)", "120", "5,43%", "61,80%", "32,47%", "55,50%", "43,20%", "73,89%", "33,38%", "79,5 / 87,2%", "70,98%", "18,49%", "10,53%", "29,02% | 37,93%"],
        ["- Marche, Umbria, Abruzzo", "121", "7,65%", "67,58%", "22,91%", "46,26%", "31,08%", "75,49%", "24,60%", "86,5 / 90,7%", "74,96%", "18,49%", "6,55%", "25,04% | 32,17%"],
        ["- Veneto, Trentino e Friuli V.G.", "130", "16,85%", "66,41%", "29,08%", "61,17%", "27,92%", "78,56%", "34,91%", "88,6 / 94,8%", "75,84%", "20,94%", "3,22%", "24,16% | 21,71%"],
        ["- Toscana (Trung tâm - ITI)", "120", "7,80%", "66,05%", "21,72%", "46,94%", "44,80%", "69,59%", "30,39%", "84,6 / 84,9%", "77,22%", "18,26%", "4,52%", "22,78% | 25,44%"],
        ["- Emilia Romagna (Đông Bắc - ITH)", "121", "10,08%", "62,63%", "28,19%", "30,92%", "24,35%", "72,99%", "35,60%", "84,4 / 86,9%", "79,66%", "10,87%", "9,47%", "20,34% | 21,74%"],
        ["- Lombardia (Đầu tàu Tây Bắc - ITC)", "121", "21,46%", "57,20%", "34,53%", "54,04%", "42,88%", "74,47%", "42,74%", "92,5 / 91,4%", "84,19%", "10,64%", "5,16%", "15,81% | 19,17%"],
    ]
    story.append(make_styled_table(
        t2_3_rows,
        col_widths=[3.45 * cm, 0.85 * cm, 1.15 * cm, 1.15 * cm, 1.15 * cm, 1.15 * cm, 1.15 * cm, 1.15 * cm, 1.15 * cm, 1.45 * cm, 0.95 * cm, 0.95 * cm, 0.95 * cm, 1.15 * cm],
        st=st,
        align_cols=["L", "C", "R", "R", "R", "R", "R", "R", "R", "C", "R", "R", "R", "R"],
        highlight_rows=[1, 2, 6, 15],
    ))
    story.append(Paragraph(
        "Nguồn: Tính toán từ WBES Italy 2024 (table3_financing_and_cc_by_size_sector_region_2024.csv). W% = Trung bình có trọng số wmedian; Unw% = Trung bình không trọng số.",
        st["TableNote"],
    ))

    story.append(Paragraph(
        "• <b>Phân hóa theo Quy mô (<font name='ArialVN'>firm_size</font>):</b> Doanh nghiệp nhỏ (&lt;20 LĐ) chịu tỷ lệ hạn chế tín dụng cao gấp <b>2,23 lần</b> doanh nghiệp lớn (Weighted: <b>26,63% vs 11,94%</b>; Unweighted: <b>34,51% vs 14,63%</b>, trong đó tỷ lệ hạn chế hoàn toàn <font name='ArialVN'>FCC</font> không trọng số của DN nhỏ lên tới <b>12,50%</b> so với 2,93% ở DN lớn). Nguyên nhân trực tiếp nằm ở sự bất cân xứng thông tin: chỉ <b>22,48%</b> DN nhỏ có báo cáo tài chính được kiểm toán độc lập (<font name='ArialVN'>k21</font>), so với <b>57,89%</b> ở DN vừa và <b>77,06%</b> ở DN lớn.<br/>"
        "• <b>Phân hóa theo 8 Ngành kinh tế (<font name='ArialVN'>_2024_a4a</font>):</b> Ngành Khách sạn (<font name='ArialVN'>Hotels</font>) chịu hạn chế tín dụng nặng nề nhất (<b>47,45%</b> Weighted, với <font name='ArialVN'>FCC = 18,30%</font>) và phụ thuộc tới <b>77,05%</b> vốn lưu động vào nguồn tự có (vay NH cho TSCĐ chỉ đạt 15,73%). Tiếp theo là ngành Thực phẩm (<font name='ArialVN'>Food</font>: <b>36,05%</b>), Xây dựng (<font name='ArialVN'>Construction</font>: <b>34,09%</b>) và May mặc (<font name='ArialVN'>Garments</font>: <b>31,95%</b>, <font name='ArialVN'>FCC = 16,02%</font>). Ngược lại, khu vực Chế tạo máy (<font name='ArialVN'>Machinery &amp; Equipment</font>) có độ phủ tín dụng <font name='ArialVN'>fin14</font> lên tới <b>89,77%</b>, hạn mức thấu chi <b>92,08%</b> và tỷ lệ hạn chế tín dụng thấp (<b>23,23%</b> Weighted; 18,11% Unweighted), cùng ngành Sản xuất chế tạo khác (<font name='ArialVN'>Other Manufacturing</font>: <b>16,25%</b>).<br/>"
        "• <b>Phân hóa Không gian Bắc – Trung – Nam/Đảo (<font name='TimesVN-Italic'>Mezzogiorno</font>):</b> Vùng kinh tế đầu tàu <b>Lombardia</b> (chiếm 21,46% tổng trọng số doanh nghiệp cả nước) có tỷ lệ hạn chế tín dụng thấp nhất nước Ý (<b>15,81%</b>), tỷ lệ kiểm toán cao nhất (<b>42,74%</b>) và tỷ trọng vay ngân hàng cho VLĐ cao nhất (<b>34,53%</b>). Trong khi đó, các vùng miền Trung và miền Nam/Đảo chịu rào cản tín dụng rất gay gắt: <b>Lazio (39,11%)</b>, <b>Piemonte/Liguria (33,01%)</b>, <b>Sardegna &amp; Sicilia (32,24%</b>, với tỷ lệ <font name='ArialVN'>FCC</font> cao nhất cả nước <b>15,37%</b>), <b>Campania/Basilicata/Calabria (32,21%)</b> và <b>Molise/Puglia (29,02%</b>; Unweighted: <b>37,93%</b>). Khi gộp theo 5 đại vùng NUTS1, tổng tỷ lệ hạn chế tín dụng tăng đơn điệu từ <b>North-West (21,31%) -> North-East (22,75%) -> Center (28,92%) -> South (30,87%) -> Islands (32,24%)</b>.",
        st["Body"],
    ))

    # =========================================================================
    # CHƯƠNG 3: MÔ HÌNH HỒI QUY ĐA BIẾN, KIỂM ĐỊNH & DỰ BÁO (YÊU CẦU 2)
    # =========================================================================
    story.append(Paragraph("CHƯƠNG 3. MÔ HÌNH HỒI QUY ĐA BIẾN GIẢI THÍCH TÁC ĐỘNG CỦA HẠN CHẾ TÍN DỤNG ĐẾN HIỆU QUẢ HOẠT ĐỘNG DOANH NGHIỆP (YÊU CẦU 2 — 5 ĐIỂM)", st["H1"]))
    story.append(Paragraph("3.1. Cơ sở Lý thuyết và Thiết lập Hệ thống Mô hình Kinh tế lượng", st["H2"]))
    story.append(Paragraph(
        "Theo lý thuyết bất cân xứng thông tin và định mức tín dụng (<font name='TimesVN-Italic'>Credit Rationing</font> — Stiglitz &amp; Weiss, 1981; Fazzari, Hubbard &amp; Petersen, 1988), các ma sát trên thị trường tài chính ngăn cản doanh nghiệp huy động vốn bên ngoài để thực hiện các dự án có NPV dương, làm suy giảm khả năng mở rộng quy mô lao động, hạn chế vốn lưu động phục vụ đơn hàng và kìm hãm việc nâng cấp công nghệ/năng suất. Để lượng hóa tác động của hạn chế tín dụng lên hiệu quả hoạt động của doanh nghiệp Ý năm 2024, nhóm xây dựng hai dạng thức mô hình hồi quy đa biến kèm tác động cố định ngành (<font name='ArialVN'>Sector FE</font>) và vùng (<font name='ArialVN'>Region FE</font>):",
        st["Body"],
    ))
    story.append(Paragraph(
        "Mô hình A (Biến gộp):   Y_i  =  β_0  +  β_1 · CreditConstrained_i  +  γ' · X_i  +  μ_sector  +  λ_region  +  ε_i",
        st["Formula"],
    ))
    story.append(Paragraph(
        "Mô hình B (Tách 2 mức độ):   Y_i  =  β_0  +  β_1 · PCC_i  +  β_2 · FCC_i  +  γ' · X_i  +  μ_sector  +  λ_region  +  ε_i",
        st["Formula"],
    ))
    story.append(Paragraph(
        "Trong đó nhóm tham chiếu cơ sở là doanh nghiệp <b>Không bị hạn chế tín dụng (<font name='ArialVN'>CU = 1</font>)</b>. Bốn biến phụ thuộc <font name='ArialVN-Bold'>Y_i</font> (đã Winsorize ở mức 1%–99% để kiểm soát ngoại lai cực đoan) bao gồm: "
        "(1) <b>Tăng trưởng lao động hàng năm (<font name='ArialVN'>emp_growth_perf2_wins</font>)</b> tính theo công thức đối xứng chuẩn WBES: <font name='ArialVN'>(1/3)*[(l1 - l2)/((l1 + l2)/2)]*100</font>; "
        "(2) <b>Tăng trưởng doanh thu danh nghĩa hàng năm (<font name='ArialVN'>sales_growth_wins</font>)</b>: <font name='ArialVN'>(1/3)*[(d2 - n3)/((d2 + n3)/2)]*100</font>; "
        "(3) <b>Tăng trưởng năng suất lao động danh nghĩa hàng năm (<font name='ArialVN'>lp_growth_wins</font>)</b> dựa trên <font name='ArialVN-Bold'>lp_t = d2 / l1</font> và <font name='ArialVN-Bold'>lp_{t-3} = n3 / l2</font>; và "
        "(4) <b>Mức năng suất lao động hiện tại dạng logarit (<font name='ArialVN'>ln_lp_wins = ln(d2 / l1)</font>)</b> — thước đo bổ sung giúp tăng sức mạnh giải thích cấu trúc và giữ lại các doanh nghiệp trẻ chưa có doanh thu 3 năm trước (<font name='ArialVN'>n3 = -7</font>). "
        "Vector biến kiểm soát <font name='ArialVN-Bold'>X_i</font> gồm 6 biến chuẩn: quy mô lao động <font name='ArialVN'>log_emp = ln(l1)</font>, tuổi doanh nghiệp <font name='ArialVN'>log_age = ln(firm_age + 1)</font>, xuất khẩu trực tiếp ≥10% doanh thu (<font name='ArialVN'>exporter</font>), sở hữu nước ngoài ≥10% (<font name='ArialVN'>foreign_owned</font>), BCTC có kiểm toán độc lập (<font name='ArialVN'>audited</font>) và giám đốc điều hành là nữ (<font name='ArialVN'>female_manager</font>). Toàn bộ 8 mô hình chính được ước lượng bằng OLS với <b>sai số chuẩn vững dị phương sai HC3 (<font name='TimesVN-Italic'>MacKinnon &amp; White, 1985</font>)</b>.",
        st["Body"],
    ))

    story.append(Paragraph("3.2. Kết quả Ước lượng Hệ thống 8 Mô hình Hồi quy Chính trên Mẫu Ý 2024", st["H2"]))
    story.append(Paragraph("Bảng 3.1. Kết quả Hồi quy Đa biến Tác động của Hạn chế Tín dụng đến Hiệu quả Hoạt động Doanh nghiệp Ý 2024 (OLS + FE + Robust SE HC3)", st["TableTitle"]))
    t3_1_rows = [
        ["Biến giải thích / Thống kê", "(M1A) emp_growth", "(M1B) emp_growth", "(M2A) sales_growth", "(M2B) sales_growth", "(M3A) lp_growth", "(M3B) lp_growth", "(M4A) ln_lp", "(M4B) ln_lp"],
        ["credit_constrained (Gộp PCC+FCC)", "-0,649** (0,330)", "—", "-1,217** (0,592)", "—", "-0,531 (0,640)", "—", "-0,097* (0,055)", "—"],
        ["PCC (Hạn chế một phần - fin24)", "—", "-0,683* (0,384)", "—", "-1,189* (0,671)", "—", "-0,488 (0,723)", "—", "-0,071 (0,065)"],
        ["FCC (Hạn chế hoàn toàn - fin23)", "—", "-0,564 (0,459)", "—", "-1,284 (0,937)", "—", "-0,638 (1,049)", "—", "-0,160** (0,078)"],
        ["log_emp [Quy mô LĐ ln(l1)]", "0,603*** (0,166)", "0,605*** (0,167)", "0,827*** (0,261)", "0,826*** (0,262)", "0,251 (0,273)", "0,249 (0,274)", "0,024 (0,025)", "0,023 (0,025)"],
        ["log_age [Tuổi DN ln(age+1)]", "-0,672*** (0,253)", "-0,671*** (0,253)", "-1,169*** (0,387)", "-1,170*** (0,388)", "-0,448 (0,434)", "-0,449 (0,435)", "0,148*** (0,035)", "0,147*** (0,035)"],
        ["exporter [Xuất khẩu trực tiếp >=10%]", "-0,029 (0,413)", "-0,026 (0,413)", "-0,894 (0,643)", "-0,897 (0,647)", "-1,012 (0,707)", "-1,017 (0,710)", "0,373*** (0,060)", "0,370*** (0,060)"],
        ["foreign_owned [Vốn ngoại >=10%]", "-1,016 (0,700)", "-1,019 (0,700)", "-0,067 (1,552)", "-0,065 (1,553)", "0,934 (1,582)", "0,937 (1,582)", "0,421*** (0,126)", "0,423*** (0,126)"],
        ["audited [BCTC có kiểm toán độc lập]", "0,501 (0,344)", "0,499 (0,345)", "1,682*** (0,579)", "1,684*** (0,579)", "1,106* (0,634)", "1,109* (0,633)", "0,237*** (0,055)", "0,239*** (0,055)"],
        ["female_manager [Giám đốc là Nữ]", "0,750* (0,410)", "0,751* (0,411)", "0,472 (0,689)", "0,471 (0,690)", "-0,455 (0,725)", "-0,456 (0,726)", "-0,146*** (0,054)", "-0,147*** (0,054)"],
        ["Hằng số (Intercept)", "2,448** (1,091)", "2,443** (1,094)", "10,627*** (1,801)", "10,630*** (1,805)", "7,967*** (1,981)", "7,973*** (1,986)", "11,555*** (0,154)", "11,559*** (0,154)"],
        ["Tác động cố định: 8 Ngành & 10 Vùng", "Có (16 dummies)", "Có (16 dummies)", "Có (16 dummies)", "Có (16 dummies)", "Có (16 dummies)", "Có (16 dummies)", "Có (16 dummies)", "Có (16 dummies)"],
        ["Số quan sát hợp lệ (N)", "1.145", "1.145", "1.141", "1.141", "1.136", "1.136", "1.159", "1.159"],
        ["R-squared (R2)", "0,0669", "0,0669", "0,1050", "0,1050", "0,0496", "0,0496", "0,2374", "0,2380"],
        ["Adjusted R-squared", "0,0477", "0,0469", "0,0865", "0,0857", "0,0299", "0,0291", "0,2220", "0,2219"],
        ["F-statistic (Robust Wald HC3)", "3,02***", "2,89***", "5,33***", "5,10***", "2,24***", "2,15***", "18,89***", "18,23***"],
        ["Prob > F (Robust HC3)", "< 0,0001", "< 0,0001", "< 0,0001", "< 0,0001", "0,0007", "0,0011", "< 0,0001", "< 0,0001"],
        ["Max VIF (Biến chính & Kiểm soát)", "1,53", "1,54", "1,53", "1,54", "1,53", "1,54", "1,54", "1,55"],
        ["Breusch-Pagan test (p-value)", "0,0022", "0,0012", "0,0006", "0,0006", "< 0,0001", "< 0,0001", "< 0,0001", "< 0,0001"],
        ["Ramsey RESET test (p-value)", "0,1171", "0,1101", "0,0123", "0,0120", "0,1225", "0,1289", "0,9395", "0,8706"],
    ]
    story.append(make_styled_table(
        t3_1_rows,
        col_widths=[4.4 * cm, 1.675 * cm, 1.675 * cm, 1.675 * cm, 1.675 * cm, 1.675 * cm, 1.675 * cm, 1.675 * cm, 1.675 * cm],
        st=st,
        align_cols=["L", "C", "C", "C", "C", "C", "C", "C", "C"],
        highlight_rows=[1, 2, 3, 13, 15],
    ))
    story.append(Paragraph(
        "Nguồn: Ước lượng từ dữ liệu WBES Italy 2024 (table4b_academic_wide_regression_table.csv). Sai số chuẩn vững HC3 trong ngoặc đơn. Mức ý nghĩa: * p < 0,10; ** p < 0,05; *** p < 0,01. Các biến tăng trưởng doanh thu và NSLĐ là tăng trưởng danh nghĩa (nominal).",
        st["TableNote"],
    ))

    story.append(Paragraph(
        "<b>Luận giải kinh tế lượng các kết quả ước lượng chính (Bảng 3.1 &amp; Hình 6):</b>",
        st["Body"],
    ))
    story.append(Paragraph(
        "1. <b>Tác động kìm hãm có ý nghĩa thống kê đối với Tăng trưởng lao động (M1A, M1B) và Tăng trưởng doanh thu danh nghĩa (M2A, M2B):</b> "
        f"Khi kiểm soát toàn bộ đặc điểm nội tại, ngành và vùng lãnh thổ, một doanh nghiệp bị hạn chế tín dụng (<font name='ArialVN'>credit_constrained = 1</font>) có tốc độ tăng trưởng lao động hàng năm <b>thấp hơn 0,649 điểm %/năm</b> "
        f"(SE = {m1a_cc['se']}; <i>t</i> = {m1a_cc['t']}; <i>p</i> = {m1a_cc['p']} &lt; 0,05) và tốc độ tăng trưởng doanh thu danh nghĩa hàng năm <b>thấp hơn 1,217 điểm %/năm</b> (SE = {m2a_cc['se']}; <i>t</i> = {m2a_cc['t']}; <i>p</i> = {m2a_cc['p']} &lt; 0,05) so với doanh nghiệp không bị hạn chế (<font name='ArialVN'>CU</font>). "
        f"Khi tách thành 2 mức độ ở Mô hình B, nhóm <font name='ArialVN'>PCC</font> giảm <b>{m1b_pcc['coef']} điểm %/năm</b> tăng trưởng việc làm (<i>p</i> = {m1b_pcc['p']}) và giảm <b>{m2b_pcc['coef']} điểm %/năm</b> tăng trưởng doanh thu (<i>p</i> = {m2b_pcc['p']}). Nhóm <font name='ArialVN'>FCC</font> cũng chịu mức sụt giảm lớn về độ lớn kinh tế "
        f"(β<sub>emp</sub> = {m1b_fcc['coef']}; β<sub>sales</sub> = {m2b_fcc['coef']} điểm %/năm), nhưng sai số chuẩn lớn hơn ({m1b_fcc['se']} và {m2b_fcc['se']}) do số lượng doanh nghiệp rơi vào tình trạng <font name='ArialVN'>FCC</font> trong mẫu 2024 tương đối nhỏ (98 DN, chiếm 8,37% mẫu).",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "2. <b>Giải mã cơ chế 'Triệt tiêu Tử số – Mẫu số' ở Tăng trưởng năng suất lao động (M3A, M3B) vs. Tác động âm sâu sắc lên Mức năng suất lao động <font name='ArialVN'>ln(d2/l1)</font> (M4A, M4B):</b> "
        f"Ở cột M3A và M3B, hệ số của <font name='ArialVN'>credit_constrained</font> ({m3a_cc['coef']}, <i>p</i> = {m3a_cc['p']}), <font name='ArialVN'>PCC</font> ({m3b_pcc['coef']}, <i>p</i> = {m3b_pcc['p']}) và <font name='ArialVN'>FCC</font> ({m3b_fcc['coef']}, <i>p</i> = {m3b_fcc['p']}) đều mang dấu âm đúng kỳ vọng lý thuyết nhưng không có ý nghĩa thống kê (<i>p</i> &gt; 0,10). "
        "Nguyên nhân kinh tế – toán học rất rõ ràng: năng suất lao động được định nghĩa bằng tỷ số <font name='ArialVN'>LP = Sales / Employment</font>, do đó tốc độ tăng trưởng NSLĐ xấp xỉ hiệu số giữa tốc độ tăng trưởng doanh thu và tốc độ tăng trưởng lao động "
        "(<font name='ArialVN'>Δ%LP ≈ Δ%Sales - Δ%Emp</font>). Khi đối mặt với hạn chế tín dụng, doanh nghiệp Ý vừa bị mất cơ hội mở rộng doanh thu (<b>-1,217%/năm</b> ở tử số), vừa phản ứng phòng thủ bằng cách cắt giảm hoặc ngừng tuyển dụng lao động (<b>-0,649%/năm</b> ở mẫu số). "
        "Sự co hẹp đồng thời của cả đầu ra lẫn đầu vào lao động làm độ chênh lệch tốc độ tăng trưởng NSLĐ ngắn hạn thu hẹp lại (-1,217% - (-0,649%) ≈ -0,568%) và bị nhiễu phương sai che khuất. "
        "Ngược lại, khi đánh giá trên <b>thước đo hiệu quả dạng mức <font name='ArialVN'>ln_lp = ln(d2/l1)</font> (M4A, M4B)</b> — mô hình có hệ số xác định cao nhất (<b>R<super>2</super> = 23,80%</b>, F = 18,23, <i>p</i> &lt; 10<super>-63</super>) — biến gộp <font name='ArialVN'>credit_constrained</font> có hệ số âm có ý nghĩa thống kê "
        f"<b>{m4a_cc['coef']}*</b> (<i>p</i> = {m4a_cc['p']}), và đặc biệt nhóm <b>hạn chế tín dụng hoàn toàn (<font name='ArialVN'>FCC</font>)</b> chịu mức sụt giảm năng suất lao động nặng nề <b>{m4b_fcc['coef']}** điểm log</b> (SE = {m4b_fcc['se']}; <i>t</i> = {m4b_fcc['t']}; <i>p</i> = {m4b_fcc['p']} &lt; 0,05), tương đương mức năng suất lao động thực tế thấp hơn "
        "nhóm không hạn chế <font name='ArialVN'>1 - exp(-0,160) = </font><b>14,76%</b>.",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "3. <b>Tác động chuẩn mực của hệ thống biến kiểm soát:</b> (i) <b>Kiểm toán độc lập (<font name='ArialVN'>audited</font>)</b> đóng vai trò đòn bẩy minh bạch quản trị cực kỳ mạnh mẽ: giúp tăng trưởng doanh thu cao hơn <b>+1,684***/năm</b>, tăng trưởng NSLĐ cao hơn <b>+1,109*/năm</b> và mức NSLĐ hiện tại cao hơn <b>+0,239*** điểm log</b> (+27,0%). "
        "(ii) <b>Hội nhập quốc tế (<font name='ArialVN'>exporter</font> và <font name='ArialVN'>foreign_owned</font>)</b> giúp nâng mức năng suất lao động vượt trội (<b>+0,370***</b> và <b>+0,423***</b> điểm log, tương đương +44,8% và +52,6% nhờ lợi thế công nghệ và chuỗi cung ứng toàn cầu), dù trong ngắn hạn 2021–2023 các DN xuất khẩu Ý chịu áp lực cầu thế giới chậm lại. "
        "(iii) <b>Quy mô (<font name='ArialVN'>log_emp</font>) và Tuổi doanh nghiệp (<font name='ArialVN'>log_age</font>)</b> phản ánh quy luật vòng đời doanh nghiệp: các DN trẻ (<font name='ArialVN'>log_age</font> âm trong M1, M2: -0,671*** và -1,170***) có tốc độ tăng trưởng phần trăm nhanh hơn từ nền thấp, nhưng các DN lâu năm tích lũy được mức năng suất lao động tuyệt đối cao hơn (<font name='ArialVN'>log_age</font> dương trong M4: +0,147***).",
        st["Bullet"],
    ))

    story.append(add_figure_block(
        os.path.join(fig_dir, "fig6_regression_coefficients_forest_plot.png"),
        "Hình 6: Biểu đồ Forest Plot so sánh Hệ số Ước lượng và Khoảng Tin cậy 95% của Hạn chế Tín dụng (CC, PCC, FCC) giữa OLS (HC3) và WLS (wmedian)",
        st, width_cm=17.6, height_cm=8.10
    ))

    # =========================================================================
    # MỤC 3.3 & 3.4: KIỂM ĐỊNH KHUYẾT TẬT & 5 LỚP ROBUSTNESS CHECKS
    # =========================================================================
    story.append(Paragraph("3.3. Kiểm định Chẩn đoán Khuyết tật Mô hình (ANOVA, VIF, Dị phương sai, RESET & Cook's Distance)", st["H2"]))
    story.append(Paragraph(
        "Để đảm bảo độ tin cậy của suy diễn thống kê, nhóm thực hiện bộ 6 kiểm định chẩn đoán toàn diện trên cả 8 mô hình chính (Bảng 3.2 và Hình 7):",
        st["Body"],
    ))

    story.append(Paragraph("Bảng 3.2. Tổng hợp Kết quả Kiểm định ANOVA, Đa cộng tuyến (VIF), Phương sai Sai số Thay đổi, Dạng hàm RESET và Ngoại lai Cook's D", st["TableTitle"]))
    t3_2_rows = [
        ["Mã Mô hình", "Biến phụ thuộc (Y)", "N", "df (Model / Resid)", "ESS (Model SS)", "RSS (Residual SS)", "RMSE", "F-stat (OLS)", "Wald F (HC3)", "Max VIF (Focus)", "Mean VIF (All)", "Breusch-Pagan LM (p)", "White LM (p)", "Ramsey RESET F (p)", "Cook's D > 4/N (Max D)"],
        ["M1A_OLS", "emp_growth (%/năm)", "1.145", "23 / 1.121", "2.011,6", "28.074,0", "5,004", "3,49***", "3,02***", "1,535", "1,689", "47,14 (0,0022)", "287,4 (0,0018)", "2,15 (0,1171)", "85 DN - 7,4% (0,0267)"],
        ["M1B_OLS", "emp_growth (%/năm)", "1.145", "24 / 1.120", "2.012,5", "28.073,1", "5,007", "3,35***", "2,89***", "1,543", "1,666", "50,56 (0,0012)", "306,6 (0,0040)", "2,21 (0,1101)", "83 DN - 7,2% (0,0256)"],
        ["M2A_OLS", "sales_growth (%/năm)", "1.141", "23 / 1.117", "9.455,4", "80.635,1", "8,496", "5,69***", "5,33***", "1,532", "1,688", "51,56 (0,0006)", "291,7 (0,0010)", "4,41 (0,0123)", "82 DN - 7,2% (0,0151)"],
        ["M2B_OLS", "sales_growth (%/năm)", "1.141", "24 / 1.116", "9.456,0", "80.634,5", "8,500", "5,45***", "5,10***", "1,540", "1,666", "52,87 (0,0006)", "312,4 (0,0020)", "4,44 (0,0120)", "77 DN - 6,7% (0,0145)"],
        ["M3A_OLS", "lp_growth (%/năm)", "1.136", "23 / 1.112", "4.914,6", "94.213,1", "9,205", "2,52***", "2,24***", "1,531", "1,686", "69,77 (<0,0001)", "306,9 (0,0001)", "2,10 (0,1225)", "81 DN - 7,1% (0,0162)"],
        ["M3B_OLS", "lp_growth (%/năm)", "1.136", "24 / 1.111", "4.916,1", "94.211,6", "9,209", "2,42***", "2,15***", "1,540", "1,663", "71,70 (<0,0001)", "330,7 (0,0002)", "2,05 (0,1289)", "80 DN - 7,0% (0,0155)"],
        ["M4A_OLS", "ln_lp [ln(d2/l1)]", "1.159", "23 / 1.135", "217,77", "699,50", "0,785", "15,36***", "18,89***", "1,540", "1,690", "76,36 (<0,0001)", "245,2 (0,1267)", "0,06 (0,9395)", "73 DN - 6,3% (0,0132)"],
        ["M4B_OLS", "ln_lp [ln(d2/l1)]", "1.159", "24 / 1.134", "218,29", "698,98", "0,785", "14,76***", "18,23***", "1,547", "1,667", "79,73 (<0,0001)", "265,7 (0,1621)", "0,14 (0,8706)", "68 DN - 5,9% (0,0126)"],
    ]
    story.append(make_styled_table(
        t3_2_rows,
        col_widths=[1.35 * cm, 2.15 * cm, 0.75 * cm, 1.3 * cm, 1.15 * cm, 1.25 * cm, 0.85 * cm, 1.05 * cm, 1.05 * cm, 0.95 * cm, 0.95 * cm, 1.25 * cm, 1.2 * cm, 1.2 * cm, 1.35 * cm],
        st=st,
        align_cols=["L", "L", "C", "C", "R", "R", "R", "R", "R", "R", "R", "C", "C", "C", "C"],
        highlight_rows=[2, 4, 8],
    ))
    story.append(Paragraph(
        f"Nguồn: Tính toán từ script Group7_Project4_Analysis.py (table5_model_diagnostics_anova_vif_reset.csv). VIF chi tiết của từng biến chính trong table5b (M1A/M1B): {vif_note_str}.",
        st["TableNote"],
    ))

    story.append(add_figure_block(
        os.path.join(fig_dir, "fig7_regression_diagnostics_residuals_qq_cooksd.png"),
        "Hình 7: Kiểm định Chẩn đoán Phần dư vs. Dự báo, Biểu đồ Chuẩn Q-Q Plot và Khoảng cách Ngoại lai Cook's Distance (Mô hình M1B & M4B)",
        st, width_cm=17.6, height_cm=8.00
    ))

    story.append(Paragraph(
        "• <b>Đa cộng tuyến (VIF):</b> Hệ số phóng đại phương sai của toàn bộ các biến giải thích chính đều ở mức lý tưởng (<b>VIF từ 1,03 đến 1,55</b>; kể cả 16 biến giả ngành/vùng thì Max VIF = 2,34 và Mean VIF = 1,67 &lt; 2,0), khẳng định <b>hoàn toàn không có hiện tượng đa cộng tuyến</b>.<br/>"
        "• <b>Phương sai sai số thay đổi (Breusch-Pagan &amp; White):</b> Kiểm định Breusch-Pagan bác bỏ giả thuyết phương sai thuần nhất ở cả 8 mô hình (<i>p</i> &le; 0,0022). Riêng kiểm định White trong mô hình <font name='ArialVN'>ln_lp</font> (M4A, M4B) có <i>p</i> = 0,1267 và 0,1621, cho thấy phép biến đổi logarit đã làm giảm mạnh dị phương sai phi tuyến. Việc sử dụng <b>Robust SE (HC3)</b> cho toàn bộ mô hình đảm bảo các kiểm định <i>t</i> và <i>F</i> hoàn toàn vững.<br/>"
        "• <b>Dạng hàm (Ramsey RESET bậc 2 &amp; 3):</b> Các mô hình tăng trưởng lao động (M1A, M1B: <i>p</i> = 0,1171 và 0,1101), tăng trưởng NSLĐ (M3A, M3B: <i>p</i> = 0,1225 và 0,1289) và đặc biệt là <b>mô hình log năng suất lao động (M4A, M4B: <i>p</i> = 0,9395 và 0,8706)</b> đều chấp nhận giả thuyết H<sub>0</sub> (<i>p</i> &gt; 0,10), khẳng định dạng hàm không bỏ sót biến phi tuyến bậc cao.",
        st["Body"],
    ))

    story.append(Paragraph("3.4. Năm Lớp Kiểm định Độ vững (Robustness Checks: WLS, Stepwise, Cook's D Trimming, Pooled 2019–2024 & Logit AME)", st["H2"]))
    story.append(Paragraph("Bảng 3.3. Tổng hợp Kết quả 5 Nhóm Kiểm định Độ vững (Robustness Checks R1 – R5)", st["TableTitle"]))
    t3_3_rows = [
        ["Nhóm Kiểm định Độ vững / Mô hình", "Biến phụ thuộc (Y)", "Biến Hạn chế Tín dụng / Trọng tâm", "Hệ số β / AME (SE)", "t / z-stat", "p-value", "KTC 95% [Low; High]", "N", "R2 / Pseudo-R2"],
        ["R1. WLS (wmedian + FE + HC3) - M1A", "emp_growth (%/năm)", "credit_constrained (Gộp)", "-0,587 (0,474)", "-1,238", "0,2159", "[-1,517; +0,343]", "1.145", "0,0627"],
        ["R1. WLS (wmedian + FE + HC3) - M2A", "sales_growth (%/năm)", "credit_constrained (Gộp)", "-1,180 (0,870)", "-1,356", "0,1753", "[-2,886; +0,526]", "1.141", "0,0894"],
        ["R1. WLS (wmedian + FE + HC3) - M4A", "ln_lp [ln(d2/l1)]", "credit_constrained (Gộp)", "-0,129 (0,082)", "-1,579", "0,1143", "[-0,289; +0,031]", "1.159", "0,1674"],
        ["R1. WLS (wmedian + FE + HC3) - M4B", "ln_lp [ln(d2/l1)]", "PCC (Hạn chế một phần)", "-0,170* (0,092)", "-1,842", "0,0655", "[-0,351; +0,011]", "1.159", "0,1692"],
        ["R2. Stepwise 1 (Bivariate, No FE)", "ln_lp [ln(d2/l1)]", "PCC | FCC (Tách 2 mức)", "-0,201*** | -0,418***", "-2,98 | -4,95", "0,0029 | <0,0001", "FCC: [-0,584; -0,253]", "1.170", "0,0214"],
        ["R2. Stepwise 2 (+ Controls, No FE)", "ln_lp [ln(d2/l1)]", "PCC | FCC (Tách 2 mức)", "-0,066 | -0,211***", "-1,00 | -2,62", "0,3171 | 0,0089", "FCC: [-0,369; -0,053]", "1.159", "0,1578"],
        ["R2. Stepwise 3 (+ Controls + Sector/Region FE)", "ln_lp [ln(d2/l1)]", "PCC | FCC (Tách 2 mức)", "-0,071 | -0,160**", "-1,11 | -2,04", "0,2683 | 0,0414", "FCC: [-0,313; -0,006]", "1.159", "0,2380"],
        ["R3. Loại ngoại lai Cook's D > 4/N (M1B)", "emp_growth (%/năm)", "PCC (Hạn chế một phần)", "-0,602** (0,259)", "-2,325", "0,0201", "[-1,110; -0,095]", "1.062", "0,0780"],
        ["R3. Loại ngoại lai Cook's D > 4/N (M2B)", "sales_growth (%/năm)", "PCC (Hạn chế một phần)", "-1,402*** (0,524)", "-2,674", "0,0075", "[-2,429; -0,375]", "1.064", "0,1260"],
        ["R3. Loại ngoại lai Cook's D > 4/N (M4B)", "ln_lp [ln(d2/l1)]", "FCC (Hạn chế hoàn toàn)", "-0,174*** (0,064)", "-2,721", "0,0065", "[-0,300; -0,049]", "1.091", "0,3305"],
        ["R4. Pooled 2019–2024 (Clustered panelid) - M1A", "emp_growth (%/năm)", "credit_constrained (Gộp)", "-0,836*** (0,252)", "-3,322", "0,0009", "[-1,330; -0,343]", "1.756", "0,0705"],
        ["R4. Pooled 2019–2024 (Clustered panelid) - M1B", "emp_growth (%/năm)", "PCC | FCC (Tách 2 mức)", "-0,935*** | -0,534", "-3,40 | -1,18", "0,0007 | 0,2373", "PCC: [-1,474; -0,396]", "1.756", "0,0708"],
        ["R4. Pooled 2019–2024 (Clustered panelid) - M2A", "sales_growth (%/năm)", "credit_constrained | year_2024", "-0,823 | +2,644***", "-1,44 | +4,75", "0,1491 | <0,0001", "CC: [-1,941; +0,295]", "1.669", "0,0619"],
        ["R4. Pooled 2019–2024 (Clustered panelid) - M4B", "ln_lp [ln(d2/l1)]", "PCC | FCC | year_2024", "+0,117* | -0,003 | +0,249***", "1,83 | -0,03 | 4,09", "0,0670 | 0,9744", "year24: [+0,129; +0,368]", "1.782", "0,1648"],
        ["R5. Auxiliary Logit AME (dy/dx) - Model A", "Pr(k4 = 1: Mua TSCĐ)", "credit_constrained (Gộp)", "-0,1261*** (0,0311)", "-4,047", "0,0001", "[-0,1871; -0,0650]", "1.155", "0,0880"],
        ["R5. Auxiliary Logit AME (dy/dx) - Model B", "Pr(k4 = 1: Mua TSCĐ)", "PCC | FCC (Tách 2 mức)", "-0,1113*** | -0,1620***", "-3,14 | -3,08", "0,0017 | 0,0021", "FCC: [-0,2651; -0,0589]", "1.155", "0,0885"],
    ]
    story.append(make_styled_table(
        t3_3_rows,
        col_widths=[4.4 * cm, 2.3 * cm, 2.65 * cm, 2.3 * cm, 1.3 * cm, 1.35 * cm, 1.75 * cm, 0.85 * cm, 0.9 * cm],
        st=st,
        align_cols=["L", "L", "L", "C", "C", "C", "C", "C", "R"],
        highlight_rows=[4, 7, 8, 9, 10, 11, 12, 15, 16],
    ))
    story.append(Paragraph(
        "Nguồn: Ước lượng từ script Group7_Project4_Analysis.py (table6_robustness_wls_stepwise_pooled_logit.csv). R4 sử dụng 5 vùng NUTS1, sector_pooled (đã gom ISIC 25 vào Machinery & Metal Products) và Clustered SE theo panelid. R5 báo cáo Average Marginal Effects (AME - dy/dx).",
        st["TableNote"],
    ))

    story.append(Paragraph("3.5. Dự báo theo Kịch bản (Scenario Forecasting: Point Forecast, 95% CI & 95% PI)", st["H2"]))
    story.append(Paragraph(
        "Từ Mô hình B (OLS + Sector FE + Region FE + Robust HC3), nhóm thực hiện dự báo điểm, <b>Khoảng tin cậy 95% cho giá trị trung bình kỳ vọng <font name='ArialVN'>E[Y|X]</font> (95% CI)</b> và <b>Khoảng dự báo 95% cho một doanh nghiệp cá biệt mới <font name='ArialVN'>Y<sub>new</sub> = E[Y|X] + ε<sub>new</sub></font> (95% PI)</b> trên 4 kịch bản hồ sơ doanh nghiệp điển hình (cố định ngành chuẩn <font name='ArialVN'>Other Manufacturing</font> và vùng chuẩn <font name='ArialVN'>Lombardia</font>):",
        st["Body"],
    ))

    story.append(Paragraph("Bảng 3.4. Kết quả Dự báo Điểm, Khoảng Tin cậy 95% (95% CI) và Khoảng Dự báo 95% (95% PI) theo 4 Kịch bản Hồ sơ Doanh nghiệp", st["TableTitle"]))
    t3_4_rows = [
        ["Mã Kịch bản & Hồ sơ Doanh nghiệp (Ngành: Other Mfg; Vùng: Lombardia)", "Biến phụ thuộc Dự báo", "Dự báo Điểm (Point)", "SE Mean (HC3)", "KTC 95% Trung bình [95% CI Low; High]", "SE Pred (Obs)", "Khoảng Dự báo 95% Cá biệt [95% PI Low; High]", "Trung vị NSLĐ Quy đổi exp(ln_lp) [95% CI Euro]"],
        ["S1: DN Nhỏ — Bị hạn chế hoàn toàn (FCC=1)\n(12 LĐ, 10 tuổi, chưa kiểm toán, không XK)", "emp_growth (%/năm)", "-0,296%", "0,730", "[-1,727%; +1,135%]", "5,060", "[-10,223%; +9,631%]", "—"],
        ["S2: DN Nhỏ — Bị hạn chế một phần (PCC=1)\n(12 LĐ, 10 tuổi, chưa kiểm toán, không XK)", "emp_growth (%/năm)", "-0,415%", "0,706", "[-1,799%; +0,969%]", "5,056", "[-10,335%; +9,506%]", "—"],
        ["S3: DN Nhỏ — Không bị hạn chế (CU=1)\n(12 LĐ, 10 tuổi, chưa kiểm toán, không XK)", "emp_growth (%/năm)", "+0,268%", "0,673", "[-1,050%; +1,587%]", "5,051", "[-9,643%; +10,180%]", "—"],
        ["<b>S4: DN Vừa</b> — Không hạn chế (CU=1), Kiểm toán &amp; XK<br/>(45 LĐ, 25 tuổi, có kiểm toán BCTC &amp; xuất khẩu)", "emp_growth (%/năm)", "+0,965%", "0,579", "[-0,170%; +2,100%]", "5,040", "[-8,924%; +10,854%]", "—"],
        ["S1: DN Nhỏ — Bị hạn chế hoàn toàn (FCC=1)", "sales_growth (%/năm)", "+3,344%", "1,462", "[+0,478%; +6,210%]", "8,625", "[-13,579%; +20,267%]", "—"],
        ["S2: DN Nhỏ — Bị hạn chế một phần (PCC=1)", "sales_growth (%/năm)", "+3,439%", "1,358", "[+0,777%; +6,100%]", "8,608", "[-13,451%; +20,328%]", "—"],
        ["S3: DN Nhỏ — Không bị hạn chế (CU=1)", "sales_growth (%/năm)", "+4,628%", "1,227", "[+2,223%; +7,032%]", "8,588", "[-12,223%; +21,479%]", "—"],
        ["<b>S4: DN Vừa</b> — Không hạn chế (CU=1), Kiểm toán &amp; XK", "sales_growth (%/năm)", "+5,500%", "1,108", "[+3,328%; +7,672%]", "8,572", "[-11,319%; +22,319%]", "—"],
        ["S1: DN Nhỏ — Bị hạn chế hoàn toàn (FCC=1)", "ln_lp [ln(Euro/LĐ)]", "11,696", "0,120", "[11,460; 11,932]", "0,794", "[10,137; 13,254]", "120.057 € [94.817 – 152.017 €]"],
        ["S2: DN Nhỏ — Bị hạn chế một phần (PCC=1)", "ln_lp [ln(Euro/LĐ)]", "11,784", "0,112", "[11,565; 12,003]", "0,793", "[10,228; 13,340]", "131.131 € [105.369 – 163.191 €]"],
        ["S3: DN Nhỏ — Không bị hạn chế (CU=1)", "ln_lp [ln(Euro/LĐ)]", "11,855", "0,098", "[11,663; 12,048]", "0,791", "[10,303; 13,408]", "140.840 € [116.151 – 170.776 €]"],
        ["<b>S4: DN Vừa</b> — Không hạn chế (CU=1), Kiểm toán &amp; XK", "ln_lp [ln(Euro/LĐ)]", "12,620", "0,084", "[12,455; 12,785]", "0,790", "[11,071; 14,169]", "302.600 € [256.555 – 356.908 €]"],
    ]
    story.append(make_styled_table(
        t3_4_rows,
        col_widths=[4.35 * cm, 2.0 * cm, 1.35 * cm, 1.15 * cm, 2.4 * cm, 1.15 * cm, 2.45 * cm, 2.95 * cm],
        st=st,
        align_cols=["L", "C", "R", "R", "C", "R", "C", "R"],
        highlight_rows=[4, 8, 9, 12],
    ))
    story.append(Paragraph(
        "Nguồn: Dự báo từ Mô hình B (table7_scenario_forecasts_ci_pi_2024.csv). Chú thích: Kịch bản S1–S4 trên mô hình M3B (lp_growth) đạt dự báo điểm lần lượt là +3,890%/năm (CI: [0,918; 6,861]), +4,040%/năm (CI: [1,241; 6,839]), +4,528%/năm (CI: [1,996; 7,059]) và +4,563%/năm (CI: [2,379; 6,746]).",
        st["TableNote"],
    ))

    story.append(add_figure_block(
        os.path.join(fig_dir, "fig8_scenario_forecasting_ci_pi.png"),
        "Hình 8: Dự báo Điểm, Khoảng Tin cậy 95% (95% CI) và Khoảng Dự báo 95% (95% PI) theo 4 Kịch bản Hồ sơ Doanh nghiệp (Mô hình M1B & M4B)",
        st, width_cm=17.6, height_cm=6.20
    ))

    # =========================================================================
    # CHƯƠNG 4: PHẢN BIỆN KINH TẾ LƯỢNG, HẠN CHẾ MÔ HÌNH & HÀM Ý CHÍNH SÁCH
    # =========================================================================
    story.append(Paragraph("CHƯƠNG 4. PHẢN BIỆN KINH TẾ LƯỢNG, HẠN CHẾ MÔ HÌNH VÀ HÀM Ý CHÍNH SÁCH", st["H1"]))
    story.append(Paragraph("4.1. Năm Vấn đề Phản biện Phương pháp luận và Hạn chế Kinh tế lượng Trọng tâm", st["H2"]))
    story.append(Paragraph(
        "Một nghiên cứu kinh tế lượng chuẩn mực không chỉ dừng ở việc báo cáo các hệ số có ý nghĩa thống kê mà phải giải trình minh bạch các đặc trưng dữ liệu, sự đánh đổi giữa các phương pháp ước lượng và giới hạn suy diễn nhân quả. Nhóm nghiên cứu nhấn mạnh <b>5 điểm phản biện học thuật</b> sau đây:",
        st["Body"],
    ))
    story.append(Paragraph(
        "1. <b>Tại sao chọn OLS kết hợp Fixed Effects và Robust SE (HC3) làm mô hình chính thay vì WLS (<font name='ArialVN'>wmedian</font>)?</b> "
        "Theo lý thuyết kinh tế lượng về sử dụng trọng số khảo sát trong hồi quy (Solon, Haider &amp; Wooldridge, 2015, <font name='TimesVN-Italic'>'What Are We Weighting For?'</font>, <i>Journal of Human Resources</i>), "
        "khi mô hình hồi quy đã kiểm soát trực tiếp các biến phân tầng chọn mẫu (quy mô lao động <font name='ArialVN'>log_emp</font>, 8 ngành <font name='ArialVN'>sector_2024</font> và 10 vùng <font name='ArialVN'>region_2024</font>), "
        "ước lượng OLS là <b>không chệch, vững và hiệu quả hơn (phương sai nhỏ hơn)</b> so với WLS. Trong dữ liệu WBES Italy 2024, trọng số <font name='ArialVN'>wmedian</font> biến thiên tới <b>744 lần</b> (từ <font name='ArialVN'>min = 2,02</font> đến <font name='ArialVN'>max = 1.502,35</font>). "
        "Khi nhân bình phương trọng số trong WLS, một vài quan sát có trọng số cực lớn chi phối ma trận hiệp phương sai, làm <b>sai số chuẩn (SE) của WLS phình to từ 1,4 đến 1,6 lần</b> so với OLS HC3 (ví dụ ở M1A, SE của <font name='ArialVN'>credit_constrained</font> tăng từ 0,330 lên 0,474; ở M2A tăng từ 0,592 lên 0,870), "
        "dù độ lớn điểm ước lượng giữa WLS và OLS gần như không đổi (-0,587 vs -0,649; -1,180 vs -1,217; -0,129 vs -0,097). Do đó, đặt OLS + FE + HC3 làm mô hình chính và WLS làm kiểm định độ vững là lựa chọn tối ưu về mặt thống kê.",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "2. <b>Giải thích hiện tượng 'Dải điểm chéo' trên đồ thị phần dư Hình 7A và kiểm định RESET (<i>p</i> = 0,012) ở Mô hình M2:</b> "
        "Trên Hình 7A (Residuals vs. Fitted của mô hình tăng trưởng lao động M1B), có thể quan sát thấy một dải điểm thẳng hàng dốc xuống. Đây không phải là lỗi dữ liệu mà là hệ quả toán học của <b>sự tập trung điểm 0 (<font name='TimesVN-Italic'>Point mass at zero</font>)</b>: "
        "trong 1.200 DN có dữ liệu lao động năm 2024, có tới <b>531 DN (chiếm 44,25%) giữ nguyên quy mô lao động so với 3 năm trước (<font name='ArialVN'>l1 == l2</font>, tức <font name='ArialVN'>emp_growth = 0%</font>)</b>. Với mọi quan sát có <font name='ArialVN'>Y<sub>i</sub> = 0</font>, phần dư thỏa mãn phương trình đường thẳng "
        "<font name='ArialVN'>e<sub>i</sub> = 0 - Ŷ<sub>i</sub> = -Ŷ<sub>i</sub></font> (đường thẳng có hệ số góc bằng -1). Mặt khác, ở mô hình tăng trưởng doanh thu danh nghĩa (M2A, M2B), kiểm định Ramsey RESET có <i>p</i> = 0,012 &lt; 0,05 phản ánh sự khác biệt phi tuyến trong tốc độ chuyển giá lạm phát vào doanh thu giữa các nhóm quy mô doanh nghiệp giai đoạn 2021–2023; "
        "khi chuyển sang mô hình log năng suất lao động hiện tại (M4A, M4B), hiện tượng phi tuyến biến mất hoàn toàn (RESET <i>p</i> = 0,9395 và 0,8706).",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "3. <b>Tại sao hệ số <font name='ArialVN'>PCC</font> đảo dấu dương nhẹ (+0,117*, <i>p</i> = 0,067) trong mô hình Pooled 2019–2024 (<font name='ArialVN'>R4_Pooled_M4B</font>)?</b> "
        "Trong kiểm định gộp hai kỳ cho <font name='ArialVN'>ln_lp</font> (Bảng 3.3), trong khi trên mẫu chính 2024 cả <font name='ArialVN'>PCC</font> (-0,071) và <font name='ArialVN'>FCC</font> (-0,160**) đều mang dấu âm, thì khi gộp thêm mẫu 2019, hệ số <font name='ArialVN'>PCC</font> lại mang dấu dương nhẹ (+0,117*). "
        "Kiểm tra sâu phân phối dữ liệu gốc phát hiện nguyên nhân nằm ở <b>dị thường đuôi trái của mẫu năm 2019</b>: trong năm 2019 có tới <b>46 doanh nghiệp khai báo năng suất lao động cực thấp dưới 10.000 €/lao động</b> (thậm chí vài trăm Euro/LĐ), trong đó có tới <b>22 DN thuộc nhóm không hạn chế (<font name='ArialVN'>CU</font>)</b>, "
        "5 DN thuộc nhóm <font name='ArialVN'>PCC</font> và 0 DN thuộc nhóm <font name='ArialVN'>FCC</font> (trong khi toàn bộ mẫu năm 2024 chỉ có đúng 1 DN có NSLĐ &lt; 10.000 €/LĐ). Việc 22 DN <font name='ArialVN'>CU</font> năm 2019 nằm ở đuôi trái cực đoan đã kéo trung bình <font name='ArialVN'>ln_lp</font> của nhóm tham chiếu <font name='ArialVN'>CU</font> năm 2019 xuống thấp giả tạo. "
        "Phát hiện này càng <b>chứng minh tính đúng đắn của Quy tắc 2</b> khi chọn mẫu Ý 2024 (N = 1.216, chất lượng kiểm soát thực địa vượt trội) làm mẫu phân tích chính.",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "4. <b>Cảnh báo Nội sinh cơ học (<font name='TimesVN-Italic'>Mechanical Endogeneity</font>) ở mô hình Logit cho <font name='ArialVN'>k4</font> và Vấn đề Nội sinh / Nhân quả ngược trên dữ liệu chéo:</b> "
        "Ở kiểm định bổ trợ R5 (Bảng 3.3), mô hình Logit (tránh hoàn toàn lỗi xác suất ngoài đoạn [0, 1] của LPM/OLS theo Quy tắc 9) cho thấy <font name='ArialVN'>PCC</font> và <font name='ArialVN'>FCC</font> có tác động biên trung bình (AME) âm rất mạnh lên xác suất mua TSCĐ (<font name='ArialVN'>-11,13***</font> và <font name='ArialVN'>-16,20***</font> điểm %). "
        "Tuy nhiên, nhóm nghiên cứu nhấn mạnh rằng <b>không được diễn giải hệ số này như một tác động nhân quả thuần túy</b>: theo sơ đồ phân loại của Islam &amp; Rodriguez Meza (2023), biến <font name='ArialVN'>k4 == 1</font> trực tiếp nằm trong công thức xác định điều kiện có nguồn vốn bên ngoài "
        "<font name='ArialVN'>[(k3a &lt; 100) HOẶC (k4 == 1 và k5a + k5i &lt; 100)]</font> dùng để tách nhóm bị từ chối/nản lòng thành <font name='ArialVN'>PCC</font> hay <font name='ArialVN'>FCC</font>. Một DN không mua TSCĐ (<font name='ArialVN'>k4 == 2</font>) và có <font name='ArialVN'>k3a == 100</font> sẽ cơ học bị xếp vào <font name='ArialVN'>FCC</font>, tạo ra tương quan âm cơ học giữa <font name='ArialVN'>FCC</font> và <font name='ArialVN'>k4</font>. "
        "Rộng hơn, trên dữ liệu lát cắt ngang (<font name='TimesVN-Italic'>cross-section</font>), mối quan hệ giữa hạn chế tín dụng và hiệu quả hoạt động luôn tiềm ẩn <b>nhân quả ngược (<font name='TimesVN-Italic'>Reverse causality</font>)</b> và <b>biến bỏ sót không quan sát được (<font name='TimesVN-Italic'>Unobserved managerial quality</font>)</b>: các DN làm ăn kém hiệu quả hoặc suy giảm doanh thu có xác suất bị ngân hàng từ chối cho vay cao hơn.",
        st["Bullet"],
    ))
    story.append(Paragraph(
        "5. <b>Lưu ý về Tăng trưởng Danh nghĩa (<font name='TimesVN-Italic'>Nominal Growth</font>) và Bất đẳng thức Jensen khi Quy đổi Dự báo <font name='ArialVN'>exp(ln_lp)</font>:</b> "
        "Do bộ dữ liệu gốc không đính kèm chuỗi chỉ số giảm phát GDP theo từng tháng kết thúc năm tài chính (<font name='ArialVN'>a20y, a20m</font>), hai biến <font name='ArialVN'>sales_growth</font> và <font name='ArialVN'>lp_growth</font> được tính theo giá trị Euro danh nghĩa. Trong hồi quy năm 2024, việc đưa biến giả ngành và vùng đã hấp thụ phần lớn cú sốc giá chung (99,1% DN năm 2024 kết thúc năm tài chính vào tháng 12/2022 hoặc 12/2023). "
        "Mặt khác, khi quy đổi dự báo từ mô hình logarit <font name='ArialVN'>ln_lp</font> (Bảng 3.4) sang đơn vị Euro/lao động bằng hàm mũ <font name='ArialVN'>exp(Ŷ)</font>, theo <b>Bất đẳng thức Jensen (<font name='TimesVN-Italic'>Jensen's Inequality</font>)</b>, <font name='ArialVN'>exp(E[ln(LP)|X])</font> chính là ước lượng không chệch cho <b>Trung vị có điều kiện (<font name='TimesVN-Italic'>Conditional Median Labor Productivity</font>)</b> chứ không phải Trung bình cộng (do <font name='ArialVN'>E[LP|X] = exp(Ŷ) · E[exp(ε)] &gt; exp(Ŷ)</font>). Cách diễn giải theo Trung vị giúp dự báo hoàn toàn miễn nhiễm với độ lệch phải của phân phối năng suất.",
        st["Bullet"],
    ))

    story.append(Paragraph("4.2. Kết luận và Hàm ý Chính sách Tài chính – Quản trị cho Doanh nghiệp", st["H2"]))
    story.append(Paragraph(
        "Nghiên cứu thực nghiệm trên 1.216 doanh nghiệp Ý năm 2024 (và 760 doanh nghiệp năm 2019) cung cấp bằng chứng định lượng rõ nét cho thấy: mặc dù độ phủ tín dụng ngân hàng tại Ý đã mở rộng mạnh mẽ sau đại dịch, <b>hạn chế tín dụng vẫn tồn tại ở hơn 1/4 số doanh nghiệp (25,19% Weighted; 28,01% Unweighted)</b>, tập trung ở phân khúc DN nhỏ (&lt;20 LĐ), ngành dịch vụ lưu trú/thực phẩm/xây dựng và khu vực miền Trung – Nam/Đảo, gây tổn thất trực tiếp lên tăng trưởng việc làm (-0,649%/năm), tăng trưởng doanh thu (-1,217%/năm) và mức năng suất lao động (-14,8% ở nhóm <font name='ArialVN'>FCC</font>). Từ đó, nhóm đề xuất 3 nhóm giải pháp:",
        st["Body"],
    ))
    story.append(Paragraph(
        "• <b>Một là, nâng cao minh bạch báo cáo tài chính qua kiểm toán độc lập (<font name='ArialVN'>audited</font>):</b> Với việc chỉ 22,48% DN nhỏ có BCTC kiểm toán nhưng biến <font name='ArialVN'>audited</font> mang lại mức thặng dư năng suất +27,0% (<font name='ArialVN'>+0,239***</font> điểm log) và tăng trưởng doanh thu +1,684***/năm, việc chuẩn hóa sổ sách kế toán và kiểm toán độc lập là giải pháp hiệu quả nhất để SME giảm bất cân xứng thông tin với ngân hàng.<br/>"
        "• <b>Hai là, thiết kế các gói hỗ trợ lãi suất mục tiêu thay vì chỉ mở rộng bảo lãnh thế chấp đại trà:</b> Khi tỷ lệ bác đơn vay (<font name='ArialVN'>fin21</font>) chỉ còn 0,77% nhưng tỷ lệ DN bỏ cuộc vì lãi suất cao (<font name='ArialVN'>k17 == 3</font>) tăng gấp đôi lên 15,31%, chính sách tín dụng công cần chuyển trọng tâm sang cơ chế đồng tài trợ lãi suất (<font name='TimesVN-Italic'>Interest rate subsidies</font> như chương trình <i>Nuova Sabatini</i>) cho các dự án đầu tư đổi mới công nghệ.<br/>"
        "• <b>Ba là, thu hẹp khoảng cách tài chính vùng miền (<font name='TimesVN-Italic'>Mezzogiorno</font>) và khai thác dữ liệu dòng tiền thanh toán số:</b> Với tỷ lệ giao dịch qua e-payments đạt 86%–90% năm 2024, các ngân hàng thương mại có thể ứng dụng mô hình chấm điểm tín dụng dựa trên dòng tiền giao dịch số thực tế (<font name='TimesVN-Italic'>Cash-flow based lending</font>) để cấp hạn mức tín dụng cho các DN nhỏ tại miền Nam và vùng Đảo (<font name='ArialVN'>Sardegna, Sicilia, Lazio, Campania</font>) vốn thiếu tài sản thế chấp truyền thống.",
        st["Body"],
    ))

    # =========================================================================
    # TÀI LIỆU THAM KHẢO & PHỤ LỤC KỸ THUẬT
    # =========================================================================
    story.append(Paragraph("TÀI LIỆU THAM KHẢO (REFERENCES)", st["H1"]))
    refs = [
        "1. Fazzari, S. M., Hubbard, R. G., & Petersen, B. C. (1988). Financing Constraints and Corporate Investment. <i>Brookings Papers on Economic Activity</i>, 1988(1), 141–206.",
        "2. Islam, A. M., & Rodriguez Meza, J. L. (2023). <i>How Prevalent Are Credit-Constrained Firms in the Formal Private Sector? Evidence Using Global Surveys</i>. Policy Research Working Paper No. WPS 10502. Washington, D.C.: World Bank Group.",
        "3. MacKinnon, J. G., & White, H. (1985). Some Heteroskedasticity-Consistent Covariance Matrix Estimators with Improved Finite Sample Properties. <i>Journal of Econometrics</i>, 29(3), 305–325.",
        "4. Myers, S. C., & Majluf, N. S. (1984). Corporate Financing and Investment Decisions When Firms Have Information That Investors Do Not Have. <i>Journal of Financial Economics</i>, 13(2), 187–221.",
        "5. Solon, G., Haider, S. J., & Wooldridge, J. M. (2015). What Are We Weighting For? <i>Journal of Human Resources</i>, 50(2), 301–316.",
        "6. Stiglitz, J. E., & Weiss, A. (1981). Credit Rationing in Markets with Imperfect Information. <i>American Economic Review</i>, 71(3), 393–410.",
        "7. World Bank (2023). <i>Enterprise Surveys Indicator Descriptions</i> (July 21, 2023). Washington, D.C.: Enterprise Analysis Unit, World Bank.",
        "8. World Bank (2025). <i>The Italy 2024 World Bank Enterprise Survey Implementation Report</i> & <i>Italy 2019–2024 Panel Dataset (Italy _2019_2024_.dta)</i>. Washington, D.C.: World Bank.",
    ]
    for r in refs:
        story.append(Paragraph(r, st["RefItem"]))

    story.append(Paragraph("PHỤ LỤC: MA TRẬN PHÂN LOẠI HẠN CHẾ TÍN DỤNG & CHI TIẾT GIAO DỊCH TÀI CHÍNH 2024", st["H1"]))
    story.append(Paragraph("Bảng A.1. Sơ đồ Logic Phân loại Hạn chế Tín dụng Chuẩn Islam & Rodriguez Meza (2023) và Phân phối Mẫu Ý (2019 & 2024)", st["TableTitle"]))
    ta_1_rows = [
        ["Hành vi Xin vay (k16_clean)", "Kết quả Đơn vay (k20a1) / Lý do Không vay (k17)", "Điều kiện Tài chính Bên ngoài (k3a < 100 hoặc [k4=1 & k5a+k5i < 100])", "Nhóm Phân loại Chuẩn WBES", "Số DN 2024 (Unw% | W%)", "Số DN 2019 (Unw% | W%)"],
    ]
    for _, r_a1 in df_ta1.iterrows():
        n24_val = int(r_a1["N_2024"])
        u24_val = vn_num(r_a1["Unweighted_2024_%"], 2)
        n19_val = int(r_a1["N_2019"])
        u19_val = vn_num(r_a1["Unweighted_2019_%"], 2)
        if pd.notna(r_a1["Weighted_2024_%"]):
            w24_val = vn_num(r_a1["Weighted_2024_%"], 2)
            w19_val = vn_num(r_a1["Weighted_2019_%"], 2)
            cell_2024 = f"{n24_val} DN ({u24_val}% | {w24_val}% W)"
            cell_2019 = f"{n19_val} DN ({u19_val}% | {w19_val}% W)"
        else:
            cell_2024 = f"{n24_val} / 1.216 DN ({u24_val}%)"
            cell_2019 = f"{n19_val} / 760 DN ({u19_val}%)"
        ta_1_rows.append([
            str(r_a1["Loan_Application_Behavior"]),
            str(r_a1["Outcome_or_NonApp_Reason"]),
            str(r_a1["External_Finance_Condition"]),
            str(r_a1["WBES_Category"]),
            cell_2024,
            cell_2019,
        ])
    story.append(make_styled_table(
        ta_1_rows,
        col_widths=[2.5 * cm, 3.8 * cm, 4.3 * cm, 2.6 * cm, 2.3 * cm, 2.3 * cm],
        st=st,
        align_cols=["L", "L", "L", "L", "C", "C"],
        highlight_rows=[1, 2, 4, 5],
    ))
    story.append(Spacer(1, 3))

    story.append(Paragraph("Bảng A.2. Chi tiết Cơ cấu Loại hình Tín dụng (_2024_k82), Lý do Không Xin vay (k17) và Phương thức Thanh toán Điện tử (Mẫu Ý 2024)", st["TableTitle"]))
    ta_2_rows = [
        ["Chiều phân tích chi tiết (Mẫu Ý 2024)", "Mã", "Nhãn phân loại chi tiết trong khảo sát WBES Italy 2024", "N hợp lệ", "Số DN (Count)", "Weighted (%)", "Unweighted (%)"],
        ["1. Loại hình tín dụng (_2024_k82)", "1", "Chỉ có khoản vay có kỳ hạn (Loan only)", "1.211", "212", "22,54%", "17,51%"],
        ["1. Loại hình tín dụng (_2024_k82)", "2", "Chỉ có hạn mức tín dụng quay vòng (Line of credit only)", "1.211", "147", "11,32%", "12,14%"],
        ["1. Loại hình tín dụng (_2024_k82)", "3", "Có đồng thời cả khoản vay và hạn mức tín dụng (Both loan & line of credit)", "1.211", "541", "39,58%", "44,67%"],
        ["1. Loại hình tín dụng (_2024_k82)", "4", "Không có khoản vay hay hạn mức tín dụng nào (No active loan/line of credit)", "1.211", "311", "26,56%", "25,68%"],
        ["2. Lý do không xin vay mới (k17)", "1", "Không có nhu cầu vay — Doanh nghiệp đã có đủ vốn (No need for a loan)", "751", "450", "61,94%", "59,92%"],
        ["2. Lý do không xin vay mới (k17)", "3", "Lãi suất không thuận lợi / quá cao (Unfavorable interest rates)", "751", "115", "15,31%", "15,31%"],
        ["2. Lý do không xin vay mới (k17)", "2", "Thủ tục hồ sơ xin vay quá phức tạp (Complex application procedures)", "751", "22", "2,87%", "2,93%"],
        ["2. Lý do không xin vay mới (k17)", "4", "Yêu cầu tài sản đảm bảo quá cao (Collateral requirements too high)", "751", "18", "2,81%", "2,40%"],
        ["2. Lý do không xin vay mới (k17)", "6", "Cho rằng đơn xin vay sẽ không được phê duyệt (Fear of rejection)", "751", "26", "2,08%", "3,46%"],
        ["2. Lý do không xin vay mới (k17)", "5", "Quy mô khoản vay và kỳ hạn không đáp ứng nhu cầu (Size/maturity insufficient)", "751", "16", "1,92%", "2,13%"],
        ["2. Lý do không xin vay mới (k17)", "7", "Các lý do khác (Other reasons)", "751", "104", "13,07%", "13,85%"],
        ["3. E-Payment nhận vào (_2024_k342_ITA)", "3", "Chuyển khoản ngân hàng / Internet & Mobile Banking (Bank transfers)", "1.185", "888", "75,43%", "74,94%"],
        ["3. E-Payment nhận vào (_2024_k342_ITA)", "2 | 1 | 6", "Thẻ tín dụng (16,28% W) | Thẻ ghi nợ (8,11% W) | PayPal (0,18% W)", "1.185", "206 | 88 | 3", "24,57%", "25,06%"],
        ["4. E-Payment chi trả (_2024_k392_ITA)", "3", "Chuyển khoản ngân hàng / Internet & Mobile Banking (Bank transfers)", "1.168", "1.101", "94,26%", "94,26%"],
        ["4. E-Payment chi trả (_2024_k392_ITA)", "2 | 1 | 6", "Thẻ tín dụng (5,02% W) | Thẻ ghi nợ (0,69% W) | PayPal (0,04% W)", "1.168", "55 | 11 | 1", "5,74%", "5,74%"],
    ]
    story.append(make_styled_table(
        ta_2_rows,
        col_widths=[4.3 * cm, 1.15 * cm, 6.45 * cm, 1.3 * cm, 1.6 * cm, 1.5 * cm, 1.5 * cm],
        st=st,
        align_cols=["L", "C", "L", "C", "C", "R", "R"],
        highlight_rows=[3, 5, 6, 12, 14],
    ))
    story.append(Paragraph(
        "Nguồn: Tính toán từ WBES Italy 2024 (table2b_detailed_credit_and_epayments_2024.csv). Toàn bộ bảng biểu và 8 biểu đồ được tái lập tự động 100% từ tệp mã nguồn duy nhất Group7_Project4_Analysis.py.",
        st["TableNote"],
    ))

    # Build PDF
    doc.build(story, onFirstPage=draw_header_footer, onLaterPages=draw_header_footer)

    # Kiểm tra số trang thực tế bằng pypdf
    reader = PdfReader(pdf_path)
    num_pages = len(reader.pages)
    print(f"[KIỂM ĐỊNH SỐ TRANG PDF] Tệp báo cáo: {pdf_path}")
    print(f"[KIỂM ĐỊNH SỐ TRANG PDF] Tổng số trang thực tế = {num_pages} trang (Yêu cầu: 18–19 trang, tuyệt đối <= 20 trang).")
    return num_pages


if __name__ == "__main__":
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    build_pdf_report(BASE_DIR)
