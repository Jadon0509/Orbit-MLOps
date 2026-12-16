"""Versioned, local multiclass model registry with auditable promotion."""
from pathlib import Path
from contextlib import closing
import sqlite3
import json
import math
import numpy as np
from sklearn.datasets import load_wine
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score

PORT = 8103
DB = Path(__file__).with_name("registry.sqlite3")
DATA = load_wine()
EXAMPLE = DATA.data[0].tolist()


def train(db, c):
    if not math.isfinite(c) or not .001 <= c <= 100:
        raise ValueError("Invalid C")
    x, v, y, labels = train_test_split(DATA.data, DATA.target, test_size=.25,
                                       stratify=DATA.target, random_state=42)
    scaler = StandardScaler().fit(x)
    model = LogisticRegression(C=c, max_iter=1000).fit(scaler.transform(x), y)
    pred = model.predict(scaler.transform(v))
    f1 = float(f1_score(labels, pred, average="macro"))
    artifact = [scaler.mean_, scaler.scale_, model.coef_, model.intercept_]
    return db.execute("INSERT INTO runs(c,f1,artifact) VALUES(?,?,?)",
                      (c, f1, json.dumps([a.tolist() for a in artifact]))).lastrowid


def deploy(db, version, reason):
    row = db.execute("SELECT f1 FROM runs WHERE id=?", (version,)).fetchone()
    if not row or row[0] < .85:
        raise ValueError("Version unavailable or below validation gate")
    db.execute("INSERT INTO history(version,reason) VALUES(?,?)", (version, reason))


def initialize(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, c REAL, f1 REAL, artifact TEXT,
        created TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS history(version INTEGER, reason TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS observations(version INTEGER, confidence REAL, shifted INTEGER);
    """)
    if not db.execute("SELECT 1 FROM history").fetchone():
        deploy(db, train(db, 1.0), "initial")


def active(db):
    return db.execute("SELECT version FROM history ORDER BY rowid DESC LIMIT 1").fetchone()[0]


def predict(db, version, raw):
    x = np.array([float(i) for i in raw.split(",")] if isinstance(raw, str) else raw, dtype=float)
    if x.shape != (13,) or not np.isfinite(x).all() or np.any(np.abs(x)>1e6):
        raise ValueError("Provide thirteen finite numbers")
    payload = db.execute("SELECT artifact FROM runs WHERE id=?", (version,)).fetchone()[0]
    mean, scale, weights, bias = map(np.array, json.loads(payload))
    z = (x-mean)/scale
    logits = weights @ z + bias
    probs = np.exp(logits-logits.max())
    probs /= probs.sum()
    unusual = bool((abs(z)>3).any())
    db.execute("INSERT INTO observations VALUES(?,?,?)", (version, float(probs.max()), int(unusual)))
    return {"class":int(probs.argmax()), "probabilities":probs.tolist(), "range_warning":unusual}


def run(data):
    with closing(sqlite3.connect(DB)) as db, db:
        initialize(db)
        action = data.get("action","status")
        result = {}
        title = "Model registry"
        if action == "train":
            vid = train(db, float(data.get("c", 1)))
            title = f"Trained v{vid} · awaiting promotion"
        elif action == "promote":
            vid = int(data["version"])
            if vid != active(db):
                deploy(db, vid, "promote")
            title = f"Serving v{vid}"
        elif action == "rollback":
            row = db.execute("SELECT version FROM history WHERE version!=? ORDER BY rowid DESC LIMIT 1",
                             (active(db),)).fetchone()
            if not row:
                raise ValueError("No previous version")
            deploy(db, row[0], "rollback")
            title = f"Restored v{row[0]}"
        elif action == "predict":
            result = predict(db, active(db), data.get("features", EXAMPLE))
            title = f"Wine class {result['class']} · {max(result['probabilities']):.1%} confidence"
            if result["range_warning"]:
                title += " · unusual input"
        elif action != "status":
            raise ValueError("Unknown action")
        live = active(db)
        n, warnings, avg = db.execute("SELECT COUNT(*), SUM(shifted), AVG(confidence) FROM observations WHERE version=?", (live,)).fetchone()
        rows = []
        for vid,c,f1,created in db.execute("SELECT id,c,f1,created FROM runs ORDER BY id DESC LIMIT 30"):
            rows.append([f"v{vid} · C {c:g} · macro F1 {f1:.3f}",
                         f"{created} UTC · " + ("Serving" if vid==live else "Eligible" if f1>=.85 else "Blocked"), f1])
        for vid,reason,ts in db.execute("SELECT * FROM history ORDER BY rowid DESC LIMIT 5"):
            rows.append([f"{reason.title()} → v{vid}", ts+" UTC"])
        return dict(title=title, prediction=result, rows=rows,
                    stats={"Live":f"v{live}", "Requests":n, "Range flags":warnings or 0,
                           "Avg confidence":f"{avg:.1%}" if n else "—"},
                    summary="Validation macro F1 on 45 samples · gate ≥ 0.85. Monitoring covers the active version. A range flag means at least one feature is over three training standard deviations from its mean.")


if __name__ == "__main__":
    import sys
    print(json.dumps(run(json.loads(sys.argv[1]) if len(sys.argv)>1 else {}), indent=2))
