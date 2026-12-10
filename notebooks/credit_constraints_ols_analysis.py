# -*- coding: utf-8 -*-
"""
=========================================================================================
BÀI TẬP LỚN MÔN DỰ BÁO KINH DOANH (HỌC KỲ 2026.1) — ĐẠI HỌC BÁCH KHOA HÀ NỘI (HUST)
Giảng viên hướng dẫn: TS. Hà Thị Thu Trang
Nhóm thực hiện: Nhóm 7 — Đề tài: Project 4
Tên tệp: Group7_Project4_Analysis.py (Script phân tích độc lập, tái lập 100% kết quả)
=========================================================================================
Mục tiêu của Script:
1. Giải nén tự động (nếu cần) và đọc trực tiếp tệp dữ liệu gốc Stata:
   `WBES-Panel_Italy2024_Data.zip` -> `Italy-2019-2024-panel-data/Italy _2019_2024_.dta`.
2. Thực thi Phase 1 (Tiền xử lý & Kiểm định chất lượng dữ liệu theo 9 Quy tắc bắt buộc):
   - Chuyển toàn bộ mã âm đặc thù của WBES (-9, -8, -7, -6, -5, -4) thành NaN.
   - Tách bạch trọng số `wmedian` theo từng năm khảo sát (2019: N=760; 2024: N=1,216).
   - Đồng bộ hóa các biến tài chính 2019–2024 (`fin14`, `k16_clean`, `k5hdj`, `k3hd`).
   - Khôi phục tỷ trọng % đầu tư TSCĐ từ giá trị Euro (`k5*1`) cho 20 DN năm 2024 và 7 DN năm 2019.
   - Tính quy mô lao động thực tế chuẩn WBES `wk14 = l1 + l6*(l8/12)` (lấy dự phòng `l1` cho 39 DN năm 2024
     và 10 DN năm 2019 khuyết biến lao động thời vụ), phân loại 3 nhóm quy mô `firm_size` đủ 1,216/1,216 DN năm 2024.
   - Cập nhật `sector_pooled` (gom các DN năm 2024 có `isic4_2digit_2024 == 25` vào nhóm `Machinery & Metal Products`
     để khớp hoàn toàn với phân ngành 2019) và 5 đại vùng `region_nuts1`.
   - Loại bỏ lỗi nhập liệu gốc ở DN `idstd = 659137` năm 2019 (`k11 = 2017` trùng năm vay `k10 = 2017`) cho chỉ tiêu `fin10`.
   - Phân loại hạn chế tín dụng chuẩn Islam & Rodriguez Meza (2023): `CU` (`fin25`), `PCC` (`fin24`), `FCC` (`fin23`),
     và biến gộp `credit_constrained`.
   - Chạy bộ kiểm định `assert` tự động (a)–(e) và xuất `data/italy_clean.csv`.
3. Thực thi Phase 2 (Phân tích mô tả & Trực quan hóa cho Yêu cầu 1 - 5 điểm):
   - Xuất 4 bảng thống kê mô tả (Weighted `wmedian` + Unweighted + Median + N) vào `outputs/tables/`.
   - Xuất 5 biểu đồ chuẩn xuất bản học thuật (300 DPI, PNG & JPG) vào `outputs/figures/`.
4. Thực thi Phase 3 (Mô hình Hồi quy đa biến, Kiểm định khuyết tật & Dự báo kịch bản cho Yêu cầu 2 - 5 điểm):
   - Ước lượng 8 mô hình hồi quy chính trên mẫu Ý 2024 (Mô hình A & B cho 4 biến phụ thuộc: `emp_growth_perf2_wins`,
     `sales_growth_wins`, `lp_growth_wins`, `ln_lp_wins`) kèm 8 Industry FE, 10 Region FE và Robust SE (HC3).
   - Chạy đầy đủ kiểm định khuyết tật: ANOVA (F-test), R²/Adj R², VIF, Breusch-Pagan, White, Ramsey RESET,
     Jarque-Bera và Cook's Distance.
   - Chạy 5 lớp kiểm định độ vững (Robustness Checks): (R1) WLS với `wmedian`; (R2) Stepwise/Nested models;
     (R3) Loại ngoại lai `Cook's D > 4/N`; (R4) Pooled 2019–2024 với 5 vùng NUTS1, `sector_pooled` và Clustered SE
     theo `panelid`; (R5) Mô hình bổ trợ Logit (Average Marginal Effects - AME) cho xác suất mua TSCĐ (`k4`).
   - Thực hiện Dự báo theo kịch bản (Scenario Forecasting) với Dự báo điểm, KTC 95% (95% CI) và Khoảng dự báo 95% (95% PI)
     cho 4 hồ sơ doanh nghiệp điển hình, xuất 5 bảng CSV và 3 biểu đồ hồi quy/chẩn đoán/dự báo (300 DPI, PNG & JPG).
=========================================================================================
"""

import os
import sys
import zipfile
import warnings
import numpy as np
import pandas as pd
import scipy.stats as stats
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor, reset_ramsey
from statsmodels.stats.diagnostic import het_breuschpagan, het_white
from statsmodels.stats.stattools import jarque_bera
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")

# Thiết lập phong cách biểu đồ chuẩn xuất bản học thuật (300 DPI, bảng màu Okabe-Ito)
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
    "font.size": 10.0,
    "axes.titlesize": 12.0,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.0,
    "axes.labelweight": "bold",
    "xtick.labelsize": 9.2,
    "ytick.labelsize": 9.2,
    "legend.fontsize": 9.0,
    "figure.titlesize": 13.5,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.28,
    "grid.linestyle": "--",
})

PALETTE = {
    "internal": "#0072B2",   # Blue (Nguồn vốn nội bộ / LN giữ lại)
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
    "wls": "#009E73",        # Green (WLS)
    "ols": "#0072B2",        # Blue (OLS)
}


# =========================================================================================
# CÁC HÀM TIỆN ÍCH THỐNG KÊ & LƯU BIỂU ĐỒ
# =========================================================================================

