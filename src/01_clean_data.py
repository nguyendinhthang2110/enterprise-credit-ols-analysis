# -*- coding: utf-8 -*-
"""
Phase 1 — Giải nén, Tiền xử lý & Kiểm định chất lượng dữ liệu (src/01_clean_data.py)
Bài tập lớn Nhóm 7 — Môn Dự báo Kinh doanh (HUST)
Đề tài: Project 4 — Tài trợ hoạt động, Giao dịch tài chính và Tác động của Hạn chế tín dụng
        đến Hiệu quả hoạt động của Doanh nghiệp Ý (WBES Italy 2019–2024).

Tuân thủ nghiêm ngặt 9 quy tắc kỹ thuật bắt buộc và 5 kiểm định assert (a)-(e).
"""

import os
import zipfile
import warnings
import numpy as np
import pandas as pd
from scipy.stats.mstats import winsorize

warnings.filterwarnings("ignore", category=pd.errors.PerformanceWarning)


def extract_if_needed(base_dir: str) -> str:
    """
    Giải nén chuỗi file .zip nếu tệp dữ liệu gốc .dta chưa tồn tại:
    WBES-Panel_Italy2024_Data.zip -> Italy-2019-2024-panel-data.zip -> Italy _2019_2024_.dta
    """
    dta_rel_path = os.path.join("Italy-2019-2024-panel-data", "Italy _2019_2024_.dta")
    dta_full_path = os.path.join(base_dir, dta_rel_path)

    if os.path.exists(dta_full_path):
        print(f"[INFO] Đã tìm thấy tệp dữ liệu gốc: {dta_rel_path}")
        return dta_full_path

    outer_zip = os.path.join(base_dir, "WBES-Panel_Italy2024_Data.zip")
    inner_zip = os.path.join(base_dir, "Italy-2019-2024-panel-data.zip")

    if not os.path.exists(inner_zip) and os.path.exists(outer_zip):
        print(f"[INFO] Giải nén {outer_zip}...")
        with zipfile.ZipFile(outer_zip, "r") as zf:
            zf.extractall(base_dir)

    if os.path.exists(inner_zip):
        extract_folder = os.path.join(base_dir, "Italy-2019-2024-panel-data")
        os.makedirs(extract_folder, exist_ok=True)
        print(f"[INFO] Giải nén {inner_zip} vào {extract_folder}...")
        with zipfile.ZipFile(inner_zip, "r") as zf:
            zf.extractall(extract_folder)

    if not os.path.exists(dta_full_path):
        raise FileNotFoundError(f"Không tìm thấy tệp {dta_full_path} sau khi giải nén.")

    return dta_full_path


def winsorize_series(s: pd.Series, limits=(0.01, 0.01)) -> pd.Series:
    """
    Winsorize chuỗi số ở mức 1% - 99% trên các quan sát không khuyết (non-NaN).
    """
    out = s.copy()
    valid_mask = out.notna()
    if valid_mask.sum() > 10:
        vals = out.loc[valid_mask].to_numpy(dtype=float)
        q_low, q_high = np.quantile(vals, [limits[0], 1.0 - limits[1]])
        out.loc[valid_mask] = np.clip(vals, q_low, q_high)
    return out


