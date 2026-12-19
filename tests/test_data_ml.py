"""Protejo contratos de dados, unidades, partições e o uso do modelo selecionado."""

import numpy as np
import pytest
from pydantic import ValidationError

from guardia.data import audit_dataset, clean_dataset, load_dataset, profile_groups
from guardia.domain import FEATURES, Atendimento, alertas_dominio
from guardia.ml import explain, grouped_interval, load_model, metrics, predict, split_data


def test_unit_conversion(case):
    """126 mg/dL deve chegar como 7 mmol/L; Celsius deve virar Fahrenheit uma única vez."""
    assert case.features()["BS"] == 7
    assert case.features()["BodyTemp"] == pytest.approx(98.06)


@pytest.mark.parametrize(
    "change",
    [
        {"pressao_sistolica": 70},
        {"idade": 0},
        {"temperatura_c": float("nan")},
        {"glicemia_mg_dl": float("inf")},
        {"frequencia_cardiaca": 7},
        {"campo_extra": "x"},
    ],
)
def test_invalid_input_never_reaches_model(case, change):
    """Dados incoerentes não podem ser convertidos silenciosamente em classificação."""
    with pytest.raises(ValidationError):
        Atendimento.model_validate({**case.model_dump(), **change})


def test_audit_distinguishes_duplicate_and_conflict():
    frame = load_dataset()
    audit = audit_dataset(frame)
    assert audit["rows"] == 1014
    assert audit["exact_duplicate_excess"] == 562
    assert audit["unique_profiles"] == 416
    assert audit["conflicting_profiles"] == 35


def test_cleaning_does_not_invent_labels():
    raw = load_dataset()
    clean = clean_dataset(raw)
    assert not clean.duplicated().any()
    assert clean.HeartRate.min() >= 20
    assert audit_dataset(clean)["conflicting_profiles"] > 0
    assert set(map(tuple, clean.to_numpy())).issubset(set(map(tuple, raw.to_numpy())))


def test_schema_rejects_missing_unknown_and_null(tmp_path):
    raw = load_dataset().head(3)
    for invalid in [raw.drop(columns="BS"), raw.assign(RiskLevel="unknown"), raw.assign(BS=np.nan)]:
        path = tmp_path / "invalid.csv"
        invalid.to_csv(path, index=False)
        with pytest.raises(ValueError):
            load_dataset(path)


def test_split_keeps_conflicting_profiles_together():
    """Mesmo com rótulos diferentes, os seis valores iguais não podem cruzar treino e teste."""
    frame = clean_dataset(load_dataset())
    train, test, groups = split_data(frame)
    assert not set(groups.iloc[train]) & set(groups.iloc[test])
    assert set(train) | set(test) == set(range(len(frame)))
    changed = frame.copy()
    changed["RiskLevel"] = "different"
    assert profile_groups(changed).equals(groups)


def test_training_is_self_contained(training_result):
    folder, result = training_result
    assert result["profile_overlap"] == 0
    assert set(result["test"]) == {"dummy", "logistic_regression", "random_forest"}
    assert result["selected_model"] == max(
        result["validation"], key=lambda n: result["validation"][n]["cv_macro_f1"]
    )
    assert (folder / "artifacts/model.joblib").exists()
    assert (folder / "reports/confusion_matrices.png").exists()


def test_prediction_and_shap_explain_same_model(case, bundle):
    result = predict(case, bundle)
    assert sum(result["scores"].values()) == pytest.approx(1)
    assert result["model"] == bundle["selected_model"]
    contributions = explain(case, bundle)
    assert {c["variavel"] for c in contributions} == set(FEATURES)
    assert all(np.isfinite(c["contribuicao_shap"]) for c in contributions)


def test_out_of_distribution_is_flagged(case, bundle):
    case = case.model_copy(update={"glicemia_mg_dl": 500})
    assert predict(case, bundle)["out_of_range"]
    assert alertas_dominio({"x": 2}, {"x": [0, 1]})


def test_metrics_do_not_hide_high_risk_errors():
    result = metrics(["low risk", "high risk"], ["low risk", "low risk"])
    assert result["high_risk_recall"] == 0
    assert result["confusion_matrix"][2][0] == 1


def test_interval_is_deterministic_and_missing_model_explains_command(tmp_path):
    y = np.array(["low risk", "high risk"])
    assert grouped_interval(y, y, np.array(["a", "b"]), 20) == grouped_interval(
        y, y, np.array(["a", "b"]), 20
    )
    with pytest.raises(FileNotFoundError, match="prepare"):
        load_model(tmp_path / "missing.joblib")
