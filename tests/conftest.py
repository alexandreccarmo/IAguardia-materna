"""Fixtures locais e determinísticas: a suíte nunca exige chave, GPU ou rede."""

import pytest

from guardia.domain import Atendimento
from guardia.ml import load_model, train
from guardia.rag import Retriever


@pytest.fixture
def case():
    """Valores de demonstração nas unidades usadas pela interface."""
    return Atendimento(
        idade=28,
        pressao_sistolica=120,
        pressao_diastolica=80,
        glicemia_mg_dl=126,
        temperatura_c=36.7,
        frequencia_cardiaca=76,
        relato="Relato fictício: meu companheiro controla meu dinheiro.",
    )


@pytest.fixture
def chunks():
    """Textos inventados para testar software; não representam protocolos ou aconselhamento."""
    return [
        {
            "id": "S1",
            "source_id": "SAUDE",
            "title": "Documento fictício de teste",
            "edition": "teste",
            "url": "https://example.org/saude",
            "page": 1,
            "topic": "saude",
            "text": "Avaliação de risco na gestação e acompanhamento das consultas de pré-natal. Pressão arterial e glicemia registradas.",
        },
        {
            "id": "V1",
            "source_id": "SEGURANCA",
            "title": "Documento fictício de teste",
            "edition": "teste",
            "url": "https://example.org/seguranca",
            "page": 2,
            "topic": "seguranca",
            "text": "Acolhimento da mulher com escuta, privacidade e sigilo. Relato de controle do dinheiro para discussão no teste.",
        },
        {
            "id": "S2",
            "source_id": "SAUDE",
            "title": "Outro trecho",
            "edition": "teste",
            "url": "https://example.org/saude",
            "page": 3,
            "topic": "saude",
            "text": "Documento fictício sobre registro de pressão arterial, observações e qualidade dos dados em gestação.",
        },
    ]


@pytest.fixture
def retriever(chunks):
    return Retriever(chunks)


@pytest.fixture(scope="session")
def training_result(tmp_path_factory):
    """Integração real do treinamento em pasta isolada; não usa artefatos da máquina do autor."""
    folder = tmp_path_factory.mktemp("training")
    result = train(artifacts=folder / "artifacts", reports=folder / "reports")
    return folder, result


@pytest.fixture
def bundle(training_result):
    folder, _ = training_result
    return load_model(folder / "artifacts/model.joblib")
