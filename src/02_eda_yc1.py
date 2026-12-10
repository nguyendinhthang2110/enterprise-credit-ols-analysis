# -*- coding: utf-8 -*-
"""
Phase 2 — Phân tích mô tả & Trực quan hóa cho Yêu cầu 1 (src/02_eda_yc1.py)
Bài tập lớn Nhóm 7 — Môn Dự báo Kinh doanh (HUST)
Đề tài: Project 4 — (1) Mô tả cách doanh nghiệp tài trợ hoạt động và đặc điểm giao dịch tài chính (5 điểm).

Áp dụng các skills:
- pandas-pro: Xử lý bảng thống kê mô tả có trọng số (wmedian) và không trọng số (unweighted).
- scientific-visualization & data-visualization: Thiết kế 5 biểu đồ chuẩn học thuật (300 DPI,
  bảng màu Okabe-Ito thân thiện mù màu, constrained_layout, không đè chữ, kèm chú thích mẫu N).
"""

import os
import warnings
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

warnings.filterwarnings("ignore", category=pd.errors.DtypeWarning)

# Thiết lập phong cách biểu đồ chuẩn xuất bản học thuật (Publication-Quality)
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
    "font.size": 10.5,
    "axes.titlesize": 12.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.5,
    "axes.labelweight": "bold",
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9.5,
    "figure.titlesize": 14.0,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.28,
    "grid.linestyle": "--",
})

# Bảng màu Okabe-Ito & Học thuật nhất quán
PALETTE = {
    "internal": "#0072B2",   # Blue (Vốn nội bộ / LN giữ lại)
    "bank": "#D55E00",       # Vermilion / Orange-Red (Vay ngân hàng)
    "supplier": "#009E73",   # Bluish Green (Tín dụng thương mại NCC/KH)
    "equity": "#CC79A7",     # Reddish Purple (Phát hành vốn CSH mới)
    "nonbank": "#E69F00",    # Orange / Gold (Tổ chức tài chính phi NH)
    "other": "#7F7F7F",      # Neutral Grey (Nguồn khác)
    "cu": "#2B5C8F",         # Deep Blue (CU - Không bị hạn chế tín dụng)
    "pcc": "#E69F00",        # Amber/Orange (PCC - Hạn chế một phần)
    "fcc": "#C43B2B",        # Crimson Red (FCC - Hạn chế hoàn toàn)
    "y2019": "#8C969E",      # Slate Grey (Năm 2019)
    "y2024": "#0072B2",      # Royal Blue (Năm 2024)
}


def weighted_mean(series: pd.Series, weights: pd.Series) -> float:
    """Tính trung bình có trọng số (wmedian) trên các quan sát hợp lệ."""
    mask = series.notna() & weights.notna() & (weights > 0)
    if mask.sum() == 0:
        return np.nan
    s = series.loc[mask].to_numpy(dtype=float)
    w = weights.loc[mask].to_numpy(dtype=float)
    return float(np.sum(s * w) / np.sum(w))


def weighted_std(series: pd.Series, weights: pd.Series) -> float:
    """Tính độ lệch chuẩn có trọng số trên các quan sát hợp lệ."""
    mask = series.notna() & weights.notna() & (weights > 0)
    if mask.sum() <= 1:
        return np.nan
    s = series.loc[mask].to_numpy(dtype=float)
    w = weights.loc[mask].to_numpy(dtype=float)
    w_mean = np.sum(s * w) / np.sum(w)
    variance = np.sum(w * (s - w_mean) ** 2) / np.sum(w)
    return float(np.sqrt(variance))


def weighted_median(series: pd.Series, weights: pd.Series) -> float:
    """Tính trung vị có trọng số (Weighted Median)."""
    mask = series.notna() & weights.notna() & (weights > 0)
    if mask.sum() == 0:
        return np.nan
    s = series.loc[mask].to_numpy(dtype=float)
    w = weights.loc[mask].to_numpy(dtype=float)
    idx = np.argsort(s)
    s_sorted = s[idx]
    w_sorted = w[idx]
    cum_w = np.cumsum(w_sorted) / np.sum(w_sorted)
    return float(s_sorted[np.searchsorted(cum_w, 0.5)])


def compute_metric_stats(df_sub: pd.DataFrame, col: str, scale: float = 1.0) -> dict:
    """Trả về N, Weighted Mean, Weighted SD, Unweighted Mean, Unweighted SD, Median."""
    s = df_sub[col] * scale
    w = df_sub["wmedian"]
    valid = s.dropna()
    return {
        "N": int(valid.count()),
        "Weighted_Mean": weighted_mean(s, w),
        "Weighted_SD": weighted_std(s, w),
        "Unweighted_Mean": float(valid.mean()) if len(valid) > 0 else np.nan,
        "Unweighted_SD": float(valid.std()) if len(valid) > 1 else np.nan,
        "Unweighted_Median": float(valid.median()) if len(valid) > 0 else np.nan,
        "Weighted_Median": weighted_median(s, w),
    }


def generate_table1_capital_structure(df: pd.DataFrame, out_dir: str) -> pd.DataFrame:
    """
    Bảng 1: Cơ cấu vốn lưu động & vốn đầu tư TSCĐ (Năm 2024 và so sánh xu hướng 2019 vs 2024).
    """
    m24 = df["year"] == 2024
    m19 = df["year"] == 2019
    df24 = df.loc[m24]
    df19 = df.loc[m19]

    items = [
        # Working Capital
        ("Vốn lưu động (Working Capital)", "fin6_wc_internal", "1.1. Nguồn vốn nội bộ / Lợi nhuận giữ lại (k3a, %)", 1.0),
        ("Vốn lưu động (Working Capital)", "fin7_wc_banks", "1.2. Vay ngân hàng thương mại / nhà nước (k3bc, %)", 1.0),
        ("Vốn lưu động (Working Capital)", "fin8_wc_supplier", "1.3. Tín dụng nhà cung cấp & khách hàng ứng trước (k3f, %)", 1.0),
        ("Vốn lưu động (Working Capital)", "fin_wc_nonbank", "1.4. Tổ chức tài chính phi ngân hàng (k3e, %)", 1.0),
        ("Vốn lưu động (Working Capital)", "fin_wc_other", "1.5. Nguồn khác: bạn bè, người thân, trái phiếu, trợ cấp (k3hd, %)", 1.0),
        ("Vốn lưu động (Working Capital)", "fin19_wc_external", "1.6. Tổng tỷ trọng Vốn lưu động từ bên ngoài (fin19 = 100 - k3a, %)", 1.0),
        ("Vốn lưu động (Working Capital)", "fin13_use_bank_wc", "1.7. Tỷ lệ DN có sử dụng vốn vay ngân hàng cho VLĐ (fin13, %)", 1.0),
        ("Vốn lưu động (Working Capital)", "fin22_use_supplier_wc", "1.8. Tỷ lệ DN có sử dụng tín dụng thương mại cho VLĐ (fin22, %)", 1.0),
        # Fixed Assets
        ("Đầu tư TSCĐ (Fixed Assets)", "perf4_buy_fixed_assets", "2.0. Tỷ lệ DN có mua sắm Tài sản cố định trong năm (k4 / perf4, %)", 100.0),
        ("Đầu tư TSCĐ (Fixed Assets)", "fin1_fa_internal", "2.1. Nguồn vốn nội bộ / Lợi nhuận giữ lại (k5a / fin1, %)", 1.0),
        ("Đầu tư TSCĐ (Fixed Assets)", "fin2_fa_banks", "2.2. Vay ngân hàng (k5bc / fin2, %)", 1.0),
        ("Đầu tư TSCĐ (Fixed Assets)", "fin3_fa_supplier", "2.3. Tín dụng nhà cung cấp & khách hàng ứng trước (k5f / fin3, %)", 1.0),
        ("Đầu tư TSCĐ (Fixed Assets)", "fin4_fa_equity", "2.4. Chủ sở hữu góp thêm / Phát hành cổ phần mới (k5i / fin4, %)", 1.0),
        ("Đầu tư TSCĐ (Fixed Assets)", "fin_fa_nonbank", "2.5. Tổ chức tài chính phi ngân hàng (k5e, %)", 1.0),
        ("Đầu tư TSCĐ (Fixed Assets)", "fin_fa_other", "2.6. Nguồn khác (k5hdj, %)", 1.0),
        ("Đầu tư TSCĐ (Fixed Assets)", "fin5_fa_other_combined", "2.7. Tổng nguồn khác chuẩn WBES (fin5 = k5e + k5hdj, %)", 1.0),
        ("Đầu tư TSCĐ (Fixed Assets)", "fin12_use_bank_fa", "2.8. Tỷ lệ DN mua TSCĐ có dùng vốn vay ngân hàng (fin12, %)", 1.0),
    ]

    rows = []
    for group, col, label, scale in items:
        st24 = compute_metric_stats(df24, col, scale=scale)
        st19 = compute_metric_stats(df19, col, scale=scale)
        rows.append({
            "Group": group,
            "Variable": col,
            "Indicator_Label": label,
            "N_2024": st24["N"],
            "Weighted_2024": round(st24["Weighted_Mean"], 2),
            "Unweighted_2024": round(st24["Unweighted_Mean"], 2),
            "SD_Unweighted_2024": round(st24["Unweighted_SD"], 2),
            "N_2019": st19["N"],
            "Weighted_2019": round(st19["Weighted_Mean"], 2),
            "Unweighted_2019": round(st19["Unweighted_Mean"], 2),
            "Diff_Weighted_24_vs_19_pp": round(st24["Weighted_Mean"] - st19["Weighted_Mean"], 2),
            "Diff_Unweighted_24_vs_19_pp": round(st24["Unweighted_Mean"] - st19["Unweighted_Mean"], 2),
        })

    t1 = pd.DataFrame(rows)
    t1.to_csv(os.path.join(out_dir, "table1_capital_structure_2019_2024.csv"), index=False, encoding="utf-8-sig")
    return t1


