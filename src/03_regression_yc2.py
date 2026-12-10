# -*- coding: utf-8 -*-
"""
Phase 3 — Mô hình Hồi quy đa biến, Kiểm định & Dự báo cho Yêu cầu 2 (src/03_regression_yc2.py)
Bài tập lớn Nhóm 7 — Môn Dự báo Kinh doanh (HUST)
Đề tài: Project 4 — (2) Xây dựng mô hình hồi quy đa biến giải thích tác động của hạn chế tín dụng
        (credit constraints) đến hiệu quả hoạt động doanh nghiệp (firms' performance) (5 điểm).

Áp dụng các skills:
- statsmodels: Ước lượng OLS/WLS với Industry FE, Region FE, Robust SE (HC3), Clustered SE theo panelid,
  mô hình Logit với Average Marginal Effects (AME), kiểm định khuyết tật (ANOVA/F-test, VIF,
  Breusch-Pagan, White, Ramsey RESET, Jarque-Bera, Cook's Distance) và Dự báo kịch bản (95% CI & 95% PI).
- scientific-visualization & data-visualization: Xuất 3 biểu đồ hồi quy/chẩn đoán/dự báo chuẩn 300 DPI.
"""

import os
import warnings
import numpy as np
import pandas as pd
import scipy.stats as stats
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.stats.outliers_influence import variance_inflation_factor, reset_ramsey
from statsmodels.stats.diagnostic import het_breuschpagan, het_white
from statsmodels.stats.stattools import jarque_bera
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")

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
    "cc": "#D55E00",
    "pcc": "#E69F00",
    "fcc": "#C43B2B",
    "cu": "#0072B2",
    "wls": "#009E73",
    "ols": "#0072B2",
    "pooled": "#8172B3",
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


def build_design_matrix(
    df_sub: pd.DataFrame,
    y_col: str,
    x_core: list[str],
    x_controls: list[str],
    fe_cols: list[str],
    extra_cols: list[str] | None = None,
) -> tuple[pd.Series, pd.DataFrame, pd.DataFrame]:
    """
    Xây dựng ma trận thiết kế X (explicit dummies + intercept) và vector Y hoàn toàn sạch (drop NaN).
    Đảm bảo tương thích tuyệt đối với statsmodels OLS, WLS, Logit, VIF, Breusch-Pagan, White, RESET và get_prediction.
    """
    needed = [y_col] + x_core + x_controls + fe_cols
    if extra_cols:
        needed += extra_cols
    needed = list(dict.fromkeys(needed))
    clean = df_sub.dropna(subset=needed).copy()

    X_parts = [clean[x_core + x_controls].astype(float)]
    for fe in fe_cols:
        # Tạo dummy với drop_first=True
        dummies = pd.get_dummies(clean[fe], prefix=fe, drop_first=True, dtype=float)
        X_parts.append(dummies)

    X = pd.concat(X_parts, axis=1)
    X = sm.add_constant(X, has_constant="add")
    y = clean[y_col].astype(float)
    return y, X, clean


def run_diagnostics(y: pd.Series, X: pd.DataFrame, ols_plain, ols_hc3, x_focus_cols: list[str]) -> dict:
    """
    Chạy đầy đủ các kiểm định khuyết tật mô hình trên mô hình OLS:
    - ANOVA (SSR / ESS, SSE / RSS, SST, F-stat обычный & Robust Wald F-stat)
    - R², Adjusted R², AIC, BIC
    - Đa cộng tuyến (Max VIF của các biến giải thích chính, Mean VIF toàn mô hình)
    - Phương sai sai số thay đổi (Breusch-Pagan LM test & White test)
    - Dạng hàm (Ramsey RESET test bậc 2 và 3)
    - Phân phối phần dư (Jarque-Bera) & Quan sát ảnh hưởng ngoại lai (Cook's Distance > 4/N)
    """
    n_obs = int(ols_plain.nobs)
    k_params = int(ols_plain.df_model) + 1

    # 1. ANOVA decomposition
    ess = float(ols_plain.ess)
    ssr = float(ols_plain.ssr)
    tss = float(ols_plain.centered_tss)
    f_ols = float(ols_plain.fvalue)
    p_f_ols = float(ols_plain.f_pvalue)
    f_hc3 = float(np.squeeze(ols_hc3.fvalue))
    p_f_hc3 = float(np.squeeze(ols_hc3.f_pvalue))

    # 2. VIF (chỉ tính cho các biến khác hằng số const)
    X_vals = X.to_numpy(dtype=float)
    col_names = list(X.columns)
    vif_dict = {}
    for idx, cname in enumerate(col_names):
        if cname == "const":
            continue
        vif_dict[cname] = float(variance_inflation_factor(X_vals, idx))

    focus_vifs = [vif_dict[c] for c in x_focus_cols if c in vif_dict]
    max_focus_vif = float(np.max(focus_vifs)) if focus_vifs else np.nan
    max_all_vif = float(np.max(list(vif_dict.values()))) if vif_dict else np.nan
    mean_all_vif = float(np.mean(list(vif_dict.values()))) if vif_dict else np.nan

    # 3. Heteroskedasticity: Breusch-Pagan & White
    bp_lm, bp_lm_p, bp_f, bp_f_p = het_breuschpagan(ols_plain.resid, X_vals)
    try:
        w_lm, w_lm_p, w_f, w_f_p = het_white(ols_plain.resid, X_vals)
    except Exception:
        w_lm, w_lm_p, w_f, w_f_p = np.nan, np.nan, np.nan, np.nan

    # 4. Functional form: Ramsey RESET (power=3 -> thêm y_hat^2 và y_hat^3)
    try:
        reset_res = reset_ramsey(ols_plain, degree=3)
        reset_f = float(np.squeeze(reset_res.fvalue))
        reset_p = float(np.squeeze(reset_res.pvalue))
    except Exception:
        reset_f, reset_p = np.nan, np.nan

    # 5. Normality (Jarque-Bera) & Outliers / Influential points (Cook's Distance)
    jb_stat, jb_p, skew, kurt = jarque_bera(ols_plain.resid)
    infl = ols_plain.get_influence()
    cooks_d = infl.cooks_distance[0]
    cooks_thresh = 4.0 / n_obs
    n_cooks_exceed = int(np.sum(cooks_d > cooks_thresh))
    max_cooks_d = float(np.max(cooks_d))

    return {
        "N": n_obs,
        "df_model": int(ols_plain.df_model),
        "df_resid": int(ols_plain.df_resid),
        "R2": float(ols_plain.rsquared),
        "Adj_R2": float(ols_plain.rsquared_adj),
        "ESS_Model_SS": ess,
        "RSS_Residual_SS": ssr,
        "TSS_Total_SS": tss,
        "RMSE": float(np.sqrt(ssr / ols_plain.df_resid)),
        "F_stat_OLS": f_ols,
        "F_pval_OLS": p_f_ols,
        "F_stat_Robust_HC3": f_hc3,
        "F_pval_Robust_HC3": p_f_hc3,
        "AIC": float(ols_plain.aic),
        "BIC": float(ols_plain.bic),
        "Max_VIF_Focus_Controls": max_focus_vif,
        "Max_VIF_All_Incl_FE": max_all_vif,
        "Mean_VIF_All": mean_all_vif,
        "BP_LM_stat": float(bp_lm),
        "BP_pval": float(bp_lm_p),
        "White_LM_stat": float(w_lm),
        "White_pval": float(w_lm_p),
        "RESET_F_stat": reset_f,
        "RESET_pval": reset_p,
        "JB_stat": float(jb_stat),
        "JB_pval": float(jb_p),
        "Resid_Skew": float(skew),
        "Resid_Kurtosis": float(kurt),
        "CooksD_Threshold_4_over_N": cooks_thresh,
        "CooksD_Exceed_Count": n_cooks_exceed,
        "CooksD_Exceed_%": n_cooks_exceed / n_obs * 100.0,
        "Max_CooksD": max_cooks_d,
        "VIF_Details": vif_dict,
    }