def save_figure_dual(fig, fig_dir: str, basename_no_ext: str):
    """Lưu biểu đồ ở cả 2 định dạng PNG và JPG ở độ phân giải 300 DPI."""
    png_path = os.path.join(fig_dir, f"{basename_no_ext}.png")
    jpg_path = os.path.join(fig_dir, f"{basename_no_ext}.jpg")
    fig.savefig(png_path, dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(jpg_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[INFO] Đã xuất biểu đồ (300 DPI): {png_path}")


def winsorize_series(s: pd.Series, limits=(0.01, 0.01)) -> pd.Series:
    """Winsorize chuỗi số ở mức phân vị 1% - 99% trên các quan sát hợp lệ."""
    out = s.copy()
    valid_mask = out.notna()
    if valid_mask.sum() > 10:
        vals = out.loc[valid_mask].to_numpy(dtype=float)
        q_low, q_high = np.quantile(vals, [limits[0], 1.0 - limits[1]])
        out.loc[valid_mask] = np.clip(vals, q_low, q_high)
    return out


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


def stars(p: float) -> str:
    if pd.isna(p):
        return ""
    if p < 0.01:
        return "***"
    if p < 0.05:
        return "**"
    if p < 0.10:
        return "*"
    return ""


# =========================================================================================
# PHASE 1: GIẢI NÉN, TIỀN XỬ LÝ & KIỂM ĐỊNH CHẤT LƯỢNG DỮ LIỆU
# =========================================================================================

def extract_if_needed(base_dir: str) -> str:
    candidate_paths = [
        os.path.join(base_dir, "data", "raw", "Italy _2019_2024_.dta"),
        os.path.join(base_dir, "Italy-2019-2024-panel-data", "Italy _2019_2024_.dta"),
    ]
    for p in candidate_paths:
        if os.path.exists(p):
            print(f"[INFO] Đã tìm thấy tệp dữ liệu gốc: {os.path.relpath(p, base_dir)}")
            return p

    raw_dir = os.path.join(base_dir, "data", "raw")
    os.makedirs(raw_dir, exist_ok=True)
    dta_full_path = os.path.join(raw_dir, "Italy _2019_2024_.dta")
    outer_zip = os.path.join(raw_dir, "WBES-Panel_Italy2024_Data.zip")
    if not os.path.exists(outer_zip):
        outer_zip = os.path.join(base_dir, "WBES-Panel_Italy2024_Data.zip")
    inner_zip = os.path.join(raw_dir, "Italy-2019-2024-panel-data.zip")

    if not os.path.exists(inner_zip) and os.path.exists(outer_zip):
        print(f"[INFO] Giải nén {outer_zip}...")
        with zipfile.ZipFile(outer_zip, "r") as zf:
            zf.extractall(raw_dir)

    if os.path.exists(inner_zip):
        print(f"[INFO] Giải nén {inner_zip} vào {raw_dir}...")
        with zipfile.ZipFile(inner_zip, "r") as zf:
            zf.extractall(raw_dir)

    if not os.path.exists(dta_full_path):
        raise FileNotFoundError(f"Không tìm thấy tệp {dta_full_path} sau khi giải nén.")

    return dta_full_path


def run_phase1_clean_data(base_dir: str) -> pd.DataFrame:
    print("=" * 85)
    print("PHASE 1: TIỀN XỬ LÝ & KIỂM ĐỊNH CHẤT LƯỢNG DỮ LIỆU WBES ITALY (2019 - 2024)")
    print("=" * 85)

    dta_path = extract_if_needed(base_dir)
    df_raw = pd.read_stata(dta_path, convert_categoricals=False)
    print(f"[INFO] Đọc thành công dữ liệu gốc (pd.read_stata): {df_raw.shape[0]} quan sát, {df_raw.shape[1]} cột.")

    # Quy tắc 1: Làm sạch mã khuyết âm (-9, -8, -7, -6, -5, -4)
    df = df_raw.copy()
    raw_n3_neg7 = pd.to_numeric(df_raw["n3"], errors="coerce") == -7
    raw_l2_neg7 = pd.to_numeric(df_raw["l2"], errors="coerce") == -7
    raw_k20a1 = pd.to_numeric(df_raw["k20a1"], errors="coerce")

    non_text_cols = [c for c in df.columns if not c.endswith("x") and c != "panel"]
    for c in non_text_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")
        df.loc[df[c] < 0, c] = np.nan

    df["raw_n3_not_in_business"] = raw_n3_neg7.astype(int)
    df["raw_l2_not_in_business"] = raw_l2_neg7.astype(int)
    df["raw_k20a1_code"] = raw_k20a1

    # Quy tắc 2: Chiến lược mẫu & Trọng số riêng từng năm
    m24 = df["year"] == 2024
    m19 = df["year"] == 2019
    print(f"[QUY TẮC 2] Mẫu 2019: N = {m19.sum()}, Tổng wmedian = {df.loc[m19, 'wmedian'].sum():,.2f}")
    print(f"[QUY TẮC 2] Mẫu 2024: N = {m24.sum()}, Tổng wmedian = {df.loc[m24, 'wmedian'].sum():,.2f} "
          f"(min={df.loc[m24, 'wmedian'].min():.2f}, max={df.loc[m24, 'wmedian'].max():.2f})")

    # Quy tắc 3: Đồng bộ biến 2019 - 2024 & Khôi phục dữ liệu TSCĐ từ Euro
    df["fin14"] = np.nan
    df.loc[m24 & df["_2024_k82"].isin([1, 2, 3]), "fin14"] = 1.0
    df.loc[m24 & (df["_2024_k82"] == 4), "fin14"] = 0.0
    df.loc[m19 & (df["_2019_k8"] == 1), "fin14"] = 1.0
    df.loc[m19 & (df["_2019_k8"] == 2), "fin14"] = 0.0
    df["credit_type_2024"] = np.where(m24, df["_2024_k82"], np.nan)

    df["k16_clean"] = np.nan
    df.loc[m24 & df["_2024_k162"].isin([1, 2, 3]), "k16_clean"] = 1.0
    df.loc[m24 & (df["_2024_k162"] == 4), "k16_clean"] = 0.0
    df.loc[m19 & (df["_2019_k16"] == 1), "k16_clean"] = 1.0
    df.loc[m19 & (df["_2019_k16"] == 2), "k16_clean"] = 0.0

    df["k5hdj_raw"] = np.where(m24, df["_2024_k5hdj"], df["_2019_BMk5hdj"])
    df["k5hdj1_raw"] = np.where(m24, df["_2024_k5hdj1"], df["_2019_BMk5hdj1"])
    bmk5a_pct = np.where(m19, df["_2019_BMk5a"].fillna(0.0), 0.0)
    bmk5b_pct = np.where(m19, df["_2019_BMk5b"].fillna(0.0), 0.0)
    df["k5hdj"] = np.where(
        df["k5hdj_raw"].notna(),
        df["k5hdj_raw"] + bmk5a_pct + bmk5b_pct,
        np.where(m19 & (df["_2019_BMk5a"].notna() | df["_2019_BMk5b"].notna()), bmk5a_pct + bmk5b_pct, np.nan),
    )

    bmk5a_val = np.where(m19, df["_2019_BMk5a1"].fillna(0.0), 0.0)
    bmk5b_val = np.where(m19, df["_2019_BMk5b1"].fillna(0.0), 0.0)
    df["k5hdj1"] = np.where(
        df["k5hdj1_raw"].notna(),
        df["k5hdj1_raw"] + bmk5a_val + bmk5b_val,
        np.where(m19 & (df["_2019_BMk5a1"].notna() | df["_2019_BMk5b1"].notna()), bmk5a_val + bmk5b_val, np.nan),
    )

    df["k3hd_raw"] = df["k3hd"]
    bmk3a_pct = np.where(m19, df["_2019_BMk3a"].fillna(0.0), 0.0)
    bmk3b_pct = np.where(m19, df["_2019_BMk3b"].fillna(0.0), 0.0)
    df["k3hd"] = np.where(df["k3hd_raw"].notna(), df["k3hd_raw"] + bmk3a_pct + bmk3b_pct, np.nan)

    pct_fa_cols = ["k5a", "k5i", "k5bc", "k5e", "k5f", "k5hdj"]
    val_fa_cols = ["k5a1", "k5i1", "k5bc1", "k5e1", "k5f1", "k5hdj1"]
    pct_all_na = df[pct_fa_cols].isna().all(axis=1)
    val_fa_sum = df[val_fa_cols].sum(axis=1, min_count=1)
    mask_recover_euro = (df["k4"] == 1) & pct_all_na & (val_fa_sum > 0)
    df["fa_recovered_from_euro"] = mask_recover_euro.astype(int)

    for p_col, v_col in zip(pct_fa_cols, val_fa_cols):
        df.loc[mask_recover_euro, p_col] = (
            df.loc[mask_recover_euro, v_col].fillna(0.0) / val_fa_sum[mask_recover_euro] * 100.0
        )

    rec_2019 = int(df.loc[m19, "fa_recovered_from_euro"].sum())
    rec_2024 = int(df.loc[m24, "fa_recovered_from_euro"].sum())
    print(f"[QUY TẮC 3] Đã khôi phục tỷ trọng % TSCĐ từ giá trị Euro cho {rec_2024} DN năm 2024 và {rec_2019} DN năm 2019.")

    wc_cols = ["k3a", "k3bc", "k3e", "k3f", "k3hd"]
    df["wc_complete_flag"] = df[wc_cols].notna().all(axis=1).astype(int)
    df["wc_sum"] = df[wc_cols].sum(axis=1, min_count=1)
    df["fa_complete_flag"] = ((df["k4"] == 1) & df[pct_fa_cols].notna().all(axis=1)).astype(int)
    df["fa_sum"] = np.where(df["k4"] == 1, df[pct_fa_cols].sum(axis=1, min_count=1), np.nan)

    # Quy tắc 4: Quy mô (wk14 -> firm_size), Ngành (sector_2024, sector_pooled), Vùng (region_2024, region_nuts1)
    temp_workers_adj = np.where((df["l6"] > 0) & df["l8"].notna(), df["l6"] * (df["l8"] / 12.0), 0.0)
    df["wk14"] = np.where(df["l1"].notna(), df["l1"] + temp_workers_adj, np.nan)
    df["wk14_fallback_l1_flag"] = (df["l1"].notna() & (df["l6"].isna() | ((df["l6"] > 0) & df["l8"].isna()))).astype(int)

    df["firm_size_code"] = np.select(
        [df["wk14"] < 20, (df["wk14"] >= 20) & (df["wk14"] < 100), df["wk14"] >= 100],
        [1, 2, 3],
        default=np.nan,
    )
    df["firm_size"] = df["firm_size_code"].map({1.0: "Small (<20)", 2.0: "Medium (20-99)", 3.0: "Large (100+)"})

    sector_2024_map = {
        1.0: "Food", 2.0: "Garments", 3.0: "Machinery & Equipment", 4.0: "Other Manufacturing",
        5.0: "Construction", 6.0: "Retail", 7.0: "Hotels", 8.0: "Other Services",
    }
    region_2024_map = {
        1.0: "Lombardia", 2.0: "Veneto, Trentino e Friuli V.G.", 3.0: "Piemonte, Valle d'Aosta e Liguria",
        4.0: "Emilia Romagna", 5.0: "Toscana", 6.0: "Marche, Umbria, Abruzzo",
        7.0: "Lazio", 8.0: "Molise, Puglia", 9.0: "Campania, Basilicata, Calabria", 10.0: "Sardegna, Sicilia",
    }
    df["sector_2024_code"] = np.where(m24, df["_2024_a4a"], np.nan)
    df["sector_2024"] = df["sector_2024_code"].map(sector_2024_map)
    df["isic4_2digit_2024"] = np.where(m24, np.floor(df["_2024_d1a2_v4"] / 100.0), np.nan)
    df["region_2024_code"] = np.where(m24, df["a2"], np.nan)
    df["region_2024"] = df["region_2024_code"].map(region_2024_map)

    nuts1_from_2024 = {
        1.0: "North-West (ITC)", 3.0: "North-West (ITC)", 2.0: "North-East (ITH)", 4.0: "North-East (ITH)",
        5.0: "Center (ITI)", 6.0: "Center (ITI)", 7.0: "Center (ITI)",
        8.0: "South (ITF)", 9.0: "South (ITF)", 10.0: "Islands (ITG)",
    }
    nuts1_from_2019 = {
        1.0: "North-West (ITC)", 2.0: "North-East (ITH)", 3.0: "Center (ITI)",
        4.0: "South (ITF)", 5.0: "Islands (ITG)",
    }
    df["region_nuts1"] = np.where(m24, df["a2"].map(nuts1_from_2024), df["a2"].map(nuts1_from_2019))

    sector_pooled_2024 = {
        1.0: "Food Manufacturing", 2.0: "Other Manufacturing (incl. Garments)",
        3.0: "Machinery & Metal Products", 4.0: "Other Manufacturing (incl. Garments)",
        5.0: "Construction & Services", 6.0: "Retail",
        7.0: "Construction & Services", 8.0: "Construction & Services",
    }
    sector_pooled_2019 = {
        1.0: "Food Manufacturing", 2.0: "Machinery & Metal Products", 3.0: "Machinery & Metal Products",
        4.0: "Other Manufacturing (incl. Garments)", 5.0: "Retail", 6.0: "Construction & Services",
    }
    df["sector_pooled"] = np.where(
        m24,
        np.where(
            df["isic4_2digit_2024"] == 25.0,
            "Machinery & Metal Products",
            df["_2024_a4a"].map(sector_pooled_2024),
        ),
        df["_2019_a4a_p"].map(sector_pooled_2019),
    )

    # Quy tắc 5: Bộ chỉ tiêu Finance đầy đủ
    valid_wc = df["wc_complete_flag"] == 1
    df["fin6_wc_internal"] = np.where(valid_wc, df["k3a"], np.nan)
    df["fin7_wc_banks"] = np.where(valid_wc, df["k3bc"], np.nan)
    df["fin_wc_nonbank"] = np.where(valid_wc, df["k3e"], np.nan)
    df["fin8_wc_supplier"] = np.where(valid_wc, df["k3f"], np.nan)
    df["fin_wc_other"] = np.where(valid_wc, df["k3hd"], np.nan)
    df["fin9_wc_other_combined"] = np.where(valid_wc, df["k3e"] + df["k3hd"], np.nan)
    df["fin19_wc_external"] = np.where(valid_wc, 100.0 - df["k3a"], np.nan)
    df["fin13_use_bank_wc"] = np.where(valid_wc, (df["k3bc"] > 0).astype(float) * 100.0, np.nan)
    df["fin22_use_supplier_wc"] = np.where(valid_wc, (df["k3f"] > 0).astype(float) * 100.0, np.nan)

    valid_fa = (df["k4"] == 1) & (np.isclose(df["fa_sum"], 100.0, atol=1e-4))
    df["fin1_fa_internal"] = np.where(valid_fa, df["k5a"], np.nan)
    df["fin4_fa_equity"] = np.where(valid_fa, df["k5i"], np.nan)
    df["fin2_fa_banks"] = np.where(valid_fa, df["k5bc"], np.nan)
    df["fin_fa_nonbank"] = np.where(valid_fa, df["k5e"], np.nan)
    df["fin3_fa_supplier"] = np.where(valid_fa, df["k5f"], np.nan)
    df["fin_fa_other"] = np.where(valid_fa, df["k5hdj"], np.nan)
    df["fin5_fa_other_combined"] = np.where(valid_fa, df["k5e"] + df["k5hdj"], np.nan)
    df["fin12_use_bank_fa"] = np.where(valid_fa, (df["k5bc"] > 0).astype(float) * 100.0, np.nan)

    df["fin15_checking_acct"] = np.where(df["k6"].isin([1, 2]), (df["k6"] == 1).astype(float), np.nan)
    df["overdraft_facility"] = np.where(df["k7"].isin([1, 2]), (df["k7"] == 1).astype(float), np.nan)
    df["fin11_collateral_req"] = np.where(
        (df["fin14"] == 1) & df["k13"].isin([1, 2]), (df["k13"] == 1).astype(float), np.nan
    )

    df["fin10_collateral_pct_raw"] = np.where(
        (df["fin11_collateral_req"] == 1) & (df["k11"] > 0) & df["k15a"].notna(),
        (df["k15a"] / df["k11"]) * 100.0,
        np.nan,
    )
    df["fin10_collateral_pct"] = np.where(df["idstd"] == 659137, np.nan, df["fin10_collateral_pct_raw"])

    df["audited"] = np.where(df["k21"].isin([1, 2]), (df["k21"] == 1).astype(float), np.nan)
    df["fin16_obstacle_major"] = np.where(df["k30"].notna(), df["k30"].isin([3, 4]).astype(float), np.nan)
    df["obst1_biggest_finance"] = np.where(df["m1a"].notna(), (df["m1a"] == 1).astype(float), np.nan)
    df["perf4_buy_fixed_assets"] = np.where(df["k4"].isin([1, 2]), (df["k4"] == 1).astype(float), np.nan)
    df["epay_received_pct_2024"] = np.where(m24, df["_2024_k33"], np.nan)
    df["epay_made_pct_2024"] = np.where(m24, df["_2024_k38"], np.nan)

    df["fin20_no_need_loan"] = np.where(
        df["k16_clean"].notna() & ((df["k16_clean"] == 1) | df["k17"].notna()),
        ((df["k16_clean"] == 0) & (df["k17"] == 1)).astype(float),
        np.nan,
    )
    df["fin21_loan_rejected"] = np.where(
        (df["k16_clean"] == 1) & df["k20a1"].isin([1, 2, 3]), (df["k20a1"] == 3).astype(float), np.nan
    )

    # Quy tắc 6: Phân loại Hạn chế tín dụng chuẩn Islam & Rodriguez Meza (2023)
    k5i_f0 = df["k5i"].fillna(0.0)
    has_wc_info = df["k3a"].notna()
    has_fa_info = (df["k4"] == 2) | ((df["k4"] == 1) & df["k5a"].notna())
    has_full_ext_info = has_wc_info & has_fa_info

    ext_fin_active = ((df["k3a"] < 100.0) | ((df["k4"] == 1) & ((df["k5a"] + k5i_f0) < 100.0))) & has_full_ext_info
    ext_fin_none = (
        (df["k3a"] == 100.0) & ((df["k4"] == 2) | ((df["k4"] == 1) & ((df["k5a"] + k5i_f0) >= 100.0))) & has_full_ext_info
    )

    cond_cu = ((df["k16_clean"] == 1) & (df["k20a1"] == 1)) | ((df["k16_clean"] == 0) & (df["k17"] == 1))
    cond_discouraged_or_rejected = ((df["k16_clean"] == 0) & df["k17"].isin([2, 3, 4, 5, 6, 7])) | (
        (df["k16_clean"] == 1) & (df["k20a1"] == 3)
    )
    cond_pcc = ((df["k16_clean"] == 1) & (df["k20a1"] == 2)) | (cond_discouraged_or_rejected & ext_fin_active)
    cond_fcc = cond_discouraged_or_rejected & ext_fin_none
    valid_cc = cond_cu | cond_pcc | cond_fcc

    df["CU"] = np.where(valid_cc, cond_cu.astype(float), np.nan)
    df["PCC"] = np.where(valid_cc, cond_pcc.astype(float), np.nan)
    df["FCC"] = np.where(valid_cc, cond_fcc.astype(float), np.nan)
    df["fin25"] = df["CU"]
    df["fin24"] = df["PCC"]
    df["fin23"] = df["FCC"]
    df["credit_constrained"] = np.where(valid_cc, ((df["PCC"] == 1.0) | (df["FCC"] == 1.0)).astype(float), np.nan)
    df["cc_category"] = np.select(
        [df["CU"] == 1.0, df["PCC"] == 1.0, df["FCC"] == 1.0],
        ["CU (Unconstrained)", "PCC (Partially Constrained)", "FCC (Fully Constrained)"],
        default=None,
    )

    # Quy tắc 7: Biến kiểm soát chuẩn
    both_exp_na = df["d3b"].isna() & df["d3c"].isna()
    df["exporter"] = np.where(
        df["d3c"].notna(),
        (df["d3c"] >= 10.0).astype(float),
        np.where(~both_exp_na & (df["d3b"] == 100.0), 0.0, np.nan),
    )
    df["exporter_total10"] = np.where(
        both_exp_na, np.nan, ((df["d3b"].fillna(0.0) + df["d3c"].fillna(0.0)) >= 10.0).astype(float)
    )
    df["foreign_owned"] = np.where(df["b2b"].notna(), (df["b2b"] >= 10.0).astype(float), np.nan)

    ref_fy = df["a20y"].fillna(df["year"])
    df["firm_age"] = np.where(df["b5"].notna(), ref_fy - df["b5"], np.nan)
    df.loc[df["firm_age"] < 0, "firm_age"] = np.nan
    df["log_age"] = np.where(df["firm_age"].notna(), np.log(df["firm_age"] + 1.0), np.nan)
    df["log_emp"] = np.where((df["l1"] > 0), np.log(df["l1"]), np.nan)
    df["female_manager"] = np.where(df["b7a"].isin([1, 2]), (df["b7a"] == 1).astype(float), np.nan)

    # Quy tắc 8: Biến hiệu quả hoạt động (Performance - Y) & Winsorization (1%-99%)
    valid_emp_gr = (df["l1"] > 0) & (df["l2"] > 0)
    df["emp_growth_perf2"] = np.where(
        valid_emp_gr, (1.0 / 3.0) * (df["l1"] - df["l2"]) / ((df["l1"] + df["l2"]) / 2.0) * 100.0, np.nan
    )

    valid_sales_gr = (df["d2"] > 0) & (df["n3"] > 0)
    df["sales_growth"] = np.where(
        valid_sales_gr, (1.0 / 3.0) * (df["d2"] - df["n3"]) / ((df["d2"] + df["n3"]) / 2.0) * 100.0, np.nan
    )

    valid_lp_gr = valid_emp_gr & valid_sales_gr
    lp_now = np.where(df["d2"].notna() & (df["l1"] > 0), df["d2"] / df["l1"], np.nan)
    lp_3ago = np.where(df["n3"].notna() & (df["l2"] > 0), df["n3"] / df["l2"], np.nan)
    df["labor_productivity"] = lp_now
    df["lp_growth"] = np.where(
        valid_lp_gr & ((lp_now + lp_3ago) > 0),
        (1.0 / 3.0) * (lp_now - lp_3ago) / ((lp_now + lp_3ago) / 2.0) * 100.0,
        np.nan,
    )
    df["ln_lp"] = np.where(lp_now > 0, np.log(lp_now), np.nan)
    df["ln_sales"] = np.where(df["d2"] > 0, np.log(df["d2"]), np.nan)

    for col in ["emp_growth_perf2", "sales_growth", "lp_growth", "ln_lp"]:
        w_col = f"{col}_wins"
        df[w_col] = np.nan
        for yr_mask in [m19, m24]:
            df.loc[yr_mask, w_col] = winsorize_series(df.loc[yr_mask, col], limits=(0.01, 0.01))

    # Kiểm định chất lượng tự động (Assertions a -> e)
    input_check_cols = [
        "l1", "l2", "l6", "l8", "d2", "n3", "d3a", "d3b", "d3c", "b2a", "b2b", "b2c", "b5", "b7", "b7a",
        "k3a", "k3bc", "k3e", "k3f", "k3hd", "k4", "k5a", "k5i", "k5bc", "k5e", "k5f", "k5hdj",
        "k6", "k7", "fin14", "k11", "k13", "k15a", "k16_clean", "k17", "k20a1", "k21", "k30",
        "_2024_k33", "_2024_k38", "firm_age", "wk14",
    ]
    assert sum(int((df[c].dropna() < 0).sum()) for c in input_check_cols) == 0, "Lỗi Assert (a): Tồn tại giá trị âm!"
    print("[PASS Assert (a)] 0 giá trị âm ở tất cả các biến đầu vào định lượng và phân loại.")

    cc_valid_df = df.dropna(subset=["CU", "PCC", "FCC"])
    assert ((cc_valid_df["CU"] + cc_valid_df["PCC"] + cc_valid_df["FCC"]) == 1.0).all(), "Lỗi Assert (b)!"
    assert ((cc_valid_df["CU"] * cc_valid_df["PCC"]) == 0).all()
    assert ((cc_valid_df["CU"] * cc_valid_df["FCC"]) == 0).all()
    assert ((cc_valid_df["PCC"] * cc_valid_df["FCC"]) == 0).all()
    print(f"[PASS Assert (b)] CU + PCC + FCC == 1 tuyệt đối (2024: N = {(cc_valid_df['year']==2024).sum()}/1216; "
          f"2019: N = {(cc_valid_df['year']==2019).sum()}/760).")

    wc_24_valid = df.loc[m24 & (df["wc_complete_flag"] == 1), "wc_sum"]
    wc_19_valid = df.loc[m19 & (df["wc_complete_flag"] == 1), "wc_sum"]
    fa_24_complete = df.loc[m24 & (df["fa_complete_flag"] == 1), "fa_sum"]
    fa_19_complete = df.loc[m19 & (df["fa_complete_flag"] == 1), "fa_sum"]
    assert np.isclose(wc_24_valid, 100.0, atol=1e-4).all()
    assert np.isclose(wc_19_valid, 100.0, atol=1e-4).all()
    assert np.isclose(fa_24_complete, 100.0, atol=1e-4).all()
    assert np.isclose(fa_19_complete, 100.0, atol=1e-4).all()
    print(f"[PASS Assert (c)] Tổng tỷ trọng VLĐ (2024: {len(wc_24_valid)}/1216; 2019: {len(wc_19_valid)}/760) "
          f"và TSCĐ (2024: {len(fa_24_complete)}/661; 2019: {len(fa_19_complete)}/98) khớp 100.0%.")

    n_size_2024 = int(df.loc[m24, "firm_size"].notna().sum())
    assert n_size_2024 == 1216, "Lỗi Assert (d)!"
    print(f"[PASS Assert (d)] firm_size năm 2024 đạt đủ {n_size_2024}/1,216 DN (0 missing): "
          f"{df.loc[m24, 'firm_size'].value_counts().to_dict()}")

    # Lưu dữ liệu sạch và bảng kiểm kê N (Assert e)
    summary_vars = [
        ("wmedian", "Trọng số mẫu (wmedian)"),
        ("wk14", "Quy mô lao động chuẩn WBES (wk14)"),
        ("firm_size", "Nhóm quy mô DN (Small/Medium/Large)"),
        ("sector_2024", "Ngành khảo sát 2024 (8 ngành _2024_a4a)"),
        ("region_2024", "Vùng khảo sát 2024 (10 vùng a2)"),
        ("region_nuts1", "Đại vùng NUTS1 (5 vùng chung 2019-2024)"),
        ("fin6_wc_internal", "Vốn lưu động: Nguồn nội bộ / LN giữ lại (k3a, %)"),
        ("fin7_wc_banks", "Vốn lưu động: Vay ngân hàng (k3bc, %)"),
        ("fin_wc_nonbank", "Vốn lưu động: Tổ chức tài chính phi NH (k3e, %)"),
        ("fin8_wc_supplier", "Vốn lưu động: Tín dụng nhà cung cấp/khách hàng (k3f, %)"),
        ("fin_wc_other", "Vốn lưu động: Nguồn khác (k3hd, %)"),
        ("fin19_wc_external", "Vốn lưu động: Tổng nguồn vốn bên ngoài (fin19, %)"),
        ("perf4_buy_fixed_assets", "Tỷ lệ DN có mua sắm TSCĐ (k4 / perf4)"),
        ("fin1_fa_internal", "Đầu tư TSCĐ: Nguồn nội bộ (k5a, % trên DN có k4=1)"),
        ("fin4_fa_equity", "Đầu tư TSCĐ: Phát hành vốn chủ sở hữu mới (k5i, %)"),
        ("fin2_fa_banks", "Đầu tư TSCĐ: Vay ngân hàng (k5bc, %)"),
        ("fin_fa_nonbank", "Đầu tư TSCĐ: Tổ chức tài chính phi NH (k5e, %)"),
        ("fin3_fa_supplier", "Đầu tư TSCĐ: Tín dụng nhà cung cấp/khách hàng (k5f, %)"),
        ("fin_fa_other", "Đầu tư TSCĐ: Nguồn khác (k5hdj, %)"),
        ("fin15_checking_acct", "Có tài khoản thanh toán/tiết kiệm (k6 / fin15)"),
        ("overdraft_facility", "Có hạn mức thấu chi (k7)"),
        ("fin14", "Có khoản vay hoặc hạn mức tín dụng (k8 / _2024_k82 / fin14)"),
        ("fin11_collateral_req", "Khoản vay có yêu cầu TSĐB (k13 / fin11, trên DN có vay)"),
        ("fin10_collateral_pct", "Giá trị TSĐB / Giá trị khoản vay (k15a/k11 / fin10, %)"),
        ("k16_clean", "Có nộp đơn xin vay vốn mới (k16 / _2024_k162)"),
        ("fin20_no_need_loan", "Không xin vay vì đủ vốn / không có nhu cầu (fin20)"),
        ("fin21_loan_rejected", "Đơn xin vay gần nhất bị từ chối (fin21)"),
        ("audited", "BCTC được kiểm toán độc lập (k21 / t2)"),
        ("fin16_obstacle_major", "Tiếp cận tài chính là rào cản lớn/rất nghiêm trọng (k30>=3 / fin16)"),
        ("epay_received_pct_2024", "Tỷ lệ doanh thu nhận qua thanh toán điện tử (_2024_k33, %)"),
        ("epay_made_pct_2024", "Tỷ lệ chi trả thực hiện qua thanh toán điện tử (_2024_k38, %)"),
        ("CU", "Không bị hạn chế tín dụng (CU / fin25)"),
        ("PCC", "Bị hạn chế tín dụng một phần (PCC / fin24)"),
        ("FCC", "Bị hạn chế tín dụng hoàn toàn (FCC / fin23)"),
        ("credit_constrained", "Biến gộp Bị hạn chế tín dụng (PCC + FCC vs CU)"),
        ("emp_growth_perf2", "Tăng trưởng lao động hàng năm (emp_growth_perf2, %)"),
        ("sales_growth", "Tăng trưởng doanh thu danh nghĩa hàng năm (sales_growth, %)"),
        ("lp_growth", "Tăng trưởng năng suất lao động danh nghĩa (lp_growth, %)"),
        ("ln_lp", "Logarit năng suất lao động hiện tại ln(d2/l1) (ln_lp)"),
        ("exporter", "Doanh nghiệp xuất khẩu trực tiếp >=10% doanh thu (exporter)"),
        ("foreign_owned", "Doanh nghiệp có vốn nước ngoài >=10% (foreign_owned)"),
        ("firm_age", "Tuổi doanh nghiệp (firm_age = a20y - b5)"),
        ("female_manager", "Giám đốc điều hành cao nhất là Nữ (female_manager)"),
    ]
    summary_rows = []
    for var_name, desc in summary_vars:
        n19 = int(df.loc[m19, var_name].notna().sum())
        n24 = int(df.loc[m24, var_name].notna().sum())
        summary_rows.append({
            "Variable": var_name,
            "Description": desc,
            "N_2019 (Total=760)": n19,
            "Valid_%_2019": round(n19 / m19.sum() * 100.0, 1),
            "N_2024 (Total=1216)": n24,
            "Valid_%_2024": round(n24 / m24.sum() * 100.0, 1),
        })
    os.makedirs(os.path.join(base_dir, "data"), exist_ok=True)
    os.makedirs(os.path.join(base_dir, "outputs", "tables"), exist_ok=True)
    summary_csv_path = os.path.join(base_dir, "outputs", "tables", "phase1_valid_observations_summary.csv")
    pd.DataFrame(summary_rows).to_csv(summary_csv_path, index=False, encoding="utf-8-sig")
    out_csv_path = os.path.join(base_dir, "data", "italy_clean.csv")
    df.to_csv(out_csv_path, index=False, encoding="utf-8-sig")
    print(f"[PASS Assert (e)] Đã lưu dữ liệu sạch ({out_csv_path}) và bảng kiểm kê N ({summary_csv_path}).")
    return df


# =========================================================================================
# PHASE 2: PHÂN TÍCH MÔ TẢ & TRỰC QUAN HÓA CHO YÊU CẦU 1
# =========================================================================================

def run_phase2_eda_and_figures(df: pd.DataFrame, base_dir: str):
    print("\n" + "=" * 85)
    print("PHASE 2: PHÂN TÍCH MÔ TẢ & TRỰC QUAN HÓA CHO YÊU CẦU 1 (5 BẢNG & 5 BIỂU ĐỒ 300 DPI)")
    print("=" * 85)

    out_tables = os.path.join(base_dir, "outputs", "tables")
    out_figures = os.path.join(base_dir, "outputs", "figures")
    os.makedirs(out_tables, exist_ok=True)
    os.makedirs(out_figures, exist_ok=True)

    m24 = df["year"] == 2024
    m19 = df["year"] == 2019
    df24 = df.loc[m24].copy()
    df19 = df.loc[m19].copy()

    # --- BẢNG 1: CƠ CẤU VỐN LƯU ĐỘNG & ĐẦU TƯ TSCĐ ---
    items_t1 = [
        ("Vốn lưu động (Working Capital)", "fin6_wc_internal", "1.1. Nguồn vốn nội bộ / Lợi nhuận giữ lại (k3a, %)", 1.0),
        ("Vốn lưu động (Working Capital)", "fin7_wc_banks", "1.2. Vay ngân hàng thương mại / nhà nước (k3bc, %)", 1.0),
        ("Vốn lưu động (Working Capital)", "fin8_wc_supplier", "1.3. Tín dụng nhà cung cấp & khách hàng ứng trước (k3f, %)", 1.0),
        ("Vốn lưu động (Working Capital)", "fin_wc_nonbank", "1.4. Tổ chức tài chính phi ngân hàng (k3e, %)", 1.0),
        ("Vốn lưu động (Working Capital)", "fin_wc_other", "1.5. Nguồn khác: bạn bè, người thân, trái phiếu, trợ cấp (k3hd, %)", 1.0),
        ("Vốn lưu động (Working Capital)", "fin19_wc_external", "1.6. Tổng tỷ trọng Vốn lưu động từ bên ngoài (fin19 = 100 - k3a, %)", 1.0),
        ("Vốn lưu động (Working Capital)", "fin13_use_bank_wc", "1.7. Tỷ lệ DN có sử dụng vốn vay ngân hàng cho VLĐ (fin13, %)", 1.0),
        ("Vốn lưu động (Working Capital)", "fin22_use_supplier_wc", "1.8. Tỷ lệ DN có sử dụng tín dụng thương mại cho VLĐ (fin22, %)", 1.0),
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
    rows_t1 = []
    for group, col, label, scale in items_t1:
        st24 = compute_metric_stats(df24, col, scale=scale)
        st19 = compute_metric_stats(df19, col, scale=scale)
        rows_t1.append({
            "Group": group, "Variable": col, "Indicator_Label": label,
            "N_2024": st24["N"], "Weighted_2024": round(st24["Weighted_Mean"], 2),
            "Unweighted_2024": round(st24["Unweighted_Mean"], 2), "SD_Unweighted_2024": round(st24["Unweighted_SD"], 2),
            "N_2019": st19["N"], "Weighted_2019": round(st19["Weighted_Mean"], 2),
            "Unweighted_2019": round(st19["Unweighted_Mean"], 2),
            "Diff_Weighted_24_vs_19_pp": round(st24["Weighted_Mean"] - st19["Weighted_Mean"], 2),
            "Diff_Unweighted_24_vs_19_pp": round(st24["Unweighted_Mean"] - st19["Unweighted_Mean"], 2),
        })
    pd.DataFrame(rows_t1).to_csv(os.path.join(out_tables, "table1_capital_structure_2019_2024.csv"), index=False, encoding="utf-8-sig")

    # --- BẢNG 2 & 2B: ĐẶC ĐIỂM GIAO DỊCH TÀI CHÍNH & PHÂN BỔ HẠN CHẾ TÍN DỤNG ---
    items_t2 = [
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
    rows_t2 = []
    for group, col, label, scale in items_t2:
        st24 = compute_metric_stats(df24, col, scale=scale)
        st19 = compute_metric_stats(df19, col, scale=scale)
        diff_w = st24["Weighted_Mean"] - st19["Weighted_Mean"] if pd.notna(st19["Weighted_Mean"]) else np.nan
        diff_u = st24["Unweighted_Mean"] - st19["Unweighted_Mean"] if pd.notna(st19["Unweighted_Mean"]) else np.nan
        rows_t2.append({
            "Category": group, "Variable": col, "Indicator_Label": label,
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
    pd.DataFrame(rows_t2).to_csv(os.path.join(out_tables, "table2_financial_transactions_and_cc_2019_2024.csv"), index=False, encoding="utf-8-sig")

    # --- BẢNG 2B: CHI TIẾT LOẠI HÌNH TÍN DỤNG (_2024_k82), KẾT QUẢ XIN VAY (k20a1), LÝ DO KHÔNG VAY (k17) & E-PAYMENT ---
    sub_rows = []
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

    k20_labels = {
        1.0: "Được phê duyệt toàn bộ (Approved in full)",
        2.0: "Được phê duyệt một phần (Approved in part)",
        3.0: "Bị từ chối thẳng (Rejected)",
    }
    s_k20_24 = df24[(df24["k16_clean"] == 1) & df24["k20a1"].isin([1.0, 2.0, 3.0])]
    for code, lbl in k20_labels.items():
        ind = (s_k20_24["k20a1"] == code).astype(float) * 100.0
        sub_rows.append({
            "Dimension": "Kết quả đơn xin vay mới năm 2024 (k20a1 trên k16=1)",
            "Code": int(code),
            "Label": lbl,
            "N_Total_Valid": len(s_k20_24),
            "Count": int((s_k20_24["k20a1"] == code).sum()),
            "Weighted_%": round(weighted_mean(ind, s_k20_24["wmedian"]), 2),
            "Unweighted_%": round(float(ind.mean()), 2),
        })

    k17_labels = {
        1.0: "Không có nhu cầu vay - Đã đủ vốn (No need for a loan)",
        2.0: "Thủ tục hồ sơ phức tạp (Complex application procedures)",
        3.0: "Lãi suất không thuận lợi / quá cao (Unfavorable interest rates)",
        4.0: "Yêu cầu tài sản đảm bảo quá cao (Collateral requirements too high)",
        5.0: "Quy mô khoản vay và kỳ hạn không đủ (Size and maturity insufficient)",
        6.0: "Cho rằng đơn vay sẽ không được duyệt (Did not think it would be approved)",
        7.0: "Lý do khác (Other reasons)",
    }
    for yr_val, df_yr, dim_k17 in [
        (2024, df24, "Lý do không xin vay mới năm 2024 (k17)"),
        (2019, df19, "Lý do không xin vay mới năm 2019 (k17)"),
    ]:
        s_k17 = df_yr.dropna(subset=["k17"])
        for code, lbl in k17_labels.items():
            ind = (s_k17["k17"] == code).astype(float) * 100.0
            sub_rows.append({
                "Dimension": dim_k17,
                "Code": int(code),
                "Label": lbl,
                "N_Total_Valid": len(s_k17),
                "Count": int((s_k17["k17"] == code).sum()),
                "Weighted_%": round(weighted_mean(ind, s_k17["wmedian"]), 2),
                "Unweighted_%": round(float(ind.mean()), 2),
            })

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
    pd.DataFrame(sub_rows).to_csv(os.path.join(out_tables, "table2b_detailed_credit_and_epayments_2024.csv"), index=False, encoding="utf-8-sig")

    # --- BẢNG A.1: PHÂN RÃ CHI TIẾT MA TRẬN HẠN CHẾ TÍN DỤNG (ISLAM & RODRIGUEZ MEZA, 2023) CHO 2024 & 2019 ---
    cc_break_rows = []
    cc_branch_defs = [
        ("Row1_CU_ApprovedFull", "1. Có nộp đơn xin vay (k16_clean = 1)", "Được phê duyệt toàn bộ (k20a1 = 1)",
         "Không yêu cầu xét (Đã tiếp cận tín dụng đầy đủ)", "CU — Không bị hạn chế (fin25)"),
        ("Row2_CU_NoNeed", "2. Không nộp đơn vay (k16_clean = 0)", "Không cần vay — Đã đủ vốn (k17 = 1)",
         "Không yêu cầu xét (Đủ nguồn vốn nội bộ)", "CU — Không bị hạn chế (fin25)"),
        ("Row3_PCC_ApprovedPart", "3. Có nộp đơn xin vay (k16_clean = 1)", "Chỉ được phê duyệt một phần (k20a1 = 2)",
         "Không yêu cầu xét (Bị hạn chế định lượng một phần)", "PCC — Hạn chế một phần (fin24)"),
        ("Row4_PCC_DiscouragedOrRejected_WithExt", "4. Có nộp đơn (k16=1) hoặc Không nộp (k16=0)",
         "Bị từ chối (k20a1=3) HOẶC Nản lòng do rào cản (k17 in 2..7)",
         "CÓ sử dụng nguồn tài chính bên ngoài (ngoài vốn CSH k5i)", "PCC — Hạn chế một phần (fin24)"),
        ("Row5_FCC_DiscouragedOrRejected_NoExt", "5. Có nộp đơn (k16=1) hoặc Không nộp (k16=0)",
         "Bị từ chối (k20a1=3) HOẶC Nản lòng do rào cản (k17 in 2..7)",
         "KHÔNG có bất kỳ nguồn tài chính bên ngoài nào (k3a=100 & k5a+k5i=100)", "FCC — Hạn chế hoàn toàn (fin23)"),
    ]
    dc24 = df24.dropna(subset=["CU", "PCC", "FCC"]).copy()
    dc19 = df19.dropna(subset=["CU", "PCC", "FCC"]).copy()

    def get_branch_masks(dc):
        m1 = (dc["k16_clean"] == 1) & (dc["k20a1"] == 1)
        m2 = (dc["k16_clean"] == 0) & (dc["k17"] == 1)
        m3 = (dc["k16_clean"] == 1) & (dc["k20a1"] == 2)
        m4 = (dc["PCC"] == 1) & (~m3)
        m5 = (dc["FCC"] == 1)
        return [m1, m2, m3, m4, m5]

    masks24 = get_branch_masks(dc24)
    masks19 = get_branch_masks(dc19)

    for (b_id, col1, col2, col3, col4), bm24, bm19 in zip(cc_branch_defs, masks24, masks19):
        n24_b = int(bm24.sum())
        unw24_b = round(float(bm24.mean() * 100.0), 2)
        w24_b = round(weighted_mean(bm24.astype(float) * 100.0, dc24["wmedian"]), 2)
        n19_b = int(bm19.sum())
        unw19_b = round(float(bm19.mean() * 100.0), 2)
        w19_b = round(weighted_mean(bm19.astype(float) * 100.0, dc19["wmedian"]), 2)
        cc_break_rows.append({
            "Branch_ID": b_id,
            "Loan_Application_Behavior": col1,
            "Outcome_or_NonApp_Reason": col2,
            "External_Finance_Condition": col3,
            "WBES_Category": col4,
            "N_2024": n24_b,
            "Unweighted_2024_%": unw24_b,
            "Weighted_2024_%": w24_b,
            "N_2019": n19_b,
            "Unweighted_2019_%": unw19_b,
            "Weighted_2019_%": w19_b,
        })
    miss24 = len(df24) - len(dc24)
    miss19 = len(df19) - len(dc19)
    cc_break_rows.append({
        "Branch_ID": "Row6_Excluded_Missing",
        "Loan_Application_Behavior": "6. Hồ sơ loại trừ (Excluded / Missing)",
        "Outcome_or_NonApp_Reason": "Đơn đang chờ duyệt (-6), tự rút đơn (4), hoặc trả lời -9",
        "External_Finance_Condition": "Thiếu thông tin phân loại (Gán = NaN theo đúng chuẩn WBES)",
        "WBES_Category": "Loại khỏi mẫu CC (Missing)",
        "N_2024": miss24,
        "Unweighted_2024_%": round(miss24 / len(df24) * 100.0, 2),
        "Weighted_2024_%": np.nan,
        "N_2019": miss19,
        "Unweighted_2019_%": round(miss19 / len(df19) * 100.0, 2),
        "Weighted_2019_%": np.nan,
    })
    pd.DataFrame(cc_break_rows).to_csv(os.path.join(out_tables, "tableA1_cc_breakdown_2019_2024.csv"), index=False, encoding="utf-8-sig")

    # --- BẢNG 3: PHÂN TỔ THEO QUY MÔ, 8 NGÀNH VÀ 10 VÙNG (MẪU 2024) ---
    subgroup_defs = [
        ("Toàn mẫu Ý 2024 (All Firms)", [("All Firms (2024)", df24)]),
        ("Quy mô doanh nghiệp (Firm Size - wk14)", [
            ("Small (<20)", df24[df24["firm_size"] == "Small (<20)"]),
            ("Medium (20-99)", df24[df24["firm_size"] == "Medium (20-99)"]),
            ("Large (100+)", df24[df24["firm_size"] == "Large (100+)"]),
        ]),
        ("Ngành kinh tế (8 Sectors - _2024_a4a)", [
            (sec, df24[df24["sector_2024"] == sec])
            for sec in ["Food", "Garments", "Machinery & Equipment", "Other Manufacturing", "Construction", "Retail", "Hotels", "Other Services"]
        ]),
        ("Vùng lãnh thổ (10 Regions - a2)", [
            (reg, df24[df24["region_2024"] == reg])
            for reg in ["Lombardia", "Veneto, Trentino e Friuli V.G.", "Piemonte, Valle d'Aosta e Liguria", "Emilia Romagna",
                        "Toscana", "Marche, Umbria, Abruzzo", "Lazio", "Molise, Puglia", "Campania, Basilicata, Calabria", "Sardegna, Sicilia"]
        ]),
        ("Đại vùng NUTS1 (5 Macro-Regions)", [
            (n1, df24[df24["region_nuts1"] == n1])
            for n1 in ["North-West (ITC)", "North-East (ITH)", "Center (ITI)", "South (ITF)", "Islands (ITG)"]
        ]),
    ]
    rows_t3 = []
    for dim_label, groups in subgroup_defs:
        for grp_name, sub in groups:
            w = sub["wmedian"]
            rows_t3.append({
                "Dimension": dim_label, "Subgroup": grp_name, "N_Firms": len(sub),
                "Weight_Share_%": round(float(w.sum() / df24["wmedian"].sum() * 100.0), 2),
                "WC_Internal_W%": round(weighted_mean(sub["fin6_wc_internal"], w), 2),
                "WC_Banks_W%": round(weighted_mean(sub["fin7_wc_banks"], w), 2),
                "WC_Supplier_W%": round(weighted_mean(sub["fin8_wc_supplier"], w), 2),
                "WC_External_fin19_W%": round(weighted_mean(sub["fin19_wc_external"], w), 2),
                "WC_Internal_Unw%": round(float(sub["fin6_wc_internal"].mean()), 2),
                "WC_Banks_Unw%": round(float(sub["fin7_wc_banks"].mean()), 2),
                "Buy_FixedAssets_k4_W%": round(weighted_mean(sub["perf4_buy_fixed_assets"] * 100.0, w), 2),
                "Buy_FixedAssets_k4_Unw%": round(float(sub["perf4_buy_fixed_assets"].mean() * 100.0), 2),
                "FA_Internal_W%": round(weighted_mean(sub["fin1_fa_internal"], w), 2),
                "FA_Banks_W%": round(weighted_mean(sub["fin2_fa_banks"], w), 2),
                "FA_Supplier_W%": round(weighted_mean(sub["fin3_fa_supplier"], w), 2),
                "Has_Loan_CreditLine_fin14_W%": round(weighted_mean(sub["fin14"] * 100.0, w), 2),
                "Has_Loan_CreditLine_fin14_Unw%": round(float(sub["fin14"].mean() * 100.0), 2),
                "Overdraft_k7_W%": round(weighted_mean(sub["overdraft_facility"] * 100.0, w), 2),
                "Audited_k21_W%": round(weighted_mean(sub["audited"] * 100.0, w), 2),
                "Finance_Major_Obstacle_fin16_W%": round(weighted_mean(sub["fin16_obstacle_major"] * 100.0, w), 2),
                "EPay_Received_k33_W%": round(weighted_mean(sub["epay_received_pct_2024"], w), 2),
                "EPay_Made_k38_W%": round(weighted_mean(sub["epay_made_pct_2024"], w), 2),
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
    pd.DataFrame(rows_t3).to_csv(os.path.join(out_tables, "table3_financing_and_cc_by_size_sector_region_2024.csv"), index=False, encoding="utf-8-sig")

    # --- VẼ 5 BIỂU ĐỒ PHASE 2 (300 DPI, PNG & JPG) ---
    # Hình 1: Cấu trúc nguồn vốn (2019 vs 2024 & Theo Quy mô DN 2024)
    fig1, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.8), layout="constrained")
    categories_a = ["Vốn lưu động\n2019 (N=629)", "Vốn lưu động\n2024 (N=1,210)", "Đầu tư TSCĐ\n2019 (N=94)", "Đầu tư TSCĐ\n2024 (N=652)"]
    data_a = {
        "Nguồn vốn nội bộ / LN giữ lại": np.array([
            weighted_mean(df19["fin6_wc_internal"], df19["wmedian"]), weighted_mean(df24["fin6_wc_internal"], df24["wmedian"]),
            weighted_mean(df19["fin1_fa_internal"], df19["wmedian"]), weighted_mean(df24["fin1_fa_internal"], df24["wmedian"]),
        ]),
        "Vay ngân hàng": np.array([
            weighted_mean(df19["fin7_wc_banks"], df19["wmedian"]), weighted_mean(df24["fin7_wc_banks"], df24["wmedian"]),
            weighted_mean(df19["fin2_fa_banks"], df19["wmedian"]), weighted_mean(df24["fin2_fa_banks"], df24["wmedian"]),
        ]),
        "Tín dụng thương mại (NCC/KH)": np.array([
            weighted_mean(df19["fin8_wc_supplier"], df19["wmedian"]), weighted_mean(df24["fin8_wc_supplier"], df24["wmedian"]),
            weighted_mean(df19["fin3_fa_supplier"], df19["wmedian"]), weighted_mean(df24["fin3_fa_supplier"], df24["wmedian"]),
        ]),
        "Vốn CSH mới / Phi NH / Khác": np.array([
            weighted_mean(df19["fin9_wc_other_combined"], df19["wmedian"]), weighted_mean(df24["fin9_wc_other_combined"], df24["wmedian"]),
            weighted_mean(df19["fin4_fa_equity"] + df19["fin5_fa_other_combined"], df19["wmedian"]),
            weighted_mean(df24["fin4_fa_equity"] + df24["fin5_fa_other_combined"], df24["wmedian"]),
        ]),
    }
    colors_a = [PALETTE["internal"], PALETTE["bank"], PALETTE["supplier"], PALETTE["other"]]
    bottom_a = np.zeros(4)
    x_a = np.arange(len(categories_a))
    for (lbl, vals), col in zip(data_a.items(), colors_a):
        bars = ax1.bar(x_a, vals, bottom=bottom_a, width=0.55, label=lbl, color=col, edgecolor="white", linewidth=1.0)
        for i, (b, v) in enumerate(zip(bars, vals)):
            if v >= 4.0:
                ax1.text(b.get_x() + b.get_width() / 2.0, bottom_a[i] + v / 2.0, f"{v:.1f}%", ha="center", va="center", color="white", fontweight="bold", fontsize=9.0)
        bottom_a += vals
    ax1.set_xticks(x_a)
    ax1.set_xticklabels(categories_a, fontweight="bold")
    ax1.set_ylim(0, 108)
    ax1.set_ylabel("Tỷ trọng nguồn vốn tài trợ (%, Weighted)")
    ax1.set_title("A. Cơ cấu nguồn vốn: Xu hướng 2019 vs 2024", pad=10)
    ax1.axvline(1.5, color="#555555", linestyle=":", linewidth=1.2)

    sizes = ["Small (<20)", "Medium (20-99)", "Large (100+)"]
    n_wc_s = int(df24.loc[df24["firm_size"] == "Small (<20)", "fin6_wc_internal"].notna().sum())
    n_wc_m = int(df24.loc[df24["firm_size"] == "Medium (20-99)", "fin6_wc_internal"].notna().sum())
    n_wc_l = int(df24.loc[df24["firm_size"] == "Large (100+)", "fin6_wc_internal"].notna().sum())
    n_fa_s = int(df24.loc[df24["firm_size"] == "Small (<20)", "fin1_fa_internal"].notna().sum())
    n_fa_m = int(df24.loc[df24["firm_size"] == "Medium (20-99)", "fin1_fa_internal"].notna().sum())
    n_fa_l = int(df24.loc[df24["firm_size"] == "Large (100+)", "fin1_fa_internal"].notna().sum())
    categories_b = [
        f"VLĐ: Small\n(N={n_wc_s})", f"VLĐ: Medium\n(N={n_wc_m})", f"VLĐ: Large\n(N={n_wc_l})",
        f"TSCĐ: Small\n(N={n_fa_s})", f"TSCĐ: Medium\n(N={n_fa_m})", f"TSCĐ: Large\n(N={n_fa_l})",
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
                ax2.text(b.get_x() + b.get_width() / 2.0, bottom_b[i] + v / 2.0, f"{v:.1f}%", ha="center", va="center", color="white", fontweight="bold", fontsize=8.5)
        bottom_b += vals
    ax2.set_xticks(x_b)
    ax2.set_xticklabels(categories_b, fontweight="bold", fontsize=8.8)
    ax2.set_ylim(0, 108)
    ax2.set_ylabel("Tỷ trọng nguồn vốn tài trợ (%, Weighted)")
    ax2.set_title("B. Cơ cấu nguồn vốn năm 2024 theo Quy mô DN (wk14)", pad=10)
    ax2.axvline(2.5, color="#555555", linestyle=":", linewidth=1.2)
    handles, labels = ax1.get_legend_handles_labels()
    fig1.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.05), ncol=4, frameon=True)
    fig1.suptitle("Hình 1: Cấu trúc nguồn tài trợ Vốn lưu động và Đầu tư TSCĐ của Doanh nghiệp Ý (2019 vs 2024)", fontsize=13.5, fontweight="bold", y=1.13)
    fig1.text(
        0.01, -0.04,
        "Nguồn: Tính toán từ dữ liệu WBES Italy 2019–2024 (trọng số wmedian riêng từng năm). "
        "Lưu ý: Tỷ trọng TSCĐ tính trên các DN có mua TSCĐ (k4=1, đã khôi phục 20 DN năm 2024 và 7 DN năm 2019 khai theo giá trị Euro); "
        "wk14 lấy dự phòng theo l1 với 39 DN năm 2024 bị khuyết biến lao động thời vụ.",
        fontsize=8.5, style="italic", color="#333333",
    )
    save_figure_dual(fig1, out_figures, "fig1_capital_structure_2019_2024")

    # Hình 2: Đặc điểm giao dịch tài chính
    fig2, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.8), layout="constrained")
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

    metrics_b = [
        ("Có vay/HMTD\n(fin14)", "fin14", 100.0),
        ("Có thấu chi\n(k7)", "overdraft_facility", 100.0),
        ("Mua sắm TSCĐ\n(k4 / perf4)", "perf4_buy_fixed_assets", 100.0),
        ("Kiểm toán BCTC\n(k21)", "audited", 100.0),
        ("Xin vay mới\n(k16)", "k16_clean", 100.0),
        ("Rào cản lớn\n(fin16)", "fin16_obstacle_major", 100.0),
    ]
    size_colors = ["#56B4E9", "#0072B2", "#003366"]
    x_b = np.arange(len(metrics_b))
    bw = 0.25
    for idx, (sz, col_sz) in enumerate(zip(sizes, size_colors)):
        sub = df24[df24["firm_size"] == sz]
        vals_sz = [weighted_mean(sub[m[1]] * m[2], sub["wmedian"]) for m in metrics_b]
        offset = (idx - 1) * bw
        bars = ax2.bar(x_b + offset, vals_sz, width=bw, label=sz, color=col_sz, edgecolor="white")
        for b, v in zip(bars, vals_sz):
            ax2.text(b.get_x() + b.get_width() / 2, v + 1.2, f"{v:.1f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color=col_sz)
    ax2.set_xticks(x_b)
    ax2.set_xticklabels([m[0] for m in metrics_b], fontweight="bold", fontsize=8.6)
    ax2.set_ylim(0, 98)
    ax2.set_ylabel("Tỷ lệ doanh nghiệp (%, Weighted)")
    ax2.set_title("B. Phân hóa giao dịch tài chính theo Quy mô DN (Năm 2024)", pad=10)
    ax2.legend(title="Quy mô DN (wk14)", loc="upper right", frameon=True)
    fig2.suptitle("Hình 2: Đặc điểm Giao dịch Tài chính, Tiếp cận Tín dụng và Kiểm toán của Doanh nghiệp Ý", fontsize=13.5, fontweight="bold", y=1.05)
    fig2.text(
        0.01, -0.04,
        "Nguồn: Tính toán từ dữ liệu WBES Italy 2019–2024. Lưu ý: Chỉ tiêu Giá trị TSĐB/Khoản vay (fin10) năm 2024 đạt Trung bình có trọng số = 88.03% "
        "(Trung vị có trọng số = 70.0%, N=248), giảm so với năm 2019 (Trung bình có trọng số đã loại lỗi id=659137 là 105.25%, Trung vị = 100.0%, N=67).",
        fontsize=8.5, style="italic", color="#333333",
    )
    save_figure_dual(fig2, out_figures, "fig2_financial_transactions_comparison")

    # Hình 3: Phân bổ Hạn chế tín dụng theo Quy mô & 8 Ngành
    fig3, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 6.0), layout="constrained", gridspec_kw={"width_ratios": [1.0, 1.35]})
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
    bot_a = np.zeros(len(lbls_a))
    for name, vals, col in [
        ("CU - Không bị hạn chế (fin25)", cu_a, PALETTE["cu"]),
        ("PCC - Hạn chế một phần (fin24)", pcc_a, PALETTE["pcc"]),
        ("FCC - Hạn chế hoàn toàn (fin23)", fcc_a, PALETTE["fcc"]),
    ]:
        bars = ax1.bar(x_a, vals, bottom=bot_a, width=0.55, label=name, color=col, edgecolor="white", linewidth=1.0)
        for i, (b, v) in enumerate(zip(bars, vals)):
            if v >= 3.2:
                ax1.text(b.get_x() + b.get_width() / 2, bot_a[i] + v / 2, f"{v:.1f}%", ha="center", va="center", color="white", fontweight="bold", fontsize=8.8)
        bot_a += vals
    for i, tot_cc in enumerate(pcc_a + fcc_a):
        ax1.text(x_a[i], 101.5, f"CC: {tot_cc:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=PALETTE["fcc"])
    ax1.set_xticks(x_a)
    ax1.set_xticklabels(lbls_a, fontweight="bold", fontsize=8.8)
    ax1.set_ylim(0, 110)
    ax1.set_ylabel("Tỷ trọng phân bổ (%, Weighted)")
    ax1.set_title("A. Hạn chế tín dụng: 2019 vs 2024 & Theo Quy mô DN", pad=10)
    ax1.axvline(1.5, color="#555555", linestyle=":", linewidth=1.2)

    sectors = ["Food", "Garments", "Machinery & Equipment", "Other Manufacturing", "Construction", "Retail", "Hotels", "Other Services"]
    sec_stats = []
    for sec in sectors:
        sub = df24[df24["sector_2024"] == sec]
        n_cc = int(sub["credit_constrained"].notna().sum())
        pcc_v = weighted_mean(sub["PCC"] * 100.0, sub["wmedian"])
        fcc_v = weighted_mean(sub["FCC"] * 100.0, sub["wmedian"])
        sec_stats.append((f"{sec} (N={n_cc})", pcc_v, fcc_v, pcc_v + fcc_v))
    sec_stats.sort(key=lambda x: x[3])
    lbls_b = [s[0] for s in sec_stats]
    pcc_b = np.array([s[1] for s in sec_stats])
    fcc_b = np.array([s[2] for s in sec_stats])
    tot_b = np.array([s[3] for s in sec_stats])
    y_b = np.arange(len(lbls_b))
    ax2.barh(y_b, pcc_b, height=0.58, label="PCC - Hạn chế một phần (fin24)", color=PALETTE["pcc"], edgecolor="white")
    ax2.barh(y_b, fcc_b, left=pcc_b, height=0.58, label="FCC - Hạn chế hoàn toàn (fin23)", color=PALETTE["fcc"], edgecolor="white")
    for i in range(len(y_b)):
        if pcc_b[i] >= 5.0:
            ax2.text(pcc_b[i] / 2, y_b[i], f"{pcc_b[i]:.1f}%", va="center", ha="center", color="white", fontweight="bold", fontsize=8.3)
        if fcc_b[i] >= 3.5:
            ax2.text(pcc_b[i] + fcc_b[i] / 2, y_b[i], f"{fcc_b[i]:.1f}%", va="center", ha="center", color="white", fontweight="bold", fontsize=8.3)
        ax2.text(
            tot_b[i] + 0.8, y_b[i], f"Tổng: {tot_b[i]:.1f}%", va="center", ha="left", color="#222222", fontweight="bold", fontsize=8.8,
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
    fig3.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.05), ncol=3, frameon=True)
    fig3.suptitle("Hình 3: Phân bổ Tình trạng Hạn chế Tín dụng của Doanh nghiệp Ý theo Quy mô và Ngành (Islam & Rodriguez Meza, 2023)", fontsize=13.2, fontweight="bold", y=1.13)
    fig3.text(0.01, -0.04, "Nguồn: Tính toán từ dữ liệu WBES Italy 2019–2024 (trọng số wmedian). Chú thích: CU = Không hạn chế; PCC = Hạn chế một phần; FCC = Hạn chế hoàn toàn; CC = PCC + FCC.", fontsize=8.5, style="italic", color="#333333")
    save_figure_dual(fig3, out_figures, "fig3_credit_constraints_by_size_and_sector_2024")

    # Hình 4: Phân hóa theo 10 Vùng lãnh thổ năm 2024
    regions = [
        "Lombardia", "Veneto, Trentino e Friuli V.G.", "Piemonte, Valle d'Aosta e Liguria", "Emilia Romagna",
        "Toscana", "Marche, Umbria, Abruzzo", "Lazio", "Molise, Puglia", "Campania, Basilicata, Calabria", "Sardegna, Sicilia",
    ]
    reg_data = []
    for reg in regions:
        sub = df24[df24["region_2024"] == reg]
        w = sub["wmedian"]
        pcc_v = weighted_mean(sub["PCC"] * 100.0, w)
        fcc_v = weighted_mean(sub["FCC"] * 100.0, w)
        reg_data.append({
            "Region": f"{reg} (N={int(sub['credit_constrained'].notna().sum())})",
            "PCC": pcc_v, "FCC": fcc_v, "Total_CC": pcc_v + fcc_v,
            "Ext_WC": weighted_mean(sub["fin19_wc_external"], w),
            "Has_Loan": weighted_mean(sub["fin14"] * 100.0, w),
        })
    reg_df = pd.DataFrame(reg_data).sort_values("Total_CC", ascending=True).reset_index(drop=True)
    fig4, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 5.8), layout="constrained", sharey=True)
    y = np.arange(len(reg_df))
    ax1.barh(y, reg_df["PCC"], height=0.58, color=PALETTE["pcc"], edgecolor="white", label="PCC - Hạn chế một phần")
    ax1.barh(y, reg_df["FCC"], left=reg_df["PCC"], height=0.58, color=PALETTE["fcc"], edgecolor="white", label="FCC - Hạn chế hoàn toàn")
    for i, row in reg_df.iterrows():
        if row["PCC"] >= 4.5:
            ax1.text(row["PCC"] / 2, i, f"{row['PCC']:.1f}%", va="center", ha="center", color="white", fontweight="bold", fontsize=8.2)
        if row["FCC"] >= 3.2:
            ax1.text(row["PCC"] + row["FCC"] / 2, i, f"{row['FCC']:.1f}%", va="center", ha="center", color="white", fontweight="bold", fontsize=8.2)
        ax1.text(
            row["Total_CC"] + 0.8, i, f"{row['Total_CC']:.1f}%", va="center", ha="left", fontweight="bold", fontsize=8.8, color="#222222",
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.85, pad=1.0),
        )
    nat_cc = weighted_mean(df24["credit_constrained"] * 100.0, df24["wmedian"])
    ax1.axvline(nat_cc, color=PALETTE["cu"], linestyle="--", linewidth=1.3, label=f"TB toàn quốc ({nat_cc:.1f}%)")
    ax1.set_yticks(y)
    ax1.set_yticklabels(reg_df["Region"], fontweight="bold", fontsize=9.2)
    ax1.set_xlim(0, 50)
    ax1.set_xlabel("Tỷ lệ DN bị hạn chế tín dụng PCC + FCC (%, Weighted)")
    ax1.set_title("A. Tỷ lệ Hạn chế tín dụng theo 10 Vùng lãnh thổ", pad=10)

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
    fig4.legend(h1 + h2, l1 + l2, loc="upper center", bbox_to_anchor=(0.5, 1.05), ncol=5, frameon=True, fontsize=8.5)
    fig4.suptitle("Hình 4: Phân hóa Không gian Tài chính Doanh nghiệp qua 10 Vùng Lãnh thổ tại Ý (Năm 2024)", fontsize=13.5, fontweight="bold", y=1.13)
    fig4.text(0.01, -0.03, "Nguồn: Tính toán từ dữ liệu WBES Italy 2024 (N = 1,216 DN, trọng số wmedian). Các vùng sắp xếp theo tổng tỷ lệ bị hạn chế tín dụng (PCC + FCC).", fontsize=8.5, style="italic", color="#333333")
    save_figure_dual(fig4, out_figures, "fig4_regional_credit_constraints_and_external_finance_2024")

    # Hình 5: Thanh toán điện tử 2024 & Lý do không xin vay (2019 vs 2024)
    fig5, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 5.8), layout="constrained")
    ep_rows = []
    for sec in sectors:
        sub = df24[df24["sector_2024"] == sec]
        w = sub["wmedian"]
        ep_rows.append({"Sector": sec, "Rec": weighted_mean(sub["epay_received_pct_2024"], w), "Made": weighted_mean(sub["epay_made_pct_2024"], w)})
    ep_df = pd.DataFrame(ep_rows).sort_values("Made", ascending=True).reset_index(drop=True)
    y_a = np.arange(len(ep_df))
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
    fig5.suptitle("Hình 5: Mức độ Thanh toán Điện tử (2024) và Nguyên nhân Doanh nghiệp Không Vay vốn (2019 vs 2024)", fontsize=13.3, fontweight="bold", y=1.05)
    fig5.text(0.01, -0.04, "Nguồn: Tính toán từ dữ liệu WBES Italy 2019–2024 (trọng số wmedian). Lưu ý: Chuyển khoản ngân hàng (Bank transfers) là phương thức e-payment chính chiếm 75.43% khi nhận tiền và 94.26% khi chi trả năm 2024.", fontsize=8.5, style="italic", color="#333333")
    save_figure_dual(fig5, out_figures, "fig5_digital_payments_and_non_application_reasons")


