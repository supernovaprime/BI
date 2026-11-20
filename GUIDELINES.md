Understood — no code, just a detailed implementation guide. Here it is in copy-paste markdown format.

---

# Ghana Macro-Financial Transmission BI Dashboard
## Implementation Guide — Detailed, Code-Free Scaffold

**Version:** 1.0  
**Purpose:** Step-by-step implementation guide for the six-month BI project  
**Audience:** You (the student), following this document to build the project yourself

---

## 1. How to Use This Document

This guide tells you **what to do, in what order, and why** — without giving you code to copy. Every section describes the task, the expected input, the expected output, and the decisions you must make. You write the code. The guide keeps you from getting lost, skipping steps, or building something that cannot be graded.

Read the whole document once before starting. Then work through it phase by phase.

---

## 2. Phase 0 — Environment Setup (Week 1, Days 1–2)

### 2.1 What You Need Installed

- **Python 3.10 or higher.** Check with `python --version` in your terminal.
- **pip** (comes with Python). Check with `pip --version`.
- **A code editor.** VS Code is recommended because it has good Python and Jupyter support. PyCharm Community is also fine.
- **Jupyter Notebook or JupyterLab.** Install via pip. You will use notebooks for exploration only, not for final pipeline logic.
- **Git** (optional but strongly recommended). You will thank yourself when you need to roll back a broken change.

### 2.2 Create the Project Environment

Create a dedicated folder for the project. Inside it, create and activate a **virtual environment** so that the libraries you install do not pollute your system Python. Every time you open a terminal to work on the project, activate this environment first. If you skip this step, you will eventually hit version conflicts that are painful to debug.

### 2.3 Install the Libraries

You will install these libraries. Understand what each one is for before installing:

| Library | What it does in this project |
|---|---|
| `requests` | Calls the StatsGH API over HTTP |
| `pandas` | Loads, cleans, aligns, and reshapes the data |
| `numpy` | Array math underneath pandas and scikit-learn |
| `matplotlib` | Produces the charts for your report |
| `seaborn` | Makes correlation heatmaps and distribution plots easier |
| `scikit-learn` | Provides Linear Regression and Random Forest |
| `statsmodels` | Runs stationarity tests and gives detailed regression summaries |
| `jupyter` | Runs your exploration notebooks |
| `pytest` | Runs the small tests that check your pipeline works |

Do not install anything else unless a specific need arises. More libraries means more time learning tools and less time analysing data.

### 2.4 Create the Folder Structure

Before writing a single line of code, create the folder tree described in Section 3. An organised structure is not cosmetic — it is what allows your pipeline to be reproducible and what allows your lecturer to see that you understood the engineering side of BI, not just the charts.

---

## 3. Project Folder Structure (Create This First)

Create the following directories and empty placeholder files. The purpose of each is explained.

```
ghana-macro-bi/
│
├── README.md                  → Project overview, how to run, data sources
├── requirements.txt           → List of installed libraries with versions
├── .gitignore                 → Tells Git what NOT to track (data, venv, cache)
│
├── data/
│   ├── raw/                   → Original API output, NEVER modified
│   ├── interim/               → Partially cleaned data (optional)
│   └── processed/             → Final modelling-ready dataset
│
├── notebooks/
│   ├── 01_data_exploration.ipynb
│   ├── 02_feature_engineering.ipynb
│   ├── 03_model_training.ipynb
│   └── 04_evaluation_visuals.ipynb
│
├── src/
│   ├── config.py              → Constants: API URLs, file paths, feature lists
│   ├── pull_data.py           → Stage 1: fetch from API
│   ├── clean_features.py      → Stage 2: clean and engineer features
│   ├── train_models.py        → Stage 3: train both models
│   ├── evaluate.py            → Stage 4: metrics and figures
│   └── utils.py               → Small shared helper functions
│
├── models/                    → Saved model files (if you save any)
│
├── reports/
│   ├── figures/               → All PNG charts for the report
│   └── model_comparison.csv   → Metrics table
│
└── tests/
    ├── test_pull_data.py
    └── test_clean_features.py
```

