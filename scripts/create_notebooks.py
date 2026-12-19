"""Gero notebooks revisáveis: cada bloco Python vem depois de uma explicação em primeira pessoa."""

from pathlib import Path
from textwrap import dedent

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
PARTS = []
SETUP = """
import importlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

# Eu mantenho o código oficial no GitHub. O Colab apenas executa uma cópia.
REPO_URL = "https://github.com/alexandreccarmo/IAguardia-materna.git"
REVISION = "main"  # Para reproduzir uma entrega específica, posso informar uma tag ou commit.
NO_COLAB = "google.colab" in sys.modules

if NO_COLAB:
    ROOT = Path("/content/IAguardia-materna")
    if not ROOT.exists():
        # Se o repositório for privado, cadastro GIT_TOKEN nos Secrets do Colab.
        # O token não entra na URL, nas saídas ou no arquivo .git/config.
        from google.colab import userdata
        try:
            token = userdata.get("GIT_TOKEN")
        except userdata.SecretNotFoundError:
            token = None
        with tempfile.TemporaryDirectory() as temp:
            env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
            if token:
                helper = Path(temp) / "askpass.py"
                helper.write_text("#!" + sys.executable + "\\nimport os, sys\\nprint('oauth2' if 'username' in sys.argv[1].lower() else os.environ['GUARDIA_GIT_TOKEN'])\\n")
                helper.chmod(0o700)
                env.update(GIT_ASKPASS=str(helper), GUARDIA_GIT_TOKEN=token)
            subprocess.run(["git", "clone", REPO_URL, str(ROOT)], env=env, check=True)
            del env
        del token
    subprocess.run(["git", "-C", str(ROOT), "checkout", REVISION], check=True)
    # Eu uso somente CPU e retiro bibliotecas multimodais que este projeto não utiliza.
    # Isso evita conflito entre versões de torch, torchvision e torchaudio no Colab.
    subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "torchvision", "torchaudio"], check=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "--index-url", "https://download.pytorch.org/whl/cpu", "torch==2.16.0"], check=True)
    # Instalo o projeto; todas as demais células importam esse mesmo pacote.
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(ROOT / "requirements-dev.txt")], check=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "--no-build-isolation", "--no-deps", "-e", str(ROOT)], check=True)
else:
    # Na minha máquina, posso abrir o notebook na raiz ou na pasta notebooks.
    ROOT = next(p for p in [Path.cwd(), Path.cwd().parent] if (p / "pyproject.toml").exists())

os.chdir(ROOT)
# Eu disponibilizo o pacote nesta sessão, sem depender de reiniciar o kernel
# para carregar o caminho criado pela instalação editável.
source_path = str(ROOT / "src")
if source_path not in sys.path:
    sys.path.insert(0, source_path)
importlib.invalidate_caches()
guardia = importlib.import_module("guardia")
print("Pacote do projeto disponível:", guardia.__file__)
os.environ.setdefault("HF_HOME", str(ROOT / "artifacts/hf_cache"))
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
print("Python:", sys.version.split()[0])
print("Commit base:", subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip())
print("Há alterações locais:", bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip()))
"""


