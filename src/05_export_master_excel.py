# -*- coding: utf-8 -*-
"""
Script phụ độc lập: src/05_export_master_excel.py
Bài tập lớn Nhóm 7 — Môn Dự báo Kinh doanh (Học kỳ 2026.1) — Đại học Bách khoa Hà Nội (HUST)
Giảng viên hướng dẫn: TS. Hà Thị Thu Trang

Chức năng:
- Gộp toàn bộ 12 bảng kết quả CSV trong `outputs/tables/` và bộ dữ liệu sạch trọng tâm năm 2024
  (`N = 1.216` DN, ~65 biến phân tích đã chuẩn hóa) vào một tệp Excel tổng hợp duy nhất:
  `outputs/Group7_Project4_Master_Summary.xlsx`.
- Định dạng chuyên nghiệp bằng `xlsxwriter` (không chỉnh sửa hay thêm phụ thuộc vào file nộp bài
  `Group7_Project4_Analysis.py`):
  + Sheet `0_Muc_Luc`: Bảng mục lục tổng hợp toàn bộ 14 sheets, kích thước dòng/cột và giải nghĩa.
  + 12 Sheets bảng kết quả (`1_Phase1_Valid_N` -> `12_TableA1_CC_Matrix`).
  + Sheet `Data_Clean_2024`: 1.216 quan sát năm 2024 x 65 biến phân tích trọng tâm.
  + Tô màu Header Navy (#0A2540), màu dòng xen kẽ (Zebra striping), tự động căn chỉnh độ rộng cột,
    cố định dòng tiêu đề (Freeze Panes), bật bộ lọc tự động (AutoFilter) và định dạng chuẩn số thập phân.
"""

import os
import numpy as np
import pandas as pd