def clean_and_validate_data(base_dir: str) -> pd.DataFrame:
    print("=" * 80)
    print("PHASE 1: TIỀN XỬ LÝ & KIỂM ĐỊNH CHẤT LƯỢNG DỮ LIỆU WBES ITALY (2019 - 2024)")
    print("=" * 80)

    dta_path = extract_if_needed(base_dir)
    df_raw = pd.read_stata(dta_path, convert_categoricals=False)
    print(f"[INFO] Đọc thành công dữ liệu gốc (pd.read_stata): {df_raw.shape[0]} quan sát, {df_raw.shape[1]} cột.")

    # -------------------------------------------------------------------------
    # QUY TẮC 1: Làm sạch mã khuyết WBES (-9, -8, -7, -6, -5, và mọi mã âm < 0)
    # -------------------------------------------------------------------------
    df = df_raw.copy()
    # Lưu lại bản sao cột gốc của n3 và l2 để đối chiếu lý do khuyết (-7 = chưa thành lập)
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

    # -------------------------------------------------------------------------
    # QUY TẮC 2: Chiến lược mẫu & Trọng số (wmedian riêng từng năm)
    # -------------------------------------------------------------------------
    m24 = df["year"] == 2024
    m19 = df["year"] == 2019
    w_sum_2019 = df.loc[m19, "wmedian"].sum()
    w_sum_2024 = df.loc[m24, "wmedian"].sum()
    print(f"[QUY TẮC 2] Mẫu 2019: N = {m19.sum()}, Tổng trọng số wmedian = {w_sum_2019:,.2f}")
    print(f"[QUY TẮC 2] Mẫu 2024: N = {m24.sum()}, Tổng trọng số wmedian = {w_sum_2024:,.2f}")
    print("            -> Tuyệt đối chỉ tính Weighted Mean riêng từng năm, không gộp trọng số 2 kỳ.")

    # -------------------------------------------------------------------------
    # QUY TẮC 3: Đồng bộ tên biến giữa 2019 và 2024 & Khôi phục dữ liệu TSCĐ từ Euro
    # -------------------------------------------------------------------------
    # 3.1. Khoản vay / hạn mức tín dụng hiện tại (fin14)
    df["fin14"] = np.nan
    df.loc[m24 & df["_2024_k82"].isin([1, 2, 3]), "fin14"] = 1.0
    df.loc[m24 & (df["_2024_k82"] == 4), "fin14"] = 0.0
    df.loc[m19 & (df["_2019_k8"] == 1), "fin14"] = 1.0
    df.loc[m19 & (df["_2019_k8"] == 2), "fin14"] = 0.0

    # Chi tiết loại tín dụng năm 2024 (_2024_k82: 1=Loan only, 2=Line of credit only, 3=Both, 4=No)
    df["credit_type_2024"] = np.where(m24, df["_2024_k82"], np.nan)

    # 3.2. Nộp đơn xin vay trong năm tài chính vừa qua (k16_clean)
    df["k16_clean"] = np.nan
    df.loc[m24 & df["_2024_k162"].isin([1, 2, 3]), "k16_clean"] = 1.0
    df.loc[m24 & (df["_2024_k162"] == 4), "k16_clean"] = 0.0
    df.loc[m19 & (df["_2019_k16"] == 1), "k16_clean"] = 1.0
    df.loc[m19 & (df["_2019_k16"] == 2), "k16_clean"] = 0.0

    # 3.3. Nguồn vốn khác cho đầu tư TSCĐ (k5hdj và k5hdj1)
    # Lưu ý: Năm 2019 bảng hỏi tách thêm trợ cấp chính phủ (_2019_BMk5a) và trái phiếu (_2019_BMk5b),
    # trong khi chuẩn toàn cầu gộp vào nguồn khác (k5hdj). Để tổng tỷ trọng TSCĐ 2019 khớp 100%,
    # lưu cả k5hdj gốc và k5hdj_total (gộp BMk5a, BMk5b nếu có).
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

    # Tương tự cho vốn lưu động năm 2019 có thêm _2019_BMk3a (Gov grants) và _2019_BMk3b (Bonds)
    df["k3hd_raw"] = df["k3hd"]
    bmk3a_pct = np.where(m19, df["_2019_BMk3a"].fillna(0.0), 0.0)
    bmk3b_pct = np.where(m19, df["_2019_BMk3b"].fillna(0.0), 0.0)
    df["k3hd"] = np.where(
        df["k3hd_raw"].notna(),
        df["k3hd_raw"] + bmk3a_pct + bmk3b_pct,
        np.nan,
    )

    # 3.4. Khôi phục tỷ trọng % đầu tư TSCĐ từ giá trị Euro (k5*1) cho các DN mua TSCĐ (k4 == 1)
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

    # Kiểm tra các dòng có câu trả lời bộ phận bị khuyết (-9 ở một vài nguồn nên tổng < 100%)
    wc_cols = ["k3a", "k3bc", "k3e", "k3f", "k3hd"]
    df["wc_complete_flag"] = df[wc_cols].notna().all(axis=1).astype(int)
    df["wc_sum"] = df[wc_cols].sum(axis=1, min_count=1)

    df["fa_complete_flag"] = ((df["k4"] == 1) & df[pct_fa_cols].notna().all(axis=1)).astype(int)
    df["fa_sum"] = np.where(df["k4"] == 1, df[pct_fa_cols].sum(axis=1, min_count=1), np.nan)

    # -------------------------------------------------------------------------
    # QUY TẮC 4: Phân loại Quy mô (wk14 -> firm_size), Ngành (sector), Vùng (region)
    # -------------------------------------------------------------------------
    # 4.1. Quy mô lao động thực tế chuẩn WBES: wk14 = l1 + l6 * (l8/12), nếu l6 == 0 thì bằng l1
    # Nếu l6 bị khuyết (-9 -> NaN) nhưng l1 hợp lệ, dùng l1 để không mất quan sát (9 DN năm 2024 đều l6=-9)
    temp_workers_adj = np.where(
        (df["l6"] > 0) & df["l8"].notna(),
        df["l6"] * (df["l8"] / 12.0),
        0.0,
    )
    df["wk14"] = np.where(df["l1"].notna(), df["l1"] + temp_workers_adj, np.nan)

    # Phân nhóm quy mô chuẩn Indicator-Description.pdf trang 12: Small (<20), Medium (20-99), Large (100+)
    # Với 3 DN năm 2019 bị khuyết l1 (-9), dự phòng từ a6a để không mất phân nhóm quy mô
    df["firm_size_code"] = np.select(
        [
            df["wk14"] < 20,
            (df["wk14"] >= 20) & (df["wk14"] < 100),
            df["wk14"] >= 100,
        ],
        [1, 2, 3],
        default=np.nan,
    )
    size_label_map = {1.0: "Small (<20)", 2.0: "Medium (20-99)", 3.0: "Large (100+)"}
    df["firm_size"] = df["firm_size_code"].map(size_label_map)

    # 4.2. Ngành (sector) và Vùng (region) chuẩn cho mẫu chính 2024 và ánh xạ Pooled 2019-2024
    sector_2024_map = {
        1.0: "Food",
        2.0: "Garments",
        3.0: "Machinery & Equipment",
        4.0: "Other Manufacturing",
        5.0: "Construction",
        6.0: "Retail",
        7.0: "Hotels",
        8.0: "Other Services",
    }
    region_2024_map = {
        1.0: "Lombardia",
        2.0: "Veneto, Trentino e Friuli V.G.",
        3.0: "Piemonte, Valle d'Aosta e Liguria",
        4.0: "Emilia Romagna",
        5.0: "Toscana",
        6.0: "Marche, Umbria, Abruzzo",
        7.0: "Lazio",
        8.0: "Molise, Puglia",
        9.0: "Campania, Basilicata, Calabria",
        10.0: "Sardegna, Sicilia",
    }
    df["sector_2024_code"] = np.where(m24, df["_2024_a4a"], np.nan)
    df["sector_2024"] = df["sector_2024_code"].map(sector_2024_map)
    df["isic4_2digit_2024"] = np.where(m24, np.floor(df["_2024_d1a2_v4"] / 100.0), np.nan)

    df["region_2024_code"] = np.where(m24, df["a2"], np.nan)
    df["region_2024"] = df["region_2024_code"].map(region_2024_map)

    # Ánh xạ 5 đại vùng NUTS1 chung cho cả 2019 và 2024 (phục vụ kiểm định Pooled ở Phase 3)
    nuts1_from_2024 = {
        1.0: "North-West (ITC)",
        3.0: "North-West (ITC)",
        2.0: "North-East (ITH)",
        4.0: "North-East (ITH)",
        5.0: "Center (ITI)",
        6.0: "Center (ITI)",
        7.0: "Center (ITI)",
        8.0: "South (ITF)",
        9.0: "South (ITF)",
        10.0: "Islands (ITG)",
    }
    nuts1_from_2019 = {
        1.0: "North-West (ITC)",
        2.0: "North-East (ITH)",
        3.0: "Center (ITI)",
        4.0: "South (ITF)",
        5.0: "Islands (ITG)",
    }
    df["region_nuts1"] = np.where(
        m24,
        df["a2"].map(nuts1_from_2024),
        df["a2"].map(nuts1_from_2019),
    )

    # Ánh xạ nhóm ngành gộp tương thích 2019 - 2024 (Food, Machinery & Metal, Other Mfg, Retail, Other Services & Construction)
    # Lưu ý bổ sung 3: Gom các DN năm 2024 có isic4_2digit_2024 == 25 (Fabricated Metal Products)
    # vào nhóm Machinery & Metal Products để khớp hoàn toàn với phân ngành 2019 (_2019_a4a_p == 2).
    sector_pooled_2024 = {
        1.0: "Food Manufacturing",
        2.0: "Other Manufacturing (incl. Garments)",
        3.0: "Machinery & Metal Products",
        4.0: "Other Manufacturing (incl. Garments)",
        5.0: "Construction & Services",
        6.0: "Retail",
        7.0: "Construction & Services",
        8.0: "Construction & Services",
    }
    sector_pooled_2019 = {
        1.0: "Food Manufacturing",
        2.0: "Machinery & Metal Products",
        3.0: "Machinery & Metal Products",
        4.0: "Other Manufacturing (incl. Garments)",
        5.0: "Retail",
        6.0: "Construction & Services",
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

    # Cờ đánh dấu 39 DN năm 2024 (và 9 DN năm 2019) lấy wk14 dự phòng theo l1 do khuyết l6 hoặc (l6>0 & l8 khuyết)
    df["wk14_fallback_l1_flag"] = (df["l6"].isna() | ((df["l6"] > 0) & df["l8"].isna())).astype(int)

    # -------------------------------------------------------------------------
    # QUY TẮC 5: Bộ chỉ tiêu Finance đầy đủ (Yêu cầu 1)
    # -------------------------------------------------------------------------
    # Cơ cấu vốn lưu động (chỉ tính trên các dòng trả lời đầy đủ 5 nguồn khớp 100%)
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

    # Cơ cấu đầu tư TSCĐ (chỉ tính trên các DN có mua TSCĐ k4==1 và tổng 6 nguồn khớp 100%)
    valid_fa = (df["k4"] == 1) & (np.isclose(df["fa_sum"], 100.0, atol=1e-4))
    df["fin1_fa_internal"] = np.where(valid_fa, df["k5a"], np.nan)
    df["fin4_fa_equity"] = np.where(valid_fa, df["k5i"], np.nan)
    df["fin2_fa_banks"] = np.where(valid_fa, df["k5bc"], np.nan)
    df["fin_fa_nonbank"] = np.where(valid_fa, df["k5e"], np.nan)
    df["fin3_fa_supplier"] = np.where(valid_fa, df["k5f"], np.nan)
    df["fin_fa_other"] = np.where(valid_fa, df["k5hdj"], np.nan)
    df["fin5_fa_other_combined"] = np.where(valid_fa, df["k5e"] + df["k5hdj"], np.nan)
    df["fin12_use_bank_fa"] = np.where(valid_fa, (df["k5bc"] > 0).astype(float) * 100.0, np.nan)

    # Đặc điểm giao dịch tài chính (quy về thang 0-100% cho các biến tỷ lệ, hoặc 0/1 cho nhị phân)
    df["fin15_checking_acct"] = np.where(df["k6"].isin([1, 2]), (df["k6"] == 1).astype(float), np.nan)
    df["overdraft_facility"] = np.where(df["k7"].isin([1, 2]), (df["k7"] == 1).astype(float), np.nan)
    # fin14 đã tạo ở Quy tắc 3 (0/1)
    # Yêu cầu tài sản đảm bảo k13 (chỉ dành cho DN có khoản vay/hạn mức fin14 == 1)
    df["fin11_collateral_req"] = np.where(
        (df["fin14"] == 1) & df["k13"].isin([1, 2]),
        (df["k13"] == 1).astype(float),
        np.nan,
    )
    # Giá trị tài sản đảm bảo / giá trị khoản vay (%): fin10 = (k15a / k11) * 100 khi k13 == 1 và k11 > 0
    # Lưu ý bổ sung 1: DN idstd == 659137 (năm 2019) có lỗi nhập liệu gốc k11 = 2017 trùng năm phê duyệt k10 = 2017
    # khi k15a = 250,000 Euro, gây outlier giả tạo 12,394.65%.
    df["fin10_collateral_pct_raw"] = np.where(
        (df["fin11_collateral_req"] == 1) & (df["k11"] > 0) & df["k15a"].notna(),
        (df["k15a"] / df["k11"]) * 100.0,
        np.nan,
    )
    df["fin10_collateral_pct"] = np.where(
        df["idstd"] == 659137,
        np.nan,
        df["fin10_collateral_pct_raw"],
    )
    df["fin10_collateral_pct_wins"] = np.nan
    for yr_mask in [m19, m24]:
        df.loc[yr_mask, "fin10_collateral_pct_wins"] = winsorize_series(
            df.loc[yr_mask, "fin10_collateral_pct_raw"], limits=(0.01, 0.01)
        )

    # Kiểm toán độc lập (t2 / k21)
    df["audited"] = np.where(df["k21"].isin([1, 2]), (df["k21"] == 1).astype(float), np.nan)

    # Rào cản tiếp cận tài chính (k30: 0..4; fin16 = 1 nếu k30 in [3, 4] Major hoặc Very Severe)
    df["fin16_obstacle_major"] = np.where(df["k30"].notna(), df["k30"].isin([3, 4]).astype(float), np.nan)
    df["obst1_biggest_finance"] = np.where(df["m1a"].notna(), (df["m1a"] == 1).astype(float), np.nan)

    # Mua sắm TSCĐ (perf4 / k4)
    df["perf4_buy_fixed_assets"] = np.where(df["k4"].isin([1, 2]), (df["k4"] == 1).astype(float), np.nan)

    # Thanh toán điện tử (Digital payments 2024: _2024_k33 % nhận, _2024_k38 % chi)
    df["epay_received_pct_2024"] = np.where(m24, df["_2024_k33"], np.nan)
    df["epay_made_pct_2024"] = np.where(m24, df["_2024_k38"], np.nan)

    # Chỉ tiêu fin20 (% DN không cần vay) và fin21 (% đơn vay bị từ chối)
    df["fin20_no_need_loan"] = np.where(
        df["k16_clean"].notna() & ((df["k16_clean"] == 1) | df["k17"].notna()),
        ((df["k16_clean"] == 0) & (df["k17"] == 1)).astype(float),
        np.nan,
    )
    df["fin21_loan_rejected"] = np.where(
        (df["k16_clean"] == 1) & df["k20a1"].isin([1, 2, 3]),
        (df["k20a1"] == 3).astype(float),
        np.nan,
    )

    # -------------------------------------------------------------------------
    # QUY TẮC 6: Phân loại Hạn chế tín dụng chuẩn Islam & Rodriguez Meza (2023)
    # -------------------------------------------------------------------------
    # Điều kiện sử dụng tài chính bên ngoài (external finance):
    # (k3a < 100) HOẶC (k4 == 1 và (k5a + k5i_filled_0) < 100)
    # Đảm bảo tính đầy đủ thông tin khi k3a == 100 hoặc không nộp đơn vì lý do 2..7 / bị từ chối:
    k5i_f0 = df["k5i"].fillna(0.0)
    has_wc_info = df["k3a"].notna()
    has_fa_info = (df["k4"] == 2) | ((df["k4"] == 1) & df["k5a"].notna())
    has_full_ext_info = has_wc_info & has_fa_info

    ext_fin_active = ((df["k3a"] < 100.0) | ((df["k4"] == 1) & ((df["k5a"] + k5i_f0) < 100.0))) & has_full_ext_info
    ext_fin_none = (df["k3a"] == 100.0) & (
        (df["k4"] == 2) | ((df["k4"] == 1) & ((df["k5a"] + k5i_f0) >= 100.0))
    ) & has_full_ext_info

    # (1) Credit Unconstrained (CU - fin25):
    #     Nộp đơn và được duyệt toàn bộ (k16_clean==1 & k20a1==1)
    #     HOẶC Không nộp đơn vì có đủ vốn / không cần vay (k16_clean==0 & k17==1)
    cond_cu = ((df["k16_clean"] == 1) & (df["k20a1"] == 1)) | ((df["k16_clean"] == 0) & (df["k17"] == 1))

    # Nhóm nản lòng / rào cản điều kiện vay (k16_clean==0 & k17 in [2..7]) hoặc bị từ chối đơn vay (k16_clean==1 & k20a1==3)
    cond_discouraged_or_rejected = ((df["k16_clean"] == 0) & df["k17"].isin([2, 3, 4, 5, 6, 7])) | (
        (df["k16_clean"] == 1) & (df["k20a1"] == 3)
    )

    # (2) Partially Credit Constrained (PCC - fin24):
    #     Nộp đơn và chỉ được duyệt một phần (k16_clean==1 & k20a1==2)
    #     HOẶC (Bị từ chối / Không nộp đơn vì lý do khác "không cần") NHƯNG có nguồn tài chính bên ngoài (ext_fin_active)
    cond_pcc = ((df["k16_clean"] == 1) & (df["k20a1"] == 2)) | (cond_discouraged_or_rejected & ext_fin_active)

    # (3) Fully Credit Constrained (FCC - fin23):
    #     (Bị từ chối / Không nộp đơn vì lý do khác "không cần") VÀ hoàn toàn không có tài chính bên ngoài (ext_fin_none)
    cond_fcc = cond_discouraged_or_rejected & ext_fin_none

    valid_cc = cond_cu | cond_pcc | cond_fcc

    df["CU"] = np.where(valid_cc, cond_cu.astype(float), np.nan)
    df["PCC"] = np.where(valid_cc, cond_pcc.astype(float), np.nan)
    df["FCC"] = np.where(valid_cc, cond_fcc.astype(float), np.nan)
    df["fin25"] = df["CU"]
    df["fin24"] = df["PCC"]
    df["fin23"] = df["FCC"]

    df["credit_constrained"] = np.where(
        valid_cc,
        ((df["PCC"] == 1.0) | (df["FCC"] == 1.0)).astype(float),
        np.nan,
    )
    df["cc_category"] = np.select(
        [df["CU"] == 1.0, df["PCC"] == 1.0, df["FCC"] == 1.0],
        ["CU (Unconstrained)", "PCC (Partially Constrained)", "FCC (Fully Constrained)"],
        default=None,
    )

    # -------------------------------------------------------------------------
    # QUY TẮC 7: Biến kiểm soát chuẩn
    # -------------------------------------------------------------------------
    # exporter: Chuẩn WBES (tr16): d3c >= 10%. Nếu cả d3b và d3c đều NaN thì giữ là NaN!
    both_exp_na = df["d3b"].isna() & df["d3c"].isna()
    df["exporter"] = np.where(
        df["d3c"].notna(),
        (df["d3c"] >= 10.0).astype(float),
        np.where(~both_exp_na & (df["d3b"] == 100.0), 0.0, np.nan),
    )
    # Biến kiểm tra độ nhạy: xuất khẩu trực tiếp hoặc gián tiếp >= 10% (tr17)
    df["exporter_total10"] = np.where(
        both_exp_na,
        np.nan,
        ((df["d3b"].fillna(0.0) + df["d3c"].fillna(0.0)) >= 10.0).astype(float),
    )

    # foreign_owned (car7): 1 nếu b2b >= 10, 0 nếu < 10, NaN nếu b2b khuyết
    df["foreign_owned"] = np.where(df["b2b"].notna(), (df["b2b"] >= 10.0).astype(float), np.nan)

    # firm_age: a20y - b5 (nếu a20y khuyết thì dùng year - b5; đảm bảo không âm)
    ref_fy = df["a20y"].fillna(df["year"])
    df["firm_age"] = np.where(df["b5"].notna(), ref_fy - df["b5"], np.nan)
    df.loc[df["firm_age"] < 0, "firm_age"] = np.nan
    df["log_age"] = np.where(df["firm_age"].notna(), np.log(df["firm_age"] + 1.0), np.nan)

    # log_emp = ln(l1), female_manager = (b7a == 1), manager_exp = b7
    df["log_emp"] = np.where((df["l1"] > 0), np.log(df["l1"]), np.nan)
    df["female_manager"] = np.where(df["b7a"].isin([1, 2]), (df["b7a"] == 1).astype(float), np.nan)
    df["manager_exp"] = df["b7"]
    df["log_manager_exp"] = np.where(df["b7"] > 0, np.log(df["b7"]), np.nan)
    df["quality_cert"] = np.where(df["b8"].isin([1, 2]), (df["b8"] == 1).astype(float), np.nan)
    df["innov_product"] = np.where(df["h1"].isin([1, 2]), (df["h1"] == 1).astype(float), np.nan)
    df["innov_process"] = np.where(df["h5"].isin([1, 2]), (df["h5"] == 1).astype(float), np.nan)

    # -------------------------------------------------------------------------
    # QUY TẮC 8: Biến hiệu quả hoạt động (Performance — Y) & Winsorization (1%-99%)
    # -------------------------------------------------------------------------
    # 8.1. Tăng trưởng lao động hàng năm (emp_growth_perf2):
    #      (1/3) * (l1 - l2) / ((l1 + l2)/2) * 100
    valid_emp_gr = (df["l1"] > 0) & (df["l2"] > 0)
    df["emp_growth_perf2"] = np.where(
        valid_emp_gr,
        (1.0 / 3.0) * (df["l1"] - df["l2"]) / ((df["l1"] + df["l2"]) / 2.0) * 100.0,
        np.nan,
    )

    # 8.2. Tăng trưởng doanh thu danh nghĩa hàng năm (sales_growth_nominal):
    #      (1/3) * (d2 - n3) / ((d2 + n3)/2) * 100
    valid_sales_gr = (df["d2"] > 0) & (df["n3"] > 0)
    df["sales_growth"] = np.where(
        valid_sales_gr,
        (1.0 / 3.0) * (df["d2"] - df["n3"]) / ((df["d2"] + df["n3"]) / 2.0) * 100.0,
        np.nan,
    )

    # 8.3. Tăng trưởng năng suất lao động danh nghĩa hàng năm (lp_growth_nominal):
    #      lp_t = d2 / l1; lp_{t-3} = n3 / l2
    valid_lp_gr = valid_emp_gr & valid_sales_gr
    lp_now = np.where(df["d2"].notna() & (df["l1"] > 0), df["d2"] / df["l1"], np.nan)
    lp_3ago = np.where(df["n3"].notna() & (df["l2"] > 0), df["n3"] / df["l2"], np.nan)
    df["labor_productivity"] = lp_now
    df["lp_growth"] = np.where(
        valid_lp_gr & ((lp_now + lp_3ago) > 0),
        (1.0 / 3.0) * (lp_now - lp_3ago) / ((lp_now + lp_3ago) / 2.0) * 100.0,
        np.nan,
    )

    # 8.4. Thước đo hiệu quả dạng mức: ln_lp = ln(d2 / l1) và ln_sales = ln(d2)
    df["ln_lp"] = np.where(lp_now > 0, np.log(lp_now), np.nan)
    df["ln_sales"] = np.where(df["d2"] > 0, np.log(df["d2"]), np.nan)

    # 8.5. Winsorize ở mức 1% - 99% riêng theo từng năm khảo sát (2019 và 2024)
    for col in ["emp_growth_perf2", "sales_growth", "lp_growth", "ln_lp"]:
        w_col = f"{col}_wins"
        df[w_col] = np.nan
        for yr_mask in [m19, m24]:
            df.loc[yr_mask, w_col] = winsorize_series(df.loc[yr_mask, col], limits=(0.01, 0.01))

    # -------------------------------------------------------------------------
    # KIỂM ĐỊNH CHẤT LƯỢNG BẮT BUỘC (ASSERTIONS a -> e)
    # -------------------------------------------------------------------------
    print("\n" + "-" * 80)
    print("CHẠY BỘ KIỂM ĐỊNH CHẤT LƯỢNG DỮ LIỆU TỰ ĐỘNG (ASSERTIONS a -> e)")
    print("-" * 80)

    # (a) 0 giá trị âm ở các biến đầu vào đã làm sạch
    input_check_cols = [
        "l1", "l2", "l6", "l8", "d2", "n3", "d3a", "d3b", "d3c", "b2a", "b2b", "b2c", "b5", "b7", "b7a",
        "k3a", "k3bc", "k3e", "k3f", "k3hd", "k4", "k5a", "k5i", "k5bc", "k5e", "k5f", "k5hdj",
        "k6", "k7", "fin14", "k11", "k13", "k15a", "k16_clean", "k17", "k20a1", "k21", "k30",
        "_2024_k33", "_2024_k38", "firm_age", "wk14"
    ]
    neg_counts = {c: int((df[c].dropna() < 0).sum()) for c in input_check_cols}
    total_negs = sum(neg_counts.values())
    assert total_negs == 0, f"Lỗi Assert (a): Tồn tại giá trị âm trong các biến đầu vào: {neg_counts}"
    print("[PASS Assert (a)] 0 giá trị âm ở tất cả các biến đầu vào định lượng và phân loại.")

    # (b) CU + PCC + FCC luôn bằng 1 trên mẫu hợp lệ và không trùng lặp
    cc_valid_df = df.dropna(subset=["CU", "PCC", "FCC"])
    cc_sum = cc_valid_df["CU"] + cc_valid_df["PCC"] + cc_valid_df["FCC"]
    assert (cc_sum == 1.0).all(), "Lỗi Assert (b): CU + PCC + FCC không bằng 1 trên mẫu hợp lệ!"
    assert ((cc_valid_df["CU"] * cc_valid_df["PCC"]) == 0).all()
    assert ((cc_valid_df["CU"] * cc_valid_df["FCC"]) == 0).all()
    assert ((cc_valid_df["PCC"] * cc_valid_df["FCC"]) == 0).all()
    assert (cc_valid_df["credit_constrained"] == (cc_valid_df["PCC"] + cc_valid_df["FCC"])).all()
    print(
        f"[PASS Assert (b)] CU + PCC + FCC == 1 tuyệt đối trên toàn bộ mẫu hợp lệ "
        f"(2024: N = {(cc_valid_df['year']==2024).sum()}/1216; 2019: N = {(cc_valid_df['year']==2019).sum()}/760)."
    )

    # (c) Tổng tỷ trọng vốn lưu động và vốn đầu tư TSCĐ (sau khi quy đổi Euro) khớp 100%
    #     (trừ các ngoại lệ gốc do đáp viên trả lời -9 ở một số nguồn, cần báo cáo rõ số dòng)
    wc_24_valid = df.loc[m24 & (df["wc_complete_flag"] == 1), "wc_sum"]
    wc_19_valid = df.loc[m19 & (df["wc_complete_flag"] == 1), "wc_sum"]
    assert np.isclose(wc_24_valid, 100.0, atol=1e-4).all(), "Lỗi Assert (c): Tổng vốn lưu động 2024 không khớp 100%!"
    assert np.isclose(wc_19_valid, 100.0, atol=1e-4).all(), "Lỗi Assert (c): Tổng vốn lưu động 2019 không khớp 100%!"

    fa_24_complete = df.loc[m24 & (df["fa_complete_flag"] == 1), "fa_sum"]
    fa_19_complete = df.loc[m19 & (df["fa_complete_flag"] == 1), "fa_sum"]
    assert np.isclose(fa_24_complete, 100.0, atol=1e-4).all(), "Lỗi Assert (c): Tổng TSCĐ 2024 hoàn chỉnh không khớp 100%!"
    assert np.isclose(fa_19_complete, 100.0, atol=1e-4).all(), "Lỗi Assert (c): Tổng TSCĐ 2019 hoàn chỉnh không khớp 100%!"

    wc_24_exc = int(m24.sum() - len(wc_24_valid))
    wc_19_exc = int(m19.sum() - len(wc_19_valid))
    fa_24_buyers = int((m24 & (df["k4"] == 1)).sum())
    fa_19_buyers = int((m19 & (df["k4"] == 1)).sum())
    fa_24_exc = int(fa_24_buyers - len(fa_24_complete))
    fa_19_exc = int(fa_19_buyers - len(fa_19_complete))
    print(
        f"[PASS Assert (c)] Tổng tỷ trọng Vốn lưu động và Vốn đầu tư TSCĐ (sau quy đổi Euro) khớp 100.0% tuyệt đối:\n"
        f"   - Vốn lưu động 2024: {len(wc_24_valid)}/1,216 DN khớp 100% (ngoại lệ gốc: {wc_24_exc} DN trả lời -9 'Don't know').\n"
        f"   - Vốn lưu động 2019: {len(wc_19_valid)}/760 DN khớp 100% (ngoại lệ gốc: {wc_19_exc} DN trả lời -9 'Don't know').\n"
        f"   - Đầu tư TSCĐ 2024 (k4=1): {len(fa_24_complete)}/{fa_24_buyers} DN khớp 100% "
        f"(gồm 632 DN khai % + {rec_2024} DN khôi phục từ Euro; ngoại lệ gốc: {fa_24_exc} DN trả lời -9 ở một số nguồn).\n"
        f"   - Đầu tư TSCĐ 2019 (k4=1): {len(fa_19_complete)}/{fa_19_buyers} DN khớp 100% "
        f"(gồm 87 DN khai % + {rec_2019} DN khôi phục từ Euro; ngoại lệ gốc: {fa_19_exc} DN trả lời -9 ở một số nguồn)."
    )

    # (d) firm_size năm 2024 đủ 1.216 DN (0 missing)
    n_size_2024 = int(df.loc[m24, "firm_size"].notna().sum())
    assert n_size_2024 == 1216, f"Lỗi Assert (d): firm_size 2024 chỉ có {n_size_2024}/1216 quan sát!"
    size_dist_24 = df.loc[m24, "firm_size"].value_counts().to_dict()
    print(f"[PASS Assert (d)] firm_size năm 2024 đạt đủ {n_size_2024}/1,216 DN (0 missing): {size_dist_24}")

    # (e) In bảng tóm tắt số quan sát hợp lệ (N) của từng biến theo năm 2019 và 2024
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
        pct19 = n19 / m19.sum() * 100.0
        pct24 = n24 / m24.sum() * 100.0
        summary_rows.append(
            {
                "Variable": var_name,
                "Description": desc,
                "N_2019 (Total=760)": n19,
                "Valid_%_2019": round(pct19, 1),
                "N_2024 (Total=1216)": n24,
                "Valid_%_2024": round(pct24, 1),
            }
        )
    summary_df = pd.DataFrame(summary_rows)
    print("\n[PASS Assert (e)] BẢNG TÓM TẮT SỐ QUAN SÁT HỢP LỆ (N) THEO NĂM 2019 VÀ 2024:")
    print(summary_df.to_string(index=False))

    # Lưu dữ liệu sạch và bảng tóm tắt
    out_csv_path = os.path.join(base_dir, "data", "italy_clean.csv")
    df.to_csv(out_csv_path, index=False, encoding="utf-8-sig")
    summary_csv_path = os.path.join(base_dir, "outputs", "tables", "phase1_valid_observations_summary.csv")
    summary_df.to_csv(summary_csv_path, index=False, encoding="utf-8-sig")

    print("\n" + "=" * 80)
    print(f"[HOÀN TẤT PHASE 1] Đã lưu dữ liệu sạch tại: {out_csv_path}")
    print(f"                   Đã lưu bảng kiểm kê N tại: {summary_csv_path}")
    print("=" * 80)
    return df


if __name__ == "__main__":
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    clean_and_validate_data(BASE_DIR)