# =========================================================================================
# PHASE 3: MÔ HÌNH HỒI QUY ĐA BIẾN, KIỂM ĐỊNH KHUYẾT TẬT & DỰ BÁO THEO KỊCH BẢN
# =========================================================================================

def build_design_matrix(
    df_sub: pd.DataFrame,
    y_col: str,
    x_core: list[str],
    x_controls: list[str],
    fe_cols: list[str],
    extra_cols: list[str] | None = None,
) -> tuple[pd.Series, pd.DataFrame, pd.DataFrame]:
    needed = [y_col] + x_core + x_controls + fe_cols
    if extra_cols:
        needed += extra_cols
    needed = list(dict.fromkeys(needed))
    clean = df_sub.dropna(subset=needed).copy()

    X_parts = [clean[x_core + x_controls].astype(float)]
    for fe in fe_cols:
        dummies = pd.get_dummies(clean[fe], prefix=fe, drop_first=True, dtype=float)
        X_parts.append(dummies)

    X = pd.concat(X_parts, axis=1)
    X = sm.add_constant(X, has_constant="add")
    y = clean[y_col].astype(float)
    return y, X, clean


def run_diagnostics(y: pd.Series, X: pd.DataFrame, ols_plain, ols_hc3, x_focus_cols: list[str]) -> dict:
    n_obs = int(ols_plain.nobs)
    ess = float(ols_plain.ess)
    ssr = float(ols_plain.ssr)
    tss = float(ols_plain.centered_tss)
    f_ols = float(ols_plain.fvalue)
    p_f_ols = float(ols_plain.f_pvalue)
    f_hc3 = float(np.squeeze(ols_hc3.fvalue))
    p_f_hc3 = float(np.squeeze(ols_hc3.f_pvalue))

    X_vals = X.to_numpy(dtype=float)
    vif_dict = {cname: float(variance_inflation_factor(X_vals, idx)) for idx, cname in enumerate(X.columns) if cname != "const"}
    focus_vifs = [vif_dict[c] for c in x_focus_cols if c in vif_dict]
    max_focus_vif = float(np.max(focus_vifs)) if focus_vifs else np.nan
    max_all_vif = float(np.max(list(vif_dict.values()))) if vif_dict else np.nan
    mean_all_vif = float(np.mean(list(vif_dict.values()))) if vif_dict else np.nan

    bp_lm, bp_lm_p, _, _ = het_breuschpagan(ols_plain.resid, X_vals)
    try:
        w_lm, w_lm_p, _, _ = het_white(ols_plain.resid, X_vals)
    except Exception:
        w_lm, w_lm_p = np.nan, np.nan

    try:
        reset_res = reset_ramsey(ols_plain, degree=3)
        reset_f = float(np.squeeze(reset_res.fvalue))
        reset_p = float(np.squeeze(reset_res.pvalue))
    except Exception:
        reset_f, reset_p = np.nan, np.nan

    jb_stat, jb_p, skew, kurt = jarque_bera(ols_plain.resid)
    cooks_d = ols_plain.get_influence().cooks_distance[0]
    cooks_thresh = 4.0 / n_obs
    n_cooks_exceed = int(np.sum(cooks_d > cooks_thresh))

    return {
        "N": n_obs, "df_model": int(ols_plain.df_model), "df_resid": int(ols_plain.df_resid),
        "R2": float(ols_plain.rsquared), "Adj_R2": float(ols_plain.rsquared_adj),
        "ESS_Model_SS": ess, "RSS_Residual_SS": ssr, "TSS_Total_SS": tss,
        "RMSE": float(np.sqrt(ssr / ols_plain.df_resid)),
        "F_stat_OLS": f_ols, "F_pval_OLS": p_f_ols,
        "F_stat_Robust_HC3": f_hc3, "F_pval_Robust_HC3": p_f_hc3,
        "AIC": float(ols_plain.aic), "BIC": float(ols_plain.bic),
        "Max_VIF_Focus_Controls": max_focus_vif, "Max_VIF_All_Incl_FE": max_all_vif, "Mean_VIF_All": mean_all_vif,
        "BP_LM_stat": float(bp_lm), "BP_pval": float(bp_lm_p),
        "White_LM_stat": float(w_lm), "White_pval": float(w_lm_p),
        "RESET_F_stat": reset_f, "RESET_pval": reset_p,
        "JB_stat": float(jb_stat), "JB_pval": float(jb_p),
        "Resid_Skew": float(skew), "Resid_Kurtosis": float(kurt),
        "CooksD_Threshold_4_over_N": cooks_thresh, "CooksD_Exceed_Count": n_cooks_exceed,
        "CooksD_Exceed_%": n_cooks_exceed / n_obs * 100.0, "Max_CooksD": float(np.max(cooks_d)),
        "VIF_Details": vif_dict,
    }


