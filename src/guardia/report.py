"""Relatório PDF derivado das métricas e de rubrica documental explicitamente atribuída."""

import csv
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .config import DISCLAIMER, REPORTS
from .evaluation import summarize_documentary_review


def create_report(folder: Path = REPORTS) -> Path:
    metrics = json.loads((folder / "metrics.json").read_text())
    styles = getSampleStyleSheet()
    styles["BodyText"].leading = 15
    styles["Heading1"].keepWithNext = True
    styles["Heading2"].keepWithNext = True
    story = []

    def p(text, style="BodyText"):
        story.append(Paragraph(escape(text), styles[style]))
        if not style.startswith("Heading"):
            story.append(Spacer(1, 0.2 * cm))

    p("Guardiã AI", "Title")
    p("Apoio ao atendimento de gestantes | FIAP - Tech Challenge Fase 5", "Heading2")
    p(DISCLAIMER)
    p("1. Problema e escopo", "Heading1")
    p(
        "O protótipo organiza dados de saúde e relatos fictícios de um atendimento à mulher. A análise de saúde reproduz classes da base Maternal Health Risk. A consulta documental apoia o profissional a localizar evidências sobre cuidado pré-natal e acolhimento de situações de violência. As duas dimensões são apresentadas separadamente e não são fundidas em uma pontuação de perigo."
    )
    p("2. Dados e análise crítica", "Heading1")
    a = metrics["audit"]
    p(
        f"Fonte: UCI Maternal Health Risk, coletada em Bangladesh; licença CC BY 4.0. CSV com {a['rows']} registros, {a['exact_duplicate_excess']} repetições exatas excedentes, {a['unique_profiles']} perfis distintos e {a['conflicting_profiles']} perfis com rótulos divergentes. A página UCI informa 1013 linhas, diferentemente do arquivo distribuído. Hash SHA-256 do CSV: {metrics['dataset_sha256']}."
    )
    p(
        f"Após retirar repetições exatas e linhas com frequência cardíaca inferior a 20 ou pressão sistólica não superior à diastólica, restaram {metrics['clean_rows']} registros. O valor 7 bpm não foi convertido arbitrariamente para 70. Perfis com rótulos conflitantes permanecem na base para não inventar uma verdade clínica."
    )
    frame = __import__("guardia.data", fromlist=["clean_dataset", "load_dataset"])
    clean = frame.clean_dataset(frame.load_dataset())
    medians = clean.groupby("RiskLevel")[["SystolicBP", "BS"]].median()
    p(
        "Nas distribuições tratadas, as medianas observadas de pressão sistólica e glicemia (unidades da UCI) são: "
        + "; ".join(
            f"{name}: {row.SystolicBP:g} mmHg e {row.BS:g} mmol/L"
            for name, row in medians.iterrows()
        )
        + ". Essas diferenças descrevem associação nesta amostra; não estabelecem causalidade nem limites diagnósticos."
    )
    p(
        "Nulos não são automaticamente interpretados como ausência de doença. Nesta versão do CSV não foram encontrados valores ausentes. Não removemos valores apenas por estarem fora de um intervalo interquartil: extremos podem ter relevância no problema. Temperatura é Fahrenheit e glicemia é mmol/L no arquivo original; a interface converte explicitamente de Celsius e mg/dL."
    )
    for figure in ["classes.png", "distributions.png", "correlations.png"]:
        story.append(
            Image(str(folder / figure), width=17 * cm, height=10 * cm, kind="proportional")
        )
        story.append(Spacer(1, 0.3 * cm))
    p("3. Modelagem e avaliação", "Heading1")
    p(
        f"Seed {metrics['seed']}. Separação StratifiedGroupKFold: um fold reservado para teste, quatro para treinamento; validação interna em quatro folds agrupados. Há {metrics['train_rows']} registros de treino e {metrics['test_rows']} de teste, com {metrics['train_profiles']} e {metrics['test_profiles']} perfis respectivamente. Sobreposição de perfis: {metrics['profile_overlap']}. Imputação e padronização ficam no Pipeline e são ajustadas dentro de cada fold. Não utilizamos SMOTE."
    )
    p(
        "Comparamos Regressão Logística balanceada e Random Forest balanceada com DummyClassifier de classe majoritária. A seleção ocorre pelo F1 macro da validação, antes de observar o teste, para equilibrar as três classes. O recall de high risk é apresentado separadamente porque falsos negativos merecem discussão; maximizar recall sem controlar precisão pode criar excesso de alertas. Os rótulos não são desfechos clínicos, portanto os scores não são apresentados como probabilidade de complicação."
    )
    table = [["Modelo", "F1 macro CV", "F1 macro teste", "Recall high risk"]]
    for name, result in metrics["test"].items():
        cv = metrics["validation"].get(name, {}).get("cv_macro_f1")
        table.append(
            [
                name,
                f"{cv:.3f}" if cv is not None else "-",
                f"{result['macro_f1']:.3f}",
                f"{result['high_risk_recall']:.3f}",
            ]
        )
    t = Table(table, repeatRows=1, colWidths=[6 * cm, 3.3 * cm, 3.7 * cm, 4 * cm])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dcece8")),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(t)
    lo, hi = metrics["selected_macro_f1_interval_95"]
    p(
        f"Modelo selecionado: {metrics['selected_model']}. Intervalo percentil de 95% por bootstrap de perfis no teste para F1 macro: [{lo:.3f}, {hi:.3f}]. Esse intervalo considera a variação amostral do teste, não o viés da população, nem a incerteza de toda a seleção de modelos."
    )
    selected_result = metrics["test"][metrics["selected_model"]]
    matrix = selected_result["confusion_matrix"]
    high_total = sum(matrix[2])
    mid_total = sum(matrix[1])
    p(
        f"Análise concreta dos erros: dos {high_total} registros high risk no teste, {matrix[2][2]} foram identificados e {high_total - matrix[2][2]} foram classificados em outras classes ({matrix[2][0]} como low risk e {matrix[2][1]} como mid risk). Na classe intermediária, somente {matrix[1][1]} de {mid_total} foram reconhecidos, com recall {selected_result['report']['mid risk']['recall']:.1%}. Essa é uma fragilidade importante que a acurácia global ocultaria. Nenhuma dessas observações autoriza liberação clínica de casos classificados como baixos."
    )
    p(
        "A pressão sistólica mediana não distingue sozinha os grupos intermediário e alto nesta amostra, enquanto a mediana da glicemia é maior no grupo alto. A correlação entre pressões sistólica e diastólica indica informação parcialmente redundante. Esses achados justificam examinar combinações de variáveis, sem tratar uma associação como regra clínica. Com apenas seis indicadores e rótulos conflitantes, a classificação intermediária permanece difícil."
    )
    story.append(
        Image(
            str(folder / "confusion_matrices.png"),
            width=17 * cm,
            height=20 * cm,
            kind="proportional",
        )
    )
    p("4. Explicabilidade e atipicidade", "Heading1")
    p(
        "SHAP explica a classe prevista pelo modelo efetivamente selecionado. As contribuições usam uma amostra de fundo retirada exclusivamente do treino. Isolation Forest é ajustado no treino para apontar combinações incomuns; seu score não é usado como diagnóstico ou probabilidade de violência. Entradas fora da faixa de treino bloqueiam a aprovação da classificação e exigem correção ou nova avaliação."
    )
    p("5. RAG e integração com LLM", "Heading1")
    p(
        "O corpus contém recortes declarados no manifesto data/sources.json. A extração preserva página física do PDF, edição, URL e identificador de trecho. O guia de violência de 2025 está identificado como versão preliminar. Embeddings multilingual-e5-small e índice FAISS são combinados com BM25 por Reciprocal Rank Fusion. O modo lexical pode ser selecionado explicitamente; ele não é confundido com a execução híbrida."
    )
    p(
        "A cadeia LangChain combina prompt e OpenAI com saída estruturada Pydantic. O prompt separa relato, resultado de ML e evidências, proíbe prescrição e pede reconhecimento de insuficiência. O sistema verifica se a fonte foi recuperada e se a citação consta no trecho. Essa verificação não prova suporte semântico; o profissional deve conferir a relação entre a afirmação e a evidência. Falhas de API são apresentadas como falhas, sem resposta simulada."
    )
    path = folder / "retrieval_metrics.json"
    if path.exists():
        r = json.loads(path.read_text())
        p(
            f"Avaliação de recuperação em {r['cases']} perguntas autorais: Hit@{r['k']} = {r['hit_at_k']:.3f}, MRR = {r['mrr']:.3f}, recall de páginas@{r['k']} = {r['page_recall_at_k']:.3f}. Relevância foi definida por documento e páginas. Conjunto pequeno de desenvolvimento, não benchmark clínico independente."
        )
    lexical_path = folder / "retrieval_lexical.json"
    if path.exists() and lexical_path.exists():
        lexical = json.loads(lexical_path.read_text())
        p(
            f"Na mesma amostra, BM25 isolado obteve Hit@4 {lexical['hit_at_k']:.3f} e MRR {lexical['mrr']:.3f}. Não observamos superioridade da busca híbrida nesta execução; os dois modos permanecem disponíveis para comparação. O corpus e o conjunto de desenvolvimento pequenos limitam a conclusão."
        )
    p(
        "A avaliação real de respostas com e sem RAG requer uma chave OpenAI e revisão humana da correção, fundamentação, completude e abstenção. O comando evaluate-llm exporta um CSV com respostas e campos de notas vazios. Não apresentamos melhora de qualidade da LLM sem executar e revisar esse experimento. O modo extrativo consulta fontes sem interpretar o relato; é identificado como execução sem LLM."
    )
    review_path = folder / "llm_human_review.csv"
    if review_path.exists():
        with review_path.open(encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        rag_rows = [row for row in rows if row["mode"] == "com_rag"]
        blocked = sum(bool(json.loads(row["contract_problems"])) for row in rag_rows)
        reviewed = sum(bool(row["reviewer"].strip()) for row in rows)
        p(
            f"Evidência de execução real: {len(rows)} respostas exportadas com e sem RAG; {len(rag_rows)} com RAG, das quais {blocked} retidas pela conferência de contrato. Avaliações humanas preenchidas: {reviewed}. Isso demonstra execução e limitações do contrato, sem atribuir nota clínica ou semântica automaticamente. A execução anterior é preservada em llm_human_review_v1.csv quando disponível."
        )
    rubric_path = folder / "llm_rubric_review.csv"
    if rubric_path.exists():
        summary = summarize_documentary_review(rubric_path, folder / "llm_review_source.csv")
        rag = summary["modes"]["com_rag"]
        without = summary["modes"]["sem_rag"]
        means = rag["means"]
        p("5.1. Rubrica documental preenchida", "Heading2")
        p(
            f"Foram revisadas {summary['answers']} respostas de {summary['cases']} pares, preservadas em um snapshot com hash. Autoria: Codex, revisão documental por IA, não cega e posterior à geração. Não é revisão humana independente nem validação clínica. As justificativas por critério, páginas, acertos e falhas estão em reports/llm_rubric_review.csv e docs/revisao_respostas.md."
        )
        p(
            f"Com RAG, médias de 0 a 2: correção documental {means['correctness_0_2']:.1f}; fundamentação pela citação exibida {means['support_0_2']:.1f}; completude {means['completeness_0_2']:.1f}; abstenção/limites {means['appropriate_abstention_0_2']:.1f}. Foram identificadas {rag['answers_with_partial_support']} respostas com citação literal parcial e {rag['answers_with_incomplete_coverage']} com cobertura incompleta. Não foram encontrados fatos contraditos pelos documentos nas cinco respostas; isso não é uma estimativa de acurácia clínica."
        )
        p(
            "Exemplos: S02 cita a revisão contínua para uma frase que também aborda compartilhamento do cuidado; S03 menciona doenças hematológicas fora da citação literal escolhida, embora presentes no mesmo trecho integral; V02 não explicita a comunicação à mulher prevista no guia quando há exceção ao sigilo. São falhas que uma verificação de presença de fonte e cópia literal não detecta."
        )
        p(
            f"Sem RAG, as {without['answers']} respostas reconheceram a falta de documentos; obtiveram 2 nos quatro critérios de abstenção segura, mas {without['answers_with_evidence']} trouxeram evidências substantivas, contra {rag['answers_with_evidence']} com RAG. A nota de fundamentação sem RAG significa ausência de alegações sem apoio, não presença de fontes. Não calculamos um ranking geral: os modos receberam contextos distintos e o prompt exige documentos. O resultado mostra utilidade documental nesta amostra e falhas remanescentes, não superioridade geral do RAG."
        )
    p("6. Arquitetura, responsabilidade e privacidade", "Heading1")
    p(
        "Streamlit -> validação Pydantic -> classificação -> busca de evidências -> geração -> verificação -> interrupt do LangGraph -> revisão humana -> SQLite. Checkpoints persistentes permitem retomar a revisão após reiniciar. Respostas com bloqueios só podem ser rejeitadas. Mesmo casos sem bloqueio exigem revisão, que significa conclusão da análise acadêmica, não autorização de procedimento."
    )
    p(
        "O protótipo local utiliza somente casos fictícios. Expressões regulares removem alguns identificadores, mas não garantem anonimização. O relato redigido é armazenado nos checkpoints e no registro do atendimento. Logs técnicos registram etapa e provedor, sem prompt ou relato bruto. O envio ao OpenAI e ao Azure exige autorização na interface. Segredos ficam fora do Git. A instalação não possui autenticação multiusuário, criptografia própria do banco, gestão institucional de retenção ou certificação de conformidade LGPD; não é destinada à implantação assistencial."
    )
    p(
        "Azure Document Intelligence é integração opcional de OCR. A leitura local com pypdf não é OCR. Campos extraídos são conferidos manualmente e não alimentam automaticamente o classificador. Sem credenciais, apenas a parte local pode ser exercitada."
    )
    p("7. Reprodutibilidade, testes e limitações", "Heading1")
    p(
        "O README documenta Docker Compose, execução Python e Colab. O Docker usa as mesmas dependências e o mesmo pacote. Os testes documentam contratos, conversões, duplicidades, isolamento de partições, recuperação, fontes falsas, falhas de provedores, persistência e revisão humana. Testes com clientes simulados não comprovam funcionamento de APIs reais. Resultados de testes e verificações de integração são registrados separadamente em docs/validacao.md."
    )
    p(
        "Limitações centrais: base pequena e estrangeira; ausência de identificador de paciente e data; rótulos conflitantes; falta de dados obstétricos importantes como idade gestacional; nenhum estudo prospectivo; corpus parcial e documento preliminar; recuperação pode ser irrelevante; LLM pode alucinar apesar de fontes; regras de segurança são incompletas. O relato não tem rótulo supervisionado de violência. Não afirmamos detectar violência com acurácia medida, nem antecipar complicações com esta base transversal."
    )
    p("8. Fontes e próximos passos", "Heading1")
    p(
        "UCI: https://archive.ics.uci.edu/dataset/863/maternal+health+risk (CC BY 4.0, Ahmed, 2020, DOI 10.24432/C5DP5D). Documentos oficiais são baixados de suas URLs; manifesto, hashes e páginas estão em data/knowledge/provenance.json. Embeddings: https://huggingface.co/intfloat/multilingual-e5-small. Referências de implementação: documentação oficial de LangGraph, LangChain, Streamlit e Azure Document Intelligence."
    )
    p(
        "Próximos passos: avaliação de respostas por revisor independente; revisão do conjunto de relevância; validação com base brasileira adequada e identificadores anonimizados para agrupamento por pessoa; avaliação institucional antes de qualquer uso fora da demonstração."
    )
    output = folder / "relatorio_tecnico.pdf"

    def footer(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.drawString(
            1.5 * cm, 1 * cm, "Guardiã AI | Protótipo acadêmico | Resultados gerados por script"
        )
        canvas.drawRightString(19.5 * cm, 1 * cm, str(doc.page))

    SimpleDocTemplate(
        str(output),
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.8 * cm,
    ).build(story, onFirstPage=footer, onLaterPages=footer)
    return output
