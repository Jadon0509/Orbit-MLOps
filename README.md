# Orbit MLOps

Train a classifier, compare experiment runs and switch the model serving local predictions.

**Python 3.12** · **scikit-learn** · **Local web app + JSON API**

## Quick start

```bash
git clone https://github.com/Jadon0509/Orbit-MLOps.git
cd Orbit-MLOps
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python server.py
```

On Windows PowerShell activate with `.venv\Scripts\Activate.ps1`. Open [the dashboard](http://127.0.0.1:8103/). The app binds to loopback only. Use one trusted local operator. Do not expose the development server to a public network.

## Run the lifecycle

1. The first visit trains v1 and creates a local SQLite registry.
2. Select **Train** with C = 0.5. Compare v2 with v1 in the run list.
3. Enter version 2 and select **Promote**. The validation gate requires macro F1 ≥ 0.85.
4. Select **Predict**. The response includes all class probabilities and a range warning. Use **Rollback** to switch to the previous different model.
5. Restart the app to verify persistence. The latest 30 runs and five deployment events appear in the UI.

```mermaid
flowchart LR
A[Wine dataset] --> B[Train and validate]
B --> C[SQLite registry]
C --> D[Promotion gate]
D --> E[Local inference]
E --> F[Monitoring]
C --> G[Rollback]
G --> E
```

## Data and evaluation

The bundled [scikit-learn Wine dataset](https://scikit-learn.org/stable/datasets/toy_dataset.html#wine-recognition-dataset) contains 178 samples across three classes. A stratified split with seed 42 reserves 45 samples for validation. The training subset fits both standardization and multiclass logistic regression. Coefficients, intercepts, mean and scale are stored as JSON. Predictions use stable softmax.

Feature order follows `load_wine().feature_names`: alcohol, malic acid, ash, alcalinity of ash, magnesium, total phenols, flavanoids, nonflavanoid phenols, proanthocyanins, color intensity, hue, OD280/OD315 of diluted wines, proline.

Validation is reused for model selection. This demo has no independent final test or delayed production labels. Range flags are individual warnings, not a population drift test. Monitoring stores class confidence and a warning bit per prediction without saving raw features. Promotion switches a local registry pointer, not a cloud deployment.

CLI example: `python app.py '{"action":"predict"}'`. Other actions are status, train (c), promote (version) and rollback.

## API

```bash
curl http://127.0.0.1:8103/health
curl -X POST http://127.0.0.1:8103/api -H 'Content-Type: application/json' -d '{"action":"predict"}'
```

The dashboard and API share the same Python functions. Export JSON downloads the current result. The included tests use local fixtures and require no external service.

[Harshit Singh Jadon](https://jadon0509.github.io/) · [LinkedIn](https://www.linkedin.com/in/harshit-singh-jadon-3132b3226)