**Why `data/raw/` must never be modified:** If you clean a file in place, you can never reproduce your original result. Always read from `raw/`, write to `processed/`. This is a basic data engineering discipline and your lecturer will notice it.

**Why notebooks are separate from `src/`:** Notebooks are for exploration and debugging. The final pipeline must live in scripts so that it runs end-to-end without opening Jupyter. If your only working code is in a notebook, your project is not reproducible.

---

## 4. Phase 1 — Data Acquisition (Week 1–2)

### 4.1 Understand the API Before Writing Any Code

The StatsGH API base address is `https://www.statsgh.com/api/data/`. You append a dataset name to the end, and optionally `?format=csv` to get CSV instead of JSON. It requires no API key and has a limit of 60 requests per minute, which is far more than you need.

**The single most important step in this phase:** Open `https://www.statsgh.com/data-vault` in your browser and read the exact dataset names listed there. The names I give you in this guide are indicative. The actual endpoint suffix must match what the Data Vault page says, or your request will return an error. Write down the exact names for:

- Interbank exchange rates
- Monetary policy rate
- Monthly CPI inflation

If "Monthly CPI inflation" is still marked as unavailable on the Data Vault page, stop and read Section 4.4 before continuing.

### 4.2 Build the Config File First

Before writing the data-pull script, create `src/config.py`. This file holds every constant the project uses: the base API URL, the endpoint names you just confirmed, the file paths, the feature column list, and the train/test split dates.

**Why this matters:** If you hardcode the API URL in five different scripts and the URL changes, you have to edit five files. If it lives in `config.py`, you edit one line. This is not over-engineering; it is what makes the pipeline maintainable and what makes your report look professional.

### 4.3 Write the Data-Pull Script

Your script should do the following, in order:

1. Read the endpoint names from `config.py`.
2. For each dataset, build the full URL by appending the endpoint name and `?format=csv`.
3. Make the HTTP request with a timeout (30 seconds is reasonable).
4. Check that the response status is 200. If not, raise an error with the status code.
5. Load the response into a pandas DataFrame.
6. Save the DataFrame as a CSV in `data/raw/`, named after the dataset.
7. Print how many rows were saved.

**Critical design decision:** Wrap each dataset pull in a try/except block so that if one endpoint fails, the script continues with the others and prints a clear error message. Do not let a single failed endpoint crash the whole pipeline. You will be debugging endpoint names in the first week; the script must survive that.

### 4.4 Handle the CPI Availability Risk Immediately

Before you build anything downstream, confirm that the monthly CPI inflation endpoint actually returns data. If it does not:

- **First fallback:** Go to the Ghana Statistical Service website and find the monthly CPI press releases. Extract the headline inflation figures manually into a CSV. This is tedious but it works.
- **Second fallback:** If only annual inflation is available, your sample size drops to five observations (2021–2025), which is too small to train and test a model. In that case, switch to the backup project: commodity prices (cocoa, gold, oil) against the exchange rate. Those series exist on StatsGH at daily and monthly frequency and give you enough observations. Document this pivot in your report.

Do not proceed to feature engineering until you have confirmed which path you are on. Building a model on data you cannot get is the most common way student projects fail.

### 4.5 Inspect the Raw Data Before Trusting It

Once the CSVs are saved, open each one in your editor or in a notebook. For each dataset, answer these questions and write the answers in a notebook:

- What are the exact column names?
- What is the date column called, and what format are the dates in?
- What is the frequency of the data? Daily? Monthly? Per-event?
- Are there missing values? How many, and where?
- Do the value ranges make sense? (Check against the reference table in Section 10.)

**Do not skip this step.** The cleaning script in the next phase depends on knowing the real column names. Guessing column names is how pipelines silently produce empty DataFrames.

### 4.6 Expected Output of Phase 1

- Three CSV files in `data/raw/`.
- A notebook (or a notes file) recording the exact column names, date formats, and frequencies of each dataset.
- A confirmed decision on whether you are using monthly CPI or falling back.

---