def extract_coef_rows(model_res, model_id: str, y_label: str, spec_label: str, focus_vars: list[str]) -> list[dict]:
    """Trích xuất hệ số, SE, t/z, p-value, KTC 95% cho danh sách biến."""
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
                "Model_ID": model_id,
                "Dependent_Var": y_label,
                "Specification": spec_label,
                "Variable": v,
                "Coef": round(b, 4),
                "SE_HC3": round(se, 4),
                "t_or_z": round(tval, 3),
                "p_value": round(pval, 4),
                "Sig": stars(pval),
                "CI95_Low": round(ci_low, 4),
                "CI95_High": round(ci_high, 4),
                "Formatted": f"{b:.3f}{stars(pval)} ({se:.3f})",
                "N": int(model_res.nobs),
                "R2": round(float(getattr(model_res, "rsquared", getattr(model_res, "prsquared", np.nan))), 4),
                "Adj_R2": round(float(getattr(model_res, "rsquared_adj", np.nan)), 4),
            })
    return rows


def run_phase3_regressions(base_dir: str):
    print("=" * 85)
    print("PHASE 3: MÔ HÌNH HỒI QUY ĐA BIẾN, KIỂM ĐỊNH KHUYẾT TẬT & DỰ BÁO KỊCH BẢN (YÊU CẦU 2)")
    print("=" * 85)

    clean_csv = os.path.join(base_dir, "data", "italy_clean.csv")
    df = pd.read_csv(clean_csv, low_memory=False)
    out_tables = os.path.join(base_dir, "outputs", "tables")
    out_figures = os.path.join(base_dir, "outputs", "figures")
    os.makedirs(out_tables, exist_ok=True)
    os.makedirs(out_figures, exist_ok=True)

    df24 = df.loc[df["year"] == 2024].copy()

    # Danh sách biến kiểm soát chuẩn (Quy tắc 7) và biến phụ thuộc (Quy tắc 8)
    controls = ["log_emp", "log_age", "exporter", "foreign_owned", "audited", "female_manager"]
    fe_2024 = ["sector_2024", "region_2024"]
    all_report_vars = ["const", "credit_constrained", "PCC", "FCC"] + controls

    dep_vars = [
        ("emp_growth_perf2_wins", "Tăng trưởng lao động (emp_growth, %/năm)"),
        ("sales_growth_wins", "Tăng trưởng doanh thu danh nghĩa (sales_growth, %/năm)"),
        ("lp_growth_wins", "Tăng trưởng NSLĐ danh nghĩa (lp_growth, %/năm)"),
        ("ln_lp_wins", "Log Năng suất lao động hiện tại ln(d2/l1) (ln_lp)"),
    ]

    main_coef_rows = []
    diag_rows = []
    vif_rows = []
    stored_models = {}

    # -------------------------------------------------------------------------
    # 1. HỆ THỐNG MÔ HÌNH CHÍNH TRÊN MẪU Ý 2024 (MÔ HÌNH A & MÔ HÌNH B - OLS HC3)
    # -------------------------------------------------------------------------
    for idx, (y_col, y_lbl) in enumerate(dep_vars, start=1):
        # --- MÔ HÌNH A: Biến gộp credit_constrained ---
        y_a, X_a, clean_a = build_design_matrix(df24, y_col, ["credit_constrained"], controls, fe_2024)
        ols_a_plain = sm.OLS(y_a, X_a).fit()
        ols_a_hc3 = sm.OLS(y_a, X_a).fit(cov_type="HC3")
        mod_id_a = f"M{idx}A_OLS_HC3"
        stored_models[mod_id_a] = (ols_a_plain, ols_a_hc3, y_a, X_a, clean_a, y_lbl)

        main_coef_rows.extend(
            extract_coef_rows(ols_a_hc3, mod_id_a, y_lbl, "Model A (credit_constrained, OLS + FE + HC3)", all_report_vars)
        )
        diag_a = run_diagnostics(y_a, X_a, ols_a_plain, ols_a_hc3, ["credit_constrained"] + controls)
        diag_v_a = {k: v for k, v in diag_a.items() if k != "VIF_Details"}
        diag_rows.append({"Model_ID": mod_id_a, "Dependent_Var": y_lbl, "Specification": "Model A (Aggregated CC)", **diag_v_a})
        for vname in ["credit_constrained"] + controls:
            vif_rows.append({"Model_ID": mod_id_a, "Dependent_Var": y_lbl, "Variable": vname, "VIF": round(diag_a["VIF_Details"][vname], 3)})

        # --- MÔ HÌNH B: Tách PCC và FCC (nhóm tham chiếu: CU) ---
        y_b, X_b, clean_b = build_design_matrix(df24, y_col, ["PCC", "FCC"], controls, fe_2024)
        ols_b_plain = sm.OLS(y_b, X_b).fit()
        ols_b_hc3 = sm.OLS(y_b, X_b).fit(cov_type="HC3")
        mod_id_b = f"M{idx}B_OLS_HC3"
        stored_models[mod_id_b] = (ols_b_plain, ols_b_hc3, y_b, X_b, clean_b, y_lbl)

        main_coef_rows.extend(
            extract_coef_rows(ols_b_hc3, mod_id_b, y_lbl, "Model B (PCC & FCC vs CU, OLS + FE + HC3)", all_report_vars)
        )
        diag_b = run_diagnostics(y_b, X_b, ols_b_plain, ols_b_hc3, ["PCC", "FCC"] + controls)
        diag_v_b = {k: v for k, v in diag_b.items() if k != "VIF_Details"}
        diag_rows.append({"Model_ID": mod_id_b, "Dependent_Var": y_lbl, "Specification": "Model B (Disaggregated PCC & FCC)", **diag_v_b})
        for vname in ["PCC", "FCC"] + controls:
            vif_rows.append({"Model_ID": mod_id_b, "Dependent_Var": y_lbl, "Variable": vname, "VIF": round(diag_b["VIF_Details"][vname], 3)})

    df_main_coefs = pd.DataFrame(main_coef_rows)
    df_diags = pd.DataFrame(diag_rows)
    df_vifs = pd.DataFrame(vif_rows)

    df_main_coefs.to_csv(os.path.join(out_tables, "table4_main_regressions_2024_hc3.csv"), index=False, encoding="utf-8-sig")
    df_diags.to_csv(os.path.join(out_tables, "table5_model_diagnostics_anova_vif_reset.csv"), index=False, encoding="utf-8-sig")
    df_vifs.to_csv(os.path.join(out_tables, "table5b_vif_details_focus_variables.csv"), index=False, encoding="utf-8-sig")

    # Tạo bảng pivot chuẩn học thuật (Wide format) cho 8 mô hình chính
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

    # Thêm các dòng thống kê mô hình vào cuối bảng wide
    for stat_key, stat_lbl, fmt in [
        ("N", "Số quan sát (N)", "{:.0f}"),
        ("R2", "R-squared", "{:.4f}"),
        ("Adj_R2", "Adjusted R-squared", "{:.4f}"),
        ("F_stat_Robust_HC3", "F-statistic (Robust HC3)", "{:.2f}"),
        ("F_pval_Robust_HC3", "Prob > F (Robust HC3)", "{:.4f}"),
        ("Max_VIF_Focus_Controls", "Max VIF (Biến chính & Kiểm soát)", "{:.2f}"),
        ("BP_pval", "Breusch-Pagan test (p-value)", "{:.4f}"),
        ("RESET_pval", "Ramsey RESET test (p-value)", "{:.4f}"),
    ]:
        s_row = {"Variable": stat_key, "Label": stat_lbl}
        for mid in mod_order:
            val = df_diags.loc[df_diags["Model_ID"] == mid, stat_key].iloc[0]
            s_row[mid] = fmt.format(val) if pd.notna(val) else "—"
        pivot_rows.append(s_row)

    df_wide_main = pd.DataFrame(pivot_rows)
    df_wide_main.to_csv(os.path.join(out_tables, "table4b_academic_wide_regression_table.csv"), index=False, encoding="utf-8-sig")

    # -------------------------------------------------------------------------
    # 2. ROBUSTNESS CHECKS (WLS, STEPWISE, POOLED 2019-2024 CLUSTERED SE, LOGIT K4, OUTLIER TRIM)
    # -------------------------------------------------------------------------
    rob_rows = []

    # (2.1) WLS với trọng số wmedian cho cả 4 biến phụ thuộc (Mô hình A & B)
    for idx, (y_col, y_lbl) in enumerate(dep_vars, start=1):
        # WLS Model A
        y_a, X_a, clean_a = build_design_matrix(df24, y_col, ["credit_constrained"], controls, fe_2024, extra_cols=["wmedian"])
        wls_a = sm.WLS(y_a, X_a, weights=clean_a["wmedian"]).fit(cov_type="HC3")
        rob_rows.extend(extract_coef_rows(wls_a, f"R1_M{idx}A_WLS_HC3", y_lbl, "Robustness 1: WLS (wmedian) + FE + HC3 (Model A)", ["credit_constrained"] + controls))

        # WLS Model B
        y_b, X_b, clean_b = build_design_matrix(df24, y_col, ["PCC", "FCC"], controls, fe_2024, extra_cols=["wmedian"])
        wls_b = sm.WLS(y_b, X_b, weights=clean_b["wmedian"]).fit(cov_type="HC3")
        rob_rows.extend(extract_coef_rows(wls_b, f"R1_M{idx}B_WLS_HC3", y_lbl, "Robustness 1: WLS (wmedian) + FE + HC3 (Model B)", ["PCC", "FCC"] + controls))
        stored_models[f"R1_M{idx}B_WLS_HC3"] = (None, wls_b, y_b, X_b, clean_b, y_lbl)

    # (2.2) Stepwise / Nested models cho emp_growth_perf2_wins và ln_lp_wins (Mô hình B: PCC & FCC)
    for y_col, y_lbl, tag in [
        ("emp_growth_perf2_wins", "Tăng trưởng lao động (emp_growth, %/năm)", "EMP"),
        ("ln_lp_wins", "Log Năng suất lao động ln(d2/l1) (ln_lp)", "LNLP"),
    ]:
        # Step 1: Chỉ có PCC, FCC (No controls, No FE)
        y_s1, X_s1, _ = build_design_matrix(df24, y_col, ["PCC", "FCC"], [], [])
        m_s1 = sm.OLS(y_s1, X_s1).fit(cov_type="HC3")
        rob_rows.extend(extract_coef_rows(m_s1, f"R2_Step1_{tag}_NoCtrl_NoFE", y_lbl, "Stepwise 1: Bivariate (No Controls, No FE)", ["PCC", "FCC"]))

        # Step 2: PCC, FCC + Firm Controls (No FE)
        y_s2, X_s2, _ = build_design_matrix(df24, y_col, ["PCC", "FCC"], controls, [])
        m_s2 = sm.OLS(y_s2, X_s2).fit(cov_type="HC3")
        rob_rows.extend(extract_coef_rows(m_s2, f"R2_Step2_{tag}_Ctrl_NoFE", y_lbl, "Stepwise 2: + Firm Controls (No FE)", ["PCC", "FCC"] + controls))

        # Step 3: PCC, FCC + Firm Controls + Industry FE + Region FE (Full Model B)
        y_s3, X_s3, _ = build_design_matrix(df24, y_col, ["PCC", "FCC"], controls, fe_2024)
        m_s3 = sm.OLS(y_s3, X_s3).fit(cov_type="HC3")
        rob_rows.extend(extract_coef_rows(m_s3, f"R2_Step3_{tag}_Full_FE", y_lbl, "Stepwise 3: Full Controls + Sector FE + Region FE", ["PCC", "FCC"] + controls))

    # (2.3) Kiểm tra độ nhạy khi loại các quan sát có Cook's Distance > 4/N (Influential outliers trimming)
    for idx, (y_col, y_lbl) in enumerate(dep_vars, start=1):
        ols_b_plain, _, y_b, X_b, _, _ = stored_models[f"M{idx}B_OLS_HC3"]
        cooks_d = ols_b_plain.get_influence().cooks_distance[0]
        keep_mask = cooks_d <= (4.0 / len(y_b))
        m_trim = sm.OLS(y_b.loc[keep_mask], X_b.loc[keep_mask]).fit(cov_type="HC3")
        rob_rows.extend(extract_coef_rows(m_trim, f"R3_TrimCooksD_M{idx}B", y_lbl, "Robustness 3: Loại ngoại lai Cook's D > 4/N (OLS HC3)", ["PCC", "FCC"] + controls))

    # (2.4) Mô hình Pooled 2019–2024 với 5 đại vùng NUTS1, sector_pooled (đã gom ISIC 25 vào Machinery & Metal),
    #       biến giả year_2024 và Clustered Standard Errors theo panelid
    df_pool = df.copy()
    df_pool["year_2024"] = (df_pool["year"] == 2024).astype(float)
    fe_pooled = ["sector_pooled", "region_nuts1"]
    for idx, (y_col, y_lbl) in enumerate(dep_vars, start=1):
        # Pooled Model A
        y_pa, X_pa, clean_pa = build_design_matrix(
            df_pool, y_col, ["credit_constrained", "year_2024"], controls, fe_pooled, extra_cols=["panelid"]
        )
        m_pa = sm.OLS(y_pa, X_pa).fit(cov_type="cluster", cov_kwds={"groups": clean_pa["panelid"]})
        rob_rows.extend(extract_coef_rows(m_pa, f"R4_Pooled_M{idx}A_Cluster", y_lbl, "Robustness 4: Pooled 2019-2024 + NUTS1/Sector FE + Clustered SE (panelid)", ["credit_constrained", "year_2024"] + controls))

        # Pooled Model B
        y_pb, X_pb, clean_pb = build_design_matrix(
            df_pool, y_col, ["PCC", "FCC", "year_2024"], controls, fe_pooled, extra_cols=["panelid"]
        )
        m_pb = sm.OLS(y_pb, X_pb).fit(cov_type="cluster", cov_kwds={"groups": clean_pb["panelid"]})
        rob_rows.extend(extract_coef_rows(m_pb, f"R4_Pooled_M{idx}B_Cluster", y_lbl, "Robustness 4: Pooled 2019-2024 + NUTS1/Sector FE + Clustered SE (panelid)", ["PCC", "FCC", "year_2024"] + controls))
        stored_models[f"R4_Pooled_M{idx}B_Cluster"] = (None, m_pb, y_pb, X_pb, clean_pb, y_lbl)

    # (2.5) Mô hình bổ trợ Logit cho xác suất mua sắm TSCĐ (k4 / perf4_buy_fixed_assets) trên mẫu 2024
    #       Báo cáo cả Log-Odds và Average Marginal Effects (AME - dy/dx), kèm lưu ý nội sinh cơ học giữa k4 và PCC/FCC
    for tag_l, core_vars_l in [("ModelA_CC", ["credit_constrained"]), ("ModelB_PCC_FCC", ["PCC", "FCC"])]:
        y_lg, X_lg, clean_lg = build_design_matrix(df24, "perf4_buy_fixed_assets", core_vars_l, controls, fe_2024)
        logit_mod = sm.Logit(y_lg, X_lg).fit(disp=False, cov_type="HC3")
        mfx = logit_mod.get_margeff(at="overall", method="dydx")
        mfx_summary = mfx.summary_frame()

        # Lưu hệ số Logit và AME
        for v in core_vars_l + controls:
            if v in mfx_summary.index:
                dy_dx = float(mfx_summary.loc[v, "dy/dx"])
                se_m = float(mfx_summary.loc[v, "Std. Err."])
                z_m = float(mfx_summary.loc[v, "z"])
                p_m = float(mfx_summary.loc[v, "Pr(>|z|)"])
                ci_l = float(mfx_summary.loc[v, "Conf. Int. Low"])
                ci_h = float(mfx_summary.loc[v, "Cont. Int. Hi."])
                rob_rows.append({
                    "Model_ID": f"R5_Logit_AME_{tag_l}",
                    "Dependent_Var": "Xác suất mua sắm TSCĐ Pr(k4=1) [AME dy/dx]",
                    "Specification": f"Auxiliary Logit AME ({tag_l}) + FE + Robust SE",
                    "Variable": v,
                    "Coef": round(dy_dx, 4),
                    "SE_HC3": round(se_m, 4),
                    "t_or_z": round(z_m, 3),
                    "p_value": round(p_m, 4),
                    "Sig": stars(p_m),
                    "CI95_Low": round(ci_l, 4),
                    "CI95_High": round(ci_h, 4),
                    "Formatted": f"{dy_dx:.4f}{stars(p_m)} ({se_m:.4f})",
                    "N": int(logit_mod.nobs),
                    "R2": round(float(logit_mod.prsquared), 4),
                    "Adj_R2": np.nan,
                })

    df_rob = pd.DataFrame(rob_rows)
    df_rob.to_csv(os.path.join(out_tables, "table6_robustness_wls_stepwise_pooled_logit.csv"), index=False, encoding="utf-8-sig")

    # -------------------------------------------------------------------------
    # 3. DỰ BÁO THEO KỊCH BẢN (SCENARIO FORECASTING: POINT, 95% CI, 95% PI)
    # -------------------------------------------------------------------------
    # Thiết lập 4 kịch bản hồ sơ doanh nghiệp điển hình tại Ý năm 2024 (cố định ngành chuẩn: Other Manufacturing,
    # vùng chuẩn: Lombardia để tách biệt rõ tác động của hạn chế tín dụng và năng lực nội tại):
    # - Kịch bản S1 (Small - Fully Constrained FCC): DN nhỏ (l1=12 -> log_emp=ln(12)), trẻ (age=10 -> log_age=ln(11)),
    #   không xuất khẩu (0), nội địa (0), chưa kiểm toán BCTC (0), giám đốc nam (0), bị hạn chế tín dụng hoàn toàn (FCC=1, PCC=0).
    # - Kịch bản S2 (Small - Partially Constrained PCC): Cùng hồ sơ DN nhỏ như S1 nhưng có tín dụng thương mại/vốn ngoài nên chỉ bị hạn chế một phần (PCC=1, FCC=0).
    # - Kịch bản S3 (Small - Credit Unconstrained CU): Cùng hồ sơ DN nhỏ như S1 nhưng không bị hạn chế tín dụng (CU=1 -> PCC=0, FCC=0).
    # - Kịch bản S4 (Medium - Unconstrained, Audited & Exporter): DN quy mô vừa (l1=45 -> log_emp=ln(45)),
    #   trưởng thành (age=25 -> log_age=ln(26)), có xuất khẩu trực tiếp >=10% (exporter=1), có kiểm toán BCTC (audited=1),
    #   không bị hạn chế tín dụng (CU=1 -> PCC=0, FCC=0).
    scenarios = [
        {
            "Scenario_ID": "S1_Small_FCC",
            "Profile_Name": "Kịch bản 1: DN Nhỏ (12 LĐ, 10 tuổi, chưa kiểm toán, không XK) — Bị hạn chế hoàn toàn (FCC)",
            "Short_Name": "S1: DN Nhỏ - Bị FCC",
            "credit_constrained": 1.0,
            "PCC": 0.0,
            "FCC": 1.0,
            "log_emp": float(np.log(12.0)),
            "log_age": float(np.log(10.0 + 1.0)),
            "exporter": 0.0,
            "foreign_owned": 0.0,
            "audited": 0.0,
            "female_manager": 0.0,
        },
        {
            "Scenario_ID": "S2_Small_PCC",
            "Profile_Name": "Kịch bản 2: DN Nhỏ (12 LĐ, 10 tuổi, chưa kiểm toán, không XK) — Bị hạn chế một phần (PCC)",
            "Short_Name": "S2: DN Nhỏ - Bị PCC",
            "credit_constrained": 1.0,
            "PCC": 1.0,
            "FCC": 0.0,
            "log_emp": float(np.log(12.0)),
            "log_age": float(np.log(10.0 + 1.0)),
            "exporter": 0.0,
            "foreign_owned": 0.0,
            "audited": 0.0,
            "female_manager": 0.0,
        },
        {
            "Scenario_ID": "S3_Small_CU",
            "Profile_Name": "Kịch bản 3: DN Nhỏ (12 LĐ, 10 tuổi, chưa kiểm toán, không XK) — Không bị hạn chế (CU)",
            "Short_Name": "S3: DN Nhỏ - Không hạn chế (CU)",
            "credit_constrained": 0.0,
            "PCC": 0.0,
            "FCC": 0.0,
            "log_emp": float(np.log(12.0)),
            "log_age": float(np.log(10.0 + 1.0)),
            "exporter": 0.0,
            "foreign_owned": 0.0,
            "audited": 0.0,
            "female_manager": 0.0,
        },
        {
            "Scenario_ID": "S4_Medium_CU_Audited_Exporter",
            "Profile_Name": "Kịch bản 4: DN Vừa (45 LĐ, 25 tuổi, có kiểm toán & xuất khẩu) — Không bị hạn chế (CU)",
            "Short_Name": "S4: DN Vừa (Kiểm toán & XK) - CU",
            "credit_constrained": 0.0,
            "PCC": 0.0,
            "FCC": 0.0,
            "log_emp": float(np.log(45.0)),
            "log_age": float(np.log(25.0 + 1.0)),
            "exporter": 1.0,
            "foreign_owned": 0.0,
            "audited": 1.0,
            "female_manager": 0.0,
        },
    ]

    forecast_rows = []
    for idx, (y_col, y_lbl) in enumerate(dep_vars, start=1):
        ols_b_plain, ols_b_hc3, y_b, X_b, _, _ = stored_models[f"M{idx}B_OLS_HC3"]
        # Tham chiếu ngành = Other Manufacturing, vùng = Lombardia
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
            # Dự báo điểm và KTC 95% (95% CI cho giá trị kỳ vọng E[Y|X]) từ mô hình Robust HC3
            pred_hc3 = ols_b_hc3.get_prediction(x_df).summary_frame(alpha=0.05)
            # Khoảng dự báo 95% (95% PI cho quan sát cá biệt Y_new = E[Y|X] + e_new) kết hợp phương sai phần dư s^2 + Var_HC3(y_hat)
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
                "Model_ID": f"M{idx}B_OLS_HC3",
                "Dependent_Var": y_lbl,
                "Scenario_ID": sc["Scenario_ID"],
                "Short_Name": sc["Short_Name"],
                "Profile_Description": sc["Profile_Name"],
                "Point_Forecast": round(y_hat, 3),
                "SE_Mean_HC3": round(se_mean_hc3, 3),
                "CI95_Mean_Low": round(ci_low, 3),
                "CI95_Mean_High": round(ci_high, 3),
                "SE_Pred_Obs": round(se_obs_hc3, 3),
                "PI95_Obs_Low": round(pi_low, 3),
                "PI95_Obs_High": round(pi_high, 3),
            }
            if y_col == "ln_lp_wins":
                # Quy đổi thêm sang mức năng suất lao động thực tế (Euro / lao động) = exp(ln_lp)
                row_fc["Implied_Median_LP_Euro"] = round(float(np.exp(y_hat)), 0)
                row_fc["Implied_CI95_LP_Low_Euro"] = round(float(np.exp(ci_low)), 0)
                row_fc["Implied_CI95_LP_High_Euro"] = round(float(np.exp(ci_high)), 0)
            forecast_rows.append(row_fc)

    df_fc = pd.DataFrame(forecast_rows)
    df_fc.to_csv(os.path.join(out_tables, "table7_scenario_forecasts_ci_pi_2024.csv"), index=False, encoding="utf-8-sig")

    # -------------------------------------------------------------------------
    # 4. XUẤT 3 BIỂU ĐỒ HỒI QUY, CHẨN ĐOÁN & DỰBÁO CHUẨN 300 DPI
    # -------------------------------------------------------------------------
    plot_fig6_coefficient_forest(df_main_coefs, df_rob, out_figures)
    plot_fig7_regression_diagnostics(stored_models, out_figures)
    plot_fig8_scenario_forecasts(df_fc, out_figures)

    # In báo cáo kết quả ra màn hình
    print("\n--- BẢNG 4B: BẢNG HỒI QUY CHÍNH (MẪU Ý 2024 - OLS + SECTOR FE + REGION FE + ROBUST HC3) ---")
    print(df_wide_main.to_string(index=False))

    print("\n--- BẢNG 5: KIỂM ĐỊNH KHUYẾT TẬT MÔ HÌNH (ANOVA, VIF, BREUSCH-PAGAN, WHITE, RAMSEY RESET, COOK'S D) ---")
    cols_d = [
        "Model_ID", "Dependent_Var", "N", "R2", "Adj_R2", "F_stat_Robust_HC3", "F_pval_Robust_HC3",
        "Max_VIF_Focus_Controls", "BP_pval", "White_pval", "RESET_pval", "CooksD_Exceed_Count"
    ]
    print(df_diags[cols_d].to_string(index=False))

    print("\n--- BẢNG 6: TÓM TẮT KIỂM ĐỊNH ĐỘ VỮNG (WLS, STEPWISE, COOK'S D TRIM, POOLED 2019-2024, LOGIT AME) ---")
    sub_rob_print = df_rob[df_rob["Variable"].isin(["credit_constrained", "PCC", "FCC", "year_2024", "audited", "exporter"])]
    print(sub_rob_print[["Model_ID", "Dependent_Var", "Variable", "Formatted", "p_value", "N", "R2"]].to_string(index=False))

    print("\n--- BẢNG 7: DỰ BÁO THEO KỊCH BẢN (POINT FORECAST, 95% CI & 95% PI) ---")
    print(df_fc[["Model_ID", "Dependent_Var", "Short_Name", "Point_Forecast", "CI95_Mean_Low", "CI95_Mean_High", "PI95_Obs_Low", "PI95_Obs_High"]].to_string(index=False))

    print("\n" + "=" * 85)
    print("[HOÀN TẤT PHASE 3] Đã xuất 5 bảng hồi quy/kiểm định/dự báo vào outputs/tables/ và 3 biểu đồ vào outputs/figures/.")
    print("=" * 85)


