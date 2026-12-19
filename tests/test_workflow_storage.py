"""Comprovo pausa, retomada após reinício e bloqueio efetivo de aprovação indevida."""

import json

import pytest

from guardia.llm import generate
from guardia.storage import Storage
from guardia.workflow import Review, Service

REVIEW = {
    "acao": "aprovar",
    "profissional": "avaliador-demo",
    "observacao": "Conferi as evidências e limitações do caso fictício.",
}


def test_graph_pauses_and_another_instance_resumes(case, bundle, retriever, tmp_path):
    first = Service(bundle, retriever, folder=tmp_path)
    result = first.start(case)
    assert result["status"] == "pendente"
    assert not result.get("review")
    second = Service(bundle, retriever, folder=tmp_path)
    completed = second.resume(result["id"], REVIEW)
    assert completed["status"] == "revisado"
    assert completed["review"]["profissional"] == "avaliador-demo"
    with pytest.raises(ValueError, match="concluído"):
        second.resume(result["id"], REVIEW)


def test_bad_source_cannot_be_approved(case, bundle, retriever, tmp_path):
    def unsafe(payload, chunks, provider):
        answer = generate(payload, chunks)
        answer["evidencias"][0]["fonte_id"] = "FONTE_INVENTADA"
        return answer

    service = Service(bundle, retriever, folder=tmp_path, generator=unsafe)
    result = service.start(case)
    assert result["problems"]
    with pytest.raises(ValueError, match="bloqueios"):
        service.resume(result["id"], REVIEW)
    rejected = service.resume(result["id"], {**REVIEW, "acao": "rejeitar"})
    assert rejected["status"] == "rejeitado"


def test_outside_training_range_requires_new_analysis(case, bundle, retriever, tmp_path):
    service = Service(bundle, retriever, folder=tmp_path)
    result = service.start(case.model_copy(update={"glicemia_mg_dl": 500}))
    assert any("distribuição" in p for p in result["problems"])
    with pytest.raises(ValueError):
        service.resume(result["id"], REVIEW)


def test_redaction_precedes_checkpoints_and_logs(case, bundle, retriever, tmp_path):
    service = Service(bundle, retriever, folder=tmp_path)
    case = case.model_copy(update={"relato": "email teste@exemplo.com; PA 120/80"})
    result = service.start(case)
    assert "teste@exemplo.com" not in json.dumps(service.storage.get(result["id"]))
    assert "120/80" in result["case"]["relato"]
    assert "email" not in json.dumps(service.storage.events(result["id"]))


def test_bad_review_cannot_complete_case():
    for change in [{"acao": "liberar"}, {"profissional": ""}, {"observacao": ""}]:
        with pytest.raises(ValueError):
            Review.model_validate({**REVIEW, **change})


def test_storage_parameterization_and_upsert(tmp_path):
    store = Storage(tmp_path / "db.sqlite")
    malicious_id = "'; DROP TABLE cases; --"
    store.save(malicious_id, {"status": "pendente"})
    store.save(malicious_id, {"status": "revisado"})
    assert len(store.list_cases()) == 1
    assert store.get(malicious_id)["status"] == "revisado"
    with pytest.raises(KeyError):
        store.get("inexistente")


def test_oversized_question_is_rejected(case, bundle, retriever, tmp_path):
    with pytest.raises(ValueError, match="1500"):
        Service(bundle, retriever, folder=tmp_path).start(case, "a" * 1501)