## 5. Phase 2 — Cleaning and Feature Engineering (Week 3–4)

### 5.1 The Goal of This Phase

Produce a single file, `data/processed/cleaned_data.csv`, with one row per month and these columns: `date`, `inflation_yoy` (the target), `policy_rate`, `usd_ghs`, plus the lag features. No missing values in any modelling column.

### 5.2 Align Everything to Monthly Frequency

Your three raw datasets will not arrive at the same frequency. Exchange rates are daily. Policy rate changes only when the MPC meets. Inflation is monthly. You must convert all three to a common monthly grid.

**Decisions you must make and document:**

- **Exchange rate:** daily data collapsed to monthly. Do you take the month-end value, the monthly average, or the last available value? The monthly average is the most defensible for macro analysis because it smooths daily noise. Document your choice.
- **Policy rate:** the MPC meets roughly six times a year. Between meetings, the rate is constant. You must forward-fill: each month takes the most recent known rate. Document that you did this and why.
- **Inflation:** already monthly. Confirm the date format and align it to the same monthly index as the others.

### 5.3 Create the Lag Features

Macroeconomic transmission is not instantaneous. The cedi's appreciation in early 2025 was cited as driving disinflation with a lag. Your model must give it the chance to capture that lag.

Create these features:

- **`inflation_lag1`**: last month's inflation. Inflation is persistent; last month predicts this month.
- **`usd_ghs_lag1`**: last month's exchange rate. Captures one-month pass-through.
- **`usd_ghs_lag3`**: exchange rate three months ago. Captures slower pass-through.

**Why lags and not just current values:** If you only use current-month values, you are asking the model to predict inflation from something that happened at the same time. That is not forecasting, and it leaks information. Lags make the model honest.

### 5.4 Handle Missing Values Deliberately

After creating lags, the first few rows will have missing values (because there is no "last month" for the first month). You have two choices:

- **Drop the rows with missing values.** Simple, defensible, and loses only a few observations.
- **Impute.** More complex, and you must justify the method.

For a project of this size, **drop the rows and say so in your report**. Document exactly how many rows were lost and why.

### 5.5 Validate the Cleaned Data

Before moving to modelling, check:

- Row count. You should have roughly 55–58 monthly rows after dropping the lag-induced missing values.
- Date range. Confirm it spans 2021 to 2025.
- Value ranges. Compare a few values against the reference table in Section 10. If your inflation column shows values like 0.05 instead of 5.4, you have a units problem (decimal vs percentage).
- No NaNs in the modelling columns.

### 5.6 Expected Output of Phase 2

- `data/processed/cleaned_data.csv` with the columns listed in Section 5.1.
- A short written note (in your notebook or a text file) recording every cleaning decision: aggregation method per variable, forward-fill for policy rate, lag choices, rows dropped.

---

## 6. Phase 3 — Model Training (Week 5–6)

### 6.1 The Chronological Split — Non-Negotiable

You will split the data by date, not randomly. Training data is 2021 through the end of 2023. Test data is 2024 through 2025.

**Why not a random split:** A random split lets the model see future data during training, which is data leakage. In time-series problems, the model must be trained only on the past and tested only on the future. If you use a random split, your reported accuracy is meaningless and your lecturer will catch it.

### 6.2 Model A — Linear Regression

This is your interpretable baseline. Train it on the training set, predict on the test set, and record:

- **R²** on the test set.
- **MAE** on the test set.
- **Coefficients** for each feature. These are the numbers you will interpret in your report: for example, "a one percentage point increase in the policy rate is associated with an X percentage point change in inflation, holding the exchange rate constant."

**What to expect:** The R² will probably be modest. Do not panic and do not hide it. A modest R² on macro data is normal and is itself a finding: it tells you that inflation in this period was driven partly by factors not in your feature set. Report it honestly and discuss what those factors might be.

### 6.3 Model B — Random Forest

This is your non-linear benchmark. Use the default settings or a small number of trees (100 is standard). Train on the same training set, predict on the same test set, and record the same metrics: R² and MAE.