def make(title, introduction, steps, name):
    notebook = nbf.v4.new_notebook()
    cells = [
        nbf.v4.new_markdown_cell(
            f"# {title}\n\n{introduction}\n\n"
            "**Projeto acadêmico. Uso somente dados públicos ou casos fictícios. Não há validação clínica.**\n\n"
            "Executo de cima para baixo. Cada bloco usa o pacote Python do repositório, evitando implementações divergentes."
        ),
        nbf.v4.new_markdown_cell(
            "## 1. Preparo meu ambiente\n\nEu identifico se estou no Colab, obtenho o repositório e instalo as dependências somente nesse ambiente. Na execução local, uso o ambiente virtual preparado no README. Registro o commit para saber exatamente qual código executei. No Colab, posso informar `GIT_TOKEN` nos Secrets se o repositório estiver privado. A primeira instalação exige internet e pode demorar; GPU não é necessária."
        ),
        nbf.v4.new_code_cell(dedent(SETUP).strip()),
    ]
    for i, (heading, explanation, code) in enumerate(steps, 2):
        cells.extend(
            [
                nbf.v4.new_markdown_cell(f"## {i}. {heading}\n\n{explanation}"),
                nbf.v4.new_code_cell(dedent(code).strip()),
            ]
        )
    cells.append(
        nbf.v4.new_markdown_cell(
            "## Conclusões e limitações\n\nNeste projeto, eu integro classificação de dados estruturados, explicabilidade com SHAP, recuperação de documentos oficiais e um fluxo com revisão humana persistente. A aplicação web e este notebook utilizam o mesmo pacote Python.\n\nA avaliação separa perfis entre treino e teste e compara os classificadores com uma referência de classe majoritária. Os rótulos da base UCI não representam desfechos clínicos prospectivos; por isso, os resultados não comprovam capacidade de prever complicações em gestantes brasileiras.\n\nNa recuperação, eu comparo BM25 e FAISS + BM25 pelas mesmas perguntas de referência. As métricas medem o encontro de fontes e páginas, sem comprovar a qualidade clínica das respostas. A avaliação opcional da OpenAI exporta novos pares para revisão. Uma rubrica documental por IA já preenchida está versionada separadamente: nas cinco respostas com RAG foram identificadas três citações parciais e duas coberturas incompletas, apesar de todas passarem na checagem automática. A revisão não é humana independente nem comprova superioridade geral do RAG.\n\nO fluxo mantém os atendimentos fictícios pendentes até uma revisão explícita. Os testes verificam o comportamento do software e seus contratos; não substituem validação clínica. O OCR Azure permanece opcional e sua integração real não foi validada com credenciais neste ambiente.\n\n## Aplicação web local\n\nO notebook demonstra treinamento, avaliação e fluxo pelo código Python. Para utilizar os formulários e consultar o histórico, eu executo a aplicação na minha máquina com Docker, seguindo o README, e acesso **http://localhost:8501**.\n\nA execução no Colab não inicia o painel da minha máquina nem transfere automaticamente os modelos e atendimentos. O Docker prepara seus próprios artefatos e mantém o histórico em volumes locais. A chave cadastrada nos Secrets do Colab também não é transferida: para geração real no painel, eu configuro o arquivo `.env` local.\n\nO código e as instruções de reprodução estão no GitHub. A cópia salva no Drive é independente do repositório."
        )
    )
    notebook.cells = cells
    notebook.metadata = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"},
        "colab": {"name": name},
    }
    PARTS.append(notebook)


make(
    "Guardiã AI — dados e modelos",
    "Eu estudo a base Maternal Health Risk antes de treinar. Meu objetivo é reproduzir seus rótulos com avaliação honesta, e não afirmar que consigo prever complicações no Brasil.",
    [
        (
            "Conheço a base e sua origem",
            "Eu carrego o CSV real da UCI, verifico seu contrato e examino duplicidades, nulos e rótulos conflitantes. O arquivo já está no repositório com atribuição CC BY 4.0. A função de download permite reconstruir a aquisição quando necessário.",
            """
    import json
    from guardia.config import DATA
    from guardia.data import audit_dataset, load_dataset, clean_dataset
    raw = load_dataset()
    audit = audit_dataset(raw)
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    display(raw.head())
    """,
        ),
        (
            "Investigo a qualidade dos dados",
            "Eu retiro repetições exatas e valores incoerentes, sem inventar correções para o valor de 7 bpm. Mantenho os rótulos divergentes porque não tenho prontuário para arbitrar qual seria correto. Não removo um caso apenas por ser extremo.",
            """
    clean = clean_dataset(raw)
    print(f"Registros brutos: {len(raw)}; após tratamento: {len(clean)}")
    display(clean.groupby("RiskLevel").agg(registros=("Age", "size"),
        mediana_idade=("Age", "median"), mediana_pressao=("SystolicBP", "median"),
        mediana_glicemia=("BS", "median")))
    print("Eu comparo estas medianas e tamanhos de grupo antes de interpretar qualquer diferença.")
    """,
        ),
        (
            "Verifico a separação dos perfis",
            "Eu agrupo os seis valores observados, independentemente do rótulo. Isso impede que um perfil repetido apareça nos dois conjuntos. Sem identificador de paciente, essa estratégia reduz vazamento, mas não prova independência por pessoa.",
            """
    from guardia.ml import split_data
    train_ids, test_ids, groups = split_data(clean)
    overlap = set(groups.iloc[train_ids]) & set(groups.iloc[test_ids])
    assert not overlap
    print("Treino:", len(train_ids), "Teste:", len(test_ids), "Perfis sobrepostos:", len(overlap))
    """,
        ),
        (
            "Treino e comparo os modelos",
            "Eu comparo Regressão Logística e Random Forest com uma referência de classe majoritária. Ajusto os hiperparâmetros por F1 macro na validação agrupada. Só depois dessa escolha calculo as métricas de teste. Imputação e escala estão dentro do Pipeline de cada fold.",
            """
    from guardia.ml import train
    from guardia.config import REPORTS
    import pandas as pd
    result = train()
    display(pd.DataFrame([{ "modelo": name,
        "F1 macro teste": value["macro_f1"], "Recall high risk": value["high_risk_recall"]}
        for name, value in result["test"].items()]))
    print("Escolha baseada na validação:", result["selected_model"])
    print("Intervalo 95% F1 macro, bootstrap por perfil:", result["selected_macro_f1_interval_95"])
    """,
        ),
        (
            "Interpreto gráficos e erros",
            "Eu observo as distribuições, a correlação e as matrizes de confusão produzidas nesta execução. Na matriz, as linhas são os rótulos observados e as colunas os previstos. Examino especialmente os casos high risk classificados em outras classes, sem ignorar o custo dos falsos positivos. As diferenças entre as classes e os erros observados descrevem o comportamento do modelo nesta base; não demonstram relações causais ou desempenho em outros serviços de saúde.",
            """
    from IPython.display import Image, display
    for filename in ["classes.png", "distributions.png", "correlations.png", "confusion_matrices.png"]:
        display(Image(filename=str(REPORTS / filename)))
    selected = result["test"][result["selected_model"]]
    display(pd.DataFrame(selected["report"]).T)
    """,
        ),
        (
            "Explico uma predição do modelo escolhido",
            "Eu uso um exemplo fictício e calculo SHAP para a classe prevista pelo modelo efetivamente selecionado. As contribuições descrevem o modelo, não causas clínicas. Os scores não são probabilidades de complicação.",
            """
    from guardia.domain import Atendimento
    from guardia.ml import load_model, predict, explain
    case = Atendimento(idade=28, pressao_sistolica=120, pressao_diastolica=80,
        glicemia_mg_dl=126, temperatura_c=36.7, frequencia_cardiaca=76)
    bundle = load_model()
    print(json.dumps(predict(case, bundle), ensure_ascii=False, indent=2))
    display(pd.DataFrame(explain(case, bundle)))
    """,
        ),
    ],
    "01_dados_e_modelos.ipynb",
)