def extract_coef_rows(model_res, model_id: str, y_label: str, spec_label: str, focus_vars: list[str]) -> list[dict]:
    rows = []
    ci = model_res.conf_int()
    for v in focus_vars:
        if v in model_res.params.index:
            b = float(model_res.params[v])
            se = float(model_res.bse[v])
            tval = float(model_res.tvalues[v])
            pval = float(model_res.pvalues[v])
            ci_low = float(ci.loc[v, 0])
            ci_high = float(ci.loc[v, 1])
            rows.append({
                "Model_ID": model_id, "Dependent_Var": y_label, "Specification": spec_label,
                "Variable": v, "Coef": round(b, 4), "SE_HC3": round(se, 4),
                "t_or_z": round(tval, 3), "p_value": round(pval, 4), "Sig": stars(pval),
                "CI95_Low": round(ci_low, 4), "CI95_High": round(ci_high, 4),
                "Formatted": f"{b:.3f}{stars(pval)} ({se:.3f})", "N": int(model_res.nobs),
                "R2": round(float(getattr(model_res, "rsquared", getattr(model_res, "prsquared", np.nan))), 4),
                "Adj_R2": round(float(getattr(model_res, "rsquared_adj", np.nan)), 4),
            })
    return rows


def run_phase3_regressions_and_forecasts(df: pd.DataFrame, base_dir: str):
    print("\n" + "=" * 85)
    print("PHASE 3: MÔ HÌNH HỒI QUY ĐA BIẾN, KIỂM ĐỊNH KHUYẾT TẬT & DỰ BÁO KỊCH BẢN (YÊU CẦU 2)")
    print("=" * 85)

    out_tables = os.path.join(base_dir, "outputs", "tables")
    out_figures = os.path.join(base_dir, "outputs", "figures")
    df24 = df.loc[df["year"] == 2024].copy()

    controls = ["log_emp", "log_age", "exporter", "foreign_owned", "audited", "female_manager"]
    fe_2024 = ["sector_2024", "region_2024"]
    all_report_vars = ["const", "credit_constrained", "PCC", "FCC"] + controls

    dep_vars = [
        ("emp_growth_perf2_wins", "Tăng trưởng lao động (emp_growth, %/năm)"),
        ("sales_growth_wins", "Tăng trưởng doanh thu danh nghĩa (sales_growth, %/năm)"),
        ("lp_growth_wins", "Tăng trưởng NSLĐ danh nghĩa (lp_growth, %/năm)"),
        ("ln_lp_wins", "Log Năng suất lao động hiện tại ln(d2/l1) (ln_lp)"),
    ]

    main_coef_rows, diag_rows, vif_rows = [], [], []
    stored_models = {}

    for idx, (y_col, y_lbl) in enumerate(dep_vars, start=1):
        # Model A
        y_a, X_a, clean_a = build_design_matrix(df24, y_col, ["credit_constrained"], controls, fe_2024)
        ols_a_plain = sm.OLS(y_a, X_a).fit()
        ols_a_hc3 = sm.OLS(y_a, X_a).fit(cov_type="HC3")
        mod_id_a = f"M{idx}A_OLS_HC3"
        stored_models[mod_id_a] = (ols_a_plain, ols_a_hc3, y_a, X_a, clean_a, y_lbl)
        main_coef_rows.extend(extract_coef_rows(ols_a_hc3, mod_id_a, y_lbl, "Model A (credit_constrained, OLS + FE + HC3)", all_report_vars))
        diag_a = run_diagnostics(y_a, X_a, ols_a_plain, ols_a_hc3, ["credit_constrained"] + controls)
        diag_rows.append({"Model_ID": mod_id_a, "Dependent_Var": y_lbl, "Specification": "Model A (Aggregated CC)", **{k: v for k, v in diag_a.items() if k != "VIF_Details"}})
        for vname in ["credit_constrained"] + controls:
            vif_rows.append({"Model_ID": mod_id_a, "Dependent_Var": y_lbl, "Variable": vname, "VIF": round(diag_a["VIF_Details"][vname], 3)})

        # Model B
        y_b, X_b, clean_b = build_design_matrix(df24, y_col, ["PCC", "FCC"], controls, fe_2024)
        ols_b_plain = sm.OLS(y_b, X_b).fit()
        ols_b_hc3 = sm.OLS(y_b, X_b).fit(cov_type="HC3")
        mod_id_b = f"M{idx}B_OLS_HC3"
        stored_models[mod_id_b] = (ols_b_plain, ols_b_hc3, y_b, X_b, clean_b, y_lbl)
        main_coef_rows.extend(extract_coef_rows(ols_b_hc3, mod_id_b, y_lbl, "Model B (PCC & FCC vs CU, OLS + FE + HC3)", all_report_vars))
        diag_b = run_diagnostics(y_b, X_b, ols_b_plain, ols_b_hc3, ["PCC", "FCC"] + controls)
        diag_rows.append({"Model_ID": mod_id_b, "Dependent_Var": y_lbl, "Specification": "Model B (Disaggregated PCC & FCC)", **{k: v for k, v in diag_b.items() if k != "VIF_Details"}})
        for vname in ["PCC", "FCC"] + controls:
            vif_rows.append({"Model_ID": mod_id_b, "Dependent_Var": y_lbl, "Variable": vname, "VIF": round(diag_b["VIF_Details"][vname], 3)})

    df_main_coefs = pd.DataFrame(main_coef_rows)
    df_diags = pd.DataFrame(diag_rows)
    df_vifs = pd.DataFrame(vif_rows)
    df_main_coefs.to_csv(os.path.join(out_tables, "table4_main_regressions_2024_hc3.csv"), index=False, encoding="utf-8-sig")
    df_diags.to_csv(os.path.join(out_tables, "table5_model_diagnostics_anova_vif_reset.csv"), index=False, encoding="utf-8-sig")
    df_vifs.to_csv(os.path.join(out_tables, "table5b_vif_details_focus_variables.csv"), index=False, encoding="utf-8-sig")

    # Bảng học thuật Wide Format (Table 4B)
    pivot_rows = []
    var_labels_pretty = [
        ("credit_constrained", "Bị hạn chế tín dụng (credit_constrained: PCC+FCC)"),
        ("PCC", "Hạn chế tín dụng một phần (PCC / fin24)"),
        ("FCC", "Hạn chế tín dụng hoàn toàn (FCC / fin23)"),
        ("log_emp", "Quy mô lao động ln(l1) (log_emp)"),
        ("log_age", "Tuổi doanh nghiệp ln(age+1) (log_age)"),
        ("exporter", "Xuất khẩu trực tiếp >=10% (exporter)"),
        ("foreign_owned", "Sở hữu nước ngoài >=10% (foreign_owned)"),
        ("audited", "BCTC có kiểm toán độc lập (audited)"),
        ("female_manager", "Giám đốc điều hành là Nữ (female_manager)"),
        ("const", "Hằng số (Intercept)"),
    ]
    mod_order = ["M1A_OLS_HC3", "M1B_OLS_HC3", "M2A_OLS_HC3", "M2B_OLS_HC3", "M3A_OLS_HC3", "M3B_OLS_HC3", "M4A_OLS_HC3", "M4B_OLS_HC3"]
    for v_code, v_pretty in var_labels_pretty:
        row_dict = {"Variable": v_code, "Label": v_pretty}
        for mid in mod_order:
            sub_m = df_main_coefs[(df_main_coefs["Model_ID"] == mid) & (df_main_coefs["Variable"] == v_code)]
            row_dict[mid] = sub_m["Formatted"].iloc[0] if len(sub_m) > 0 else "—"
        pivot_rows.append(row_dict)

    for stat_key, stat_lbl, fmt in [
        ("N", "Số quan sát (N)", "{:.0f}"), ("R2", "R-squared", "{:.4f}"), ("Adj_R2", "Adjusted R-squared", "{:.4f}"),
        ("F_stat_Robust_HC3", "F-statistic (Robust HC3)", "{:.2f}"), ("F_pval_Robust_HC3", "Prob > F (Robust HC3)", "{:.4f}"),
        ("Max_VIF_Focus_Controls", "Max VIF (Biến chính & Kiểm soát)", "{:.2f}"),
        ("BP_pval", "Breusch-Pagan test (p-value)", "{:.4f}"), ("RESET_pval", "Ramsey RESET test (p-value)", "{:.4f}"),
    ]:
        s_row = {"Variable": stat_key, "Label": stat_lbl}
        for mid in mod_order:
            val = df_diags.loc[df_diags["Model_ID"] == mid, stat_key].iloc[0]
            s_row[mid] = fmt.format(val) if pd.notna(val) else "—"
        pivot_rows.append(s_row)

    pd.DataFrame(pivot_rows).to_csv(os.path.join(out_tables, "table4b_academic_wide_regression_table.csv"), index=False, encoding="utf-8-sig")

    # Robustness Checks (Table 6)
    rob_rows = []
    for idx, (y_col, y_lbl) in enumerate(dep_vars, start=1):
        y_a, X_a, clean_a = build_design_matrix(df24, y_col, ["credit_constrained"], controls, fe_2024, extra_cols=["wmedian"])
        wls_a = sm.WLS(y_a, X_a, weights=clean_a["wmedian"]).fit(cov_type="HC3")
        rob_rows.extend(extract_coef_rows(wls_a, f"R1_M{idx}A_WLS_HC3", y_lbl, "Robustness 1: WLS (wmedian) + FE + HC3 (Model A)", ["credit_constrained"] + controls))

        y_b, X_b, clean_b = build_design_matrix(df24, y_col, ["PCC", "FCC"], controls, fe_2024, extra_cols=["wmedian"])
        wls_b = sm.WLS(y_b, X_b, weights=clean_b["wmedian"]).fit(cov_type="HC3")
        rob_rows.extend(extract_coef_rows(wls_b, f"R1_M{idx}B_WLS_HC3", y_lbl, "Robustness 1: WLS (wmedian) + FE + HC3 (Model B)", ["PCC", "FCC"] + controls))

    for y_col, y_lbl, tag in [
        ("emp_growth_perf2_wins", "Tăng trưởng lao động (emp_growth, %/năm)", "EMP"),
        ("ln_lp_wins", "Log Năng suất lao động ln(d2/l1) (ln_lp)", "LNLP"),
    ]:
        y_s1, X_s1, _ = build_design_matrix(df24, y_col, ["PCC", "FCC"], [], [])
        rob_rows.extend(extract_coef_rows(sm.OLS(y_s1, X_s1).fit(cov_type="HC3"), f"R2_Step1_{tag}_NoCtrl_NoFE", y_lbl, "Stepwise 1: Bivariate (No Controls, No FE)", ["PCC", "FCC"]))
        y_s2, X_s2, _ = build_design_matrix(df24, y_col, ["PCC", "FCC"], controls, [])
        rob_rows.extend(extract_coef_rows(sm.OLS(y_s2, X_s2).fit(cov_type="HC3"), f"R2_Step2_{tag}_Ctrl_NoFE", y_lbl, "Stepwise 2: + Firm Controls (No FE)", ["PCC", "FCC"] + controls))
        y_s3, X_s3, _ = build_design_matrix(df24, y_col, ["PCC", "FCC"], controls, fe_2024)
        rob_rows.extend(extract_coef_rows(sm.OLS(y_s3, X_s3).fit(cov_type="HC3"), f"R2_Step3_{tag}_Full_FE", y_lbl, "Stepwise 3: Full Controls + Sector FE + Region FE", ["PCC", "FCC"] + controls))

    for idx, (y_col, y_lbl) in enumerate(dep_vars, start=1):
        ols_b_plain, _, y_b, X_b, _, _ = stored_models[f"M{idx}B_OLS_HC3"]
        cooks_d = ols_b_plain.get_influence().cooks_distance[0]
        keep_mask = cooks_d <= (4.0 / len(y_b))
        m_trim = sm.OLS(y_b.loc[keep_mask], X_b.loc[keep_mask]).fit(cov_type="HC3")
        rob_rows.extend(extract_coef_rows(m_trim, f"R3_TrimCooksD_M{idx}B", y_lbl, "Robustness 3: Loại ngoại lai Cook's D > 4/N (OLS HC3)", ["PCC", "FCC"] + controls))

    df_pool = df.copy()
    df_pool["year_2024"] = (df_pool["year"] == 2024).astype(float)
    fe_pooled = ["sector_pooled", "region_nuts1"]
    for idx, (y_col, y_lbl) in enumerate(dep_vars, start=1):
        y_pa, X_pa, clean_pa = build_design_matrix(df_pool, y_col, ["credit_constrained", "year_2024"], controls, fe_pooled, extra_cols=["panelid"])
        m_pa = sm.OLS(y_pa, X_pa).fit(cov_type="cluster", cov_kwds={"groups": clean_pa["panelid"]})
        rob_rows.extend(extract_coef_rows(m_pa, f"R4_Pooled_M{idx}A_Cluster", y_lbl, "Robustness 4: Pooled 2019-2024 + NUTS1/Sector FE + Clustered SE (panelid)", ["credit_constrained", "year_2024"] + controls))

        y_pb, X_pb, clean_pb = build_design_matrix(df_pool, y_col, ["PCC", "FCC", "year_2024"], controls, fe_pooled, extra_cols=["panelid"])
        m_pb = sm.OLS(y_pb, X_pb).fit(cov_type="cluster", cov_kwds={"groups": clean_pb["panelid"]})
        rob_rows.extend(extract_coef_rows(m_pb, f"R4_Pooled_M{idx}B_Cluster", y_lbl, "Robustness 4: Pooled 2019-2024 + NUTS1/Sector FE + Clustered SE (panelid)", ["PCC", "FCC", "year_2024"] + controls))

    for tag_l, core_vars_l in [("ModelA_CC", ["credit_constrained"]), ("ModelB_PCC_FCC", ["PCC", "FCC"])]:
        y_lg, X_lg, _ = build_design_matrix(df24, "perf4_buy_fixed_assets", core_vars_l, controls, fe_2024)
        logit_mod = sm.Logit(y_lg, X_lg).fit(disp=False, cov_type="HC3")
        mfx_summary = logit_mod.get_margeff(at="overall", method="dydx").summary_frame()
        for v in core_vars_l + controls:
            if v in mfx_summary.index:
                dy_dx = float(mfx_summary.loc[v, "dy/dx"])
                se_m = float(mfx_summary.loc[v, "Std. Err."])
                z_m = float(mfx_summary.loc[v, "z"])
                p_m = float(mfx_summary.loc[v, "Pr(>|z|)"])
                ci_l = float(mfx_summary.loc[v, "Conf. Int. Low"])
                ci_h = float(mfx_summary.loc[v, "Cont. Int. Hi."])
                rob_rows.append({
                    "Model_ID": f"R5_Logit_AME_{tag_l}", "Dependent_Var": "Xác suất mua sắm TSCĐ Pr(k4=1) [AME dy/dx]",
                    "Specification": f"Auxiliary Logit AME ({tag_l}) + FE + Robust SE", "Variable": v,
                    "Coef": round(dy_dx, 4), "SE_HC3": round(se_m, 4), "t_or_z": round(z_m, 3),
                    "p_value": round(p_m, 4), "Sig": stars(p_m), "CI95_Low": round(ci_l, 4), "CI95_High": round(ci_h, 4),
                    "Formatted": f"{dy_dx:.4f}{stars(p_m)} ({se_m:.4f})", "N": int(logit_mod.nobs),
                    "R2": round(float(logit_mod.prsquared), 4), "Adj_R2": np.nan,
                })

    df_rob = pd.DataFrame(rob_rows)
    df_rob.to_csv(os.path.join(out_tables, "table6_robustness_wls_stepwise_pooled_logit.csv"), index=False, encoding="utf-8-sig")

    # Scenario Forecasting (Table 7)
    scenarios = [
        {"Scenario_ID": "S1_Small_FCC", "Profile_Name": "Kịch bản 1: DN Nhỏ (12 LĐ, 10 tuổi, chưa kiểm toán, không XK) — Bị hạn chế hoàn toàn (FCC)", "Short_Name": "S1: DN Nhỏ - Bị FCC", "PCC": 0.0, "FCC": 1.0, "log_emp": float(np.log(12.0)), "log_age": float(np.log(11.0)), "exporter": 0.0, "foreign_owned": 0.0, "audited": 0.0, "female_manager": 0.0},
        {"Scenario_ID": "S2_Small_PCC", "Profile_Name": "Kịch bản 2: DN Nhỏ (12 LĐ, 10 tuổi, chưa kiểm toán, không XK) — Bị hạn chế một phần (PCC)", "Short_Name": "S2: DN Nhỏ - Bị PCC", "PCC": 1.0, "FCC": 0.0, "log_emp": float(np.log(12.0)), "log_age": float(np.log(11.0)), "exporter": 0.0, "foreign_owned": 0.0, "audited": 0.0, "female_manager": 0.0},
        {"Scenario_ID": "S3_Small_CU", "Profile_Name": "Kịch bản 3: DN Nhỏ (12 LĐ, 10 tuổi, chưa kiểm toán, không XK) — Không bị hạn chế (CU)", "Short_Name": "S3: DN Nhỏ - Không hạn chế (CU)", "PCC": 0.0, "FCC": 0.0, "log_emp": float(np.log(12.0)), "log_age": float(np.log(11.0)), "exporter": 0.0, "foreign_owned": 0.0, "audited": 0.0, "female_manager": 0.0},
        {"Scenario_ID": "S4_Medium_CU_Audited_Exporter", "Profile_Name": "Kịch bản 4: DN Vừa (45 LĐ, 25 tuổi, có kiểm toán & xuất khẩu) — Không bị hạn chế (CU)", "Short_Name": "S4: DN Vừa (Kiểm toán & XK) - CU", "PCC": 0.0, "FCC": 0.0, "log_emp": float(np.log(45.0)), "log_age": float(np.log(26.0)), "exporter": 1.0, "foreign_owned": 0.0, "audited": 1.0, "female_manager": 0.0},
    ]
    forecast_rows = []
    for idx, (y_col, y_lbl) in enumerate(dep_vars, start=1):
        ols_b_plain, ols_b_hc3, _, X_b, _, _ = stored_models[f"M{idx}B_OLS_HC3"]
        for sc in scenarios:
            x_new = pd.Series(0.0, index=X_b.columns)
            x_new["const"] = 1.0
            for k_var in ["PCC", "FCC", "log_emp", "log_age", "exporter", "foreign_owned", "audited", "female_manager"]:
                if k_var in x_new.index:
                    x_new[k_var] = sc[k_var]
            if "sector_2024_Other Manufacturing" in x_new.index:
                x_new["sector_2024_Other Manufacturing"] = 1.0
            if "region_2024_Lombardia" in x_new.index:
                x_new["region_2024_Lombardia"] = 1.0

            x_df = pd.DataFrame([x_new], columns=X_b.columns)
            pred_hc3 = ols_b_hc3.get_prediction(x_df).summary_frame(alpha=0.05)
            y_hat = float(pred_hc3["mean"].iloc[0])
            se_mean_hc3 = float(pred_hc3["mean_se"].iloc[0])
            ci_low = float(pred_hc3["mean_ci_lower"].iloc[0])
            ci_high = float(pred_hc3["mean_ci_upper"].iloc[0])

            s2_resid = float(ols_b_plain.mse_resid)
            se_obs_hc3 = float(np.sqrt(se_mean_hc3 ** 2 + s2_resid))
            t_crit = float(stats.t.ppf(0.975, df=ols_b_plain.df_resid))
            pi_low = y_hat - t_crit * se_obs_hc3
            pi_high = y_hat + t_crit * se_obs_hc3

            row_fc = {
                "Model_ID": f"M{idx}B_OLS_HC3", "Dependent_Var": y_lbl, "Scenario_ID": sc["Scenario_ID"],
                "Short_Name": sc["Short_Name"], "Profile_Description": sc["Profile_Name"],
                "Point_Forecast": round(y_hat, 3), "SE_Mean_HC3": round(se_mean_hc3, 3),
                "CI95_Mean_Low": round(ci_low, 3), "CI95_Mean_High": round(ci_high, 3),
                "SE_Pred_Obs": round(se_obs_hc3, 3), "PI95_Obs_Low": round(pi_low, 3), "PI95_Obs_High": round(pi_high, 3),
            }
            if y_col == "ln_lp_wins":
                row_fc["Implied_Median_LP_Euro"] = round(float(np.exp(y_hat)), 0)
                row_fc["Implied_CI95_LP_Low_Euro"] = round(float(np.exp(ci_low)), 0)
                row_fc["Implied_CI95_LP_High_Euro"] = round(float(np.exp(ci_high)), 0)
            forecast_rows.append(row_fc)

    df_fc = pd.DataFrame(forecast_rows)
    df_fc.to_csv(os.path.join(out_tables, "table7_scenario_forecasts_ci_pi_2024.csv"), index=False, encoding="utf-8-sig")

    # --- VẼ 3 BIỂU ĐỒ PHASE 3 (300 DPI, PNG & JPG) ---
    # Hình 6: Forest Plot hệ số hồi quy
    fig6, axes = plt.subplots(2, 2, figsize=(14.0, 8.2), layout="constrained")
    axes = axes.flatten()
    panels_6 = [
        (1, "A. Tăng trưởng Lao động hàng năm (perf2)"),
        (2, "B. Tăng trưởng Doanh thu danh nghĩa hàng năm"),
        (3, "C. Tăng trưởng Năng suất lao động danh nghĩa"),
        (4, "D. Mức Năng suất lao động hiện tại ln(d2/l1)"),
    ]
    for ax, (idx, panel_title) in zip(axes, panels_6):
        specs = [
            ("CC (Gộp) — OLS 2024 (HC3)", df_main_coefs, f"M{idx}A_OLS_HC3", "credit_constrained", PALETTE["ols"], "o"),
            ("CC (Gộp) — WLS 2024 (wmedian)", df_rob, f"R1_M{idx}A_WLS_HC3", "credit_constrained", PALETTE["wls"], "s"),
            ("PCC (Một phần) — OLS 2024 (HC3)", df_main_coefs, f"M{idx}B_OLS_HC3", "PCC", PALETTE["pcc"], "o"),
            ("PCC (Một phần) — WLS 2024 (wmedian)", df_rob, f"R1_M{idx}B_WLS_HC3", "PCC", PALETTE["wls"], "s"),
            ("FCC (Hoàn toàn) — OLS 2024 (HC3)", df_main_coefs, f"M{idx}B_OLS_HC3", "FCC", PALETTE["fcc"], "o"),
            ("FCC (Hoàn toàn) — WLS 2024 (wmedian)", df_rob, f"R1_M{idx}B_WLS_HC3", "FCC", PALETTE["wls"], "s"),
        ][::-1]
        y_pos = np.arange(len(specs))
        ax.axvline(0.0, color="#222222", linestyle="--", linewidth=1.2, alpha=0.85)
        for i, (lbl, src_df, mid, vname, col, marker) in enumerate(specs):
            row = src_df[(src_df["Model_ID"] == mid) & (src_df["Variable"] == vname)]
            if len(row) > 0:
                b = float(row["Coef"].iloc[0])
                lo = float(row["CI95_Low"].iloc[0])
                hi = float(row["CI95_High"].iloc[0])
                sig = str(row["Sig"].iloc[0])
                ax.errorbar(b, i, xerr=[[b - lo], [hi - b]], fmt=marker, color=col, ecolor=col, elinewidth=2.0, capsize=4, markersize=7)
                ax.text(b, i + 0.23, f"{b:.3f}{sig} [{lo:.2f}, {hi:.2f}]", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=col, bbox=dict(facecolor="white", edgecolor="none", alpha=0.8, pad=0.5))
        ax.set_yticks(y_pos)
        ax.set_yticklabels([s[0] for s in specs], fontweight="bold", fontsize=8.8)
        ax.set_ylim(-0.6, len(specs) - 0.3)
        ax.set_title(panel_title, pad=8)
        ax.set_xlabel("Hệ số hồi quy β và Khoảng tin cậy 95% (Nhóm tham chiếu: CU)")
    fig6.suptitle("Hình 6: Ước lượng Tác động của Hạn chế Tín dụng (CC, PCC, FCC) đến Hiệu quả Hoạt động Doanh nghiệp Ý (OLS vs WLS, 2024)", fontsize=13.5, fontweight="bold", y=1.03)
    fig6.text(0.01, -0.03, "Nguồn: Ước lượng từ dữ liệu WBES Italy 2024 (N = 1,136–1,159 DN). Tất cả mô hình đều kiểm soát quy mô ln(l1), tuổi ln(age+1), xuất khẩu, sở hữu nước ngoài, kiểm toán BCTC, giới tính lãnh đạo, cố định 8 ngành (Sector FE) và 10 vùng (Region FE) với sai số chuẩn vững HC3. Mức ý nghĩa: * p<0.10, ** p<0.05, *** p<0.01.", fontsize=8.5, style="italic", color="#333333")
    save_figure_dual(fig6, out_figures, "fig6_regression_coefficients_forest_plot")

    # Hình 7: Chẩn đoán Phần dư, Q-Q Plot & Cook's Distance
    fig7, axes = plt.subplots(2, 2, figsize=(13.8, 8.2), layout="constrained")
    ols_1b, _, y_1b, _, _, _ = stored_models["M1B_OLS_HC3"]
    ols_4b, _, y_4b, _, _, _ = stored_models["M4B_OLS_HC3"]

    ax = axes[0, 0]
    fitted_1b, resid_1b = ols_1b.fittedvalues, ols_1b.resid
    ax.scatter(fitted_1b, resid_1b, alpha=0.45, s=22, color=PALETTE["cu"], edgecolors="none")
    ax.axhline(0.0, color=PALETTE["fcc"], linestyle="--", linewidth=1.4)
    xs1 = np.linspace(fitted_1b.min(), fitted_1b.max(), 100)
    ax.plot(xs1, np.poly1d(np.polyfit(fitted_1b, resid_1b, 2))(xs1), color=PALETTE["pcc"], linewidth=2.0, label="Đường khớp bậc 2 (LOESS proxy)")
    ax.set_title("A. Phần dư vs Giá trị dự báo — Mô hình Tăng trưởng LĐ (M1B)", pad=8)
    ax.set_xlabel("Giá trị dự báo (Fitted values, %/năm)")
    ax.set_ylabel("Phần dư (Residuals)")
    ax.legend(loc="upper right", frameon=True)

    ax = axes[0, 1]
    std_resid_1b = (resid_1b - resid_1b.mean()) / resid_1b.std()
    (osm, osr), (slope, intercept, _) = stats.probplot(std_resid_1b, dist="norm", plot=None)
    ax.scatter(osm, osr, alpha=0.45, s=22, color=PALETTE["cu"], label="Phần dư chuẩn hóa thực tế")
    ax.plot(osm, slope * osm + intercept, color=PALETTE["fcc"], linewidth=1.8, linestyle="--", label="Phân phối chuẩn lý thuyết")
    ax.set_title("B. Biểu đồ Q-Q Plot Phần dư — Mô hình Tăng trưởng LĐ (M1B)", pad=8)
    ax.set_xlabel("Phân vị chuẩn lý thuyết (Theoretical Quantiles)")
    ax.set_ylabel("Phân vị phần dư chuẩn hóa (Sample Quantiles)")
    ax.legend(loc="lower right", frameon=True)

    ax = axes[1, 0]
    fitted_4b, resid_4b = ols_4b.fittedvalues, ols_4b.resid
    ax.scatter(fitted_4b, resid_4b, alpha=0.45, s=22, color=PALETTE["wls"], edgecolors="none")
    ax.axhline(0.0, color=PALETTE["fcc"], linestyle="--", linewidth=1.4)
    xs4 = np.linspace(fitted_4b.min(), fitted_4b.max(), 100)
    ax.plot(xs4, np.poly1d(np.polyfit(fitted_4b, resid_4b, 2))(xs4), color=PALETTE["pcc"], linewidth=2.0, label="Đường khớp bậc 2 (RESET p = 0.87)")
    ax.set_title("C. Phần dư vs Giá trị dự báo — Mô hình Năng suất LĐ ln_lp (M4B)", pad=8)
    ax.set_xlabel("Giá trị dự báo ln(d2/l1) (Fitted values)")
    ax.set_ylabel("Phần dư (Residuals)")
    ax.legend(loc="upper right", frameon=True)

    ax = axes[1, 1]
    cooks_4b = ols_4b.get_influence().cooks_distance[0]
    thresh_4b = 4.0 / len(y_4b)
    obs_idx = np.arange(len(cooks_4b))
    ax.vlines(obs_idx, 0, cooks_4b, color=PALETTE["cu"], alpha=0.45, linewidth=0.9)
    exceed_mask = cooks_4b > thresh_4b
    ax.scatter(obs_idx[exceed_mask], cooks_4b[exceed_mask], color=PALETTE["fcc"], s=25, zorder=4, label=f"Vượt ngưỡng 4/N ({exceed_mask.sum()} DN)")
    ax.axhline(thresh_4b, color=PALETTE["fcc"], linestyle="--", linewidth=1.4, label=f"Ngưỡng 4/N = {thresh_4b:.4f}")
    ax.set_title("D. Kiểm định Ngoại lai Cook's Distance — Mô hình ln_lp (M4B)", pad=8)
    ax.set_xlabel("Chỉ số quan sát trong mẫu hồi quy (Observation index)")
    ax.set_ylabel("Khoảng cách Cook (Cook's Distance)")
    ax.legend(loc="upper right", frameon=True)
    fig7.suptitle("Hình 7: Kiểm định Chẩn đoán Phần dư, Tính Chuẩn và Quan sát Ngoại lai (Cook's Distance) của Mô hình Hồi quy 2024", fontsize=13.5, fontweight="bold", y=1.03)
    fig7.text(0.01, -0.03, "Nguồn: Tính toán từ mô hình OLS (M1B và M4B) trên mẫu WBES Italy 2024. Lưu ý: Dải điểm chéo ở Hình 7A tương ứng với các DN có lao động ổn định (l1 = l2 -> emp_growth = 0%).", fontsize=8.5, style="italic", color="#333333")
    save_figure_dual(fig7, out_figures, "fig7_regression_diagnostics_residuals_qq_cooksd")

    # Hình 8: Dự báo theo kịch bản (95% CI & 95% PI)
    fig8, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 5.8), layout="constrained")
    panels_8 = [
        (ax1, "M1B_OLS_HC3", "A. Dự báo Tăng trưởng Lao động hàng năm (emp_growth, %/năm)", "Tăng trưởng lao động dự báo (%/năm)"),
        (ax2, "M4B_OLS_HC3", "B. Dự báo Log Năng suất Lao động hiện tại ln(d2/l1)", "Log Năng suất lao động dự báo ln(Euro/LĐ)"),
    ]
    sc_colors = [PALETTE["fcc"], PALETTE["pcc"], PALETTE["cu"], PALETTE["wls"]]
    for ax, mid, title, ylabel in panels_8:
        sub = df_fc[df_fc["Model_ID"] == mid].reset_index(drop=True)
        x = np.arange(len(sub))
        for i, row in sub.iterrows():
            yh = float(row["Point_Forecast"])
            ci_l, ci_h = float(row["CI95_Mean_Low"]), float(row["CI95_Mean_High"])
            pi_l, pi_h = float(row["PI95_Obs_Low"]), float(row["PI95_Obs_High"])
            col = sc_colors[i]
            ax.vlines(i, pi_l, pi_h, color=col, linestyle=":", linewidth=1.8, alpha=0.65, label="Khoảng dự báo 95% (95% PI)" if i == 0 else "")
            ax.scatter([i, i], [pi_l, pi_h], color=col, marker="_", s=90, alpha=0.7)
            ax.errorbar(i, yh, yerr=[[yh - ci_l], [ci_h - yh]], fmt="o", color=col, ecolor=col, elinewidth=4.0, capsize=6, markersize=8, label="Dự báo điểm & KTC 95% (95% CI)" if i == 0 else "")
            if mid == "M4B_OLS_HC3":
                euro_val = float(row["Implied_Median_LP_Euro"]) / 1000.0
                lbl_txt = f"{yh:.2f}\n(~{euro_val:,.0f}k €)\nCI:[{ci_l:.2f}, {ci_h:.2f}]"
            else:
                lbl_txt = f"{yh:.2f}%/năm\nCI:[{ci_l:.2f}, {ci_h:.2f}]"
            ax.text(i + 0.08, yh, lbl_txt, ha="left", va="center", fontsize=8.3, fontweight="bold", color=col, bbox=dict(facecolor="white", edgecolor=col, alpha=0.88, boxstyle="round,pad=0.25"))
        if mid == "M1B_OLS_HC3":
            ax.axhline(0.0, color="#444444", linestyle="--", linewidth=1.1)
        ax.set_xticks(x)
        ax.set_xticklabels(sub["Short_Name"], fontweight="bold", fontsize=8.8, rotation=10)
        ax.set_xlim(-0.4, len(sub) - 0.15)
        ax.set_ylabel(ylabel)
        ax.set_title(title, pad=10)
        ax.legend(loc="upper left", frameon=True, fontsize=8.6)
    fig8.suptitle("Hình 8: Dự báo Điểm, Khoảng Tin cậy 95% (95% CI) và Khoảng Dự báo 95% (95% PI) theo 4 Kịch bản Hồ sơ Doanh nghiệp", fontsize=13.3, fontweight="bold", y=1.04)
    fig8.text(0.01, -0.04, "Nguồn: Dự báo từ Mô hình B (OLS + Sector FE + Region FE + Robust HC3) trên mẫu WBES Italy 2024 (Ngành chuẩn: Other Manufacturing; Vùng chuẩn: Lombardia). Chú thích: exp(ln_lp) phản ánh Trung vị năng suất lao động dự báo (Euro/LĐ) để tránh sai lệch bất đẳng thức Jensen.", fontsize=8.5, style="italic", color="#333333")
    save_figure_dual(fig8, out_figures, "fig8_scenario_forecasting_ci_pi")

    print("\n" + "=" * 85)
    print("[HOÀN TẤT TOÀN BỘ QUY TRÌNH] Script độc lập Group7_Project4_Analysis.py đã thực thi 100% thành công!")
    print("=" * 85)


if __name__ == "__main__":
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    df_clean = run_phase1_clean_data(BASE_DIR)
    run_phase2_eda_and_figures(df_clean, BASE_DIR)
    run_phase3_regressions_and_forecasts(df_clean, BASE_DIR)
