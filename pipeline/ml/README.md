# Churn And Risk

v1 ships an explainable risk score in dbt, not trained ML.

The current risk output is `mart_risk_scores`. It uses failed invoices, recent
contraction, account size, and a small watchlist baseline.

`train.py` and `score.py` remain as future work for a leakage-safe scikit-learn
model once there is enough real history to evaluate precision at k honestly.