SHEET_CONFIGS = [
    (
        "1_Phase1_Valid_N",
        "phase1_valid_observations_summary.csv",
        "Phase 1 (Chương 1 - Bảng 1.1)",
        "Kiểm kê số lượng và tỷ lệ % quan sát hợp lệ (N) của 43 biến phân tích theo từng năm khảo sát (2019: N=760; 2024: N=1.216) — Kiểm định Assert (e).",
    ),
    (
        "2_Table1_Capital_Struct",
        "table1_capital_structure_2019_2024.csv",
        "Phase 2 (Chương 2 - Bảng 2.1 & Hình 1)",
        "Cơ cấu nguồn vốn tài trợ Vốn lưu động (k3*) và Đầu tư Tài sản cố định (k4, k5* sau khi khôi phục từ Euro) năm 2024 vs 2019 (Weighted & Unweighted).",
    ),
    (
        "3_Table2_Fin_Trans_CC",
        "table2_financial_transactions_and_cc_2019_2024.csv",
        "Phase 2 (Chương 2 - Bảng 2.2 & Hình 2)",
        "Đặc điểm 17 chỉ tiêu giao dịch tài chính, tài sản đảm bảo (fin11, fin10 đã loại lỗi id=659137), kiểm toán, thanh toán số và phân bổ CU/PCC/FCC (2024 vs 2019).",
    ),
    (
        "4_Table2b_Credit_EPay24",
        "table2b_detailed_credit_and_epayments_2024.csv",
        "Phase 2 (Chương 2 & Phụ lục Bảng A.2, Hình 5)",
        "Phân rã chi tiết cơ cấu loại hình tín dụng (_2024_k82), kết quả đơn vay (k20a1 trên N=422), lý do không xin vay (k17 năm 2024 & 2019) và phương thức E-Payment.",
    ),
    (
        "5_Table3_Subgroups_2024",
        "table3_financing_and_cc_by_size_sector_region_2024.csv",
        "Phase 2 (Chương 2 - Bảng 2.3, Hình 3 & Hình 4)",
        "Phân tổ cơ cấu tài trợ, giao dịch tài chính và hạn chế tín dụng (CU, PCC, FCC) theo 3 nhóm Quy mô (wk14), 8 Ngành (_2024_a4a), 10 Vùng (a2) và 5 vùng NUTS1.",
    ),
    (
        "6_Table4_Main_Reg_Long",
        "table4_main_regressions_2024_hc3.csv",
        "Phase 3 (Chương 3 - Bảng 3.1 & Hình 6)",
        "Kết quả chi tiết 8 mô hình hồi quy chính trên mẫu Ý 2024 (M1A–M4B: OLS + 8 Sector FE + 10 Region FE + Robust SE HC3) dạng bảng dọc (Coef, SE, t, p, 95% CI).",
    ),
    (
        "7_Table4b_Reg_Wide_Acad",
        "table4b_academic_wide_regression_table.csv",
        "Phase 3 (Chương 3 - Bảng 3.1 chuẩn học thuật)",
        "Bảng tổng hợp 8 mô hình hồi quy chính (M1A–M4B) định dạng ngang chuẩn bài báo kinh tế lượng (hệ số kèm sao ý nghĩa, SE HC3 trong ngoặc, R2, F-stat, VIF, RESET).",
    ),
    (
        "8_Table5_Diagnostics",
        "table5_model_diagnostics_anova_vif_reset.csv",
        "Phase 3 (Chương 3 - Bảng 3.2 & Hình 7)",
        "Kiểm định chẩn đoán khuyết tật cho 8 mô hình chính: Phân tích phương sai ANOVA (ESS, RSS, TSS, F-test), R2, Adj R2, VIF, Breusch-Pagan, White, Ramsey RESET, Jarque-Bera, Cook's D.",
    ),
    (
        "9_Table5b_VIF_Details",
        "table5b_vif_details_focus_variables.csv",
        "Phase 3 (Chương 3 - Chi tiết VIF Bảng 3.2)",
        "Hệ số phóng đại phương sai (VIF) chi tiết của từng biến hạn chế tín dụng (credit_constrained, PCC, FCC) và 6 biến kiểm soát trên cả 8 mô hình chính (VIF đều <= 1,55).",
    ),
    (
        "10_Table6_Robustness",
        "table6_robustness_wls_stepwise_pooled_logit.csv",
        "Phase 3 (Chương 3 - Bảng 3.3 Robustness R1–R5)",
        "Tổng hợp 5 lớp kiểm định độ vững: (R1) WLS với wmedian; (R2) Stepwise; (R3) Lọc ngoại lai Cook's D > 4/N; (R4) Pooled 2019–2024 Clustered SE theo panelid; (R5) Logit AME cho k4.",
    ),
    (
        "11_Table7_Forecasts",
        "table7_scenario_forecasts_ci_pi_2024.csv",
        "Phase 3 (Chương 3 - Bảng 3.4 & Hình 8)",
        "Dự báo điểm (Point Forecast), Khoảng tin cậy 95% trung bình (95% CI) và Khoảng dự báo 95% cá biệt (95% PI) cho 4 kịch bản hồ sơ doanh nghiệp (S1 -> S4) kèm quy đổi Euro/LĐ.",
    ),
    (
        "12_TableA1_CC_Matrix",
        "tableA1_cc_breakdown_2019_2024.csv",
        "Phase 2 & Phụ lục (Bảng A.1)",
        "Phân rã 6 nhánh ma trận phân loại hạn chế tín dụng chuẩn Islam & Rodriguez Meza (2023) theo hành vi xin vay (k16), kết quả (k20a1), lý do (k17) và vốn bên ngoài (2024 & 2019).",
    ),
]

