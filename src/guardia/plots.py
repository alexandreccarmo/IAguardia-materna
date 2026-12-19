"""Gráficos salvos a partir da execução real, compartilhados pelo relatório e pelo Colab."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from .domain import FEATURES, LABELS


def generate_figures(raw: pd.DataFrame, clean: pd.DataFrame, results: dict, folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")
    fig, ax = plt.subplots(figsize=(7, 4))
    pd.DataFrame(
        {"Bruto": raw.RiskLevel.value_counts(), "Após tratamento": clean.RiskLevel.value_counts()}
    ).reindex(LABELS).plot.bar(ax=ax)
    ax.set(title="Classes antes e depois do tratamento", ylabel="Registros", xlabel="Rótulo UCI")
    fig.tight_layout()
    fig.savefig(folder / "classes.png", dpi=160)
    plt.close(fig)
    fig, axes = plt.subplots(2, 3, figsize=(12, 7))
    for column, ax in zip(FEATURES, axes.flat, strict=True):
        sns.boxplot(data=clean, x="RiskLevel", y=column, order=LABELS, ax=ax)
    fig.suptitle("Distribuições observadas por rótulo: associações, não causas")
    fig.tight_layout()
    fig.savefig(folder / "distributions.png", dpi=160)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(clean[FEATURES].corr(), annot=True, fmt=".2f", cmap="vlag", center=0, ax=ax)
    fig.tight_layout()
    fig.savefig(folder / "correlations.png", dpi=160)
    plt.close(fig)
    fig, axes = plt.subplots(len(results), 1, figsize=(7, 3 * len(results)), squeeze=False)
    for (name, result), ax in zip(results.items(), axes.flat, strict=True):
        sns.heatmap(
            result["confusion_matrix"],
            annot=True,
            fmt="d",
            xticklabels=LABELS,
            yticklabels=LABELS,
            cmap="Blues",
            cbar=False,
            ax=ax,
        )
        ax.set(title=name, xlabel="Predito", ylabel="Observado")
    fig.tight_layout()
    fig.savefig(folder / "confusion_matrices.png", dpi=160)
    plt.close(fig)
