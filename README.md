# ForensiChain AI — Digital Evidence Chain of Custody Management System

An AI-assisted system for tracking digital evidence handling (who accessed
what, when, and whether it was tampered with), built around the
[Cybercrime Forensic Dataset](https://www.kaggle.com/datasets/jimohyusuf/cybercrime-forensic-dataset)
(Kaggle) as a stand-in for real investigation activity logs.

## Quickstart

```bash
pip install -r requirements.txt

# Rebuild the data pipeline (only needed if data/processed/ is missing)
python scripts/01_data_cleaning.py
python scripts/02_feature_engineering.py
python scripts/03_train_models.py

# Launch the dashboard
streamlit run frontend/main.py
```

## Project layout

```
data/
  raw/                       Original Kaggle CSV (not modified)
  processed/                 Cleaned + feature-engineered CSVs
scripts/
  01_data_cleaning.py        Type fixes, null handling, dedup, date parts
  02_feature_engineering.py  Behavioral features, causal per-user rollups
  03_train_models.py         Trains Random Forest + Isolation Forest
notebooks/
  eda.ipynb                  Exploratory analysis + all EDA figures
backend/
  risk_scoring.py            Transparent rule-based risk scorer (used by the dashboard)
  custody_ledger.py          SQLite-backed evidence hashing & custody trail
  models/                    Saved trained models + feature list
  server.py                  (reserved — API layer, not yet implemented)
frontend/
  main.py                    Streamlit dashboard (6 tabs, see below)
reports/
  figures/                   All generated chart PNGs (EDA + model eval)
  model_evaluation.md        Written interpretation of model results
  model_evaluation.json      Raw metrics
```

## Dashboard tabs (`frontend/main.py`)

1. **Overview** — KPIs and distribution charts (label balance, risk tiers,
   hourly volume, suspicious rate by activity type).
2. **Risk Leaderboard** — per-user aggregate risk, computed live from
   filtered events.
3. **Chain of Custody Log** — full filterable event log with risk scores;
   exportable as CSV.
4. **Investigate User** — drill into a single user's event timeline and
   risk trajectory.
5. **Evidence & Hashing** — upload a file to register it as evidence
   (SHA-256 hash computed on ingest), then re-upload later to verify
   integrity; any hash mismatch is flagged as tampering. Backed by a local
   SQLite ledger (`data/custody_ledger.db`, generated at runtime, not
   committed).
6. **AI Model Evaluation** — Random Forest / Isolation Forest results,
   with the honest finding that neither model beats random guessing on
   this dataset (see below).

## Why the dashboard uses a rule-based risk score, not the trained model

We trained a Random Forest (supervised) and an Isolation Forest
(unsupervised) on the engineered features. **Both perform at chance level**
(Random Forest ROC AUC ≈ 0.50; every feature's correlation with the label is
under 0.03). This means `Label`/`Anomaly_Type` in this particular Kaggle
dataset are not derived from the other logged fields — full analysis in
[`reports/model_evaluation.md`](reports/model_evaluation.md).

Given that, the dashboard scores events with an explicit, auditable rule set
(`backend/risk_scoring.py`) instead of an untrustworthy model — every score
can be justified point-by-point, which also fits the project's own
"legally defensible" goal better than a black box would. The trained models
are still saved under `backend/models/` and the pipeline
(`02_feature_engineering.py` → `03_train_models.py`) is ready to produce a
real classifier if run against a dataset with genuine behavioral signal.

## Architecture note

The original project blueprint specifies Supabase (Postgres) + FastAPI +
Celery/Redis for the ingestion/ledger layer. This build uses local
SQLite + direct Python function calls instead, so the whole system runs
without any cloud accounts or API keys. `backend/custody_ledger.py` is
written so the storage layer can be swapped for Supabase later without
changing its function signatures.

## Team

| Member | Role | Primary units |
|---|---|---|
| Rehita | Data Engineer — sourcing, cleaning, preprocessing, feature engineering | Unit 1 (Python data structures), Unit 3 (Pandas) |
| Olivia | EDA & Insight Lead — exploratory analysis, visualizations, insight narrative | Unit 3 (Pandas), Unit 4 (Matplotlib/Seaborn/GeoPandas) |
| Jaskirat | Modelling Lead — model selection, training, evaluation, interpretation | Unit 2 (NumPy), Unit 3 (Pandas) |
| Dhruv | App & Report Lead — Streamlit app, report writing, video production | Unit 5 (Streamlit, deployment) |
