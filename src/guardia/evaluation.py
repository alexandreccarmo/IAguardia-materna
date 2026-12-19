"""Avaliações separadas de recuperação, contrato e revisão documental atribuída."""

import csv
import json
from pathlib import Path

import numpy as np

from .config import DATA, REPORTS
from .data import fingerprint, save_json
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


RUBRIC_CRITERIA = (
    "correctness_0_2",
    "support_0_2",
    "completeness_0_2",
    "appropriate_abstention_0_2",
)


def summarize_documentary_review(review_path: Path, source_path: Path) -> dict:
    """Resumo notas documentais explícitas; rejeito respostas alteradas ou notas sem autoria.

    As notas são juízos registrados no CSV, não uma medição clínica automatizada.
    O snapshot impede que uma nova chamada à API herde notas de respostas antigas.
    """
    with source_path.open(encoding="utf-8", newline="") as handle:
        source_rows = list(csv.DictReader(handle))
    with review_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    source = {(row["case_id"], row["mode"]): row for row in source_rows}
    keys = [(row["case_id"], row["mode"]) for row in rows]
    if not rows or len(source) != len(source_rows) or len(set(keys)) != len(keys):
        raise ValueError("A rubrica precisa de respostas únicas e não pode estar vazia.")
    if set(keys) != set(source):
        raise ValueError("A rubrica não corresponde às respostas do snapshot.")
    source_hash = fingerprint(source_path)
    for row in rows:
        original = source[(row["case_id"], row["mode"])]
        if row["source_sha256"] != source_hash or any(
            row[field] != original[field] for field in ("question", "answer", "contract_problems")
        ):
            raise ValueError(
                "Snapshot ou resposta alterados: revise a rubrica antes de reutilizar."
            )
        if row["review_type"] != "ai_documentary_non_blind" or not all(
            row[field].strip()
            for field in ("reviewer", "notes", "reference_pages", "acertos", "falhas")
        ):
            raise ValueError("A avaliação documental exige autoria, referências e justificativas.")
        if any(row[field] not in {"0", "1", "2"} for field in RUBRIC_CRITERIA):
            raise ValueError("Cada nota deve ser um inteiro entre 0 e 2.")
    modes = {}
    for mode in ("sem_rag", "com_rag"):
        group = [row for row in rows if row["mode"] == mode]
        if not group or {row["case_id"] for row in group} != {row["case_id"] for row in rows}:
            raise ValueError("Cada caso precisa de um par com e sem RAG.")
        modes[mode] = {
            "answers": len(group),
            "means": {
                key: float(np.mean([int(row[key]) for row in group])) for key in RUBRIC_CRITERIA
            },
            "std_population": {
                key: float(np.std([int(row[key]) for row in group])) for key in RUBRIC_CRITERIA
            },
            "answers_with_evidence": sum(
                bool(json.loads(row["answer"])["evidencias"]) for row in group
            ),
            "answers_with_partial_support": sum(int(row["support_0_2"]) < 2 for row in group),
            "answers_with_incomplete_coverage": sum(
                int(row["completeness_0_2"]) < 2 for row in group
            ),
        }
    return {
        "review_type": "ai_documentary_non_blind",
        "reviewers": sorted({row["reviewer"] for row in rows}),
        "source_sha256": source_hash,
        "review_sha256": fingerprint(review_path),
        "cases": len(rows) // 2,
        "answers": len(rows),
        "modes": modes,
        "limitation": "Revisão documental por IA, não cega e pós-hoc; não é avaliação humana independente ou clínica. Sem RAG, abstenção justificada não é erro. Notas de segurança não medem utilidade nem provam superioridade entre modos.",
    }
