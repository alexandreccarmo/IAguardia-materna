"""Testes de fronteira do OCR, geração do relatório e jornada local pela interface Streamlit."""

import io
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from pypdf import PdfReader
from reportlab.pdfgen import canvas

from guardia.ocr import extract_document


def pdf_bytes(pages=1):
    stream = io.BytesIO()
    pdf = canvas.Canvas(stream)
    for _ in range(pages):
        pdf.drawString(30, 700, "Ficha ficticia: pressao 120/80 e glicemia 126 mg/dL.")
        pdf.showPage()
    pdf.save()
    return stream.getvalue()


def test_local_reader_is_not_presented_as_ocr():
    result = extract_document(pdf_bytes())
    assert "120/80" in result["text"]
    assert "não OCR" in result["provider"]


@pytest.mark.parametrize(
    "payload,mode",
    [
        (b"", "local"),
        (b"x" * (4 * 1024 * 1024 + 1), "local"),
        (b"imagem", "local"),
        (pdf_bytes(3), "local"),
        (pdf_bytes(), "desconhecido"),
    ],
)
def test_invalid_ocr_inputs_fail_explicitly(payload, mode):
    with pytest.raises(ValueError):
        extract_document(payload, mode)


def test_azure_requires_credentials(monkeypatch):
    monkeypatch.delenv("AZURE_DOCUMENT_ENDPOINT", raising=False)
    monkeypatch.delenv("AZURE_DOCUMENT_KEY", raising=False)
    with pytest.raises(ValueError, match="Configure"):
        extract_document(pdf_bytes(), "azure")


def test_azure_adapter_with_mock_is_identified_as_contract_test(monkeypatch):
    """Cliente simulado confere o contrato do SDK; não comprova OCR na nuvem."""
    import azure.ai.documentintelligence

    monkeypatch.setenv("AZURE_DOCUMENT_ENDPOINT", "https://example.org")
    monkeypatch.setenv("AZURE_DOCUMENT_KEY", "fake-key-for-unit-test")
    client = MagicMock()
    client.begin_analyze_document.return_value.result.return_value.content = "Texto fictício"
    factory = MagicMock(return_value=client)
    monkeypatch.setattr(azure.ai.documentintelligence, "DocumentIntelligenceClient", factory)
    result = extract_document(pdf_bytes(), "azure")
    assert result["text"] == "Texto fictício"
    assert client.begin_analyze_document.call_args.args[0] == "prebuilt-read"


def test_report_has_real_metrics_and_limitations(training_result):
    from guardia.report import create_report

    folder, result = training_result
    pdf = create_report(folder / "reports")
    text = " ".join(page.extract_text() for page in PdfReader(pdf).pages)
    assert "Guardiã AI" in text
    assert result["selected_model"] in text
    assert "não apresentamos" in text.lower()
    assert len(PdfReader(pdf).pages) > 2


def test_report_separates_retrieval_contract_and_human_review(training_result):
    """O PDF deve distinguir busca, citações e notas humanas, sem inventar avaliação clínica."""
    import csv
    import json
    import shutil

    from guardia.report import create_report

    folder, _ = training_result
    reports = folder / "reports"
    retrieval = {"cases": 1, "k": 4, "hit_at_k": 1.0, "mrr": 0.5, "page_recall_at_k": 1.0}
    for name in ["retrieval_metrics.json", "retrieval_lexical.json"]:
        (reports / name).write_text(json.dumps(retrieval))
    with (reports / "llm_human_review.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["mode", "contract_problems", "reviewer"])
        writer.writeheader()
        writer.writerow({"mode": "com_rag", "contract_problems": "[]", "reviewer": ""})
        writer.writerow({"mode": "sem_rag", "contract_problems": '["sem fonte"]', "reviewer": ""})
    text = " ".join(p.extract_text() for p in PdfReader(create_report(reports)).pages)
    assert "2 respostas exportadas" in text
    assert "Avaliações humanas preenchidas: 0" in text
    # Notas documentais por IA não podem aumentar a contagem de avaliações humanas.
    for name in ("llm_rubric_review.csv", "llm_review_source.csv"):
        shutil.copyfile(Path("reports") / name, reports / name)
    text = " ".join(p.extract_text() for p in PdfReader(create_report(reports)).pages)
    text = " ".join(text.split())
    assert "Avaliações humanas preenchidas: 0" in text
    assert "revisão documental por IA" in text
    assert "3 respostas com citação literal parcial" in text


def test_streamlit_case_and_persistent_review(
    case, bundle, retriever, training_result, tmp_path, monkeypatch
):
    """Navego pela tela de verdade com AppTest; apenas rede e carga do índice são substituídas."""
    from streamlit.testing.v1 import AppTest

    import guardia.config
    import guardia.ml
    import guardia.rag

    folder, _ = training_result
    monkeypatch.setattr(guardia.config, "ARTIFACTS", folder / "artifacts")
    (folder / "artifacts/knowledge.faiss").touch()
    monkeypatch.setenv("GUARDIA_RUNTIME", str(tmp_path))
    monkeypatch.setenv("LLM_PROVIDER", "extractive")
    monkeypatch.setattr(guardia.ml, "load_model", lambda: bundle)
    monkeypatch.setattr(
        guardia.rag.Retriever, "load", classmethod(lambda cls, hybrid=True: retriever)
    )
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py").run(timeout=30)
    assert not app.exception
    app.checkbox[0].check()
    app.button[0].click().run(timeout=30)
    assert not app.exception
    assert app.session_state["result"]["status"] == "pendente"
    # A revisão tem formulário separado e só conclui após conferência explícita.
    next(t for t in app.text_input if "revisor" in t.label).input("avaliador-demo")
    next(t for t in app.text_area if t.label.startswith("Observações")).input(
        "Conferi as evidências do caso fictício."
    )
    next(c for c in app.checkbox if c.label.startswith("Conferi os dados")).check()
    next(b for b in app.button if b.label == "Registrar revisão").click().run(timeout=30)
    assert not app.exception
    assert app.session_state["result"]["status"] == "revisado"
    for page in ["Histórico e auditoria", "Resultados e fontes", "Ler ficha"]:
        next(r for r in app.radio if r.label == "Navegação").set_value(page).run(timeout=30)
        assert not app.exception
