"""Gradient boosting ensemble for 3-class match outcome prediction (H/D/A).

Soft-voting ensemble: each base model produces P(H), P(D), P(A); we average
those probability vectors, then take argmax for the predicted class. We keep
per-model probabilities accessible so the API can surface model agreement.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier

CLASSES = ["A", "D", "H"]  # alphabetical - matches LabelEncoder default order


class Ensemble:
    def __init__(self, random_state: int = 42) -> None:
        self.random_state = random_state
        self.encoder = LabelEncoder()
        self.encoder.fit(CLASSES)

        self.cat = CatBoostClassifier(
            iterations=600,
            learning_rate=0.05,
            depth=6,
            loss_function="MultiClass",
            random_seed=random_state,
            verbose=False,
        )
        self.lgb = LGBMClassifier(
            n_estimators=600,
            learning_rate=0.05,
            num_leaves=31,
            max_depth=-1,
            random_state=random_state,
            verbose=-1,
        )
        self.xgb = XGBClassifier(
            n_estimators=600,
            learning_rate=0.05,
            max_depth=6,
            objective="multi:softprob",
            num_class=3,
            random_state=random_state,
            eval_metric="mlogloss",
            verbosity=0,
        )

    # ------------------------------------------------------------------
    def fit(self, X: np.ndarray, y: List[str]) -> "Ensemble":
        y_enc = self.encoder.transform(y)
        self.cat.fit(X, y_enc)
        self.lgb.fit(X, y_enc)
        self.xgb.fit(X, y_enc)
        return self

    # ------------------------------------------------------------------
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Return averaged probabilities, shape (n, 3) in column order [A, D, H]."""
        p_cat = self.cat.predict_proba(X)
        p_lgb = self.lgb.predict_proba(X)
        p_xgb = self.xgb.predict_proba(X)
        return (p_cat + p_lgb + p_xgb) / 3.0

    # ------------------------------------------------------------------
    def predict(self, X: np.ndarray) -> List[str]:
        proba = self.predict_proba(X)
        idx = np.argmax(proba, axis=1)
        return list(self.encoder.inverse_transform(idx))

    # ------------------------------------------------------------------
    def predict_one(self, x: np.ndarray) -> Tuple[str, Dict[str, float]]:
        """Predict one sample; return (label, {H, D, A: probability})."""
        x = np.asarray(x).reshape(1, -1)
        proba = self.predict_proba(x)[0]
        labels = list(self.encoder.classes_)
        probs = {label: float(p) for label, p in zip(labels, proba)}
        label = max(probs, key=probs.get)
        return label, probs

    # ------------------------------------------------------------------
    def feature_importances(self, feature_names: List[str]) -> Dict[str, float]:
        """Averaged, normalized feature importances across the three models."""
        cat_imp = np.array(self.cat.get_feature_importance())
        lgb_imp = np.array(self.lgb.feature_importances_, dtype=float)
        xgb_imp = np.array(self.xgb.feature_importances_, dtype=float)

        def _norm(v: np.ndarray) -> np.ndarray:
            s = v.sum()
            return v / s if s > 0 else v

        avg = (_norm(cat_imp) + _norm(lgb_imp) + _norm(xgb_imp)) / 3.0
        return {name: float(imp) for name, imp in zip(feature_names, avg)}
