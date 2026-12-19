"""Interface Python/Streamlit. Execução: streamlit run app.py."""

import json
import os

import pandas as pd
import streamlit as st
from pydantic import ValidationError

from guardia.config import ARTIFACTS, DATA, DISCLAIMER, REPORTS
from guardia.domain import LABEL_PT, Atendimento
from guardia.ml import explain, load_model
from guardia.ocr import extract_document
from guardia.rag import Retriever
from guardia.workflow import Service

st.set_page_config(
    page_title="Guardiã AI — apoio ao atendimento de gestantes", page_icon="🌿", layout="wide"
)
st.title("🌿 Guardiã AI — apoio ao atendimento de gestantes")
st.caption("Apoio ao atendimento da mulher · Projeto acadêmico FIAP · Fase 5")
st.info(DISCLAIMER)


@st.cache_resource
def resources(hybrid: bool):
    return load_model(), Retriever.load(hybrid=hybrid)


def render_result(result):
    """Apresento a origem de cada saída e deixo explícito o que ainda depende de revisão."""
    st.subheader("Análise do atendimento")
    st.code(result["id"], language=None)
    st.write(f"**Situação:** {result['status']}")
    prediction = result["prediction"]
    left, right = st.columns(2)
    with left:
        st.markdown("#### Dados de saúde")
        if prediction["out_of_range"]:
            st.error("Classificação retida: há dados fora da distribuição de treinamento.")
            st.write(prediction["out_of_range"])
        else:
            st.metric("Classificação estimada", LABEL_PT[prediction["label"]])
        st.caption(prediction["score_warning"])
        st.dataframe(
            pd.DataFrame(
                {
                    "Rótulo UCI": list(prediction["scores"]),
                    "Score": list(prediction["scores"].values()),
                }
            ),
            hide_index=True,
        )
        if prediction["atypical"]:
            st.warning(
                "Combinação atípica segundo Isolation Forest. Atipicidade não equivale a gravidade clínica."
            )
        if st.button("Explicar classificação com SHAP", key="shap_" + result["id"]):
            with st.spinner("Calculando contribuições do modelo selecionado..."):
                st.dataframe(
                    explain(Atendimento.model_validate(result["case"]), bundle), hide_index=True
                )
            st.caption(
                "Contribuição para a classe prevista. Associação aprendida pelo modelo, sem interpretação causal."
            )
    with right:
        st.markdown("#### Relato e evidências")
        answer = result["answer"]
        st.caption(f"Modo: {answer['provider']} · Modelo: {answer.get('model') or 'sem LLM'}")
        if result["problems"]:
            st.error("Resposta retida. Não pode ser aprovada enquanto houver bloqueios.")
            st.write(result["problems"])
            with st.expander("Inspecionar resposta retida para corrigir"):
                st.json(answer)
        else:
            st.write(answer["resumo_relato"])
            for claim in answer["evidencias"]:
                st.write(claim["texto"])
                st.caption(f"Fonte: {claim['fonte_id']}")
                st.code(claim["trecho"], language=None, wrap_lines=True)
            st.write("**Perguntas para revisão:**", answer["perguntas_para_revisao"])
            st.warning(answer["limites"])
    st.markdown("#### Fontes recuperadas: confira o contexto")
    for chunk in result["chunks"]:
        with st.expander(f"{chunk['title']} · PDF p. {chunk['page']} · {chunk['edition']}"):
            st.write(chunk["text"])
            st.link_button("Abrir documento oficial", chunk["url"] + f"#page={chunk['page']}")
            st.caption(chunk["id"])
    if result["status"] == "pendente":
        st.markdown("#### Revisão profissional")
        with st.form("review_" + result["id"]):
            reviewer = st.text_input("Identificador do revisor (exemplo: avaliador-demo)")
            note = st.text_area("Observações: aplicabilidade das fontes, correções e limitações")
            action = st.selectbox(
                "Decisão", ["rejeitar"] if result["problems"] else ["aprovar", "rejeitar"]
            )
            acknowledged = st.checkbox(
                "Conferi os dados, o conteúdo e a relação entre afirmações e fontes."
            )
            submitted = st.form_submit_button("Registrar revisão")
        if submitted:
            if not acknowledged:
                st.error("Confirme a conferência antes de registrar a revisão.")
            else:
                try:
                    st.session_state["result"] = service.resume(
                        result["id"], {"acao": action, "profissional": reviewer, "observacao": note}
                    )
                    st.rerun()
                except (ValueError, ValidationError) as error:
                    st.error(str(error))
    st.download_button(
        "Exportar atendimento fictício em JSON",
        json.dumps(result, ensure_ascii=False, indent=2),
        file_name=f"atendimento_{result['id']}.json",
        mime="application/json",
    )