Additionally, extract the **feature importances**. This tells you which features the Random Forest relied on most. Compare this ranking against your intuition and against the Linear Regression coefficients. If Random Forest says the exchange rate matters most but Linear Regression gives it a tiny coefficient, that discrepancy is worth discussing in your report.

**Why Random Forest and not XGBoost:** With roughly 55 observations, XGBoost will overfit easily and requires careful tuning. Random Forest is more robust at this sample size and requires almost no tuning. Choosing the more robust model is a defensible methodological decision, and you should state it explicitly.

### 6.4 Save the Results

Save a metrics table with one row per model and columns for R² and MAE. Save the test-set predictions alongside the actual values and the dates, so that the evaluation phase can plot them. Save the Linear Regression coefficients and the Random Forest feature importances in a readable format.

### 6.5 Expected Output of Phase 3

- `reports/model_comparison.csv` with R² and MAE for both models.
- `data/processed/predictions.csv` with date, actual inflation, Linear Regression prediction, Random Forest prediction.
- A written record of the coefficients and feature importances.

---

## 7. Phase 4 — Evaluation and Visualisation (Week 7–9)

### 7.1 The Three Figures You Must Produce

Your report needs at minimum these three charts. Each one answers a specific question.

**Figure 1 — Actual vs Predicted over time.** A line chart with the test period on the x-axis and inflation on the y-axis. Three lines: actual inflation, Linear Regression prediction, Random Forest prediction. This chart answers: which model tracked the 2025 disinflation better, and where did each model go wrong?

**Figure 2 — Random Forest feature importance.** A horizontal bar chart ranking the features by importance. This answers: what did the non-linear model rely on most?

**Figure 3 — Correlation heatmap of features.** A heatmap showing pairwise correlations between the features and the target. This answers: is there multicollinearity between the policy rate and the exchange rate, and how strongly is each feature correlated with inflation?

**Optional Figure 4 — Residual plot for Linear Regression.** A scatter plot of residuals against predicted values. This answers: do the residuals look random (good) or do they show a pattern (evidence that a linear model is misspecified)?

### 7.2 Make the Charts Report-Ready

Every chart must have:

- A clear title that states what the chart shows, not just the variable names.
- Labelled axes with units (percentage points, GHS per USD, etc.).
- A legend when there is more than one line.
- A light grid for readability.
- A caption in the report that tells the reader what to notice.

A chart without a caption is decoration. A chart with a caption is analysis.

### 7.3 The Analytical Narrative — This Is Where the Marks Are

The charts are the evidence. The narrative is the product. In your report, for each figure, write a short paragraph that answers:

- What does the chart show?
- Why does it look that way?
- What does it mean for the research question?

For example, if Random Forest clearly outperforms Linear Regression on the test set, the narrative is: "The non-linear model reduced MAE by X percentage points, which suggests that the transmission from exchange rate to inflation is not constant across the range of exchange rate movements — small appreciations matter less than large ones. This has a practical implication for pricing decisions: firms should not assume a proportional relationship."

If both models perform similarly, the narrative is: "The two models produced comparable errors, which suggests that, over this period, the relationship is approximately linear and simple rules of thumb are adequate for budgeting."

**Both narratives are valid.** You are not betting on a winner. You are reporting what the evidence says.

### 7.4 Expected Output of Phase 4

- Three (or four) PNG figures in `reports/figures/`.
- A written analytical narrative that connects each figure to the research question.

---

## 8. Phase 5 — Optional Interactive Dashboard (Week 10)

If you have time and want to push the delivery quality, build a simple interactive layer using Panel or Streamlit. This is optional and should not come at the expense of the report.

**What the interactive layer should do, at minimum:**

- Let the user select a date range.
- Show the inflation, policy rate, and exchange rate series for that range.
- Show the model comparison metrics.
- Show the feature importance chart.

**What it should not do:** try to be a full application. A few filters and a few charts is enough. The value is in demonstrating that you can deliver an interactive BI artefact, not in building a product.

---

## 9. Phase 6 — Documentation and Defense (Week 11–16)

### 9.1 The Report Structure