make(
    "Guardiã AI — RAG e avaliação",
    "Eu construo uma base rastreável com documentos oficiais e avalio se a busca encontra as páginas relevantes. Esse resultado mede recuperação, não qualidade clínica da resposta.",
    [
        (
            "Examino as fontes",
            "Eu confiro URLs, edições e páginas do recorte. O guia de violência está identificado como versão preliminar, informação apresentada junto às fontes no notebook e na aplicação.",
            """
    import json
    from guardia.config import DATA, ARTIFACTS, REPORTS
    from guardia.rag import prepare_corpus
    sources = json.loads((DATA / "sources.json").read_text())
    display(sources)
    # Eu uso o corpus versionado ou extraio novamente dos PDFs oficiais se ele não existir.
    path = DATA / "knowledge/chunks.json"
    chunks = json.loads(path.read_text()) if path.exists() else prepare_corpus()
    print("Trechos no recorte:", len(chunks))
    display(chunks[0])
    """,
        ),
        (
            "Construo o índice híbrido",
            "Eu gero embeddings com multilingual-e5-small e salvo o índice FAISS. A primeira execução baixa pesos públicos. A busca combina significado e termos pelo RRF. Não interpreto o score de recuperação como grau de certeza da informação.",
            """
    from guardia.rag import build_index, Retriever
    metadata = build_index(chunks)
    print(metadata)
    retriever = Retriever.load(hybrid=True)
    """,
        ),
        (
            "Inspeciono uma consulta",
            "Eu leio o trecho e abro o documento para verificar se a página responde à pergunta. A página informada corresponde à posição física no PDF. Um resultado próximo por significado ainda pode não ser adequado ao caso.",
            """
    question = "Como abordar o relato com privacidade e escuta sem julgamento?"
    found = retriever.search(question, k=4)
    for chunk in found:
        print(chunk["id"], "|", chunk["title"], "| PDF p.", chunk["page"])
        print(chunk["text"])
        print(chunk["url"] + "#page=" + str(chunk["page"]))
        print()
    """,
        ),
        (
            "Comparo busca lexical e híbrida",
            "Eu utilizo perguntas autorais com páginas de referência registradas em data/evaluation.json. Comparo as duas buscas sem alterar as perguntas após ver o resultado. Este é um conjunto pequeno de desenvolvimento; não o apresento como avaliação clínica independente.",
            """
    import pandas as pd
    from guardia.evaluation import evaluate_retrieval
    from guardia.data import save_json
    cases = json.loads((DATA / "evaluation.json").read_text())
    lexical_result = evaluate_retrieval(Retriever(chunks), cases)
    hybrid_result = evaluate_retrieval(retriever, cases)
    display(pd.DataFrame([{ "busca": name, "Hit@4": r["hit_at_k"], "MRR": r["mrr"],
        "Recall páginas@4": r["page_recall_at_k"]}
        for name, r in [("BM25", lexical_result), ("FAISS + BM25", hybrid_result)]]))
    save_json(REPORTS / "retrieval_metrics.json", hybrid_result)
    display(pd.DataFrame(hybrid_result["details"]))
    """,
        ),
        (
            "Diferencio extração de geração por LLM",
            "Eu consulto trechos em modo extrativo sem usar uma API. Este modo ajuda a testar o fluxo, mas não resume ou interpreta o relato com uma LLM. A verificação abaixo confere procedência e cópia; a sustentação semântica precisa de revisão.",
            """
    from guardia.llm import generate, verify_answer
    answer = generate({"pergunta": question, "relato": "Caso fictício."}, found, provider="extractive")
    print(json.dumps(answer, ensure_ascii=False, indent=2))
    print("Bloqueios de contrato:", verify_answer(answer, found))
    """,
        ),
        (
            "Avalio a LLM com e sem RAG (opcional)",
            "Eu disponibilizo a avaliação real como uma etapa opcional, que requer chave OpenAI e consome a API. No Colab, cadastro OPENAI_API_KEY nos Secrets. São duas chamadas por caso: com e sem RAG. As notas ficam vazias para revisão humana de correção, fundamentação, completude e abstenção. Não concluo que houve melhora apenas porque o formato está correto.",
            """
    import os
    EXECUTAR_LLM_REAL = False  # Eu altero conscientemente para True quando quiser executar a avaliação paga.
    if EXECUTAR_LLM_REAL:
        if NO_COLAB:
            from google.colab import userdata
            os.environ["OPENAI_API_KEY"] = userdata.get("OPENAI_API_KEY")
        from guardia.evaluation import export_human_evaluation
        output = REPORTS / "llm_human_review.csv"
        rows = export_human_evaluation(retriever, output, limit=5)
        print("Respostas exportadas:", rows, "Arquivo:", output)
    else:
        print("Geração real não executada neste bloco. Não atribuo métricas à LLM sem avaliação.")
    """,
        ),
        (
            "Examino a rubrica preenchida e as falhas das respostas",
            "Eu examino uma revisão documental por IA das dez respostas versionadas, com notas, acertos, falhas e referências. Ela não é uma revisão humana independente. O snapshot congela as respostas avaliadas: uma nova execução paga gera outras respostas, que precisam de outra revisão. Eu separo abstenção segura de utilidade e não uso soma das notas para ranquear os modos. Este bloco não consome a API. As justificativas completas estão em docs/revisao_respostas.md e no CSV exibido.",
            """
    import pandas as pd
    from guardia.evaluation import RUBRIC_CRITERIA, summarize_documentary_review
    review_path = REPORTS / "llm_rubric_review.csv"
    snapshot_path = REPORTS / "llm_review_source.csv"
    review_summary = summarize_documentary_review(review_path, snapshot_path)
    save_json(REPORTS / "llm_rubric_summary.json", review_summary)
    print("Autoria: Codex — revisão documental por IA, não cega; não é validação clínica.")
    display(pd.DataFrame([
        {"modo": mode, "respostas": values["answers"],
         "com evidências": values["answers_with_evidence"],
         "citação parcial": values["answers_with_partial_support"],
         "cobertura incompleta": values["answers_with_incomplete_coverage"],
         **values["means"]}
        for mode, values in review_summary["modes"].items()
    ]))
    reviewed_answers = pd.read_csv(review_path)
    display(reviewed_answers[["case_id", "mode", *RUBRIC_CRITERIA, "acertos", "falhas"]])
    print(review_summary["limitation"])
    """,
        ),
    ],
    "02_rag_e_avaliacao.ipynb",
)

