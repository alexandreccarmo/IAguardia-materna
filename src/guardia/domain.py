"""Contrato de entrada: valido unidades e recuso dados ausentes ou incoerentes."""

import math

from pydantic import BaseModel, ConfigDict, Field, model_validator

FEATURES = ["Age", "SystolicBP", "DiastolicBP", "BS", "BodyTemp", "HeartRate"]
LABELS = ["low risk", "mid risk", "high risk"]
LABEL_PT = {
    "low risk": "Baixo (rótulo da base)",
    "mid risk": "Intermediário (rótulo da base)",
    "high risk": "Alto (rótulo da base)",
}


class Atendimento(BaseModel):
    """Recebo °C e mg/dL na interface e converto para as unidades originais da UCI."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    idade: int = Field(ge=10, le=70)
    pressao_sistolica: float = Field(ge=50, le=250)
    pressao_diastolica: float = Field(ge=20, le=180)
    glicemia_mg_dl: float = Field(ge=20, le=600)
    temperatura_c: float = Field(ge=30, le=43)
    frequencia_cardiaca: float = Field(ge=20, le=250)
    relato: str = Field(default="", max_length=4000)

    @model_validator(mode="after")
    def coerencia_pressao(self):
        """Uma inconsistência de entrada exige correção, não uma predição silenciosa."""
        if self.pressao_sistolica <= self.pressao_diastolica:
            raise ValueError(
                "A pressão sistólica deve ser maior que a diastólica. Confira a medida."
            )
        return self

    def features(self) -> dict[str, float]:
        """Uso o fator convencional aproximado 18 para converter glicose mg/dL em mmol/L."""
        return dict(
            zip(
                FEATURES,
                [
                    float(self.idade),
                    self.pressao_sistolica,
                    self.pressao_diastolica,
                    self.glicemia_mg_dl / 18,
                    self.temperatura_c * 9 / 5 + 32,
                    self.frequencia_cardiaca,
                ],
                strict=True,
            )
        )


def alertas_dominio(features: dict, ranges: dict) -> list[str]:
    """Fora da distribuição não significa doença: sinalizo a limitação do modelo."""
    return [
        f"{key}: fora da faixa observada no treino ({low:g}–{high:g})."
        for key, (low, high) in ranges.items()
        if not math.isfinite(features[key]) or not low <= features[key] <= high
    ]