CORE_CLEAN_2024_COLS = [
    # 1. Định danh, Trọng số & Phân tầng (11 biến)
    "idstd",
    "panelid",
    "year",
    "panel",
    "wmedian",
    "wk14",
    "wk14_fallback_l1_flag",
    "firm_size",
    "sector_2024",
    "isic4_2digit_2024",
    "region_2024",
    "region_nuts1",
    "sector_pooled",
    # 2. Quy mô gốc, Doanh thu & Đặc điểm cơ bản đã làm sạch mã âm (6 biến)
    "l1",
    "l2",
    "d2",
    "n3",
    "d3c",
    "b2b",
    # 3. Tài trợ Vốn lưu động & Đầu tư Tài sản cố định (16 biến)
    "fin6_wc_internal",
    "fin7_wc_banks",
    "fin8_wc_supplier",
    "fin_wc_nonbank",
    "fin_wc_other",
    "fin19_wc_external",
    "fin13_use_bank_wc",
    "fin22_use_supplier_wc",
    "perf4_buy_fixed_assets",
    "fa_recovered_from_euro",
    "fin1_fa_internal",
    "fin2_fa_banks",
    "fin3_fa_supplier",
    "fin4_fa_equity",
    "fin_fa_nonbank",
    "fin_fa_other",
    "fin12_use_bank_fa",
    # 4. Giao dịch Tài chính, Thế chấp & Thanh toán Điện tử 2024 (15 biến)
    "fin15_checking_acct",
    "overdraft_facility",
    "fin14",
    "credit_type_2024",
    "fin11_collateral_req",
    "fin10_collateral_pct",
    "k16_clean",
    "k17",
    "k20a1",
    "fin20_no_need_loan",
    "fin21_loan_rejected",
    "audited",
    "fin16_obstacle_major",
    "obst1_biggest_finance",
    "epay_received_pct_2024",
    "epay_made_pct_2024",
    # 5. Phân loại Hạn chế Tín dụng chuẩn Islam & Rodriguez Meza 2023 (5 biến)
    "cc_category",
    "CU",
    "PCC",
    "FCC",
    "credit_constrained",
    # 6. Biến Kiểm soát & Hiệu quả Hoạt động Y trong Hồi quy (11 biến)
    "firm_age",
    "log_age",
    "log_emp",
    "exporter",
    "foreign_owned",
    "female_manager",
    "labor_productivity",
    "emp_growth_perf2_wins",
    "sales_growth_wins",
    "lp_growth_wins",
    "ln_lp_wins",
]


def is_integer_like_col(col_name: str, series: pd.Series) -> bool:
    """Kiểm tra cột số nguyên (cỡ mẫu N, mã định danh, cờ nhị phân 0/1)."""
    int_keywords = [
        "idstd", "panelid", "year", "Code", "Count", "N", "N_2024", "N_2019",
        "N_Total_Valid", "N_Firms", "N_Valid_CC", "N_2019 (Total=760)", "N_2024 (Total=1216)",
        "df_model", "df_resid", "CookD_Gt_4_over_N_Count", "flag", "firm_size_code",
        "sector_2024_code", "region_2024_code", "STT",
    ]
    if col_name in int_keywords or col_name.startswith("N_"):
        return True
    valid = series.dropna()
    if len(valid) == 0:
        return False
    if pd.api.types.is_integer_dtype(valid):
        return True
    if pd.api.types.is_float_dtype(valid):
        return bool(np.all(np.isclose(valid, np.round(valid), atol=1e-9)))
    return False


def is_four_decimal_col(col_name: str) -> bool:
    """Kiểm tra các cột thống kê kinh tế lượng cần hiển thị 3-4 chữ số thập phân."""
    kw4 = [
        "Coef", "SE", "SE_HC3", "t_or_z", "p_value", "CI95_Low", "CI95_High",
        "R2", "Adj_R2", "R2_or_PseudoR2", "Adj_R2_or_LL", "VIF", "Max_VIF_Focus",
        "Mean_VIF_Focus", "Max_VIF_All", "Mean_VIF_All", "BP_p_value", "White_p_value",
        "RESET_p_value", "JB_p_value", "F_p_value_OLS", "F_p_value_Robust",
        "CookD_Max", "CookD_Threshold_4_over_N", "RMSE", "Point_Forecast",
        "SE_Mean_HC3", "CI95_Mean_Low", "CI95_Mean_High", "SE_Pred_Obs",
        "PI95_Obs_Low", "PI95_Obs_High", "log_age", "log_emp", "ln_lp", "ln_lp_wins",
    ]
    return col_name in kw4


