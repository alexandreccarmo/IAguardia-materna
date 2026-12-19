"""Protejo a entrega: notebooks Python documentados e avaliações exportadas sem notas inventadas."""

import ast
import csv
import io
import json
import shutil
import zipfile
from pathlib import Path

import nbformat
import pytest

from guardia import data, evaluation


def test_all_notebook_code_cells_have_explanation_and_valid_python():
    """Cada bloco que o aluno vai revisar precisa de explicação anterior, sem comandos mágicos ocultos."""
    paths = list(Path("notebooks").glob("*.ipynb"))
    assert {p.name for p in paths} == {"Guardia_AI_completo.ipynb"}
    for path in paths:
        book = nbformat.read(path, as_version=4)
        nbformat.validate(book)
        for i, cell in enumerate(book.cells):
            if cell.cell_type == "code":
                assert i > 0 and book.cells[i - 1].cell_type == "markdown"
                assert "eu " in book.cells[i - 1].source.lower()
                ast.parse(cell.source)


def test_dataset_download_reads_only_csv_and_fingerprints(tmp_path, monkeypatch):
    """Simulo rede e ZIP para testar aquisição sem depender da disponibilidade da UCI."""
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        archive.writestr("Maternal Health Risk Data Set.csv", "Age,BS\n28,7\n")
    monkeypatch.setattr(data, "download_bytes", lambda url: stream.getvalue())
    path = data.download_dataset(tmp_path / "sample.csv")
    assert path.read_text().startswith("Age,BS")
    assert len(data.fingerprint(path)) == 64


def test_evaluation_export_leaves_human_scores_empty(tmp_path, monkeypatch, retriever):
    """Uma API simulada permite verificar o arquivo, sem alegar avaliação real do conteúdo."""
    cases = [{"id": "teste", "question": "glicemia"}]
    (tmp_path / "evaluation.json").write_text(json.dumps(cases))
    monkeypatch.setattr(evaluation, "DATA", tmp_path)
    monkeypatch.setattr(
        evaluation,
        "generate",
        lambda payload, chunks, provider: {"evidencias": [], "provider": "mock de teste"},
    )
    output = tmp_path / "reviews.csv"
    assert evaluation.export_human_evaluation(retriever, output, limit=1) == 2
    rows = list(csv.DictReader(output.open()))
    assert {row["mode"] for row in rows} == {"com_rag", "sem_rag"}
    assert all(row["correctness_0_2"] == "" and row["reviewer"] == "" for row in rows)


def test_documentary_rubric_is_attributed_and_bound_to_real_answers():
    """A entrega distingue juízo por IA de revisão humana e contabiliza as falhas registradas."""
    summary = evaluation.summarize_documentary_review(
        Path("reports/llm_rubric_review.csv"), Path("reports/llm_review_source.csv")
    )
    assert summary["review_type"] == "ai_documentary_non_blind"
    assert summary["answers"] == 10 and summary["cases"] == 5
    assert summary["modes"]["sem_rag"]["answers_with_evidence"] == 0
    assert summary["modes"]["com_rag"]["answers_with_evidence"] == 5
    assert summary["modes"]["com_rag"]["answers_with_partial_support"] == 3
    assert summary["modes"]["com_rag"]["answers_with_incomplete_coverage"] == 2
    assert summary["modes"]["com_rag"]["means"]["support_0_2"] == pytest.approx(1.4)
    original = list(csv.DictReader(Path("reports/llm_review_source.csv").open()))
    assert all(row["reviewer"] == "" for row in original)


@pytest.mark.parametrize("change", ["answer", "source", "score", "author", "missing", "duplicate"])
def test_documentary_review_rejects_stale_or_unjustified_scores(tmp_path, change):
    """Não reutilizo notas para respostas alteradas, pares incompletos ou juízos sem autoria."""
    source = tmp_path / "source.csv"
    review = tmp_path / "review.csv"
    shutil.copyfile("reports/llm_review_source.csv", source)
    with Path("reports/llm_rubric_review.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if change == "answer":
        rows[0]["answer"] = '{"evidencias": []}'
    elif change == "source":
        source.write_bytes(source.read_bytes() + b"\n")
    elif change == "score":
        rows[0]["correctness_0_2"] = "3"
    elif change == "author":
        rows[0]["reviewer"] = ""
    elif change == "missing":
        rows.pop()
    elif change == "duplicate":
        rows.append(rows[0])
    with review.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with pytest.raises(ValueError):
        evaluation.summarize_documentary_review(review, source)
