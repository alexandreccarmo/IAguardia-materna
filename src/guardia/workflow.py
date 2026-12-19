"""LangGraph com interrupção real: o atendimento só termina após revisão humana."""

from typing import TypedDict
from uuid import uuid4

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from pydantic import BaseModel, Field

from .config import runtime_dir
from .domain import Atendimento
from .llm import generate, verify_answer
from .ml import predict
from .privacy import redact
from .storage import Storage


class Review(BaseModel):
    acao: str = Field(pattern=r"^(aprovar|rejeitar)$")
    profissional: str = Field(min_length=3, max_length=80)
    observacao: str = Field(min_length=5, max_length=2000)


class State(TypedDict, total=False):
    id: str
    case: dict
    question: str
    prediction: dict
    chunks: list[dict]
    answer: dict
    problems: list[str]
    review: dict
    status: str


def build_graph(
    bundle, retriever, saver, storage: Storage, provider="extractive", generator=generate
):
    def classify(state):
        result = predict(Atendimento.model_validate(state["case"]), bundle)
        storage.event(
            state["id"], "classificar", "Modelo executado; sem decisão clínica automática."
        )
        return {"prediction": result}

    def retrieve(state):
        query = state.get("question") or "estratificação risco gestação pressão arterial glicemia"
        # As duas dimensões são apresentadas como evidências independentes, sem somar scores.
        health = retriever.search(query, k=2, topic="saude")
        safety_query = (
            state["case"].get("relato", "") or "acolhimento sigilo escuta mulher violência"
        )
        safety = retriever.search(safety_query, k=2, topic="seguranca")
        chunks = health + safety
        storage.event(state["id"], "recuperar", f"{len(chunks)} trechos recuperados.")
        return {"chunks": chunks}

    def respond(state):
        # Somente o relato já redigido e os dados estritamente necessários chegam à API.
        answer = generator(
            {
                "relato": state["case"]["relato"],
                "pergunta": state.get("question", ""),
                "analise_modelo": state["prediction"],
            },
            state["chunks"],
            provider=provider,
        )
        storage.event(state["id"], "gerar", f"Provedor: {provider}.")
        return {"answer": answer}

    def verify(state):
        problems = verify_answer(state["answer"], state["chunks"])
        if state["prediction"]["out_of_range"]:
            problems.append("Entrada fora da distribuição de treino: classificação retida.")
        storage.event(
            state["id"],
            "verificar",
            f"{len(problems)} bloqueios; revisão humana obrigatória em todos os casos.",
        )
        return {"problems": problems, "status": "pendente"}

    def review(state):
        # Não há efeito colateral antes de interrupt: o nó é reexecutado ao retomar.
        decision = Review.model_validate(
            interrupt(
                {
                    "id": state["id"],
                    "bloqueios": state["problems"],
                    "mensagem": "Revisar evidências e registrar decisão. Bloqueios impedem aprovação.",
                }
            )
        )
        if state["problems"] and decision.acao == "aprovar":
            raise ValueError(
                "Atendimento bloqueado: rejeite e corrija os dados ou a resposta em uma nova análise."
            )
        return {
            "review": decision.model_dump(),
            "status": "revisado" if decision.acao == "aprovar" else "rejeitado",
        }

    graph = StateGraph(State)
    for name, function in [
        ("classificar", classify),
        ("recuperar", retrieve),
        ("gerar", respond),
        ("verificar", verify),
        ("revisar", review),
    ]:
        graph.add_node(name, function)
    graph.add_edge(START, "classificar")
    for a, b in [
        ("classificar", "recuperar"),
        ("recuperar", "gerar"),
        ("gerar", "verificar"),
        ("verificar", "revisar"),
        ("revisar", END),
    ]:
        graph.add_edge(a, b)
    return graph.compile(checkpointer=saver)


class Service:
    """Reabro o checkpoint em cada operação; a revisão pode ocorrer após reiniciar a aplicação."""

    def __init__(self, bundle, retriever, provider="extractive", folder=None, generator=generate):
        self.bundle, self.retriever, self.provider = bundle, retriever, provider
        self.folder = folder or runtime_dir()
        self.storage = Storage(self.folder / "app.sqlite")
        self.generator = generator

    def _invoke(self, case_id, value):
        with SqliteSaver.from_conn_string(str(self.folder / "checkpoints.sqlite")) as saver:
            graph = build_graph(
                self.bundle, self.retriever, saver, self.storage, self.provider, self.generator
            )
            output = graph.invoke(value, {"configurable": {"thread_id": case_id}})
        result = {k: v for k, v in output.items() if not k.startswith("__")}
        self.storage.save(case_id, result)
        return result

    def start(self, case: Atendimento, question: str = "") -> dict:
        case_id = str(uuid4())
        sanitized = case.model_dump()
        sanitized["relato"] = redact(sanitized["relato"])
        if len(question) > 1500:
            raise ValueError("Pergunta limitada a 1500 caracteres.")
        return self._invoke(
            case_id, {"id": case_id, "case": sanitized, "question": redact(question)}
        )

    def resume(self, case_id: str, review: dict) -> dict:
        decision = Review.model_validate(review)
        current = self.storage.get(case_id)
        if current["status"] != "pendente":
            raise ValueError("Este atendimento já foi concluído.")
        if current["problems"] and decision.acao == "aprovar":
            raise ValueError("Há bloqueios. Corrija o caso em uma nova análise.")
        result = self._invoke(case_id, Command(resume=decision.model_dump()))
        self.storage.event(case_id, "revisar", result["status"])
        return result