Your report should follow this structure. Each section has a purpose.

1. **Introduction.** The problem, the research question, and why it matters to businesses in Ghana. Reference the 2025 disinflation and the cedi's appreciation.
2. **Data sources.** Where the data came from, how it was accessed, the licence, and the known limitations (including the CPI availability issue and the 2025 exchange rate discrepancy between sources).
3. **Methodology.** The pipeline stages, the chronological split, the two models, and the metrics. Justify every choice.
4. **Results.** The metrics table, the figures, and the coefficients and feature importances.
5. **Discussion.** The analytical narrative. What the comparison tells you about linearity. What it means for pricing and import cost decisions.
6. **Limitations.** Small sample, structural break in 2025, omitted variables (global food prices, fuel prices, fiscal policy), and the fact that this is predictive modelling, not causal inference.
7. **Conclusion.** The one-sentence answer to the research question.
8. **References.** Every data source and method cited.

### 9.2 The Demo Video

Record a five-minute walkthrough. Show the pipeline running from the terminal (pull, clean, train, evaluate), then show the figures and explain what they mean. The purpose is to prove the pipeline is reproducible and that you understand every step.

### 9.3 Defense Preparation

Prepare for these questions:

- **"Why not ARIMA?"** Because ARIMA is univariate and does not answer whether the relationship between variables is linear or non-linear.
- **"Your sample is small — is this valid?"** You are not claiming causal inference. You are comparing out-of-sample predictive performance, which is valid even with small n. State the limitation.
- **"2025 was unusual — doesn't that invalidate the model?"** The opposite. It makes the comparison more informative. A linear model fit on 2021–2023 may fail on 2025, and that failure is the finding.
- **"Why Random Forest and not XGBoost?"** Robustness at small sample size and minimal tuning. Choosing the robust model is a methodological decision, not a limitation.
- **"What would you do differently with more time?"** Add more features (global food prices, fuel prices), extend the sample, test a VAR model, and validate on a holdout period beyond 2025.

### 9.4 Expected Output of Phase 6

- Final report (10–15 pages).
- Demo video (5 minutes).
- Defense slides.
- All figures and data files organised in the project folder.

---

## 10. Data Validation Reference

Use this table to sanity-check your cleaned data. If your values are wildly different, you have an alignment or units problem.

| Variable | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Policy rate (end-year, %) | 14.50 | 27.00 | 30.00 | 27.00 | 18.00 |
| USD/GHS (period average) | 5.81 | 8.27 | 11.02 | 14.18 | 12.56 |
| Inflation (Dec, y/y %) | 12.6 | 54.1 | 23.2 | — | 5.4 |

**Note on the 2025 exchange rate:** Different sources report different values (12.56 vs 15.69), likely reflecting period-average vs end-of-period methodology. Document the discrepancy in your report rather than silently picking one.

---

## 11. Quality Checklist (Run Before Submission)

Go through this list. Every item must be true.

- [ ] `data/raw/` contains the original API output, unmodified.
- [ ] `data/processed/cleaned_data.csv` has no missing values in modelling columns.
- [ ] The train/test split is chronological, not random.
- [ ] Both models were trained on the same features and the same split.
- [ ] R² and MAE are reported for both models on the test set.
- [ ] The three required figures exist in `reports/figures/` and each has a caption in the report.
- [ ] The report has a limitations section that discusses sample size, structural break, and omitted variables.
- [ ] Every data source is cited with its licence.
- [ ] The pipeline runs end-to-end from the terminal without opening a notebook.
- [ ] The demo video shows the pipeline running.

---

## 12. One-Sentence Defense (Memorise This)

> "I built a reproducible BI pipeline on real Bank of Ghana data to test whether inflation's response to policy rate and exchange rate movements during Ghana's 2025 disinflation was linear or non-linear, and I used the comparison between Linear Regression and Random Forest as evidence, not as a model beauty contest."

---

**End of implementation guide.** Print it, keep it next to you, and tick off each phase as you finish it. When you get stuck, the answer is almost always in the phase you are currently in — not in a new library or a new model.