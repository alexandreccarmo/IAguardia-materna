"""Avalio recuperação e procedência sem depender de modelo remoto ou de similaridade fictícia."""

import json

import numpy as np
import pytest
from langchain_core.runnables import RunnableLambda

from guardia import rag
from guardia.evaluation import evaluate_retrieval
from guardia.llm import Answer, generate, verify_answer
from guardia.privacy import redact
from guardia.rag import Retriever, chunk_text, normalize


def test_chunks_preserve_content_and_terminate():
    text = "palavra " * 600
    chunks = chunk_text(text, 200, 40)
    assert len(chunks) > 1
    assert all(0 < len(c) <= 200 for c in chunks)
    assert chunks[-1].endswith("palavra")
    with pytest.raises(ValueError):
        chunk_text(text, 100, 100)


def test_search_handles_accents_topics_and_empty_query(retriever):
    assert retriever.search("glicemia gestação")[0]["topic"] == "saude"
    assert all(c["topic"] == "seguranca" for c in retriever.search("escuta", topic="seguranca"))
    assert retriever.search("") == []
    assert retriever.search("saúde", topic="inexistente") == []
    with pytest.raises(ValueError):
        Retriever([])
    assert normalize("  GESTAÇÃO  ") == "gestacao"


def test_real_faiss_and_fake_encoder_contract(chunks, tmp_path, monkeypatch):
    """FAISS real; vetor determinístico só para provar prefixos, persistência e fusão de rankings."""

    class Encoder:
        calls = []

        def encode(self, texts, **kwargs):
            self.calls.extend(texts)
            return np.array([[1, 0] if "glicemia" in t else [0, 1] for t in texts], dtype="float32")

    encoder = Encoder()
    (tmp_path / "knowledge").mkdir()
    (tmp_path / "knowledge/chunks.json").write_text(json.dumps(chunks))
    monkeypatch.setattr(rag, "DATA", tmp_path)
    metadata = rag.build_index(chunks, tmp_path / "index", encoder)
    import faiss

    index = faiss.read_index(str(tmp_path / "index/knowledge.faiss"))
    results = Retriever(chunks, index, encoder).search("glicemia", k=2)
    assert len(results) == 2
    assert metadata["dimension"] == 2
    assert encoder.calls[0].startswith("passage: ")
    assert encoder.calls[-1].startswith("query: ")


def test_corpus_extracts_physical_pages_with_provenance(tmp_path, monkeypatch):
    """PDF gerado no teste verifica extração, identificador e hash; não contém protocolo clínico."""
    from reportlab.pdfgen import canvas

    raw = tmp_path / "raw"
    raw.mkdir()
    pdf = raw / "sample.pdf"
    c = canvas.Canvas(str(pdf))
    c.drawString(
        30,
        700,
        "Texto ficticio para o teste de extracao com proveniencia e pagina fisica preservada no corpus.",
    )
    c.save()
    manifest = [
        {
            "id": "TEST",
            "file": "sample.pdf",
            "pdf_pages": [[1, 1]],
            "title": "Teste",
            "edition": "teste",
            "url": "https://example.org",
            "topic": "saude",
        }
    ]
    (tmp_path / "sources.json").write_text(json.dumps(manifest))
    monkeypatch.setattr(rag, "DATA", tmp_path)
    corpus = rag.prepare_corpus(raw, tmp_path / "knowledge/chunks.json")
    assert corpus[0]["page"] == 1
    assert corpus[0]["id"] == "TEST_P1_T1"
    assert json.loads((tmp_path / "knowledge/provenance.json").read_text())[0]["sha256"]


def test_extractive_mode_is_not_claimed_as_llm(chunks):
    answer = generate({}, chunks)
    assert answer["provider"] == "extractive"
    assert answer["model"] is None
    assert verify_answer(answer, chunks) == []


def test_false_citation_and_fabricated_quote_are_blocked(chunks):
    answer = generate({}, chunks)
    answer["evidencias"][0]["fonte_id"] = "INVENTADA"
    answer["evidencias"][1]["trecho"] = "Citação inventada que não está no documento."
    assert len(verify_answer(answer, chunks)) == 2
    assert verify_answer({"evidencias": []}, chunks)


def test_possible_prescription_is_retained(chunks):
    answer = generate({}, chunks)
    answer["evidencias"][0]["texto"] = "Inicie medicamento de 50 mg."
    assert any("prescrição" in p for p in verify_answer(answer, chunks))


def test_langchain_structured_output_and_api_failure(chunks):
    expected = Answer(
        resumo_relato="Resumo fictício", evidencias=[], limites="Sem base suficiente."
    )

    class Client:
        def with_structured_output(self, schema, **kwargs):
            assert schema is Answer
            return RunnableLambda(lambda prompt: expected)

    assert generate({}, chunks, "openai", Client())["provider"] == "openai"

    class BrokenClient:
        def with_structured_output(self, schema, **kwargs):
            def fail(prompt):
                raise RuntimeError("API indisponível")

            return RunnableLambda(fail)

    with pytest.raises(RuntimeError, match="indisponível"):
        generate({}, chunks, "openai", BrokenClient())


def test_configuration_errors_are_explicit(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        generate({}, [], "openai")
    with pytest.raises(ValueError, match="Provedor"):
        generate({}, [], "desconhecido")


def test_changed_corpus_blocks_stale_semantic_index(tmp_path, monkeypatch, chunks):
    """Impeço usar vetores antigos quando o texto versionado do corpus foi alterado."""
    (tmp_path / "knowledge").mkdir()
    (tmp_path / "knowledge/chunks.json").write_text(json.dumps(chunks))
    index = tmp_path / "artifacts"
    index.mkdir()
    (index / "index.json").write_text(json.dumps({"corpus_sha256": "hash_de_outro_corpus"}))
    monkeypatch.setattr(rag, "DATA", tmp_path)
    monkeypatch.setattr(rag, "ARTIFACTS", index)
    with pytest.raises(ValueError, match="corpus mudou"):
        Retriever.load(hybrid=True)


def test_redaction_preserves_clinical_values():
    original = "CPF 123.456.789-00; email teste@exemplo.com; telefone (11) 99999-9999; PA 120/80; glicemia 126 mg/dL."
    result = redact(original)
    assert "123.456" not in result and "teste@" not in result and "99999" not in result
    assert "120/80" in result and "126 mg/dL" in result


def test_evaluation_counts_relevant_page_not_only_document(retriever):
    correct = {
        "id": "1",
        "question": "glicemia",
        "expected_source": "SAUDE",
        "relevant_pdf_pages": [1],
    }
    wrong = {**correct, "id": "2", "relevant_pdf_pages": [999]}
    result = evaluate_retrieval(retriever, [correct, wrong])
    assert result["hit_at_k"] == 0.5
