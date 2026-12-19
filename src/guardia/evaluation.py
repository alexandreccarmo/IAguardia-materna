"""Avaliações distintas para recuperação, contrato da resposta e revisão semântica humana."""

import csv
import json
from pathlib import Path

import numpy as np

from .config import DATA, REPORTS
from .data import save_json
from .llm import generate, verify_answer


def evaluate_retrieval(retriever, cases: list[dict], k=4) -> dict:
    """Meço acerto de fonte+página no top-k; não confundo essa métrica com qualidade clínica."""
    details = []
    for case in cases:
        found = retriever.search(case["question"], k=k)
        ranks = [
            rank
            for rank, c in enumerate(found, 1)
            if c["source_id"] == case["expected_source"] and c["page"] in case["relevant_pdf_pages"]
        ]
        relevant = {(case["expected_source"], page) for page in case["relevant_pdf_pages"]}
        retrieved = {(c["source_id"], c["page"]) for c in found}
        details.append(
            {
                "id": case["id"],
                "question": case["question"],
                "hit": bool(ranks),
                "reciprocal_rank": 1 / min(ranks) if ranks else 0,
                "page_recall": len(relevant & retrieved) / len(relevant),
                "retrieved": [{"source": c["source_id"], "page": c["page"]} for c in found],
            }
        )
    return {
        "cases": len(cases),
        "k": k,
        "hit_at_k": float(np.mean([d["hit"] for d in details])),
        "mrr": float(np.mean([d["reciprocal_rank"] for d in details])),
        "page_recall_at_k": float(np.mean([d["page_recall"] for d in details])),
        "details": details,
        "limitation": "Conjunto de desenvolvimento autoral pequeno. Não é teste clínico externo nem benchmark independente.",
    }


def run_retrieval_evaluation(retriever, reports: Path = REPORTS) -> dict:
    cases = json.loads((DATA / "evaluation.json").read_text())
    result = evaluate_retrieval(retriever, cases)
    save_json(reports / "retrieval_metrics.json", result)
    return result


def export_human_evaluation(retriever, output: Path, limit=5):
    """Com chave válida, gero pares com/sem RAG para revisão cega; não atribuo nota sem avaliador."""
    all_cases = json.loads((DATA / "evaluation.json").read_text())
    # Alterno as fontes para não avaliar somente saúde quando o limite for pequeno.
    groups = {}
    for case in all_cases:
        groups.setdefault(case.get("expected_source", "geral"), []).append(case)
    cases = []
    for index in range(max(len(group) for group in groups.values())):
        for group in groups.values():
            if index < len(group):
                cases.append(group[index])
    cases = cases[:limit]
    rows = []
    for case in cases:
        for mode in ["sem_rag", "com_rag"]:
            chunks = retriever.search(case["question"]) if mode == "com_rag" else []
            answer = generate(
                {"pergunta": case["question"], "relato": "Caso acadêmico sem paciente."},
                chunks,
                provider="openai",
            )
            rows.append(
                {
                    "case_id": case["id"],
                    "mode": mode,
                    "question": case["question"],
                    "answer": json.dumps(answer, ensure_ascii=False),
                    "contract_problems": json.dumps(
                        verify_answer(answer, chunks), ensure_ascii=False
                    ),
                    "correctness_0_2": "",
                    "support_0_2": "",
                    "completeness_0_2": "",
                    "appropriate_abstention_0_2": "",
                    "reviewer": "",
                    "notes": "",
                }
            )
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)
