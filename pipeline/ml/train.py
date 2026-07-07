"""Future trained churn model.

v1 uses the dbt `mart_risk_scores` heuristic. A trained model should only land
when these honesty constraints can be met:

  1. No target leakage. Features are computed strictly from data available
     *before* the churn label window. Anything that encodes the outcome (e.g.
     a cancellation timestamp inside the feature window) is excluded.
  2. Honest evaluation. We report precision@k for the top-k at-risk accounts a
     CS team could actually call this week, not a flattering global AUC.
"""

from __future__ import annotations


def train_churn_model() -> None:
    """Fit the model on labeled, leakage-free features and persist the artifact.

    TODO: build features from the marts, time-split train/test, fit a
    gradient-boosted / logistic baseline, evaluate precision@k, save the model.
    """
    raise NotImplementedError("trained churn modeling is future work")


if __name__ == "__main__":
    train_churn_model()