make(
    "Guardiã AI — fluxo e revisão",
    "Eu demonstro um atendimento fictício completo. O LangGraph interrompe a execução e salva um checkpoint antes da revisão; a decisão não é automatizada.",
    [
        (
            "Verifico os artefatos necessários",
            "Eu uso o modelo e o índice produzidos nas partes anteriores deste notebook. Se estiver num novo runtime, preparo novamente pelo mesmo comando usado no Docker. Os checkpoints do Colab desaparecem ao encerrar o runtime, a menos que eu os exporte para um local persistente.",
            """
    import json
    from guardia.config import ARTIFACTS
    if not (ARTIFACTS / "model.joblib").exists() or not (ARTIFACTS / "knowledge.faiss").exists():
        subprocess.run([sys.executable, "-m", "guardia", "prepare"], check=True)
    from guardia.domain import Atendimento
    from guardia.ml import load_model
    from guardia.rag import Retriever
    from guardia.workflow import Service
    service = Service(load_model(), Retriever.load(hybrid=True), provider="extractive")
    """,
        ),
        (
            "Inicio um caso fictício",
            "Eu registro somente dados encenados, sem identificadores pessoais. Começo no modo extrativo para tornar a demonstração acessível sem chave. Para demonstrar LLM real, seleciono OpenAI no painel ou executo o bloco opcional da parte de RAG.",
            """
    case = Atendimento(idade=28, pressao_sistolica=120, pressao_diastolica=80,
        glicemia_mg_dl=126, temperatura_c=36.7, frequencia_cardiaca=76,
        relato="Caso fictício: meu companheiro controla meu dinheiro e dificulta minhas consultas.")
    result = service.start(case, "Como consultar protocolos de cuidado e acolhimento?")
    print("Situação:", result["status"])
    print(json.dumps(result["answer"], ensure_ascii=False, indent=2))
    assert result["status"] == "pendente"
    """,
        ),
        (
            "Retomo a revisão de forma explícita",
            "Eu só registro a revisão após ler os dados e as fontes. Deixo a confirmação desativada para que o notebook não aprove automaticamente. Aprovação significa que revisei a análise acadêmica, não que autorizei qualquer procedimento. Se houver bloqueios, só posso rejeitar e iniciar uma análise corrigida.",
            """
    CONFIRMEI_REVISAO = False  # Eu mudo para True somente depois de revisar a saída anterior.
    if CONFIRMEI_REVISAO:
        action = "rejeitar" if result["problems"] else "aprovar"
        result = service.resume(result["id"], {"acao": action,
            "profissional": "avaliador-demo", "observacao": "Conferi os dados e as fontes do caso fictício."})
    print("Situação atual:", service.storage.get(result["id"])["status"])
    display(service.storage.events(result["id"]))
    """,
        ),
        (
            "Executo os testes e gero o relatório",
            "Eu verifico o software com a suíte local, sem consumir API. Clientes simulados testam contratos, mas não comprovam funcionamento da nuvem. O relatório é gerado dos resultados salvos para manter os números consistentes com a execução.",
            """
    subprocess.run([sys.executable, "-m", "pytest", "-q"], check=True)
    subprocess.run([sys.executable, "-m", "guardia", "report"], check=True)
    print("Eu abro reports/relatorio_tecnico.pdf e reviso os resultados antes da entrega.")
    """,
        ),
    ],
    "03_fluxo_e_revisao.ipynb",
)