def write_formatted_sheet(
    workbook,
    worksheet,
    df: pd.DataFrame,
    formats: dict,
    freeze_col: int = 1,
    min_col_width: int = 11,
    max_col_width: int = 48,
):
    """Ghi dữ liệu DataFrame vào worksheet kèm định dạng chuẩn học thuật."""
    n_rows, n_cols = df.shape
    worksheet.set_row(0, 26)

    # Ghi dòng Header
    for c_idx, col_name in enumerate(df.columns):
        worksheet.write(0, c_idx, str(col_name), formats["header"])

    # Phân loại định dạng từng cột
    col_types = []
    for col_name in df.columns:
        s = df[col_name]
        if pd.api.types.is_numeric_dtype(s):
            if is_integer_like_col(col_name, s):
                col_types.append("int")
            elif is_four_decimal_col(col_name):
                col_types.append("dec4")
            else:
                col_types.append("dec2")
        else:
            col_types.append("text")

    # Ghi từng dòng dữ liệu với màu nền xen kẽ (Zebra striping)
    for r_idx in range(n_rows):
        row_parity = "even" if (r_idx % 2 == 0) else "odd"
        worksheet.set_row(r_idx + 1, 19)
        for c_idx in range(n_cols):
            val = df.iat[r_idx, c_idx]
            ctype = col_types[c_idx]
            if pd.isna(val):
                fmt = formats[f"text_center_{row_parity}"] if ctype != "text" else formats[f"text_left_{row_parity}"]
                worksheet.write_blank(r_idx + 1, c_idx, None, fmt)
            else:
                if ctype == "int":
                    worksheet.write_number(r_idx + 1, c_idx, int(round(float(val))), formats[f"int_{row_parity}"])
                elif ctype == "dec4":
                    worksheet.write_number(r_idx + 1, c_idx, float(val), formats[f"dec4_{row_parity}"])
                elif ctype == "dec2":
                    worksheet.write_number(r_idx + 1, c_idx, float(val), formats[f"dec2_{row_parity}"])
                else:
                    txt = str(val)
                    # Căn giữa các cột mã ngắn hoặc dấu sao ý nghĩa
                    if len(txt) <= 6 and c_idx > 0:
                        worksheet.write_string(r_idx + 1, c_idx, txt, formats[f"text_center_{row_parity}"])
                    else:
                        worksheet.write_string(r_idx + 1, c_idx, txt, formats[f"text_left_{row_parity}"])

    # Tự động căn chỉnh độ rộng cột
    sample_df = df.head(250)
    for c_idx, col_name in enumerate(df.columns):
        header_len = len(str(col_name))
        if len(sample_df) > 0:
            vals_str = sample_df.iloc[:, c_idx].dropna().astype(str)
            max_val_len = int(vals_str.map(len).max()) if len(vals_str) > 0 else 0
        else:
            max_val_len = 0
        width = max(header_len + 3, min(max_val_len + 3, max_col_width))
        width = max(width, min_col_width)
        worksheet.set_column(c_idx, c_idx, width)

    # Cố định dòng tiêu đề (Freeze Panes) và bật AutoFilter
    worksheet.freeze_panes(1, freeze_col)
    if n_rows > 0 and n_cols > 0:
        worksheet.autofilter(0, 0, n_rows, n_cols - 1)


