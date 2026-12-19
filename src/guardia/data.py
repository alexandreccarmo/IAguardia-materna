"""Aquisição rastreável e auditoria da base pública real Maternal Health Risk."""

import hashlib
import io
import json
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

from .config import DATA
from .domain import FEATURES, LABELS

DATASET_URL = "https://archive.ics.uci.edu/static/public/863/maternal+health+risk.zip"


def download_bytes(url: str) -> bytes:
    """Baixo apenas as URLs definidas no projeto, com timeout e identificação da aplicação."""
    request = urllib.request.Request(url, headers={"User-Agent": "GuardiaMaterna-academic/0.1"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def download_dataset(destination: Path = DATA / "raw/maternal_health.csv") -> Path:
    """Extraio somente o CSV esperado; não executo nem extraio caminhos do arquivo ZIP."""
    archive = zipfile.ZipFile(io.BytesIO(download_bytes(DATASET_URL)))
    name = next(n for n in archive.namelist() if n.endswith(".csv"))
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(archive.read(name))
    return destination


def load_dataset(path: Path = DATA / "raw/maternal_health.csv") -> pd.DataFrame:
    """Valido o esquema antes de aceitar os dados para análise ou treinamento."""
    frame = pd.read_csv(path)
    if set(frame.columns) != set(FEATURES + ["RiskLevel"]):
        raise ValueError("Colunas diferentes do contrato da base UCI.")
    for column in FEATURES:
        frame[column] = pd.to_numeric(frame[column], errors="raise")
    if frame.isna().any().any() or not set(frame.RiskLevel).issubset(LABELS):
        raise ValueError("Valores ausentes ou rótulos desconhecidos na base.")
    return frame


def audit_dataset(frame: pd.DataFrame) -> dict:
    """Distingo repetição exata de perfis iguais com classificações conflitantes."""
    conflicts = frame.groupby(FEATURES)["RiskLevel"].nunique()
    return {
        "rows": len(frame),
        "exact_duplicate_excess": int(frame.duplicated().sum()),
        "unique_profiles": len(conflicts),
        "conflicting_profiles": int((conflicts > 1).sum()),
        "classes": frame.RiskLevel.value_counts().sort_index().to_dict(),
        "missing": frame.isna().sum().to_dict(),
        "ranges": {k: [float(frame[k].min()), float(frame[k].max())] for k in FEATURES},
        "notes": [
            "A página UCI informa 1013 registros, mas o CSV distribuído tem 1014.",
            "Não há identificador de paciente, centro ou data: independência por pessoa e validação temporal não são verificáveis.",
            "Os rótulos de risco não são desfechos prospectivos nem evidência de causalidade.",
            "HeartRate=7 e idades extremas exigem investigação; não corrigimos valores por adivinhação.",
        ],
    }


def clean_dataset(frame: pd.DataFrame) -> pd.DataFrame:
    """Retiro repetições exatas e valores manifestamente incoerentes; preservo casos extremos plausíveis.

    Rótulos divergentes são mantidos e seus perfis nunca atravessam partições.
    Sem prontuário original, não há justificativa para escolher arbitrariamente um rótulo.
    """
    return (
        frame.drop_duplicates()
        .loc[lambda d: (d.HeartRate >= 20) & (d.SystolicBP > d.DiastolicBP)]
        .reset_index(drop=True)
    )


def profile_groups(frame: pd.DataFrame) -> pd.Series:
    """Agrupo os seis valores observados, sem utilizar o rótulo na formação do grupo."""
    return frame[FEATURES].apply(lambda row: "|".join(f"{float(v):g}" for v in row), axis=1)


def save_json(path: Path, value: dict | list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