def generate_table2_transactions_and_cc(df: pd.DataFrame, out_dir: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Bảng 2: Đặc điểm giao dịch tài chính (k6, k7, fin14, k13, fin10, k21, fin16/k30,
    thanh toán số 2024) và phân bổ hạn chế tín dụng CU / PCC / FCC (2024 vs 2019).
    Bao gồm xử lý chi tiết cho fin10_collateral_pct (lỗi nhập liệu idstd=659137 năm 2019).
    """
    m24 = df["year"] == 2024
    m19 = df["year"] == 2019
    df24 = df.loc[m24]
    df19 = df.loc[m19]

    items = [
        ("Dịch vụ Ngân hàng & Tín dụng", "fin15_checking_acct", "Có tài khoản thanh toán hoặc tiết kiệm (k6 / fin15, %)", 100.0),
        ("Dịch vụ Ngân hàng & Tín dụng", "overdraft_facility", "Có hạn mức thấu chi (Overdraft facility - k7, %)", 100.0),
        ("Dịch vụ Ngân hàng & Tín dụng", "fin14", "Đang có khoản vay hoặc hạn mức tín dụng (k8 / _2024_k82 / fin14, %)", 100.0),
        ("Tài sản đảm bảo (Collateral)", "fin11_collateral_req", "Tỷ lệ khoản vay có yêu cầu tài sản đảm bảo (k13 / fin11, %)", 100.0),
        ("Tài sản đảm bảo (Collateral)", "fin10_collateral_pct", "Giá trị TSĐB / Giá trị khoản vay - Đã loại lỗi id=659137 năm 2019 (fin10, %)", 1.0),
        ("Nhu cầu & Kết quả Xin vay", "k16_clean", "Có nộp đơn xin vay vốn mới trong năm tài chính vừa qua (k16, %)", 100.0),
        ("Nhu cầu & Kết quả Xin vay", "fin20_no_need_loan", "Không nộp đơn xin vay vì đã đủ vốn / không có nhu cầu (fin20, %)", 100.0),
        ("Nhu cầu & Kết quả Xin vay", "fin21_loan_rejected", "Tỷ lệ đơn xin vay bị từ chối thẳng (fin21, % trên số nộp đơn)", 100.0),
        ("Minh bạch & Cảm nhận Rào cản", "audited", "Báo cáo tài chính được kiểm toán độc lập (k21 / t2, %)", 100.0),
        ("Minh bạch & Cảm nhận Rào cản", "fin16_obstacle_major", "Đánh giá tiếp cận tài chính là rào cản Lớn/Rất nghiêm trọng (k30>=3 / fin16, %)", 100.0),
        ("Minh bạch & Cảm nhận Rào cản", "obst1_biggest_finance", "Chọn Tiếp cận tài chính là rào cản lớn nhất số 1 (m1a==1 / obst1, %)", 100.0),
        ("Thanh toán số (Chỉ có năm 2024)", "epay_received_pct_2024", "Tỷ trọng doanh thu nhận qua thanh toán điện tử (_2024_k33, %)", 1.0),
        ("Thanh toán số (Chỉ có năm 2024)", "epay_made_pct_2024", "Tỷ trọng chi trả thực hiện qua thanh toán điện tử (_2024_k38, %)", 1.0),
        ("Phân loại Hạn chế Tín dụng", "CU", "Không bị hạn chế tín dụng (CU / fin25, %)", 100.0),
        ("Phân loại Hạn chế Tín dụng", "PCC", "Bị hạn chế tín dụng một phần (PCC / fin24, %)", 100.0),
        ("Phân loại Hạn chế Tín dụng", "FCC", "Bị hạn chế tín dụng hoàn toàn (FCC / fin23, %)", 100.0),
        ("Phân loại Hạn chế Tín dụng", "credit_constrained", "Tổng tỷ lệ DN bị hạn chế tín dụng (PCC + FCC, %)", 100.0),
    ]

    rows = []
    for group, col, label, scale in items:
        st24 = compute_metric_stats(df24, col, scale=scale)
        st19 = compute_metric_stats(df19, col, scale=scale)
        diff_w = st24["Weighted_Mean"] - st19["Weighted_Mean"] if pd.notna(st19["Weighted_Mean"]) else np.nan
        diff_u = st24["Unweighted_Mean"] - st19["Unweighted_Mean"] if pd.notna(st19["Unweighted_Mean"]) else np.nan
        rows.append({
            "Category": group,
            "Variable": col,
            "Indicator_Label": label,
            "N_2024": st24["N"],
            "Weighted_Mean_2024": round(st24["Weighted_Mean"], 2) if pd.notna(st24["Weighted_Mean"]) else np.nan,
            "Unweighted_Mean_2024": round(st24["Unweighted_Mean"], 2) if pd.notna(st24["Unweighted_Mean"]) else np.nan,
            "Weighted_Median_2024": round(st24["Weighted_Median"], 2) if pd.notna(st24["Weighted_Median"]) else np.nan,
            "Unweighted_Median_2024": round(st24["Unweighted_Median"], 2) if pd.notna(st24["Unweighted_Median"]) else np.nan,
            "N_2019": st19["N"],
            "Weighted_Mean_2019": round(st19["Weighted_Mean"], 2) if pd.notna(st19["Weighted_Mean"]) else np.nan,
            "Unweighted_Mean_2019": round(st19["Unweighted_Mean"], 2) if pd.notna(st19["Unweighted_Mean"]) else np.nan,
            "Weighted_Median_2019": round(st19["Weighted_Median"], 2) if pd.notna(st19["Weighted_Median"]) else np.nan,
            "Unweighted_Median_2019": round(st19["Unweighted_Median"], 2) if pd.notna(st19["Unweighted_Median"]) else np.nan,
            "Diff_Weighted_24_vs_19": round(diff_w, 2) if pd.notna(diff_w) else np.nan,
            "Diff_Unweighted_24_vs_19": round(diff_u, 2) if pd.notna(diff_u) else np.nan,
        })

    t2 = pd.DataFrame(rows)
    t2.to_csv(os.path.join(out_dir, "table2_financial_transactions_and_cc_2019_2024.csv"), index=False, encoding="utf-8-sig")

    # Bảng phụ chi tiết cho năm 2024: Loại hình tín dụng (_2024_k82), Lý do không vay (k17), Phương thức e-payment (_2024_k342_ITA, _2024_k392_ITA)
    sub_rows = []
    # (A) Loại hình tín dụng 2024 (_2024_k82)
    k82_labels = {
        1.0: "Chỉ có khoản vay (Loan only)",
        2.0: "Chỉ có hạn mức tín dụng (Line of credit only)",
        3.0: "Có cả khoản vay và hạn mức tín dụng (Both loan & line of credit)",
        4.0: "Không có khoản vay hay hạn mức tín dụng (No active loan/line of credit)",
    }
    s_k82 = df24.dropna(subset=["_2024_k82"])
    for code, lbl in k82_labels.items():
        ind = (s_k82["_2024_k82"] == code).astype(float) * 100.0
        sub_rows.append({
            "Dimension": "Cơ cấu loại hình tín dụng 2024 (_2024_k82)",
            "Code": int(code),
            "Label": lbl,
            "N_Total_Valid": len(s_k82),
            "Count": int((s_k82["_2024_k82"] == code).sum()),
            "Weighted_%": round(weighted_mean(ind, s_k82["wmedian"]), 2),
            "Unweighted_%": round(float(ind.mean()), 2),
        })

    # (B) Lý do không nộp đơn xin vay 2024 (k17)
    k17_labels = {
        1.0: "Không có nhu cầu vay - Đã đủ vốn (No need for a loan)",
        2.0: "Thủ tục hồ sơ phức tạp (Complex application procedures)",
        3.0: "Lãi suất không thuận lợi / quá cao (Unfavorable interest rates)",
        4.0: "Yêu cầu tài sản đảm bảo quá cao (Collateral requirements too high)",
        5.0: "Quy mô khoản vay và kỳ hạn không đủ (Size and maturity insufficient)",
        6.0: "Cho rằng đơn vay sẽ không được duyệt (Did not think it would be approved)",
        7.0: "Lý do khác (Other reasons)",
    }
    s_k17 = df24.dropna(subset=["k17"])
    for code, lbl in k17_labels.items():
        ind = (s_k17["k17"] == code).astype(float) * 100.0
        sub_rows.append({
            "Dimension": "Lý do không xin vay mới năm 2024 (k17)",
            "Code": int(code),
            "Label": lbl,
            "N_Total_Valid": len(s_k17),
            "Count": int((s_k17["k17"] == code).sum()),
            "Weighted_%": round(weighted_mean(ind, s_k17["wmedian"]), 2),
            "Unweighted_%": round(float(ind.mean()), 2),
        })

    # (C) Phương thức thanh toán điện tử chính khi Nhận tiền (_2024_k342_ITA) và Chi tiền (_2024_k392_ITA)
    epay_labels = {
        1.0: "Thẻ ghi nợ (Debit cards)",
        2.0: "Thẻ tín dụng (Credit cards)",
        3.0: "Chuyển khoản ngân hàng / Internet & Mobile Banking (Bank transfers)",
        4.0: "Phương thức khác (Other)",
        5.0: "Ví Apple Pay / Google Pay",
        6.0: "PayPal",
    }
    for col_ep, dim_name in [
        ("_2024_k342_ITA", "Phương thức e-payment chính nhận từ khách hàng (_2024_k342_ITA)"),
        ("_2024_k392_ITA", "Phương thức e-payment chính dùng chi trả (_2024_k392_ITA)"),
    ]:
        s_ep = df24.dropna(subset=[col_ep])
        for code, lbl in epay_labels.items():
            cnt = int((s_ep[col_ep] == code).sum())
            if cnt > 0:
                ind = (s_ep[col_ep] == code).astype(float) * 100.0
                sub_rows.append({
                    "Dimension": dim_name,
                    "Code": int(code),
                    "Label": lbl,
                    "N_Total_Valid": len(s_ep),
                    "Count": cnt,
                    "Weighted_%": round(weighted_mean(ind, s_ep["wmedian"]), 2),
                    "Unweighted_%": round(float(ind.mean()), 2),
                })

    t2_sub = pd.DataFrame(sub_rows)
    t2_sub.to_csv(os.path.join(out_dir, "table2b_detailed_credit_and_epayments_2024.csv"), index=False, encoding="utf-8-sig")
    return t2, t2_sub


def generate_table3_subgroups_2024(df: pd.DataFrame, out_dir: str) -> pd.DataFrame:
    """
    Bảng 3: So sánh cơ cấu tài trợ, giao dịch tài chính và tỷ lệ hạn chế tín dụng
    theo Quy mô (Small/Medium/Large), 8 Ngành (_2024_a4a) và 10 Vùng (a2) trên mẫu chính Ý 2024 (N = 1.216).
    """
    df24 = df.loc[df["year"] == 2024].copy()

    subgroup_defs = [
        ("Toàn mẫu Ý 2024 (All Firms)", [("All Firms (2024)", df24)]),
        (
            "Quy mô doanh nghiệp (Firm Size - wk14)",
            [
                ("Small (<20)", df24[df24["firm_size"] == "Small (<20)"]),
                ("Medium (20-99)", df24[df24["firm_size"] == "Medium (20-99)"]),
                ("Large (100+)", df24[df24["firm_size"] == "Large (100+)"]),
            ],
        ),
        (
            "Ngành kinh tế (8 Sectors - _2024_a4a)",
            [
                (sec, df24[df24["sector_2024"] == sec])
                for sec in [
                    "Food",
                    "Garments",
                    "Machinery & Equipment",
                    "Other Manufacturing",
                    "Construction",
                    "Retail",
                    "Hotels",
                    "Other Services",
                ]
            ],
        ),
        (
            "Vùng lãnh thổ (10 Regions - a2)",
            [
                (reg, df24[df24["region_2024"] == reg])
                for reg in [
                    "Lombardia",
                    "Veneto, Trentino e Friuli V.G.",
                    "Piemonte, Valle d'Aosta e Liguria",
                    "Emilia Romagna",
                    "Toscana",
                    "Marche, Umbria, Abruzzo",
                    "Lazio",
                    "Molise, Puglia",
                    "Campania, Basilicata, Calabria",
                    "Sardegna, Sicilia",
                ]
            ],
        ),
        (
            "Đại vùng NUTS1 (5 Macro-Regions)",
            [
                (n1, df24[df24["region_nuts1"] == n1])
                for n1 in [
                    "North-West (ITC)",
                    "North-East (ITH)",
                    "Center (ITI)",
                    "South (ITF)",
                    "Islands (ITG)",
                ]
            ],
        ),
    ]

    rows = []
    for dim_label, groups in subgroup_defs:
        for grp_name, sub in groups:
            w = sub["wmedian"]
            rows.append({
                "Dimension": dim_label,
                "Subgroup": grp_name,
                "N_Firms": len(sub),
                "Weight_Share_%": round(float(w.sum() / df24["wmedian"].sum() * 100.0), 2),
                # Working Capital (Weighted & Unweighted)
                "WC_Internal_W%": round(weighted_mean(sub["fin6_wc_internal"], w), 2),
                "WC_Banks_W%": round(weighted_mean(sub["fin7_wc_banks"], w), 2),
                "WC_Supplier_W%": round(weighted_mean(sub["fin8_wc_supplier"], w), 2),
                "WC_External_fin19_W%": round(weighted_mean(sub["fin19_wc_external"], w), 2),
                "WC_Internal_Unw%": round(float(sub["fin6_wc_internal"].mean()), 2),
                "WC_Banks_Unw%": round(float(sub["fin7_wc_banks"].mean()), 2),
                # Fixed Assets Investment
                "Buy_FixedAssets_k4_W%": round(weighted_mean(sub["perf4_buy_fixed_assets"] * 100.0, w), 2),
                "Buy_FixedAssets_k4_Unw%": round(float(sub["perf4_buy_fixed_assets"].mean() * 100.0), 2),
                "FA_Internal_W%": round(weighted_mean(sub["fin1_fa_internal"], w), 2),
                "FA_Banks_W%": round(weighted_mean(sub["fin2_fa_banks"], w), 2),
                "FA_Supplier_W%": round(weighted_mean(sub["fin3_fa_supplier"], w), 2),
                # Financial Transactions & Digital Payments
                "Has_Loan_CreditLine_fin14_W%": round(weighted_mean(sub["fin14"] * 100.0, w), 2),
                "Has_Loan_CreditLine_fin14_Unw%": round(float(sub["fin14"].mean() * 100.0), 2),
                "Overdraft_k7_W%": round(weighted_mean(sub["overdraft_facility"] * 100.0, w), 2),
                "Audited_k21_W%": round(weighted_mean(sub["audited"] * 100.0, w), 2),
                "Finance_Major_Obstacle_fin16_W%": round(weighted_mean(sub["fin16_obstacle_major"] * 100.0, w), 2),
                "EPay_Received_k33_W%": round(weighted_mean(sub["epay_received_pct_2024"], w), 2),
                "EPay_Made_k38_W%": round(weighted_mean(sub["epay_made_pct_2024"], w), 2),
                # Credit Constraints (Islam & Rodriguez Meza 2023)
                "N_Valid_CC": int(sub["credit_constrained"].notna().sum()),
                "CU_fin25_W%": round(weighted_mean(sub["CU"] * 100.0, w), 2),
                "PCC_fin24_W%": round(weighted_mean(sub["PCC"] * 100.0, w), 2),
                "FCC_fin23_W%": round(weighted_mean(sub["FCC"] * 100.0, w), 2),
                "Constrained_Total_W%": round(weighted_mean(sub["credit_constrained"] * 100.0, w), 2),
                "CU_fin25_Unw%": round(float(sub["CU"].mean() * 100.0), 2),
                "PCC_fin24_Unw%": round(float(sub["PCC"].mean() * 100.0), 2),
                "FCC_fin23_Unw%": round(float(sub["FCC"].mean() * 100.0), 2),
                "Constrained_Total_Unw%": round(float(sub["credit_constrained"].mean() * 100.0), 2),
            })

    t3 = pd.DataFrame(rows)
    t3.to_csv(os.path.join(out_dir, "table3_financing_and_cc_by_size_sector_region_2024.csv"), index=False, encoding="utf-8-sig")
    return t3


def plot_fig1_capital_structure(df: pd.DataFrame, fig_dir: str):
    """
    Hình 1: So sánh cấu trúc nguồn vốn tài trợ Vốn lưu động và Đầu tư TSCĐ của DN Ý
    (Panel A: So sánh 2019 vs 2024 có trọng số wmedian; Panel B: Phân hóa theo Quy mô DN năm 2024).
    """
    m24 = df["year"] == 2024
    m19 = df["year"] == 2019
    df24 = df.loc[m24]
    df19 = df.loc[m19]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.8), layout="constrained")

    # --- Panel A: 2019 vs 2024 (Working Capital & Fixed Assets, Weighted) ---
    categories_a = [
        "Vốn lưu động\n2019 (N=629)",
        "Vốn lưu động\n2024 (N=1,210)",
        "Đầu tư TSCĐ\n2019 (N=94)",
        "Đầu tư TSCĐ\n2024 (N=652)",
    ]

    wc19_int = weighted_mean(df19["fin6_wc_internal"], df19["wmedian"])
    wc19_bnk = weighted_mean(df19["fin7_wc_banks"], df19["wmedian"])
    wc19_sup = weighted_mean(df19["fin8_wc_supplier"], df19["wmedian"])
    wc19_oth = weighted_mean(df19["fin9_wc_other_combined"], df19["wmedian"])

    wc24_int = weighted_mean(df24["fin6_wc_internal"], df24["wmedian"])
    wc24_bnk = weighted_mean(df24["fin7_wc_banks"], df24["wmedian"])
    wc24_sup = weighted_mean(df24["fin8_wc_supplier"], df24["wmedian"])
    wc24_oth = weighted_mean(df24["fin9_wc_other_combined"], df24["wmedian"])

    fa19_int = weighted_mean(df19["fin1_fa_internal"], df19["wmedian"])
    fa19_bnk = weighted_mean(df19["fin2_fa_banks"], df19["wmedian"])
    fa19_sup = weighted_mean(df19["fin3_fa_supplier"], df19["wmedian"])
    fa19_oth = weighted_mean(df19["fin4_fa_equity"] + df19["fin5_fa_other_combined"], df19["wmedian"])

    fa24_int = weighted_mean(df24["fin1_fa_internal"], df24["wmedian"])
    fa24_bnk = weighted_mean(df24["fin2_fa_banks"], df24["wmedian"])
    fa24_sup = weighted_mean(df24["fin3_fa_supplier"], df24["wmedian"])
    fa24_oth = weighted_mean(df24["fin4_fa_equity"] + df24["fin5_fa_other_combined"], df24["wmedian"])

    data_a = {
        "Nguồn vốn nội bộ / LN giữ lại": np.array([wc19_int, wc24_int, fa19_int, fa24_int]),
        "Vay ngân hàng": np.array([wc19_bnk, wc24_bnk, fa19_bnk, fa24_bnk]),
        "Tín dụng thương mại (NCC/KH)": np.array([wc19_sup, wc24_sup, fa19_sup, fa24_sup]),
        "Vốn CSH mới / Phi NH / Khác": np.array([wc19_oth, wc24_oth, fa19_oth, fa24_oth]),
    }
    colors_a = [PALETTE["internal"], PALETTE["bank"], PALETTE["supplier"], PALETTE["other"]]

    bottom_a = np.zeros(4)
    x_a = np.arange(len(categories_a))
    for (lbl, vals), col in zip(data_a.items(), colors_a):
        bars = ax1.bar(x_a, vals, bottom=bottom_a, width=0.55, label=lbl, color=col, edgecolor="white", linewidth=1.0)
        for i, (b, v) in enumerate(zip(bars, vals)):
            if v >= 4.0:
                ax1.text(
                    b.get_x() + b.get_width() / 2.0,
                    bottom_a[i] + v / 2.0,
                    f"{v:.1f}%",
                    ha="center",
                    va="center",
                    color="white" if col != PALETTE["other"] else "white",
                    fontweight="bold",
                    fontsize=9.0,
                )
        bottom_a += vals

    ax1.set_xticks(x_a)
    ax1.set_xticklabels(categories_a, fontweight="bold")
    ax1.set_ylim(0, 108)
    ax1.set_ylabel("Tỷ trọng nguồn vốn tài trợ (%, Weighted)")
    ax1.set_title("A. Cơ cấu nguồn vốn: Xu hướng 2019 vs 2024", pad=10)
    ax1.axvline(1.5, color="#555555", linestyle=":", linewidth=1.2)

    # --- Panel B: 2024 By Firm Size (Small, Medium, Large) ---
    sizes = ["Small (<20)", "Medium (20-99)", "Large (100+)"]
    n_wc_s = int(df24.loc[df24["firm_size"] == "Small (<20)", "fin6_wc_internal"].notna().sum())
    n_wc_m = int(df24.loc[df24["firm_size"] == "Medium (20-99)", "fin6_wc_internal"].notna().sum())
    n_wc_l = int(df24.loc[df24["firm_size"] == "Large (100+)", "fin6_wc_internal"].notna().sum())
    n_fa_s = int(df24.loc[df24["firm_size"] == "Small (<20)", "fin1_fa_internal"].notna().sum())
    n_fa_m = int(df24.loc[df24["firm_size"] == "Medium (20-99)", "fin1_fa_internal"].notna().sum())
    n_fa_l = int(df24.loc[df24["firm_size"] == "Large (100+)", "fin1_fa_internal"].notna().sum())

    categories_b = [
        f"VLĐ: Small\n(N={n_wc_s})",
        f"VLĐ: Medium\n(N={n_wc_m})",
        f"VLĐ: Large\n(N={n_wc_l})",
        f"TSCĐ: Small\n(N={n_fa_s})",
        f"TSCĐ: Medium\n(N={n_fa_m})",
        f"TSCĐ: Large\n(N={n_fa_l})",
    ]
    int_b, bnk_b, sup_b, oth_b = [], [], [], []
    for sz in sizes:
        sub = df24[df24["firm_size"] == sz]
        w = sub["wmedian"]
        int_b.append(weighted_mean(sub["fin6_wc_internal"], w))
        bnk_b.append(weighted_mean(sub["fin7_wc_banks"], w))
        sup_b.append(weighted_mean(sub["fin8_wc_supplier"], w))
        oth_b.append(weighted_mean(sub["fin9_wc_other_combined"], w))
    for sz in sizes:
        sub = df24[df24["firm_size"] == sz]
        w = sub["wmedian"]
        int_b.append(weighted_mean(sub["fin1_fa_internal"], w))
        bnk_b.append(weighted_mean(sub["fin2_fa_banks"], w))
        sup_b.append(weighted_mean(sub["fin3_fa_supplier"], w))
        oth_b.append(weighted_mean(sub["fin4_fa_equity"] + sub["fin5_fa_other_combined"], w))

    data_b = {
        "Nguồn vốn nội bộ / LN giữ lại": np.array(int_b),
        "Vay ngân hàng": np.array(bnk_b),
        "Tín dụng thương mại (NCC/KH)": np.array(sup_b),
        "Vốn CSH mới / Phi NH / Khác": np.array(oth_b),
    }

    bottom_b = np.zeros(6)
    x_b = np.arange(len(categories_b))
    for (lbl, vals), col in zip(data_b.items(), colors_a):
        bars = ax2.bar(x_b, vals, bottom=bottom_b, width=0.58, label=lbl, color=col, edgecolor="white", linewidth=1.0)
        for i, (b, v) in enumerate(zip(bars, vals)):
            if v >= 4.2:
                ax2.text(
                    b.get_x() + b.get_width() / 2.0,
                    bottom_b[i] + v / 2.0,
                    f"{v:.1f}%",
                    ha="center",
                    va="center",
                    color="white",
                    fontweight="bold",
                    fontsize=8.5,
                )
        bottom_b += vals

    ax2.set_xticks(x_b)
    ax2.set_xticklabels(categories_b, fontweight="bold", fontsize=8.8)
    ax2.set_ylim(0, 108)
    ax2.set_ylabel("Tỷ trọng nguồn vốn tài trợ (%, Weighted)")
    ax2.set_title("B. Cơ cấu nguồn vốn năm 2024 theo Quy mô DN (wk14)", pad=10)
    ax2.axvline(2.5, color="#555555", linestyle=":", linewidth=1.2)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.05), ncol=4, frameon=True)
    fig.suptitle(
        "Hình 1: Cấu trúc nguồn tài trợ Vốn lưu động và Đầu tư TSCĐ của Doanh nghiệp Ý (2019 vs 2024)",
        fontsize=13.5,
        fontweight="bold",
        y=1.13,
    )
    fig.text(
        0.01,
        -0.04,
        "Nguồn: Tính toán từ dữ liệu WBES Italy 2019–2024 (trọng số wmedian riêng từng năm). "
        "Lưu ý: Tỷ trọng TSCĐ tính trên các DN có mua TSCĐ (k4=1, đã khôi phục 20 DN năm 2024 và 7 DN năm 2019 khai theo giá trị Euro); "
        "wk14 lấy dự phòng theo l1 với 39 DN năm 2024 bị khuyết biến lao động thời vụ.",
        fontsize=8.5,
        style="italic",
        color="#333333",
    )

    out_path = os.path.join(fig_dir, "fig1_capital_structure_2019_2024.png")
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[INFO] Đã xuất biểu đồ 1: {out_path}")


def plot_fig2_financial_transactions(df: pd.DataFrame, fig_dir: str):
    """
    Hình 2: Đặc điểm giao dịch tài chính và tiếp cận dịch vụ ngân hàng của DN Ý (2019 vs 2024, Weighted)
    kèm phân rã theo Quy mô DN năm 2024.
    """
    m24 = df["year"] == 2024
    m19 = df["year"] == 2019
    df24 = df.loc[m24]
    df19 = df.loc[m19]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.8), layout="constrained")

    # --- Panel A: So sánh 2019 vs 2024 trên 8 chỉ tiêu giao dịch cốt lõi ---
    metrics_a = [
        ("Tài khoản NH (k6)", "fin15_checking_acct", 100.0),
        ("Hạn mức thấu chi (k7)", "overdraft_facility", 100.0),
        ("Có vay/hạn mức TD (fin14)", "fin14", 100.0),
        ("Khoản vay cần TSĐB (fin11)", "fin11_collateral_req", 100.0),
        ("Kiểm toán BCTC (k21)", "audited", 100.0),
        ("Mua sắm TSCĐ (k4/perf4)", "perf4_buy_fixed_assets", 100.0),
        ("Có nộp đơn xin vay (k16)", "k16_clean", 100.0),
        ("TC là rào cản lớn (fin16)", "fin16_obstacle_major", 100.0),
    ]

    labels_a = [m[0] for m in metrics_a][::-1]
    vals_19 = [weighted_mean(df19[m[1]] * m[2], df19["wmedian"]) for m in metrics_a][::-1]
    vals_24 = [weighted_mean(df24[m[1]] * m[2], df24["wmedian"]) for m in metrics_a][::-1]

    y = np.arange(len(labels_a))
    h = 0.36
    b24 = ax1.barh(y + h / 2, vals_24, height=h, label="Năm 2024 (N=1,216)", color=PALETTE["y2024"], edgecolor="white")
    b19 = ax1.barh(y - h / 2, vals_19, height=h, label="Năm 2019 (N=760)", color=PALETTE["y2019"], edgecolor="white")

    for bar in b24:
        w_val = bar.get_width()
        ax1.text(w_val + 1.0, bar.get_y() + bar.get_height() / 2, f"{w_val:.1f}%", va="center", ha="left", fontsize=8.5, fontweight="bold", color=PALETTE["y2024"])
    for bar in b19:
        w_val = bar.get_width()
        ax1.text(w_val + 1.0, bar.get_y() + bar.get_height() / 2, f"{w_val:.1f}%", va="center", ha="left", fontsize=8.2, color="#555555")

    ax1.set_yticks(y)
    ax1.set_yticklabels(labels_a, fontweight="bold")
    ax1.set_xlim(0, 114)
    ax1.set_xlabel("Tỷ lệ doanh nghiệp (%, Weighted theo wmedian)")
    ax1.set_title("A. Biến động đặc điểm giao dịch tài chính (2019 vs 2024)", pad=10)
    ax1.legend(loc="lower right", frameon=True)

    # --- Panel B: Các chỉ tiêu tài chính trọng tâm năm 2024 theo Quy mô DN ---
    metrics_b = [
        ("Có vay/HMTD\n(fin14)", "fin14", 100.0),
        ("Có thấu chi\n(k7)", "overdraft_facility", 100.0),
        ("Mua sắm TSCĐ\n(k4 / perf4)", "perf4_buy_fixed_assets", 100.0),
        ("Kiểm toán BCTC\n(k21)", "audited", 100.0),
        ("Xin vay mới\n(k16)", "k16_clean", 100.0),
        ("Rào cản lớn\n(fin16)", "fin16_obstacle_major", 100.0),
    ]
    sizes = ["Small (<20)", "Medium (20-99)", "Large (100+)"]
    size_colors = ["#56B4E9", "#0072B2", "#003366"]

    x_b = np.arange(len(metrics_b))
    bw = 0.25
    for idx, (sz, col_sz) in enumerate(zip(sizes, size_colors)):
        sub = df24[df24["firm_size"] == sz]
        vals_sz = [weighted_mean(sub[m[1]] * m[2], sub["wmedian"]) for m in metrics_b]
        offset = (idx - 1) * bw
        bars = ax2.bar(x_b + offset, vals_sz, width=bw, label=sz, color=col_sz, edgecolor="white")
        for b, v in zip(bars, vals_sz):
            ax2.text(
                b.get_x() + b.get_width() / 2,
                v + 1.2,
                f"{v:.1f}",
                ha="center",
                va="bottom",
                fontsize=7.8,
                fontweight="bold",
                color=col_sz,
            )

    ax2.set_xticks(x_b)
    ax2.set_xticklabels([m[0] for m in metrics_b], fontweight="bold", fontsize=8.6)
    ax2.set_ylim(0, 98)
    ax2.set_ylabel("Tỷ lệ doanh nghiệp (%, Weighted)")
    ax2.set_title("B. Phân hóa giao dịch tài chính theo Quy mô DN (Năm 2024)", pad=10)
    ax2.legend(title="Quy mô DN (wk14)", loc="upper right", frameon=True)

    fig.suptitle(
        "Hình 2: Đặc điểm Giao dịch Tài chính, Tiếp cận Tín dụng và Kiểm toán của Doanh nghiệp Ý",
        fontsize=13.5,
        fontweight="bold",
        y=1.05,
    )
    fig.text(
        0.01,
        -0.04,
        "Nguồn: Tính toán từ dữ liệu WBES Italy 2019–2024. Lưu ý: Chỉ tiêu Giá trị TSĐB/Khoản vay (fin10) năm 2024 đạt Trung bình có trọng số = 88.03% "
        "(Trung vị có trọng số = 70.0%, N=248), giảm so với năm 2019 (Trung bình có trọng số đã loại lỗi id=659137 là 105.25%, Trung vị = 100.0%, N=67).",
        fontsize=8.5,
        style="italic",
        color="#333333",
    )

    out_path = os.path.join(fig_dir, "fig2_financial_transactions_comparison.png")
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[INFO] Đã xuất biểu đồ 2: {out_path}")


def plot_fig3_credit_constraints_size_sector(df: pd.DataFrame, fig_dir: str):
    """
    Hình 3: Phân bổ Hạn chế tín dụng (CU / PCC / FCC theo Islam & Rodriguez Meza, 2023)
    so sánh 2019 vs 2024, theo Quy mô DN và theo 8 Ngành kinh tế (Mẫu 2024).
    """
    df24 = df.loc[df["year"] == 2024]
    df19 = df.loc[df["year"] == 2019]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 6.0), layout="constrained", gridspec_kw={"width_ratios": [1.0, 1.35]})

    # --- Panel A: 2019 vs 2024 & By Firm Size 2024 ---
    groups_a = [
        (f"Toàn mẫu 2019\n(N={int(df19['credit_constrained'].notna().sum())})", df19),
        (f"Toàn mẫu 2024\n(N={int(df24['credit_constrained'].notna().sum()):,})", df24),
        (f"Small (<20)\n2024 (N={int(df24.loc[df24['firm_size']=='Small (<20)', 'credit_constrained'].notna().sum())})", df24[df24["firm_size"] == "Small (<20)"]),
        (f"Medium (20-99)\n2024 (N={int(df24.loc[df24['firm_size']=='Medium (20-99)', 'credit_constrained'].notna().sum())})", df24[df24["firm_size"] == "Medium (20-99)"]),
        (f"Large (100+)\n2024 (N={int(df24.loc[df24['firm_size']=='Large (100+)', 'credit_constrained'].notna().sum())})", df24[df24["firm_size"] == "Large (100+)"]),
    ]

    lbls_a = [g[0] for g in groups_a]
    cu_a = np.array([weighted_mean(g[1]["CU"] * 100.0, g[1]["wmedian"]) for g in groups_a])
    pcc_a = np.array([weighted_mean(g[1]["PCC"] * 100.0, g[1]["wmedian"]) for g in groups_a])
    fcc_a = np.array([weighted_mean(g[1]["FCC"] * 100.0, g[1]["wmedian"]) for g in groups_a])

    x_a = np.arange(len(lbls_a))
    series_a = [
        ("CU - Không bị hạn chế (fin25)", cu_a, PALETTE["cu"]),
        ("PCC - Hạn chế một phần (fin24)", pcc_a, PALETTE["pcc"]),
        ("FCC - Hạn chế hoàn toàn (fin23)", fcc_a, PALETTE["fcc"]),
    ]
    bot_a = np.zeros(len(lbls_a))
    for name, vals, col in series_a:
        bars = ax1.bar(x_a, vals, bottom=bot_a, width=0.55, label=name, color=col, edgecolor="white", linewidth=1.0)
        for i, (b, v) in enumerate(zip(bars, vals)):
            if v >= 3.2:
                ax1.text(
                    b.get_x() + b.get_width() / 2,
                    bot_a[i] + v / 2,
                    f"{v:.1f}%",
                    ha="center",
                    va="center",
                    color="white",
                    fontweight="bold",
                    fontsize=8.8,
                )
        bot_a += vals

    # Ghi nhãn tổng tỷ lệ hạn chế tín dụng (PCC+FCC) phía trên
    for i, tot_cc in enumerate(pcc_a + fcc_a):
        ax1.text(
            x_a[i],
            101.5,
            f"CC: {tot_cc:.1f}%",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color=PALETTE["fcc"],
        )

    ax1.set_xticks(x_a)
    ax1.set_xticklabels(lbls_a, fontweight="bold", fontsize=8.8)
    ax1.set_ylim(0, 110)
    ax1.set_ylabel("Tỷ trọng phân bổ (%, Weighted)")
    ax1.set_title("A. Hạn chế tín dụng: 2019 vs 2024 & Theo Quy mô DN", pad=10)
    ax1.axvline(1.5, color="#555555", linestyle=":", linewidth=1.2)

    # --- Panel B: 8 Ngành kinh tế năm 2024 (Xếp hạng theo Tổng tỷ lệ bị hạn chế PCC + FCC) ---
    sectors = [
        "Food",
        "Garments",
        "Machinery & Equipment",
        "Other Manufacturing",
        "Construction",
        "Retail",
        "Hotels",
        "Other Services",
    ]
    sec_stats = []
    for sec in sectors:
        sub = df24[df24["sector_2024"] == sec]
        n_cc = int(sub["credit_constrained"].notna().sum())
        cu_v = weighted_mean(sub["CU"] * 100.0, sub["wmedian"])
        pcc_v = weighted_mean(sub["PCC"] * 100.0, sub["wmedian"])
        fcc_v = weighted_mean(sub["FCC"] * 100.0, sub["wmedian"])
        sec_stats.append((f"{sec} (N={n_cc})", cu_v, pcc_v, fcc_v, pcc_v + fcc_v))

    # Sắp xếp tăng dần theo tổng tỷ lệ bị hạn chế tín dụng để thanh cao nhất ở trên cùng
    sec_stats.sort(key=lambda x: x[4])
    lbls_b = [s[0] for s in sec_stats]
    pcc_b = np.array([s[2] for s in sec_stats])
    fcc_b = np.array([s[3] for s in sec_stats])
    tot_b = np.array([s[4] for s in sec_stats])

    y_b = np.arange(len(lbls_b))
    ax2.barh(y_b, pcc_b, height=0.58, label="PCC - Hạn chế một phần (fin24)", color=PALETTE["pcc"], edgecolor="white")
    ax2.barh(y_b, fcc_b, left=pcc_b, height=0.58, label="FCC - Hạn chế hoàn toàn (fin23)", color=PALETTE["fcc"], edgecolor="white")

    for i in range(len(y_b)):
        if pcc_b[i] >= 5.0:
            ax2.text(pcc_b[i] / 2, y_b[i], f"{pcc_b[i]:.1f}%", va="center", ha="center", color="white", fontweight="bold", fontsize=8.3)
        if fcc_b[i] >= 3.5:
            ax2.text(pcc_b[i] + fcc_b[i] / 2, y_b[i], f"{fcc_b[i]:.1f}%", va="center", ha="center", color="white", fontweight="bold", fontsize=8.3)
        ax2.text(
            tot_b[i] + 0.8,
            y_b[i],
            f"Tổng: {tot_b[i]:.1f}%",
            va="center",
            ha="left",
            color="#222222",
            fontweight="bold",
            fontsize=8.8,
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.85, pad=1.0),
        )

    mean_cc_24 = weighted_mean(df24["credit_constrained"] * 100.0, df24["wmedian"])
    ax2.axvline(mean_cc_24, color=PALETTE["cu"], linestyle="--", linewidth=1.4, label=f"TB toàn mẫu 2024 ({mean_cc_24:.1f}%)")

    ax2.set_yticks(y_b)
    ax2.set_yticklabels(lbls_b, fontweight="bold", fontsize=9.0)
    ax2.set_xlim(0, 48)
    ax2.set_xlabel("Tỷ lệ DN bị hạn chế tín dụng PCC + FCC (%, Weighted)")
    ax2.set_title("B. Phân hóa Hạn chế tín dụng theo 8 Ngành kinh tế (Năm 2024)", pad=10)
    ax2.legend(loc="lower right", frameon=True, fontsize=8.5)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.05), ncol=3, frameon=True)
    fig.suptitle(
        "Hình 3: Phân bổ Tình trạng Hạn chế Tín dụng của Doanh nghiệp Ý theo Quy mô và Ngành (Islam & Rodriguez Meza, 2023)",
        fontsize=13.2,
        fontweight="bold",
        y=1.13,
    )
    fig.text(
        0.01,
        -0.04,
        "Nguồn: Tính toán từ dữ liệu WBES Italy 2019–2024 (trọng số wmedian). "
        "Chú thích: CU = Không hạn chế; PCC = Hạn chế một phần; FCC = Hạn chế hoàn toàn; CC = PCC + FCC.",
        fontsize=8.5,
        style="italic",
        color="#333333",
    )

    out_path = os.path.join(fig_dir, "fig3_credit_constraints_by_size_and_sector_2024.png")
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[INFO] Đã xuất biểu đồ 3: {out_path}")


def plot_fig4_regional_disparities(df: pd.DataFrame, fig_dir: str):
    """
    Hình 4: Bất bình đẳng vùng miền (10 Vùng khảo sát năm 2024) về Hạn chế tín dụng (PCC + FCC)
    và Tỷ trọng sử dụng nguồn vốn bên ngoài cho Vốn lưu động (fin19).
    """
    df24 = df.loc[df["year"] == 2024]

    regions = [
        "Lombardia",
        "Veneto, Trentino e Friuli V.G.",
        "Piemonte, Valle d'Aosta e Liguria",
        "Emilia Romagna",
        "Toscana",
        "Marche, Umbria, Abruzzo",
        "Lazio",
        "Molise, Puglia",
        "Campania, Basilicata, Calabria",
        "Sardegna, Sicilia",
    ]

    reg_data = []
    for reg in regions:
        sub = df24[df24["region_2024"] == reg]
        w = sub["wmedian"]
        pcc_v = weighted_mean(sub["PCC"] * 100.0, w)
        fcc_v = weighted_mean(sub["FCC"] * 100.0, w)
        cc_v = pcc_v + fcc_v
        ext_wc = weighted_mean(sub["fin19_wc_external"], w)
        loan_v = weighted_mean(sub["fin14"] * 100.0, w)
        n_cc = int(sub["credit_constrained"].notna().sum())
        reg_data.append({
            "Region": f"{reg} (N={n_cc})",
            "Raw_Region": reg,
            "PCC": pcc_v,
            "FCC": fcc_v,
            "Total_CC": cc_v,
            "Ext_WC": ext_wc,
            "Has_Loan": loan_v,
        })

    reg_df = pd.DataFrame(reg_data).sort_values("Total_CC", ascending=True).reset_index(drop=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 5.8), layout="constrained", sharey=True)

    y = np.arange(len(reg_df))
    ax1.barh(y, reg_df["PCC"], height=0.58, color=PALETTE["pcc"], edgecolor="white", label="PCC - Hạn chế một phần")
    ax1.barh(y, reg_df["FCC"], left=reg_df["PCC"], height=0.58, color=PALETTE["fcc"], edgecolor="white", label="FCC - Hạn chế hoàn toàn")

    for i, row in reg_df.iterrows():
        if row["PCC"] >= 4.5:
            ax1.text(row["PCC"] / 2, i, f"{row['PCC']:.1f}%", va="center", ha="center", color="white", fontweight="bold", fontsize=8.2)
        if row["FCC"] >= 3.2:
            ax1.text(row["PCC"] + row["FCC"] / 2, i, f"{row['FCC']:.1f}%", va="center", ha="center", color="white", fontweight="bold", fontsize=8.2)
        ax1.text(
            row["Total_CC"] + 0.8,
            i,
            f"{row['Total_CC']:.1f}%",
            va="center",
            ha="left",
            fontweight="bold",
            fontsize=8.8,
            color="#222222",
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.85, pad=1.0),
        )

    nat_cc = weighted_mean(df24["credit_constrained"] * 100.0, df24["wmedian"])
    ax1.axvline(nat_cc, color=PALETTE["cu"], linestyle="--", linewidth=1.3, label=f"TB toàn quốc ({nat_cc:.1f}%)")
    ax1.set_yticks(y)
    ax1.set_yticklabels(reg_df["Region"], fontweight="bold", fontsize=9.2)
    ax1.set_xlim(0, 50)
    ax1.set_xlabel("Tỷ lệ DN bị hạn chế tín dụng PCC + FCC (%, Weighted)")
    ax1.set_title("A. Tỷ lệ Hạn chế tín dụng theo 10 Vùng lãnh thổ", pad=10)
    ax1.legend(loc="lower right", frameon=True, fontsize=8.5)

    # Panel B: Tỷ lệ có khoản vay/hạn mức tín dụng (fin14) vs Tỷ trọng vốn lưu động bên ngoài (fin19)
    h = 0.36
    b_loan = ax2.barh(y + h / 2, reg_df["Has_Loan"], height=h, color=PALETTE["internal"], edgecolor="white", label="Tỷ lệ DN có khoản vay / HMTD (fin14, %)")
    b_ext = ax2.barh(y - h / 2, reg_df["Ext_WC"], height=h, color=PALETTE["supplier"], edgecolor="white", label="Tỷ trọng VLĐ tài trợ từ bên ngoài (fin19, %)")

    for bar in b_loan:
        v = bar.get_width()
        ax2.text(v + 0.8, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", ha="left", fontsize=8.2, fontweight="bold", color=PALETTE["internal"])
    for bar in b_ext:
        v = bar.get_width()
        ax2.text(v + 0.8, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", ha="left", fontsize=8.2, color=PALETTE["supplier"])

    ax2.set_xlim(0, 92)
    ax2.set_xlabel("Tỷ lệ / Tỷ trọng (%, Weighted)")
    ax2.set_title("B. Độ phủ Tín dụng (fin14) & Tỷ trọng VLĐ bên ngoài (fin19)", pad=10)

    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend_.remove()
    fig.legend(h1 + h2, l1 + l2, loc="upper center", bbox_to_anchor=(0.5, 1.05), ncol=5, frameon=True, fontsize=8.5)

    fig.suptitle(
        "Hình 4: Phân hóa Không gian Tài chính Doanh nghiệp qua 10 Vùng Lãnh thổ tại Ý (Năm 2024)",
        fontsize=13.5,
        fontweight="bold",
        y=1.13,
    )
    fig.text(
        0.01,
        -0.03,
        "Nguồn: Tính toán từ dữ liệu WBES Italy 2024 (N = 1,216 DN, trọng số wmedian). "
        "Các vùng sắp xếp theo tổng tỷ lệ bị hạn chế tín dụng (PCC + FCC).",
        fontsize=8.5,
        style="italic",
        color="#333333",
    )

    out_path = os.path.join(fig_dir, "fig4_regional_credit_constraints_and_external_finance_2024.png")
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[INFO] Đã xuất biểu đồ 4: {out_path}")


def plot_fig5_digital_payments_and_non_application(df: pd.DataFrame, fig_dir: str):
    """
    Hình 5: Đặc điểm Thanh toán điện tử (_2024_k33, _2024_k38) theo Ngành/Quy mô
    và Phân tích Lý do Doanh nghiệp không nộp đơn xin vay vốn mới (k17) năm 2024.
    """
    df24 = df.loc[df["year"] == 2024]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 5.8), layout="constrained")

    # --- Panel A: Thanh toán điện tử nhận vào (_2024_k33) & chi ra (_2024_k38) theo Ngành ---
    sectors = [
        "Food",
        "Garments",
        "Machinery & Equipment",
        "Other Manufacturing",
        "Construction",
        "Retail",
        "Hotels",
        "Other Services",
    ]
    ep_rows = []
    for sec in sectors:
        sub = df24[df24["sector_2024"] == sec]
        w = sub["wmedian"]
        ep_rows.append({
            "Sector": sec,
            "Rec": weighted_mean(sub["epay_received_pct_2024"], w),
            "Made": weighted_mean(sub["epay_made_pct_2024"], w),
        })
    ep_df = pd.DataFrame(ep_rows).sort_values("Made", ascending=True).reset_index(drop=True)

    y_a = np.arange(len(ep_df))
    h = 0.36
    b_made = ax1.barh(y_a + h / 2, ep_df["Made"], height=h, color=PALETTE["internal"], edgecolor="white", label="Chi trả qua e-payment (_2024_k38, %)")
    b_rec = ax1.barh(y_a - h / 2, ep_df["Rec"], height=h, color=PALETTE["bank"], edgecolor="white", label="Doanh thu nhận qua e-payment (_2024_k33, %)")

    for bar in b_made:
        v = bar.get_width()
        ax1.text(v + 0.8, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", ha="left", fontsize=8.3, fontweight="bold", color=PALETTE["internal"])
    for bar in b_rec:
        v = bar.get_width()
        ax1.text(v + 0.8, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", ha="left", fontsize=8.3, color=PALETTE["bank"])

    ax1.set_yticks(y_a)
    ax1.set_yticklabels(ep_df["Sector"], fontweight="bold")
    ax1.set_xlim(0, 114)
    ax1.set_xlabel("Tỷ trọng giao dịch điện tử trung bình (%, Weighted)")
    ax1.set_title("A. Mức độ số hóa thanh toán theo 8 Ngành (Năm 2024)", pad=10)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, 1.02), ncol=2, frameon=True, fontsize=8.4)

    # --- Panel B: Cơ cấu lý do không nộp đơn xin vay vốn mới (k17) so sánh 2019 vs 2024 ---
    k17_map = [
        (1.0, "Đủ vốn / Không có nhu cầu vay\n(No need for a loan)"),
        (3.0, "Lãi suất không thuận lợi\n(Unfavorable interest rates)"),
        (2.0, "Thủ tục hồ sơ phức tạp\n(Complex procedures)"),
        (4.0, "Yêu cầu TSĐB quá cao\n(Collateral too high)"),
        (6.0, "Nghĩ sẽ không được duyệt\n(Fear of rejection)"),
        (5.0, "Quy mô / kỳ hạn vay không đủ\n(Size/maturity insufficient)"),
        (7.0, "Lý do khác\n(Other reasons)"),
    ][::-1]

    s19_k17 = df.loc[(df["year"] == 2019) & df["k17"].notna()]
    s24_k17 = df24.loc[df24["k17"].notna()]

    lbls_b = [item[1] for item in k17_map]
    v19_b = [weighted_mean((s19_k17["k17"] == item[0]).astype(float) * 100.0, s19_k17["wmedian"]) for item in k17_map]
    v24_b = [weighted_mean((s24_k17["k17"] == item[0]).astype(float) * 100.0, s24_k17["wmedian"]) for item in k17_map]

    y_b = np.arange(len(lbls_b))
    b24_k = ax2.barh(y_b + h / 2, v24_b, height=h, color=PALETTE["y2024"], edgecolor="white", label=f"Năm 2024 (N={len(s24_k17)})")
    b19_k = ax2.barh(y_b - h / 2, v19_b, height=h, color=PALETTE["y2019"], edgecolor="white", label=f"Năm 2019 (N={len(s19_k17)})")

    for bar in b24_k:
        v = bar.get_width()
        ax2.text(v + 0.8, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", ha="left", fontsize=8.3, fontweight="bold", color=PALETTE["y2024"])
    for bar in b19_k:
        v = bar.get_width()
        ax2.text(v + 0.8, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", ha="left", fontsize=8.2, color="#555555")

    ax2.set_yticks(y_b)
    ax2.set_yticklabels(lbls_b, fontweight="bold", fontsize=8.8)
    ax2.set_xlim(0, 88)
    ax2.set_xlabel("Tỷ lệ trên nhóm DN không nộp đơn xin vay (%, Weighted)")
    ax2.set_title("B. Lý do không nộp đơn xin vay vốn (k17: 2019 vs 2024)", pad=10)
    ax2.legend(loc="lower right", frameon=True, fontsize=8.6)

    fig.suptitle(
        "Hình 5: Mức độ Thanh toán Điện tử (2024) và Nguyên nhân Doanh nghiệp Không Vay vốn (2019 vs 2024)",
        fontsize=13.3,
        fontweight="bold",
        y=1.05,
    )
    fig.text(
        0.01,
        -0.04,
        "Nguồn: Tính toán từ dữ liệu WBES Italy 2019–2024 (trọng số wmedian). "
        "Lưu ý: Chuyển khoản ngân hàng (Bank transfers) là phương thức e-payment chính chiếm 75.43% khi nhận tiền và 94.26% khi chi trả năm 2024.",
        fontsize=8.5,
        style="italic",
        color="#333333",
    )

    out_path = os.path.join(fig_dir, "fig5_digital_payments_and_non_application_reasons.png")
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[INFO] Đã xuất biểu đồ 5: {out_path}")


def run_phase2_eda(base_dir: str):
    print("=" * 80)
    print("PHASE 2: PHÂN TÍCH MÔ TẢ & TRỰC QUAN HÓA CHO YÊU CẦU 1 (WBES ITALY)")
    print("=" * 80)

    clean_csv = os.path.join(base_dir, "data", "italy_clean.csv")
    df = pd.read_csv(clean_csv, low_memory=False)

    out_tables = os.path.join(base_dir, "outputs", "tables")
    out_figures = os.path.join(base_dir, "outputs", "figures")
    os.makedirs(out_tables, exist_ok=True)
    os.makedirs(out_figures, exist_ok=True)

    t1 = generate_table1_capital_structure(df, out_tables)
    t2, t2_sub = generate_table2_transactions_and_cc(df, out_tables)
    t3 = generate_table3_subgroups_2024(df, out_tables)

    print("\n--- BẢNG 1: CƠ CẤU NGUỒN VỐN LƯU ĐỘNG & ĐẦU TƯ TSCĐ (2024 vs 2019) ---")
    print(t1[["Indicator_Label", "N_2024", "Weighted_2024", "Unweighted_2024", "N_2019", "Weighted_2019", "Diff_Weighted_24_vs_19_pp"]].to_string(index=False))

    print("\n--- BẢNG 2: ĐẶC ĐIỂM GIAO DỊCH TÀI CHÍNH & PHÂN BỔ HẠN CHẾ TÍN DỤNG ---")
    print(t2[["Indicator_Label", "N_2024", "Weighted_Mean_2024", "Unweighted_Mean_2024", "Weighted_Median_2024", "N_2019", "Weighted_Mean_2019", "Weighted_Median_2019"]].to_string(index=False))

    print("\n--- BẢNG 2B: CHI TIẾT LOẠI HÌNH TÍN DỤNG, LÝ DO KHÔNG VAY & E-PAYMENTS (2024) ---")
    print(t2_sub.to_string(index=False))

    print("\n--- BẢNG 3: PHÂN TỔ THEO QUY MÔ, 8 NGÀNH VÀ 10 VÙNG (MẪU Ý 2024) ---")
    cols_t3 = [
        "Dimension", "Subgroup", "N_Firms", "WC_Internal_W%", "WC_Banks_W%",
        "Buy_FixedAssets_k4_W%", "FA_Internal_W%", "FA_Banks_W%",
        "Has_Loan_CreditLine_fin14_W%", "EPay_Received_k33_W%", "EPay_Made_k38_W%",
        "CU_fin25_W%", "PCC_fin24_W%", "FCC_fin23_W%", "Constrained_Total_W%"
    ]
    print(t3[cols_t3].to_string(index=False))

    # Vẽ 5 biểu đồ chuẩn 300 DPI
    plot_fig1_capital_structure(df, out_figures)
    plot_fig2_financial_transactions(df, out_figures)
    plot_fig3_credit_constraints_size_sector(df, out_figures)
    plot_fig4_regional_disparities(df, out_figures)
    plot_fig5_digital_payments_and_non_application(df, out_figures)

    print("\n" + "=" * 80)
    print("[HOÀN TẤT PHASE 2] Đã xuất 4 bảng CSV vào outputs/tables/ và 5 biểu đồ 300 DPI vào outputs/figures/.")
    print("=" * 80)


if __name__ == "__main__":
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    run_phase2_eda(BASE_DIR)