with st.sidebar:
    st.header("Execução local")
    st.caption("Use apenas dados fictícios; a remoção de identificadores é limitada.")
    page = st.radio(
        "Navegação",
        ["Novo atendimento", "Histórico e auditoria", "Resultados e fontes", "Ler ficha"],
    )
    provider = st.selectbox(
        "Geração de resposta",
        ["extractive", "openai"],
        index=1 if os.getenv("LLM_PROVIDER") == "openai" else 0,
        format_func=lambda p: (
            "Extrativo — consulta sem LLM" if p == "extractive" else "OpenAI — LLM real via API"
        ),
    )
    hybrid = st.toggle("Busca híbrida FAISS + BM25", value=True)
    if not hybrid:
        st.caption("Busca lexical BM25 selecionada explicitamente; embeddings não são usados.")
    st.caption("Azure é opcional e utilizado somente na tela de leitura de ficha.")

if not (ARTIFACTS / "model.joblib").exists() or not (DATA / "knowledge/chunks.json").exists():
    st.warning("Prepare os artefatos antes de usar o painel.")
    st.code("python -m guardia prepare")
    st.stop()
if hybrid and not (ARTIFACTS / "knowledge.faiss").exists():
    st.warning("Índice semântico ausente. Execute o preparo completo ou selecione busca lexical.")
    st.stop()

try:
    with st.spinner("Carregando modelo e base documental..."):
        bundle, retriever = resources(hybrid)
    service = Service(bundle, retriever, provider)
except Exception:
    st.error(
        "Não foi possível carregar os artefatos. Confira a preparação e os diagnósticos no terminal."
    )
    st.stop()

if page == "Novo atendimento":
    st.subheader("Novo atendimento fictício")
    st.write(
        "Preencha os indicadores nas unidades mostradas. Relato e dados de saúde serão analisados separadamente."
    )
    with st.form("case"):
        a, b, c = st.columns(3)
        age = a.number_input("Idade (anos)", min_value=10, max_value=70, value=28)
        systolic = b.number_input(
            "Pressão sistólica (mmHg)", min_value=50, max_value=250, value=120
        )
        diastolic = c.number_input(
            "Pressão diastólica (mmHg)", min_value=20, max_value=180, value=80
        )
        glucose = a.number_input("Glicemia (mg/dL)", min_value=20.0, max_value=600.0, value=126.0)
        temperature = b.number_input("Temperatura (°C)", min_value=30.0, max_value=43.0, value=36.7)
        heart = c.number_input("Frequência cardíaca (bpm)", min_value=20, max_value=250, value=76)
        narrative = st.text_area(
            "Relato fictício — sem nome, telefone, endereço ou prontuário",
            max_chars=4000,
            placeholder="Exemplo encenado: Meu companheiro controla meu dinheiro e dificulta minhas consultas.",
        )
        question = st.text_input("Pergunta opcional para consulta aos protocolos", max_chars=1500)
        fictional = st.checkbox(
            "Confirmo que este é um caso fictício e conheço as limitações do protótipo."
        )
        consent = st.checkbox(
            "Autorizo enviar os dados fictícios à API OpenAI, se o modo OpenAI estiver selecionado."
        )
        submit = st.form_submit_button("Analisar atendimento", type="primary")
    if submit:
        if not fictional or (provider == "openai" and not consent):
            st.error(
                "Confirme o uso de caso fictício e, no modo OpenAI, a autorização de envio à API."
            )
        else:
            try:
                case = Atendimento(
                    idade=age,
                    pressao_sistolica=systolic,
                    pressao_diastolica=diastolic,
                    glicemia_mg_dl=glucose,
                    temperatura_c=temperature,
                    frequencia_cardiaca=heart,
                    relato=narrative,
                )
                with st.spinner("Analisando dados e recuperando evidências..."):
                    st.session_state["result"] = service.start(case, question)
            except (ValueError, ValidationError) as error:
                st.error(str(error))
            except Exception:
                st.error(
                    "Falha no serviço de geração. Verifique chave, modelo, quota e conectividade; nenhuma resposta simulada substituiu a API."
                )
    if "result" in st.session_state:
        render_result(st.session_state["result"])

