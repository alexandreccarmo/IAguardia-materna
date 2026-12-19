"""Experimento reproduzível: separo perfis antes de ajustar qualquer transformação."""

import platform
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score, recall_score
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .config import ARTIFACTS, DATA, REPORTS
from .data import audit_dataset, clean_dataset, fingerprint, load_dataset, profile_groups, save_json
from .domain import FEATURES, LABELS, Atendimento, alertas_dominio

SEED = 42


def split_data(frame: pd.DataFrame):
    """Reservo um dos cinco folds como teste; o mesmo perfil nunca aparece nos dois lados."""
    groups = profile_groups(frame)
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    train, test = next(splitter.split(frame[FEATURES], frame.RiskLevel, groups))
    if set(groups.iloc[train]) & set(groups.iloc[test]):
        raise AssertionError("Vazamento de perfis entre treino e teste.")
    return train, test, groups


def metrics(y_true, y_pred) -> dict:
    """Reporto cada classe: a média global não pode esconder erros na classe de maior risco."""
    report = classification_report(y_true, y_pred, labels=LABELS, output_dict=True, zero_division=0)
    return {
        "macro_f1": float(
            f1_score(y_true, y_pred, labels=LABELS, average="macro", zero_division=0)
        ),
        "high_risk_recall": float(
            recall_score(y_true, y_pred, labels=["high risk"], average="macro", zero_division=0)
        ),
        "report": report,
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=LABELS).tolist(),
        "label_order": LABELS,
    }


def grouped_interval(y_true, y_pred, groups, repeats: int = 300) -> list[float]:
    """Bootstrap por perfil no teste; expresso incerteza amostral sem alegar validação externa."""
    rng = np.random.default_rng(SEED)
    unique = np.unique(groups)
    values = []
    for _ in range(repeats):
        indices = np.concatenate(
            [
                np.flatnonzero(groups == g)
                for g in rng.choice(unique, size=len(unique), replace=True)
            ]
        )
        values.append(
            f1_score(
                y_true[indices], y_pred[indices], labels=LABELS, average="macro", zero_division=0
            )
        )
    return np.quantile(values, [0.025, 0.975]).tolist()


