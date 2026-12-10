# Enterprise Credit Constraints & Firm Performance: Multivariate OLS Analysis (Italy 2019–2024)

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Econometrics](https://img.shields.io/badge/Econometrics-OLS%20%7C%20WLS%20%7C%20Logit%20AME-0A2540?style=flat-square)
![Statsmodels](https://img.shields.io/badge/Statsmodels-HC3%20%26%20Cluster%20SE-005A9C?style=flat-square)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Pipeline-150458?style=flat-square&logo=pandas&logoColor=white)
![Business Analytics](https://img.shields.io/badge/Business%20Analytics-World%20Bank%20ES-009E73?style=flat-square)

---

## Executive Summary

This project investigates **how Italian enterprises finance their operations** and **quantifies the econometric impact of credit constraints on firm performance**—including annual nominal revenue growth (`sales_growth`), annual employment growth (`emp_growth_perf2`), labor productivity growth (`lp_growth`), and current log labor productivity (`ln_lp`)—using micro-level firm data from the **World Bank Enterprise Surveys (WBES) Italy 2019–2024**.

Between 2019 and 2024, Italian firms underwent a structural shift from informal supplier trade credit toward formal bank credit, supported by public credit guarantee schemes (*Fondo di Garanzia per le PMI* and *SACE Garanzia Italia*). Yet under the European Central Bank's 2022–2024 monetary tightening cycle, **25.19%** of Italian firms (weighted; **28.01%** unweighted) remained credit-constrained in 2024—driven primarily by **discouraged borrowers deterred by high interest rates** (nearly doubling from **8.38%** in 2019 to **15.31%** in 2024) rather than outright loan rejections (**0.77%** weighted). Controlling for firm size, age, export orientation, foreign ownership, external financial audits, female leadership, 8 industry fixed effects, and 10 regional fixed effects with `HC3` robust standard errors, credit-constrained firms experience **-1.217 percentage points/year** lower nominal revenue growth ($p = 0.0399$) and **-0.649 percentage points/year** lower employment growth ($p = 0.0489$), while **fully credit-constrained (`FCC`) firms suffer a -0.160 log-point (-14.76%) labor productivity penalty** ($p = 0.0414$).

---

## Dataset & Sample Scope

- **Source:** World Bank Enterprise Surveys (WBES) — Italy 2019–2024 Panel Dataset (`Italy _2019_2024_.dta`, official World Bank microdata).
- **Total Raw Panel:** **1,976 firm-year observations** across two stratified random sampling waves:
  - **2024 Wave (Primary Analysis Sample):** **1,216 firms** (stratified across 8 sectors and 10 Italian regions; sum of `wmedian` = 167,884.67).
  - **2019 Wave (Trend Benchmark & Pooled Robustness):** **760 firms** (sum of `wmedian` = 360,625.03; 56 panel firms interviewed in both waves, linked via `panelid`).
- **Credit Constraint Classification (`N = 1,848` valid firms total: `1,171` in 2024 + `677` in 2019):** Following the official World Bank framework of **Islam & Rodriguez Meza (2023)**, firms are partitioned into three mutually exclusive tiers:
  - **`CU` (Credit Unconstrained — `fin25`):** **74.81%** weighted (**71.99%** unweighted, 843 firms) in 2024.
  - **`PCC` (Partially Credit Constrained — `fin24`):** **18.55%** weighted (**19.64%** unweighted, 230 firms) in 2024.
  - **`FCC` (Fully Credit Constrained — `fin23`):** **6.64%** weighted (**8.37%** unweighted, 98 firms) in 2024.
- **Regression Sample Sizes:**
  - **Main 2024 OLS + Fixed Effects + `HC3` models:** `N = 1,141` (revenue growth), `N = 1,145` (employment growth), `N = 1,136` (labor productivity growth), and `N = 1,159` (log labor productivity).
  - **Pooled 2019–2024 Clustered SE models (`panelid`):** `N = 1,669` (revenue growth), `N = 1,756` (employment growth), and `N = 1,782` (log labor productivity).
- **Data Cleaning Rigor:** All WBES negative missing codes (`-9, -8, -7, -6, -5, -4`) converted to `NaN`; fixed-asset financing shares recovered from Euro-denominated fields (`k5*1`) for 20 firms in 2024 and 7 firms in 2019; `wmedian` sampling weights strictly separated by survey year; 2019 collateral data-entry outlier (`idstd = 659137`, where `k11 = 2017` duplicated approval year `k10`) isolated; growth outcomes winsorized at 1%–99% per wave.

---

## Methodology

### 1. Main Multivariate OLS Specifications (2024 Primary Sample)
We estimate two complementary model families across 4 firm-performance outcomes ($Y_i$), scaling up to **23–24 regressors** (credit-constraint indicators + 6 firm-level controls + 7 industry dummies + 9 regional dummies):

$$\text{Model A (Pooled Indicator):} \quad Y_i = \beta_0 + \beta_1 \cdot \text{CreditConstrained}_i + \gamma' X_i + \mu_{\text{sector}} + \lambda_{\text{region}} + \varepsilon_i$$

$$\text{Model B (Tiered Intensity):} \quad Y_i = \beta_0 + \beta_1 \cdot \text{PCC}_i + \beta_2 \cdot \text{FCC}_i + \gamma' X_i + \mu_{\text{sector}} + \lambda_{\text{region}} + \varepsilon_i$$

- **Controls ($X_i$):** Log permanent employment (`log_emp`), log firm age (`log_age`), direct exporter $\ge 10\%$ (`exporter`), foreign ownership $\ge 10\%$ (`foreign_owned`), externally audited financial statements (`audited`), and female top manager (`female_manager`).
- **Inference & Diagnostics:** Heteroskedasticity-consistent **MacKinnon–White `HC3` standard errors** (selected after Breusch–Pagan tests rejected homoskedasticity at $p \le 0.0022$), **Clustered SE by `panelid`** for 2019–2024 pooled regressions, **VIF** multicollinearity checks (all focus/control $\text{VIF} \le 1.55$), **Ramsey RESET** functional-form tests, **Jarque–Bera** normality checks, and **Cook's Distance** outlier diagnostics.

### 2. Five-Layer Robustness & Scenario Forecasting Suite
1. **R1 — Weighted Least Squares (`WLS`):** Weighted by `wmedian` + FE + `HC3` (confirming point-estimate direction while demonstrating variance inflation from the 744x weight dispersion, following Solon, Haider & Wooldridge, 2015).
2. **R2 — Progressive / Stepwise Specifications:** Bivariate (`Stepwise 1`) $\rightarrow$ Adding Firm Controls (`Stepwise 2`) $\rightarrow$ Adding 8 Sector & 10 Region Fixed Effects (`Stepwise 3`).
3. **R3 — Cook's Distance Outlier Trimming:** Re-estimation excluding influential observations with $\text{Cook's } D > 4/N$.
4. **R4 — Pooled 2019–2024 Panel Regressions:** Harmonized 5 NUTS1 macro-regions, harmonized `sector_pooled`, year indicator (`year_2024`), and **Clustered SE by `panelid`** (`N = 1,669` for revenue growth; `N = 1,756` for employment growth).
5. **R5 — Auxiliary Logit Model (`AME`):** Average Marginal Effects on fixed-asset investment probability `Pr(k4 = 1)` (with explicit econometric discussion of mechanical endogeneity between `k4` and `fin24/fin23`).

---

## Key Empirical Findings

### 1. Financing Structure & Credit Constraints Across Italian Firms (2019 vs. 2024)
- **Shift from Trade Credit to Formal Banking:** Bank financing of working capital surged from **6.26%** (2019) to **28.49%** (2024, weighted), while supplier credit fell from **22.87%** to **8.66%**. Fixed-asset investment participation (`k4`) jumped from **14.55%** to **49.79%**, with bank-financed shares rising from **18.97%** to **35.53%**.
- **Public Guarantee Impact (*Fondo di Garanzia* & *SACE*):** Active loan/credit-line coverage (`fin14`) expanded from **23.35%** to **73.44%**, collateral requirements (`fin11`) dropped from **57.30%** to **31.22%**, and collateral-to-loan ratios (`fin10`) fell from **105.25%** (median 100%) to **88.03%** (median 70%).
- **The High-Rate Discouragement Paradox:** Only **0.77%** weighted (**2/422** applications) were directly rejected (`fin21`), yet firms abstaining from loan applications due to unfavorable interest rates (`k17 = 3`) nearly doubled from **8.38%** (2019) to **15.31%** (2024).
- **Structural Disparities:** Small firms (<20 workers) face **2.23x** the credit constraint rate of large firms (**26.63%** vs. **11.94%** weighted); constraints peak in **Hotels (47.45%)**, **Food (36.05%)**, and **Construction (34.09%)**, and follow a clear North–South gradient from **Lombardia (15.81%)** to **Lazio (39.11%)** and **Sardegna & Sicilia (32.24%, `FCC = 15.37%`)**.

![Credit Constraints Distribution by Size and Sector](assets/credit_constraints_distribution.png)

### 2. Multivariate OLS Regression Results (2024 Main Sample, `HC3` Robust SE)

| Specification / Metric | `(M1A)` Emp. Growth (%/yr) | `(M1B)` Emp. Growth (%/yr) | `(M2A)` Sales Growth (%/yr) | `(M2B)` Sales Growth (%/yr) | `(M3A)` LP Growth (%/yr) | `(M4A)` Log LP `ln(d2/l1)` | `(M4B)` Log LP `ln(d2/l1)` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`credit_constrained` (PCC+FCC)** | **-0.649\*\*** (0.330) | — | **-1.217\*\*** (0.592) | — | -0.531 (0.640) | **-0.097\*** (0.055) | — |
| **`PCC` (Partially Constrained)** | — | **-0.683\*** (0.384) | — | **-1.189\*** (0.671) | — | — | -0.071 (0.065) |
| **`FCC` (Fully Constrained)** | — | -0.564 (0.459) | — | -1.284 (0.937) | — | — | **-0.160\*\*** (0.078) |
| `audited` (External Audit) | 0.501 (0.344) | 0.499 (0.345) | **1.682\*\*\*** (0.579) | **1.684\*\*\*** (0.579) | **1.106\*** (0.634) | **0.237\*\*\*** (0.055) | **0.239\*\*\*** (0.055) |
| `exporter` ($\ge 10\%$ Direct) | -0.029 (0.413) | -0.026 (0.413) | -0.894 (0.643) | -0.897 (0.647) | -1.012 (0.707) | **0.373\*\*\*** (0.060) | **0.370\*\*\*** (0.060) |
| `foreign_owned` ($\ge 10\%$) | -1.016 (0.700) | -1.019 (0.700) | -0.067 (1.552) | -0.065 (1.553) | 0.934 (1.582) | **0.421\*\*\*** (0.126) | **0.423\*\*\*** (0.126) |
| **8 Sector FE & 10 Region FE** | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| **Observations (`N`)** | **1,145** | **1,145** | **1,141** | **1,141** | **1,136** | **1,159** | **1,159** |
| **$R^2$ / Adjusted $R^2$** | 0.0669 / 0.0477 | 0.0669 / 0.0469 | 0.1050 / 0.0865 | 0.1050 / 0.0857 | 0.0496 / 0.0299 | **0.2374 / 0.2220** | **0.2380 / 0.2219** |
| **Robust Wald $F$ (`HC3`)** | 3.02\*\*\* | 2.89\*\*\* | 5.33\*\*\* | 5.10\*\*\* | 2.24\*\*\* | **18.89\*\*\*** | **18.23\*\*\*** |
| **Max VIF (Focus & Controls)** | 1.53 | 1.54 | 1.53 | 1.54 | 1.53 | 1.54 | 1.55 |

*Notes: `HC3` robust standard errors in parentheses. Significance levels: `* p < 0.10`, `** p < 0.05`, `*** p < 0.01`. Revenue and labor productivity growth are nominal. In Pooled 2019–2024 Clustered SE robustness checks, `credit_constrained` remains strongly negative for employment growth (`-0.836***`, `p = 0.0009`, `N = 1,756`) and negative for nominal revenue growth (`-0.823`, `p = 0.1491`, `N = 1,669`). After Cook's D outlier trimming (`R3`), `FCC` reaches `-0.174***` (`p = 0.0065`, $R^2 = 0.3305$) in `M4B`.*

![OLS vs WLS Regression Coefficient Forest Plot](assets/ols_vs_wls_regression_forest_plot.png)

### 3. Scenario Forecasting (95% Confidence & Prediction Intervals)
Using `M1B` and `M4B` (benchmark: *Other Manufacturing* in *Lombardia*), relieving credit constraints and upgrading governance produces substantial economic gains:
- **S1 (Small Firm, `FCC`, unaudited, non-exporter):** Predicted employment growth **-0.30%/yr**, revenue growth **+3.34%/yr**, conditional median labor productivity **€120,057 / worker** (`ln_lp = 11.696`).
- **S3 (Small Firm, `CU`, unaudited, non-exporter):** Predicted employment growth **+0.27%/yr**, revenue growth **+4.63%/yr**, conditional median labor productivity **€140,840 / worker** (`ln_lp = 11.855`).
- **S4 (Medium Firm, `CU`, audited & exporter):** Predicted employment growth **+0.97%/yr**, revenue growth **+5.50%/yr**, conditional median labor productivity **€302,600 / worker** (`ln_lp = 12.620`).

![Scenario Forecasting with 95% CI and 95% PI](assets/scenario_forecasting_ci_pi.png)

---

## Repository Structure

```text
enterprise-credit-ols-analysis/
├── assets/                                   # Embedded 300 DPI PNG figures for README
│   ├── credit_constraints_distribution.png
│   ├── ols_vs_wls_regression_forest_plot.png
│   └── scenario_forecasting_ci_pi.png
├── data/
│   ├── italy_clean.csv                       # Cleaned & validated WBES Italy 2019-2024 dataset (1,976 obs)
│   └── raw/
│       ├── Italy _2019_2024_.dta             # Raw World Bank Stata dataset (5.4 MB)
│       └── WBES-Panel_Italy2024_Data.zip     # Original archive
├── docs/                                     # Official World Bank methodology & implementation PDFs
├── notebooks/
│   └── credit_constraints_ols_analysis.py    # Standalone end-to-end reproducible analysis script
├── outputs/
│   ├── figures/                              # All 8 publication-quality 300 DPI figures (PNG & JPG)
│   └── tables/                               # All 12 statistical, regression, diagnostic & forecast CSVs
├── reports/
│   ├── Group7_Project4_Report.pdf            # Final 18-page academic report (Vietnamese)
│   └── Group7_Project4_Master_Summary.xlsx   # 14-sheet formatted Excel master workbook
├── src/                                      # Modular pipeline scripts (01_clean -> 05_export_excel)
├── .gitignore
├── requirements.txt
└── README.md
```

---

## How to Run

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Run the end-to-end econometric pipeline** (data cleaning, assertions, weighted EDA, 8 main OLS models, 5 robustness checks, scenario forecasts, and 8 high-resolution charts):
   ```bash
   python notebooks/credit_constraints_ols_analysis.py
   ```
3. *(Optional)* **Rebuild the formatted 14-sheet Excel summary workbook:**
   ```bash
   python src/05_export_master_excel.py
   ```