elif page == "Histórico e auditoria":
    rows = service.storage.list_cases()
    st.subheader("Histórico local")
    if rows:
        st.dataframe(rows, hide_index=True)
        selected = st.selectbox("Atendimento", [row["id"] for row in rows])
        result = service.storage.get(selected)
        render_result(result)
        st.markdown("#### Trilha de auditoria")
        st.dataframe(service.storage.events(selected), hide_index=True)
    else:
        st.info("Nenhum atendimento registrado nesta instalação.")

elif page == "Resultados e fontes":
    st.subheader("Evidências do experimento")
    if (REPORTS / "metrics.json").exists():
        m = json.loads((REPORTS / "metrics.json").read_text())
        st.write(f"Modelo selecionado por validação agrupada: **{m['selected_model']}**")
        st.dataframe(
            [
                {
                    "modelo": name,
                    "F1 macro teste": result["macro_f1"],
                    "Recall high risk": result["high_risk_recall"],
                }
                for name, result in m["test"].items()
            ],
            hide_index=True,
        )
        st.warning(
            "Esses resultados medem reprodução dos rótulos da base UCI. Não demonstram validade clínica nem desempenho no Brasil."
        )
        for file in ["classes.png", "distributions.png", "confusion_matrices.png"]:
            if (REPORTS / file).exists():
                st.image(str(REPORTS / file))
    st.json(json.loads((DATA / "sources.json").read_text()))
    st.caption("As páginas citadas são posições físicas no PDF, contadas a partir de 1.")

elif page == "Ler ficha":
    st.subheader("Leitura de ficha fictícia — conferência manual obrigatória")
    mode = st.radio(
        "Extrator",
        ["local", "azure"],
        format_func=lambda v: (
            "PDF com texto — leitura local" if v == "local" else "PDF ou imagem — OCR Azure"
        ),
    )
    upload = st.file_uploader(
        "Ficha de até duas páginas e 4 MiB", type=["pdf", "png", "jpg", "jpeg"]
    )
    consent = st.checkbox(
        "O documento é fictício; autorizo envio ao Azure se esse modo estiver selecionado."
    )
    if st.button("Extrair texto") and upload:
        if not consent:
            st.error("Confirme a autorização antes de processar.")
        else:
            try:
                extracted = extract_document(upload.getvalue(), mode)
                st.caption(extracted["provider"])
                st.text_area(
                    "Texto extraído: confira valores e unidades antes de preencher o atendimento",
                    extracted["text"],
                    height=300,
                )
                st.warning(extracted["warning"])
            except Exception:
                st.error(
                    "Falha na extração. Confira formato, tamanho, credenciais e conectividade. Nenhum valor foi preenchido automaticamente."
                )
