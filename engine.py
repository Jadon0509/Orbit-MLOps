"""Reproducible challenger evaluation and distribution monitoring."""
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from scipy.stats import ks_2samp
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import app

TITLE = "Orbit"
TAG = "Model operations"
STAGES = ["Train", "Validate", "Compare", "Monitor"]


def inputs():
    d = app.DATA
    return train_test_split(d.data, d.target, stratify=d.target, test_size=.25, random_state=42)


def tournament(track=False):
    x, test, y, labels = inputs()
    folds = StratifiedKFold(5, shuffle=True, random_state=12)
    digest = hashlib.sha256(x.tobytes() + y.tobytes()).hexdigest()
    rows = []
    for c in [.01, .1, 1., 10.]:
        pipeline = make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=1000))
        values = cross_val_score(pipeline, x, y, scoring="f1_macro", cv=folds)
        rows.append((float(values.mean()), float(values.std()), c))
        if track:
            import mlflow
            mlflow.set_tracking_uri("sqlite:///experiments.db")
            mlflow.set_experiment("orbit-wine")
            with mlflow.start_run(run_name=f"candidate-C-{c}"):
                mlflow.log_params({"C": c, "training_digest": digest, "fold_seed": 12})
                mlflow.log_metrics({"cv_f1": float(values.mean()), "cv_sd": float(values.std())})
    rows.sort(key=lambda r: (-r[0], r[2]))
    best = rows[0][2]
    fitted = make_pipeline(StandardScaler(), LogisticRegression(C=best, max_iter=1000)).fit(x, y)
    score = f1_score(labels, fitted.predict(test), average="macro")
    return dict(title="Challenger selection", digest=digest, candidate=best,
                stats={"Training": len(x), "Holdout": len(test), "Best C": best,
                       "Holdout F1": round(float(score), 4)},
                summary="Ranked by five-fold macro F1 on training rows only. The holdout is reused by the registry. Promotion remains manual.",
                rows=[[f"C = {c:g}", f"Mean macro F1 {m:.4f} · fold SD {sd:.4f}", m] for m, sd, c in rows])


def drift(batch):
    x, _, _, _ = inputs()
    batch = np.asarray(batch, dtype=float)
    if batch.ndim != 2 or batch.shape[1] != 13 or not 20 <= len(batch) <= 5000 or not np.isfinite(batch).all():
        raise ValueError("Expected 20–5000 rows of 13 finite values")
    rows = []
    for i, name in enumerate(app.DATA.feature_names):
        result = ks_2samp(x[:, i], batch[:, i])
        adjusted = min(1.0, float(result.pvalue) * x.shape[1])
        rows.append([name, f"Adjusted p {adjusted:.3g}", float(result.statistic), adjusted])
    rows.sort(key=lambda r: -r[2])
    flags = sum(row[3] < .05 for row in rows)
    return dict(title="Distribution watch", stats={"Reference": len(x), "Batch": len(batch),
                "Features": len(rows), "Flagged": flags}, rows=[r[:3] for r in rows],
                summary="Bars show KS distance. Bonferroni adjustment covers thirteen features. Review significant shifts before collecting new labels. Drift alone cannot establish model decay.")


def run(payload):
    if payload.get("action") == "drift":
        return drift(payload["batch"])
    if payload.get("action") == "evaluate":
        return tournament()
    return app.run(payload)


def scenarios():
    _, holdout, _, _ = inputs()
    shifted = holdout.copy()
    shifted[:, 0] += 3
    result = tournament()
    with TemporaryDirectory() as tmp, patch.object(app, "DB", Path(tmp) / "registry.db"):
        app.run({"action": "train", "c": result["candidate"]})
        promoted = app.run({"action": "promote", "version": 2})
        restored = app.run({"action": "rollback"})
    assert restored["stats"]["Live"] == "v1"
    simulated = drift(shifted)
    assert simulated["stats"]["Flagged"] >= 1
    return {"Candidates": result, "Holdout batch": drift(holdout), "Simulated shift": simulated,
            "Promote": promoted, "Rollback": restored}


if __name__ == "__main__":
    import sys
    if "--track" in sys.argv:
        Path("evaluation.json").write_text(json.dumps(tournament(True), indent=2))
    else:
        print(json.dumps(scenarios(), indent=2))