book = PARTS[0]
book.cells[0].source = (
    "# Guardiã AI — apoio ao atendimento de gestantes\n\n"
    "Eu executo o projeto completo neste único notebook: dados, treinamento, explicabilidade, "
    "RAG, avaliação, fluxo com revisão humana e testes. Executo de cima para baixo, em CPU. "
    "A geração paga pela OpenAI é opcional e fica desativada por padrão.\n\n"
    "**Projeto acadêmico: uso apenas dados públicos e casos fictícios. Não há validação clínica.**\n\n"
    "O painel web é executado localmente com Docker, conforme o README. "
    "Neste notebook eu demonstro o mesmo fluxo pelo pacote Python compartilhado."
)
book.cells[1].source += (
    " Eu preparo o PyTorch apenas para CPU e removo torchvision/torchaudio, que não são "
    "usados neste projeto. Se o Colab solicitar reinício após instalar os pacotes, "
    "eu reinicio a sessão e executo esta célula novamente antes de continuar."
)
cells = book.cells[:3]
for section, part in enumerate(PARTS, 1):
    title = part.cells[0].source.splitlines()[0].removeprefix("# ")
    if section == 1:
        title = "Dados e modelos"
    cells.append(nbf.v4.new_markdown_cell(f"# Parte {section} — {title}"))
    for cell in part.cells[3:-1]:
        if cell.cell_type == "markdown":
            first, rest = cell.source.split("\n", 1)
            cell.source = "## " + first.split(". ", 1)[1] + "\n" + rest
        cells.append(cell)
cells.append(PARTS[-1].cells[-1])
book.cells = cells
book.metadata["colab"]["name"] = "Guardia_AI_completo.ipynb"
nbf.write(book, ROOT / "notebooks/Guardia_AI_completo.ipynb")
print("Notebook único gerado, com explicação antes de cada bloco Python.")
