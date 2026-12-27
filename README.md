# 🌙 Zippto Night Owl
### Late-Night Delivery Profitability & Growth Analytics

An end-to-end data analytics project evaluating the financial
viability of midnight grocery delivery and the effectiveness
of a randomised free-delivery experiment.

**Author:** Veron Nirmal  
**Competition:** India AI Open — Data Analyst (Gen AI)  
**Analysis period:** 3 August – 22 November 2026

[Live Dashboard](https://zippto-night-owl-veron.streamlit.app/) |
[Analytical Report](report/Zippto_Night_Owl_Final_Report.pdf) |
[SQL Answers](outputs/answer_table.csv)

---

## Business Problem

Zippto launched midnight-to-4 AM grocery delivery across four
Indian cities and randomly waived delivery fees for approximately
half of its customers.

The analysis investigates three business questions.

- Is late-night delivery financially sustainable?
- Does free delivery generate incremental customer demand?
- Which cities should continue, restructure or reconsider
  night operations?

## Executive Summary

Night delivery generated ₹13.94 million in GMV across 29,343
orders but recorded a contribution loss of ₹631,513.43.

Free delivery increased ordering frequency by 14.85% while
reducing variable contribution by ₹12.48 per assigned user.

The recommended strategy is to discontinue blanket free
delivery, pause expansion and prioritise city-level profitability.

## Key Findings

| Metric | Day | Night |
|---|---:|---:|
| Delivered orders | 144,383 | 29,343 |
| Average order value | ₹575.30 | ₹475.08 |
| On-time delivery | 66.58% | 80.31% |
| Refund rate | 1.81% | 2.72% |
| Variable contribution/order | ₹97.17 | ₹48.71 |
| Contribution/order | ₹97.17 | −₹21.52 |

## City-Level Profitability

| City | Night CM/Order | Break-even Growth |
|---|---:|---:|
| Bengaluru | −₹1.77 | 3.58% |
| Mumbai | −₹9.41 | 19.60% |
| Gurugram | −₹50.65 | 106.24% |
| Hyderabad | −₹52.14 | 105.02% |

Hyderabad and Gurugram accounted for 83.81% of total night
contribution losses.

## A/B Experiment Results

The experiment included all 42,000 randomly assigned customers,
including those who placed zero night orders.

| Metric | Result |
|---|---:|
| Control users | 20,902 |
| Free-delivery users | 21,098 |
| Order frequency lift | +14.85% |
| 95% bootstrap confidence interval | 10.19%–19.88% |
| Conversion difference | +0.35 pp |
| Variable contribution/user difference | −₹12.48 |
| Week 1 lift | 36.57% |
| Week 8 lift | −0.03% |

The initial increase in demand weakened substantially over
eight weeks, consistent with a novelty effect.

## Data Quality

| Cleaning Stage | Records |
|---|---:|
| Raw dataset | 340,249 |
| Duplicate rows removed | 3,702 |
| Test orders excluded | 900 |
| Cancelled orders excluded | 8,661 |
| Refund transactions separated | 10,005 |
| Final delivered orders | 316,981 |

Additional cleaning included city standardisation, UTC-to-IST
conversion, refund reconciliation and missing-value validation.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data processing |
| Pandas | Cleaning and aggregation |
| NumPy | Numerical calculations |
| DuckDB | SQL analytics |
| SciPy | Statistical hypothesis testing |
| Plotly | Interactive visualisations |
| Streamlit | Dashboard development |
| PyArrow | Parquet storage |
| GitHub | Version control |

## Project Structure

```text
zippto-night-owl/
├── notebooks/       # Analytical notebooks
├── sql/             # Business question queries
├── src/             # Supporting source code
├── outputs/         # Analytical results
│   ├── charts/
│   ├── dashboard_data/
│   ├── experiment_analysis/
│   ├── financial_analysis/
│   └── sql_results/
├── report/          # Final analytical report
├── app.py           # Streamlit application
├── requirements.txt
├── requirements-windows.txt
└── README.md
```

## Dashboard Features

- Six dynamic business KPIs
- City, hour band, week and experiment filters
- Store-level drill-down
- Contribution margin breakdown
- Experiment results and confidence intervals
- Weekly novelty effect analysis
- Twelve SQL questions and answers
- Data quality audit
- CSV downloads

## Run the Dashboard Locally

### 1. Clone the repository

```bash
git clone https://github.com/veronnirmal/zippto-night-owl.git
cd zippto-night-owl
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

### 3. Install dashboard dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Launch the application

```bash
python -m streamlit run app.py
```

The prepared dashboard dataset is included in the repository.

## Reproducing the Analysis

The original dataset is excluded from version control.

[Download the original dataset](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip)

1. Extract the source files into `data/raw/`.
2. Install the analytical dependencies, including DuckDB,
   SciPy, NumPy and a Jupyter environment.
3. Run the analytical notebooks in numerical order.
4. Review the generated validation and financial outputs.
5. Launch the Streamlit dashboard.

The Windows development environment is recorded in
`requirements-windows.txt`.

## Analytical Assumptions

- Night orders cover 00:00–03:59 IST.
- Launch date is 28 September 2026.
- Gross margin on discounted goods is 22%.
- Packaging costs ₹7 per order.
- Night operating costs are ₹2,300 per enabled store-night.
- Fixed operating expenses include all eligible store-nights.
- Experiment analysis follows intention-to-treat principles.
- Refund-adjusted profitability is reported separately
  as a sensitivity analysis.

## Supporting Resources

- [Final Analytical Report](report/Zippto_Night_Owl_Final_Report.pdf)
- [Complete Answer Table](outputs/answer_table.csv)
- [SQL Queries](sql/)
- [Data Quality Audit](outputs/data_quality_audit.csv)
- [Financial Analysis](outputs/financial_analysis/)
- [Experiment Analysis](outputs/experiment_analysis/)
- [SQL Validation](outputs/sql_validation.csv)

## AI-Assisted Development

ChatGPT assisted with code development, debugging,
statistical interpretation and documentation.

AI-generated suggestions were evaluated against the supplied
business definitions, cost sheet and analytical outputs.
The final report documents verification methods, limitations
and a specific AI-generated mistake that required correction.

---

Developed by **Veron Nirmal**

India AI Open | Data Analyst (Gen AI)