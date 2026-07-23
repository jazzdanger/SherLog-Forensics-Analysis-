# ForensiChain AI — Model Evaluation

Models: `scripts/03_train_models.py` | Full metrics: `reports/model_evaluation.json`

## Setup

- **Random Forest** (supervised, `class_weight="balanced"`): predicts `Label`
  (Normal / Suspicious) from 18 engineered features (time-of-day, login
  attempts, file size, activity-type one-hot, per-user prior history).
- **Isolation Forest** (unsupervised): flags anomalies from the same features
  without using `Label`, contamination set to the true Suspicious rate (16.7%).
- 75/25 stratified train/test split, `random_state=42`.

## Headline result: the features do not predict the label

| Metric | Random Forest | Isolation Forest |
|---|---|---|
| Precision (Suspicious) | 0.158 | 0.134 |
| Recall (Suspicious) | 0.328 | 0.140 |
| F1 (Suspicious) | 0.213 | 0.137 |
| ROC AUC | **0.498** | — |

A ROC AUC of 0.498 is statistically indistinguishable from 0.5 — the model
performs no better than random guessing. This isn't a tuning problem: a
direct Pearson correlation between every engineered feature and the binary
label tops out at **|r| = 0.025** (`Hour`), an order of magnitude below
anything a classifier could exploit. See `notebooks/eda.ipynb` for the full
feature/label correlation table.

**Conclusion**: in this Kaggle dataset, `Label` and `Anomaly_Type` appear to
be assigned independently of the other logged fields (timestamp, login
attempts, file size, activity type, resource path) — i.e. randomly, not
generated from a learnable rule linking behavior to risk. This is a property
of the synthetic dataset, not a bug in feature engineering or model choice:
the same near-chance AUC holds across multiple Random Forest depths/tree
counts tested, and Isolation Forest's unsupervised anomaly flags agree with
Random Forest's supervised predictions only ~53% of the time — barely above
what two independent random flaggers would agree on by chance.

## Implication for the dashboard

Because no trained model on this dataset can be trusted for actual risk
decisions, the Streamlit dashboard's risk score
(`backend/risk_scoring.py`) uses a **transparent, rule-based** scorer instead
of these trained models: it adds explicit, auditable point values for
off-hours activity, high login attempts, sensitive resource paths, failed
actions, and existing anomaly flags. This also fits the project's own
"legally defensible" and "auditable" goals better than an opaque model would
— every risk score can be explained to a court by pointing at which rule
fired, which a black-box ROC-0.5 classifier could not do even if its
accuracy were higher.

The trained Random Forest / Isolation Forest models are still saved to
`backend/models/` and are wired up so a **future, non-synthetic** dataset
with real behavioral signal (e.g. real SOC logs) can be dropped into the
same pipeline (`scripts/02_feature_engineering.py` →
`scripts/03_train_models.py`) and immediately produce a usable classifier —
today's near-chance result is a statement about this dataset, not about the
pipeline's validity.

## Figures

- `reports/figures/12_confusion_matrix.png`
- `reports/figures/13_feature_importance.png` — importances are near-uniform
  across features, consistent with no real signal
- `reports/figures/14_roc_curve.png` — the curve sits on the diagonal