def build_master_excel(base_dir: str) -> str:
    tables_dir = os.path.join(base_dir, "outputs", "tables")
    clean_csv_path = os.path.join(base_dir, "data", "italy_clean.csv")
    out_xlsx_path = os.path.join(base_dir, "outputs", "Group7_Project4_Master_Summary.xlsx")

    # Đọc toàn bộ 12 bảng CSV
    loaded_tables = []
    for sheet_name, csv_name, phase_str, desc_str in SHEET_CONFIGS:
        csv_path = os.path.join(tables_dir, csv_name)
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"Không tìm thấy bảng CSV: {csv_path}")
        df_tbl = pd.read_csv(csv_path)
        loaded_tables.append((sheet_name, csv_name, phase_str, desc_str, df_tbl))

    # Đọc và lọc dữ liệu sạch mẫu chính 2024 (1.216 DN x ~65 biến phân tích trọng tâm)
    df_clean_all = pd.read_csv(clean_csv_path, low_memory=False)
    df_2024 = df_clean_all[df_clean_all["year"] == 2024].copy()
    selected_cols = [c for c in CORE_CLEAN_2024_COLS if c in df_2024.columns]
    df_clean_2024 = df_2024[selected_cols].reset_index(drop=True)

    # Tạo bảng Mục lục cho Sheet 0_Muc_Luc
    toc_rows = [
        {
            "STT": 0,
            "Tên Sheet trong Excel": "0_Muc_Luc",
            "Tệp Nguồn Tương ứng": "Tổng hợp tự động (Index)",
            "Giai đoạn / Vị trí trong Báo cáo PDF": "Trang mở đầu (Overview)",
            "Số Dòng": len(SHEET_CONFIGS) + 2,
            "Số Cột": 7,
            "Mô tả Nội dung & Ý nghĩa Kinh tế lượng": "Mục lục tổng hợp toàn bộ 14 sheets trong tệp Excel Master Summary của Nhóm 7 — Project 4 (WBES Italy 2019–2024).",
        }
    ]
    for idx, (sheet_name, csv_name, phase_str, desc_str, df_tbl) in enumerate(loaded_tables, start=1):
        toc_rows.append({
            "STT": idx,
            "Tên Sheet trong Excel": sheet_name,
            "Tệp Nguồn Tương ứng": f"outputs/tables/{csv_name}",
            "Giai đoạn / Vị trí trong Báo cáo PDF": phase_str,
            "Số Dòng": df_tbl.shape[0],
            "Số Cột": df_tbl.shape[1],
            "Mô tả Nội dung & Ý nghĩa Kinh tế lượng": desc_str,
        })
    toc_rows.append({
        "STT": len(loaded_tables) + 1,
        "Tên Sheet trong Excel": "Data_Clean_2024",
        "Tệp Nguồn Tương ứng": "data/italy_clean.csv (Lọc year == 2024)",
        "Giai đoạn / Vị trí trong Báo cáo PDF": "Mẫu phân tích chính Ý 2024 (N = 1.216)",
        "Số Dòng": df_clean_2024.shape[0],
        "Số Cột": df_clean_2024.shape[1],
        "Mô tả Nội dung & Ý nghĩa Kinh tế lượng": (
            f"Bộ dữ liệu vi mô đã làm sạch của 1.216 doanh nghiệp Ý năm 2024 với {df_clean_2024.shape[1]} biến trọng tâm "
            "(định danh, trọng số wmedian, quy mô wk14, 8 ngành, 10 vùng, nguồn vốn VLĐ/TSCĐ, giao dịch tài chính, e-payments, CU/PCC/FCC, biến kiểm soát & hiệu quả Y)."
        ),
    })
    df_toc = pd.DataFrame(toc_rows)

    # Khởi tạo ExcelWriter với engine xlsxwriter
    with pd.ExcelWriter(out_xlsx_path, engine="xlsxwriter") as writer:
        workbook = writer.book

        # Khởi tạo hệ thống định dạng (Formats)
        base_font = {"font_name": "Segoe UI", "font_size": 10}
        border_cfg = {"border": 1, "border_color": "#D0D7DE"}

        formats = {
            "banner_title": workbook.add_format({
                "font_name": "Segoe UI", "font_size": 13, "bold": True,
                "font_color": "#FFFFFF", "bg_color": "#0A2540",
                "align": "left", "valign": "vcenter",
            }),
            "banner_sub": workbook.add_format({
                "font_name": "Segoe UI", "font_size": 10, "italic": True,
                "font_color": "#0A2540", "bg_color": "#E8F1FA",
                "align": "left", "valign": "vcenter",
            }),
            "header": workbook.add_format({
                "font_name": "Segoe UI", "font_size": 10, "bold": True,
                "font_color": "#FFFFFF", "bg_color": "#0A2540",
                "align": "center", "valign": "vcenter", "text_wrap": True,
                "border": 1, "border_color": "#0A2540",
            }),
        }

        for parity, bg_hex in [("even", "#FFFFFF"), ("odd", "#F4F8FB")]:
            formats[f"text_left_{parity}"] = workbook.add_format({
                **base_font, **border_cfg, "bg_color": bg_hex,
                "align": "left", "valign": "vcenter",
            })
            formats[f"text_center_{parity}"] = workbook.add_format({
                **base_font, **border_cfg, "bg_color": bg_hex,
                "align": "center", "valign": "vcenter",
            })
            formats[f"int_{parity}"] = workbook.add_format({
                **base_font, **border_cfg, "bg_color": bg_hex,
                "align": "right", "valign": "vcenter", "num_format": "#,##0",
            })
            formats[f"dec2_{parity}"] = workbook.add_format({
                **base_font, **border_cfg, "bg_color": bg_hex,
                "align": "right", "valign": "vcenter", "num_format": "#,##0.00",
            })
            formats[f"dec4_{parity}"] = workbook.add_format({
                **base_font, **border_cfg, "bg_color": bg_hex,
                "align": "right", "valign": "vcenter", "num_format": "0.0000",
            })

        # 1. Ghi Sheet 0_Muc_Luc (có Banner tiêu đề phía trên)
        ws_toc = workbook.add_worksheet("0_Muc_Luc")
        writer.sheets["0_Muc_Luc"] = ws_toc
        ws_toc.set_row(0, 28)
        ws_toc.set_row(1, 22)
        ws_toc.merge_range(
            0, 0, 0, 6,
            "BÀI TẬP LỚN DỰ BÁO KINH DOANH (HỌC KỲ 2026.1) — ĐẠI HỌC BÁCH KHOA HÀ NỘI (HUST) | NHÓM 7 — PROJECT 4",
            formats["banner_title"],
        )
        ws_toc.merge_range(
            1, 0, 1, 6,
            "GVHD: TS. Hà Thị Thu Trang | Dữ liệu: World Bank Enterprise Surveys (WBES Italy 2019–2024, Mẫu chính 2024: N = 1.216 DN) | Danh mục 14 Sheets Kết quả & Dữ liệu sạch",
            formats["banner_sub"],
        )

        # Ghi bảng mục lục từ dòng 3 (index 3)
        start_row = 3
        ws_toc.set_row(start_row, 26)
        for c_idx, col_name in enumerate(df_toc.columns):
            ws_toc.write(start_row, c_idx, col_name, formats["header"])

        for r_idx in range(len(df_toc)):
            parity = "even" if (r_idx % 2 == 0) else "odd"
            ws_toc.set_row(start_row + 1 + r_idx, 21)
            ws_toc.write_number(start_row + 1 + r_idx, 0, int(df_toc.iat[r_idx, 0]), formats[f"int_{parity}"])
            ws_toc.write_string(start_row + 1 + r_idx, 1, str(df_toc.iat[r_idx, 1]), formats[f"text_left_{parity}"])
            ws_toc.write_string(start_row + 1 + r_idx, 2, str(df_toc.iat[r_idx, 2]), formats[f"text_left_{parity}"])
            ws_toc.write_string(start_row + 1 + r_idx, 3, str(df_toc.iat[r_idx, 3]), formats[f"text_left_{parity}"])
            ws_toc.write_number(start_row + 1 + r_idx, 4, int(df_toc.iat[r_idx, 4]), formats[f"int_{parity}"])
            ws_toc.write_number(start_row + 1 + r_idx, 5, int(df_toc.iat[r_idx, 5]), formats[f"int_{parity}"])
            ws_toc.write_string(start_row + 1 + r_idx, 6, str(df_toc.iat[r_idx, 6]), formats[f"text_left_{parity}"])

        toc_widths = [7, 26, 44, 36, 11, 11, 95]
        for c_idx, w_val in enumerate(toc_widths):
            ws_toc.set_column(c_idx, c_idx, w_val)
        ws_toc.freeze_panes(start_row + 1, 2)
        ws_toc.autofilter(start_row, 0, start_row + len(df_toc), len(df_toc.columns) - 1)

        # 2. Ghi 12 Sheets bảng kết quả CSV
        for sheet_name, _, _, _, df_tbl in loaded_tables:
            ws = workbook.add_worksheet(sheet_name)
            writer.sheets[sheet_name] = ws
            write_formatted_sheet(workbook, ws, df_tbl, formats, freeze_col=1, min_col_width=11, max_col_width=46)

        # 3. Ghi Sheet Data_Clean_2024 (1.216 DN x 65 biến sạch trọng tâm)
        ws_data = workbook.add_worksheet("Data_Clean_2024")
        writer.sheets["Data_Clean_2024"] = ws_data
        write_formatted_sheet(workbook, ws_data, df_clean_2024, formats, freeze_col=2, min_col_width=12, max_col_width=28)

    file_size_kb = os.path.getsize(out_xlsx_path) / 1024.0
    print("=" * 85)
    print(f"[THÀNH CÔNG] Đã xuất tệp Excel tổng hợp: {out_xlsx_path}")
    print(f"[THÔNG TIN]  Dung lượng: {file_size_kb:,.1f} KB | Tổng số Sheets: {len(loaded_tables) + 2}")
    print(f"[THÔNG TIN]  Sheet Data_Clean_2024: {df_clean_2024.shape[0]} dòng (DN năm 2024) x {df_clean_2024.shape[1]} biến phân tích trọng tâm.")
    print("=" * 85)
    return out_xlsx_path


if __name__ == "__main__":
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    build_master_excel(BASE_DIR)