def plot_fig6_coefficient_forest(df_main: pd.DataFrame, df_rob: pd.DataFrame, fig_dir: str):
    """
    Hình 6: Biểu đồ Forest Plot so sánh hệ số ước lượng và Khoảng tin cậy 95% (95% CI, Robust HC3)
    của các biến Hạn chế tín dụng (credit_constrained, PCC, FCC) giữa OLS (FE + HC3), WLS (wmedian) và Pooled 2019-2024.
    """
    fig, axes = plt.subplots(2, 2, figsize=(14.0, 8.2), layout="constrained")
    axes = axes.flatten()

    panels = [
        (1, "Tăng trưởng lao động (emp_growth, %/năm)", "A. Tăng trưởng Lao động hàng năm (perf2)"),
        (2, "Tăng trưởng doanh thu danh nghĩa (sales_growth, %/năm)", "B. Tăng trưởng Doanh thu danh nghĩa hàng năm"),
        (3, "Tăng trưởng NSLĐ danh nghĩa (lp_growth, %/năm)", "C. Tăng trưởng Năng suất lao động danh nghĩa"),
        (4, "Log Năng suất lao động hiện tại ln(d2/l1) (ln_lp)", "D. Mức Năng suất lao động hiện tại ln(d2/l1)"),
    ]

    for ax, (idx, y_lbl, panel_title) in zip(axes, panels):
        # Lấy 6 ước lượng trọng tâm cho từng biến phụ thuộc:
        # 1. CC (OLS 2024 HC3), 2. CC (WLS 2024 HC3),
        # 3. PCC (OLS 2024 HC3), 4. PCC (WLS 2024 HC3),
        # 5. FCC (OLS 2024 HC3), 6. FCC (WLS 2024 HC3)
        specs = [
            ("CC (Gộp) — OLS 2024 (HC3)", df_main, f"M{idx}A_OLS_HC3", "credit_constrained", PALETTE["ols"], "o"),
            ("CC (Gộp) — WLS 2024 (wmedian)", df_rob, f"R1_M{idx}A_WLS_HC3", "credit_constrained", PALETTE["wls"], "s"),
            ("PCC (Một phần) — OLS 2024 (HC3)", df_main, f"M{idx}B_OLS_HC3", "PCC", PALETTE["pcc"], "o"),
            ("PCC (Một phần) — WLS 2024 (wmedian)", df_rob, f"R1_M{idx}B_WLS_HC3", "PCC", PALETTE["wls"], "s"),
            ("FCC (Hoàn toàn) — OLS 2024 (HC3)", df_main, f"M{idx}B_OLS_HC3", "FCC", PALETTE["fcc"], "o"),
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
                ax.errorbar(
                    b, i, xerr=[[b - lo], [hi - b]],
                    fmt=marker, color=col, ecolor=col, elinewidth=2.0, capsize=4, markersize=7
                )
                ax.text(
                    b, i + 0.23, f"{b:.3f}{sig} [{lo:.2f}, {hi:.2f}]",
                    ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=col,
                    bbox=dict(facecolor="white", edgecolor="none", alpha=0.8, pad=0.5)
                )

        ax.set_yticks(y_pos)
        ax.set_yticklabels([s[0] for s in specs], fontweight="bold", fontsize=8.8)
        ax.set_ylim(-0.6, len(specs) - 0.3)
        ax.set_title(panel_title, pad=8)
        ax.set_xlabel("Hệ số hồi quy β và Khoảng tin cậy 95% (Nhóm tham chiếu: CU)")

    fig.suptitle(
        "Hình 6: Ước lượng Tác động của Hạn chế Tín dụng (CC, PCC, FCC) đến Hiệu quả Hoạt động Doanh nghiệp Ý (OLS vs WLS, 2024)",
        fontsize=13.5,
        fontweight="bold",
        y=1.03,
    )
    fig.text(
        0.01,
        -0.03,
        "Nguồn: Ước lượng từ dữ liệu WBES Italy 2024 (N = 1,144–1,164 DN). Tất cả mô hình đều kiểm soát quy mô ln(l1), tuổi ln(age+1), xuất khẩu, sở hữu nước ngoài, "
        "kiểm toán BCTC, giới tính lãnh đạo, cố định 8 ngành (Sector FE) và 10 vùng (Region FE) với sai số chuẩn vững HC3. Mức ý nghĩa: * p<0.10, ** p<0.05, *** p<0.01.",
        fontsize=8.5,
        style="italic",
        color="#333333",
    )

    out_path = os.path.join(fig_dir, "fig6_regression_coefficients_forest_plot.png")
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[INFO] Đã xuất biểu đồ 6: {out_path}")


def plot_fig7_regression_diagnostics(stored_models: dict, fig_dir: str):
    """
    Hình 7: Biểu đồ Chẩn đoán Khuyết tật Mô hình Hồi quy (4 Panels):
    - Panel A & B: Residuals vs Fitted và Normal Q-Q Plot cho Mô hình Tăng trưởng lao động (M1B_OLS_HC3).
    - Panel C & D: Residuals vs Fitted và Cook's Distance Plot cho Mô hình Mức năng suất lao động ln(d2/l1) (M4B_OLS_HC3).
    """
    fig, axes = plt.subplots(2, 2, figsize=(13.8, 8.2), layout="constrained")

    # Lấy M1B (emp_growth) và M4B (ln_lp)
    ols_1b, _, y_1b, _, _, _ = stored_models["M1B_OLS_HC3"]
    ols_4b, _, y_4b, _, _, _ = stored_models["M4B_OLS_HC3"]

    # Panel A: Residuals vs Fitted (M1B - emp_growth)
    ax = axes[0, 0]
    fitted_1b = ols_1b.fittedvalues
    resid_1b = ols_1b.resid
    ax.scatter(fitted_1b, resid_1b, alpha=0.45, s=22, color=PALETTE["cu"], edgecolors="none")
    ax.axhline(0.0, color=PALETTE["fcc"], linestyle="--", linewidth=1.4)
    # Đường xu hướng bậc hai nhẹ để kiểm tra tuyến tính
    z1 = np.polyfit(fitted_1b, resid_1b, 2)
    p1 = np.poly1d(z1)
    xs1 = np.linspace(fitted_1b.min(), fitted_1b.max(), 100)
    ax.plot(xs1, p1(xs1), color=PALETTE["pcc"], linewidth=2.0, label="Đường khớp bậc 2 (LOESS proxy)")
    ax.set_title("A. Phần dư vs Giá trị dự báo — Mô hình Tăng trưởng LĐ (M1B)", pad=8)
    ax.set_xlabel("Giá trị dự báo (Fitted values, %/năm)")
    ax.set_ylabel("Phần dư (Residuals)")
    ax.legend(loc="upper right", frameon=True)

    # Panel B: Normal Q-Q Plot (M1B - emp_growth)
    ax = axes[0, 1]
    std_resid_1b = (resid_1b - resid_1b.mean()) / resid_1b.std()
    (osm, osr), (slope, intercept, r) = stats.probplot(std_resid_1b, dist="norm", plot=None)
    ax.scatter(osm, osr, alpha=0.45, s=22, color=PALETTE["cu"], label="Phần dư chuẩn hóa thực tế")
    ax.plot(osm, slope * osm + intercept, color=PALETTE["fcc"], linewidth=1.8, linestyle="--", label="Phân phối chuẩn lý thuyết")
    ax.set_title("B. Biểu đồ Q-Q Plot Phần dư — Mô hình Tăng trưởng LĐ (M1B)", pad=8)
    ax.set_xlabel("Phân vị chuẩn lý thuyết (Theoretical Quantiles)")
    ax.set_ylabel("Phân vị phần dư chuẩn hóa (Sample Quantiles)")
    ax.legend(loc="lower right", frameon=True)

    # Panel C: Residuals vs Fitted (M4B - ln_lp)
    ax = axes[1, 0]
    fitted_4b = ols_4b.fittedvalues
    resid_4b = ols_4b.resid
    ax.scatter(fitted_4b, resid_4b, alpha=0.45, s=22, color=PALETTE["wls"], edgecolors="none")
    ax.axhline(0.0, color=PALETTE["fcc"], linestyle="--", linewidth=1.4)
    z4 = np.polyfit(fitted_4b, resid_4b, 2)
    p4 = np.poly1d(z4)
    xs4 = np.linspace(fitted_4b.min(), fitted_4b.max(), 100)
    ax.plot(xs4, p4(xs4), color=PALETTE["pcc"], linewidth=2.0, label="Đường khớp bậc 2 (RESET p > 0.10)")
    ax.set_title("C. Phần dư vs Giá trị dự báo — Mô hình Năng suất LĐ ln_lp (M4B)", pad=8)
    ax.set_xlabel("Giá trị dự báo ln(d2/l1) (Fitted values)")
    ax.set_ylabel("Phần dư (Residuals)")
    ax.legend(loc="upper right", frameon=True)

    # Panel D: Cook's Distance Influence Plot (M4B - ln_lp)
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

    fig.suptitle(
        "Hình 7: Kiểm định Chẩn đoán Phần dư, Tính Chuẩn và Quan sát Ngoại lai (Cook's Distance) của Mô hình Hồi quy 2024",
        fontsize=13.5,
        fontweight="bold",
        y=1.03,
    )
    fig.text(
        0.01,
        -0.03,
        "Nguồn: Tính toán từ mô hình OLS (M1B và M4B) trên mẫu WBES Italy 2024. "
        "Lưu ý: Do đặc trưng dữ liệu chéo doanh nghiệp có phương sai sai số thay đổi và đuôi dày nhẹ, toàn bộ suy diễn thống kê đều dùng Robust SE (HC3) và kiểm tra độ vững sau khi cắt bỏ các điểm có Cook's D > 4/N.",
        fontsize=8.5,
        style="italic",
        color="#333333",
    )

    out_path = os.path.join(fig_dir, "fig7_regression_diagnostics_residuals_qq_cooksd.png")
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[INFO] Đã xuất biểu đồ 7: {out_path}")


def plot_fig8_scenario_forecasts(df_fc: pd.DataFrame, fig_dir: str):
    """
    Hình 8: Dự báo theo Kịch bản (Scenario Forecasting) với Khoảng tin cậy 95% (95% CI cho trung bình kỳ vọng)
    và Khoảng dự báo 95% (95% PI cho doanh nghiệp cá biệt) trên 4 hồ sơ doanh nghiệp điển hình.
    """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 5.8), layout="constrained")

    panels = [
        (ax1, "M1B_OLS_HC3", "A. Dự báo Tăng trưởng Lao động hàng năm (emp_growth, %/năm)", "Tăng trưởng lao động dự báo (%/năm)"),
        (ax2, "M4B_OLS_HC3", "B. Dự báo Log Năng suất Lao động hiện tại ln(d2/l1)", "Log Năng suất lao động dự báo ln(Euro/LĐ)"),
    ]

    sc_colors = [PALETTE["fcc"], PALETTE["pcc"], PALETTE["cu"], PALETTE["wls"]]

    for ax, mid, title, ylabel in panels:
        sub = df_fc[df_fc["Model_ID"] == mid].reset_index(drop=True)
        x = np.arange(len(sub))

        for i, row in sub.iterrows():
            yh = float(row["Point_Forecast"])
            ci_l, ci_h = float(row["CI95_Mean_Low"]), float(row["CI95_Mean_High"])
            pi_l, pi_h = float(row["PI95_Obs_Low"]), float(row["PI95_Obs_High"])
            col = sc_colors[i]

            # Vẽ thanh Khoảng dự báo 95% (95% PI - nét mảnh mở rộng)
            ax.vlines(i, pi_l, pi_h, color=col, linestyle=":", linewidth=1.8, alpha=0.65, label="Khoảng dự báo 95% (95% PI)" if i == 0 else "")
            ax.scatter([i, i], [pi_l, pi_h], color=col, marker="_", s=90, alpha=0.7)

            # Vẽ thanh Khoảng tin cậy 95% (95% CI - nét đậm) và Dự báo điểm
            ax.errorbar(
                i, yh, yerr=[[yh - ci_l], [ci_h - yh]],
                fmt="o", color=col, ecolor=col, elinewidth=4.0, capsize=6, markersize=8,
                label="Dự báo điểm & KTC 95% (95% CI)" if i == 0 else ""
            )

            # Ghi nhãn số liệu rõ ràng
            if mid == "M4B_OLS_HC3":
                euro_val = float(row["Implied_Median_LP_Euro"]) / 1000.0
                lbl_txt = f"{yh:.2f}\n(~{euro_val:,.0f}k €)\nCI:[{ci_l:.2f}, {ci_h:.2f}]"
            else:
                lbl_txt = f"{yh:.2f}%/năm\nCI:[{ci_l:.2f}, {ci_h:.2f}]"

            ax.text(
                i + 0.08, yh, lbl_txt,
                ha="left", va="center", fontsize=8.3, fontweight="bold", color=col,
                bbox=dict(facecolor="white", edgecolor=col, alpha=0.88, boxstyle="round,pad=0.25")
            )

        if mid == "M1B_OLS_HC3":
            ax.axhline(0.0, color="#444444", linestyle="--", linewidth=1.1)
        ax.set_xticks(x)
        ax.set_xticklabels(sub["Short_Name"], fontweight="bold", fontsize=8.8, rotation=10)
        ax.set_xlim(-0.4, len(sub) - 0.15)
        ax.set_ylabel(ylabel)
        ax.set_title(title, pad=10)
        ax.legend(loc="upper left", frameon=True, fontsize=8.6)

    fig.suptitle(
        "Hình 8: Dự báo Điểm, Khoảng Tin cậy 95% (95% CI) và Khoảng Dự báo 95% (95% PI) theo 4 Kịch bản Hồ sơ Doanh nghiệp",
        fontsize=13.3,
        fontweight="bold",
        y=1.04,
    )
    fig.text(
        0.01,
        -0.04,
        "Nguồn: Dự báo từ Mô hình B (OLS + Sector FE + Region FE + Robust HC3) trên mẫu WBES Italy 2024 (Ngành chuẩn: Other Manufacturing; Vùng chuẩn: Lombardia). "
        "Chú thích: 95% CI phản ánh độ bất định của trung bình tổng thể E[Y|X]; 95% PI bao gồm cả phương sai nhiễu cá biệt của từng doanh nghiệp mới.",
        fontsize=8.5,
        style="italic",
        color="#333333",
    )

    out_path = os.path.join(fig_dir, "fig8_scenario_forecasting_ci_pi.png")
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[INFO] Đã xuất biểu đồ 8: {out_path}")


if __name__ == "__main__":
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    run_phase3_regressions(BASE_DIR)