def train(
    dataset: Path = DATA / "raw/maternal_health.csv",
    artifacts: Path = ARTIFACTS,
    reports: Path = REPORTS,
) -> dict:
    """Seleciono por F1 macro na validação agrupada. Consulto o teste só após essa seleção."""
    raw = load_dataset(dataset)
    frame = clean_dataset(raw)
    train_idx, test_idx, groups = split_data(frame)
    X, y = frame[FEATURES], frame.RiskLevel
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
    candidates = {
        "logistic_regression": (
            LogisticRegression(max_iter=2000, class_weight="balanced", random_state=SEED),
            {"model__alpha": [0.1, 1.0, 10.0]},
        ),
        "random_forest": (
            RandomForestClassifier(
                n_estimators=200, class_weight="balanced_subsample", random_state=SEED, n_jobs=1
            ),
            {"model__max_depth": [4, 8, None], "model__min_samples_leaf": [2, 5]},
        ),
    }
    fitted, validation = {}, {}
    for name, (estimator, parameters) in candidates.items():
        pipeline = Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("model", estimator),
            ]
        )
        cv = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=SEED)
        search = GridSearchCV(pipeline, parameters, scoring="f1_macro", cv=cv, n_jobs=1)
        search.fit(X_train, y_train, groups=groups.iloc[train_idx])
        fitted[name] = search.best_estimator_
        validation[name] = {"cv_macro_f1": float(search.best_score_), "params": search.best_params_}
    selected = max(validation, key=lambda name: validation[name]["cv_macro_f1"])
    baseline = DummyClassifier(strategy="most_frequent").fit(X_train, y_train)
    results = {
        name: metrics(y_test, estimator.predict(X_test)) for name, estimator in fitted.items()
    }
    results["dummy"] = metrics(y_test, baseline.predict(X_test))
    result = {
        "dataset_sha256": fingerprint(dataset),
        "seed": SEED,
        "python": platform.python_version(),
        "audit": audit_dataset(raw),
        "clean_rows": len(frame),
        "removed_rows": len(raw) - len(frame),
        "train_rows": len(train_idx),
        "test_rows": len(test_idx),
        "train_profiles": int(groups.iloc[train_idx].nunique()),
        "test_profiles": int(groups.iloc[test_idx].nunique()),
        "profile_overlap": 0,
        "selection_metric": "CV F1 macro, 4 folds agrupados por perfil",
        "selected_model": selected,
        "validation": validation,
        "test": results,
        "selected_macro_f1_interval_95": grouped_interval(
            y_test.to_numpy(), fitted[selected].predict(X_test), groups.iloc[test_idx].to_numpy()
        ),
    }
    # O detector descreve atipicidade do conjunto, não perigo clínico.
    detector = IsolationForest(contamination=0.05, n_estimators=100, random_state=SEED).fit(X_train)
    artifacts.mkdir(parents=True, exist_ok=True)
    bundle = {
        "pipeline": fitted[selected],
        "detector": detector,
        "selected_model": selected,
        "dataset_sha256": result["dataset_sha256"],
        "ranges": {k: [float(X_train[k].min()), float(X_train[k].max())] for k in FEATURES},
        "background": X_train.sample(min(30, len(X_train)), random_state=SEED),
        "test_metrics": results[selected],
    }
    joblib.dump(bundle, artifacts / "model.joblib")
    save_json(
        artifacts / "split.json",
        {"train_indices": train_idx.tolist(), "test_indices": test_idx.tolist()},
    )
    save_json(reports / "metrics.json", result)
    from .plots import generate_figures

    generate_figures(raw, frame, results, reports)
    return result


def load_model(path: Path = ARTIFACTS / "model.joblib") -> dict:
    """Carrego somente artefatos produzidos por este projeto; joblib não é formato seguro para uploads."""
    if not path.exists():
        raise FileNotFoundError("Modelo não preparado. Execute: python -m guardia prepare")
    return joblib.load(path)


def predict(case: Atendimento, bundle: dict) -> dict:
    values = case.features()
    frame = pd.DataFrame([values], columns=FEATURES)
    pipeline = bundle["pipeline"]
    predicted = str(pipeline.predict(frame)[0])
    probabilities = dict(
        zip(pipeline.classes_, pipeline.predict_proba(frame)[0].tolist(), strict=True)
    )
    return {
        "label": predicted,
        "scores": probabilities,
        "score_warning": "Scores de classificação não calibrados; não são probabilidades de complicação.",
        "out_of_range": alertas_dominio(values, bundle["ranges"]),
        "atypical": bool(bundle["detector"].predict(frame)[0] == -1),
        "model": bundle["selected_model"],
        "features": values,
    }


def explain(case: Atendimento, bundle: dict) -> list[dict]:
    """Calculo SHAP da classe prevista pelo modelo realmente selecionado, sem interpretação causal."""
    import shap

    pipeline = bundle["pipeline"]
    frame = pd.DataFrame([case.features()], columns=FEATURES)

    def probability(array):
        return pipeline.predict_proba(pd.DataFrame(array, columns=FEATURES))

    explainer = shap.Explainer(probability, bundle["background"], algorithm="exact")
    explanation = explainer(frame)
    index = list(pipeline.classes_).index(pipeline.predict(frame)[0])
    contributions = explanation.values[0, :, index]
    return [
        {
            "variavel": feature,
            "valor": float(frame.iloc[0][feature]),
            "contribuicao_shap": float(value),
        }
        for feature, value in sorted(
            zip(FEATURES, contributions, strict=True), key=lambda pair: abs(pair[1]), reverse=True
        )
    ]
