"""Comandos reproduzíveis usados no terminal, Docker e Colab."""

import argparse
import json

from .config import DATA, REPORTS


def main():
    parser = argparse.ArgumentParser(description="Guardiã AI — apoio ao atendimento de gestantes")
    parser.add_argument(
        "command",
        choices=["prepare", "train", "index", "evaluate", "evaluate-llm", "report", "demo"],
    )
    parser.add_argument(
        "--lexical", action="store_true", help="Usa BM25 explicitamente, sem baixar embeddings."
    )
    parser.add_argument(
        "--limit", type=int, default=5, help="Quantidade de casos na avaliação paga da LLM."
    )
    parser.add_argument(
        "--provider",
        choices=["extractive", "openai"],
        default="extractive",
        help="No comando demo, OpenAI executa uma chamada real com caso fictício.",
    )
    args = parser.parse_args()
    if args.command in ["prepare", "train"]:
        from .data import download_dataset
        from .ml import train

        if not (DATA / "raw/maternal_health.csv").exists():
            download_dataset()
        result = train()
        print(
            json.dumps(
                {"selected_model": result["selected_model"], "test": result["test"]}, indent=2
            )
        )
    if args.command in ["prepare", "index"]:
        from .rag import Retriever, build_index, prepare_corpus

        path = DATA / "knowledge/chunks.json"
        chunks = json.loads(path.read_text()) if path.exists() else prepare_corpus()
        if not args.lexical:
            build_index(chunks)
        from .evaluation import run_retrieval_evaluation

        print(
            json.dumps(run_retrieval_evaluation(Retriever.load(hybrid=not args.lexical)), indent=2)
        )
    if args.command == "evaluate":
        from .evaluation import run_retrieval_evaluation
        from .rag import Retriever

        print(
            json.dumps(run_retrieval_evaluation(Retriever.load(hybrid=not args.lexical)), indent=2)
        )
    if args.command == "evaluate-llm":
        if not 1 <= args.limit <= 20:
            parser.error("--limit deve estar entre 1 e 20 (duas chamadas por caso).")
        from .evaluation import export_human_evaluation
        from .rag import Retriever

        print(
            export_human_evaluation(
                Retriever.load(hybrid=not args.lexical),
                REPORTS / "llm_human_review.csv",
                args.limit,
            )
        )
    if args.command in ["prepare", "report"]:
        from .report import create_report

        print(create_report())
    if args.command == "demo":
        from .domain import Atendimento
        from .ml import load_model
        from .rag import Retriever
        from .workflow import Service

        service = Service(
            load_model(), Retriever.load(hybrid=not args.lexical), provider=args.provider
        )
        result = service.start(
            Atendimento(
                idade=28,
                pressao_sistolica=120,
                pressao_diastolica=80,
                glicemia_mg_dl=126,
                temperatura_c=36.7,
                frequencia_cardiaca=76,
                relato="Caso fictício: meu companheiro controla meu dinheiro.",
            )
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        print("Execução pausada para revisão. Use o histórico da aplicação para retomar.")


if __name__ == "__main__":
    main()
