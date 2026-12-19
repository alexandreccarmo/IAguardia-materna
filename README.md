# Guardiã AI — apoio ao atendimento de gestantes

Projeto acadêmico FIAP, IA para Devs, Fase 5. Aplicação inteiramente em **Python**, com Streamlit, ML, OpenAI, RAG e revisão humana persistente. O professor executa tudo localmente; não publicamos uma URL.

**Sem validação clínica. Use somente casos fictícios na interface.** O modelo reproduz rótulos de pesquisa: não diagnostica, não prevê complicações validadas e não autoriza conduta clínica ou decisão de proteção.

## Links e materiais para entrega

| Material | Link / situação |
|---|---|
| Código-fonte, Dockerfile, testes e documentação | [Repositório GitHub](https://github.com/alexandreccarmo/IAguardia-materna) |
| Experimentos completos e treinamento | [Executar notebook no Google Colab](https://colab.research.google.com/github/alexandreccarmo/IAguardia-materna/blob/main/notebooks/Guardia_AI_completo.ipynb) |
| Relatório técnico em PDF | [Abrir relatório](https://github.com/alexandreccarmo/IAguardia-materna/blob/main/reports/relatorio_tecnico.pdf) |
| Vídeo demonstrativo de até 15 minutos | **Pendente de gravação e publicação no YouTube ou Vimeo**, como público ou não listado. [Roteiro](docs/roteiro_video.md) |

Conforme o enunciado, a entrega reúne o repositório, o relatório técnico e o vídeo. O link do Colab facilita a reprodução dos experimentos e complementa o repositório. Se a plataforma solicitar o PDF como arquivo, anexe também `reports/relatorio_tecnico.pdf`.

Para avaliar a interface, siga **Executar com Docker** e abra `http://localhost:8501` na máquina que executa o container. Para avaliar os experimentos, siga **Google Colab**. As duas formas de execução são independentes; não há endereço público da aplicação web.

## O que a aplicação faz

1. Recebe indicadores de saúde e um relato fictício.
2. Valida campos e unidades; estima uma classe com o modelo selecionado na validação.
3. Apresenta SHAP e sinaliza entradas fora da distribuição ou atípicas.
4. Recupera documentos oficiais de saúde e acolhimento da mulher.
5. Gera uma explicação com OpenAI ou apresenta trechos no modo extrativo, explicitamente sem LLM.
6. Verifica citações, pausa o LangGraph e exige revisão humana.
7. Persiste revisão, histórico e auditoria em SQLite local.

A tela de leitura de ficha permite extração de texto de PDF local ou OCR Azure opcional. Nenhum valor extraído alimenta o classificador automaticamente.

## Executar com Docker — recomendado ao professor

Pré-requisitos: Git, Docker Desktop/Engine com Compose v2 atualizado e internet na primeira preparação. Não precisa de GPU ou conta Azure. Para geração real, precisa de chave OpenAI e créditos da API, cobrados separadamente do ChatGPT.

```bash
git clone https://github.com/alexandreccarmo/IAguardia-materna.git
cd IAguardia-materna
docker compose up --build
```

Abra **http://localhost:8501** na própria máquina. O Compose vincula a porta a `127.0.0.1`. Na primeira execução, o container treina os modelos e baixa os pesos de embeddings. Aguarde o endereço do Streamlit; instalação e downloads podem levar vários minutos. Modelos e checkpoints permanecem em volumes locais.

Sem `.env`, o painel usa **modo extrativo, sem LLM**. Para demonstrar o requisito de integração com LLM, configure OpenAI abaixo. Falha de API nunca é substituída por resposta simulada.

```bash
docker compose run --rm guardia python -m pytest -q
docker compose down
```

`down` para o serviço sem apagar dados. **`docker compose down -v` apaga os volumes e atendimentos**; use somente se quiser zerar a instalação.

## Configurar OpenAI

Crie uma chave em [API keys](https://platform.openai.com/api-keys) e confira os [créditos da organização](https://platform.openai.com/settings/organization/billing/overview). A chave não é fornecida pelo projeto. Não a coloque no Git ou em uma célula de notebook.

```bash
# macOS / Linux
cp .env.example .env
```

```powershell
# Windows PowerShell
Copy-Item .env.example .env
```

Edite `.env` localmente:

```dotenv
LLM_PROVIDER=openai
OPENAI_API_KEY=sua_chave_aqui
OPENAI_MODEL=gpt-6.1-terra
```

O snapshot é configurável e precisa estar disponível no projeto da conta. Usamos **ChatOpenAI + Responses API + saída estruturada**, sem armazenar a resposta para recuperação pela API (`store=False`). Isso não promete retenção zero pelo provedor. Os embeddings e o índice são locais.

Após editar `.env`, reinicie o Streamlit ou recrie o container:

```bash
docker compose up --build --force-recreate
```

No painel, selecione “OpenAI — LLM real via API” e autorize o envio do caso fictício. Chave inválida, ausência de créditos, recusa ou falha de serviço são erros explícitos. `.env` é excluído do Git e do contexto de build do Docker.

## Executar com Python

Python de referência: **3.12**. Faixa suportada: 3.11 a 3.13; não usar Python 3.14. Dependências diretas fixadas em `requirements.txt` e ferramentas de desenvolvimento em `requirements-dev.txt`.

### macOS / Linux

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pip install --no-deps --no-build-isolation -e .
python -m guardia prepare
python -m streamlit run app.py
```

### Windows PowerShell

Chame o Python do ambiente diretamente, sem precisar alterar a política de execução:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
.\.venv\Scripts\python.exe -m guardia prepare
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Abra http://localhost:8501. Para testar sem baixar os pesos, execute `python -m guardia prepare --lexical` e desative a busca híbrida no painel. Esse modo é BM25 e não demonstra a busca semântica.

## Google Colab

Use o [notebook completo](notebooks/Guardia_AI_completo.ipynb), com todas as etapas em sequência: dados e modelos, SHAP, RAG e avaliação, atendimento com revisão humana, testes e relatório.

**[Abrir o projeto completo no Colab](https://colab.research.google.com/github/alexandreccarmo/IAguardia-materna/blob/main/notebooks/Guardia_AI_completo.ipynb)**

Abra o link, escolha **Arquivo → Salvar uma cópia no Drive**, conecte uma sessão com CPU e execute os blocos de cima para baixo. Cada bloco Python tem explicação anterior **em primeira pessoa**, com objetivo, decisões e limitações. A instalação inicial precisa de internet e pode demorar. Se o Colab solicitar reinício após instalar os pacotes, reinicie e execute novamente a preparação do ambiente.

O notebook importa o mesmo pacote da aplicação e registra o commit executado. Para os blocos opcionais de geração real, configure `OPENAI_API_KEY` nos Secrets e permita acesso ao notebook; esses blocos permanecem desativados por padrão. O restante pode ser executado sem chave OpenAI. Se o repositório estiver privado, importe o `.ipynb` e configure `GIT_TOKEN` nos Secrets com permissão de leitura. Tokens não são incluídos na URL do Git.

Salvar no Drive **não** atualiza o GitHub. O runtime do Colab é temporário; exporte resultados que queira conservar. Docker roda na máquina do avaliador; Colab não hospeda o painel.

## Do notebook para o painel web

O Colab permite executar e revisar os experimentos. Para usar a interface, execute na sua máquina, na pasta do projeto:

```bash
docker compose up -d --build
```

Abra **http://localhost:8501**. No menu **Novo atendimento**, selecione o provedor, preencha um caso fictício e envie para análise. Confira a classificação, as fontes e as perguntas de revisão; depois registre a revisão humana. O menu **Histórico e auditoria** permite consultar os atendimentos locais.

Notebook e painel compartilham o código, mas usam ambientes e arquivos independentes. Não é necessário executar o Colab antes de iniciar o Docker: o painel prepara seus próprios modelos e índice. Os atendimentos feitos no Colab não aparecem automaticamente no painel. Para usar OpenAI no painel, configure o `.env` local; os Secrets do Colab não são transferidos.

## Arquitetura e fluxo funcional

```mermaid
flowchart TD
    A[Profissional: caso fictício] --> B[Streamlit: formulário ou conferência da ficha]
    B --> C[Pydantic: campos e unidades]
    C --> D[ML: classificação e atipicidade]
    D --> E[RAG: saúde e segurança separadamente]
    E --> F{Modo}
    F -->|OpenAI| G[LangChain: prompt e saída estruturada]
    F -->|Extrativo| H[Trechos sem LLM]
    G --> I[Verificação de fonte e citação]
    H --> I
    I --> J[LangGraph interrupt: checkpoint persistido]
    J --> K{Revisão humana}
    K -->|Aprovado e sem bloqueios| L[Análise revisada]
    K -->|Rejeitado| M[Corrigir em uma nova análise]
    L --> N[SQLite: histórico e auditoria]
    M --> N
```

O backend impede aprovação de resposta com bloqueios. Toda análise exige revisão, mesmo sem bloqueios. Concluir a revisão não equivale a autorizar procedimento clínico.

| Módulo em `src/guardia` | Responsabilidade |
|---|---|
| `domain.py` / `privacy.py` | Contratos, conversões e redução limitada de identificadores |
| `data.py` | Aquisição, auditoria, tratamento e agrupamento por perfil |
| `ml.py` / `plots.py` | Modelos, validação, métricas, SHAP, Isolation Forest e gráficos |
| `rag.py` | PDFs, proveniência, embeddings, FAISS, BM25 e fusão RRF |
| `llm.py` | OpenAI, prompt LangChain, modo extrativo e verificação |
| `workflow.py` / `storage.py` | Grafo, checkpoint, revisão e SQLite parametrizado |
| `ocr.py` | Leitura local e integração opcional Azure |
| `evaluation.py` / `report.py` | Avaliações e PDF derivado dos resultados |

Decisões e detalhes: [arquitetura](docs/arquitetura.md), [dados e modelos](docs/dados_modelos.md), [testes](docs/testes.md), [avaliação da LLM](docs/avaliacao_llm.md) e [validação realizada](docs/validacao.md).

## Dados e resultados

Base pública real: [Maternal Health Risk, UCI](https://archive.ics.uci.edu/dataset/863/maternal%2Bhealth%2Brisk), Ahmed (2020), DOI 10.24432/C5DP5D, **CC BY 4.0**, coletada em Bangladesh. O arquivo possui 1014 registros, 562 repetições exatas excedentes e 35 perfis com rótulos divergentes. Não há identificador de paciente ou data.

Regressão Logística e Random Forest são comparadas com baseline majoritário. Perfis iguais permanecem na mesma partição; transformações são ajustadas dentro dos folds. A seleção ocorre pelo F1 macro da validação. O teste apresenta métricas por classe, matriz de confusão e intervalo por bootstrap de perfis. Não afirmamos independência por paciente, validade no Brasil ou previsão de desfechos clínicos.

Resultados completos: [metrics.json](reports/metrics.json), gráficos em `reports/` e [relatório técnico PDF](reports/relatorio_tecnico.pdf). Relatório e figuras são gerados da mesma execução, evitando conclusões com números antigos.

## Fontes e avaliação do RAG

[Manifesto](data/sources.json), [proveniência e hashes](data/knowledge/provenance.json), corpus em `data/knowledge/chunks.json`. Fontes: Manual de Gestação de Alto Risco (MS, 2022) e Guia prático de cuidado à mulher em situação de violência (MS, 2025, **versão preliminar**). O recorte é parcial e declarado no manifesto. As páginas são posições físicas do PDF.

Embeddings [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small), FAISS e BM25 combinados por RRF. Não indexamos fichas de atendimento como protocolos. Vinte perguntas autorais com páginas relevantes permitem comparar recuperação; não são benchmark clínico independente.

```bash
python -m guardia evaluate
python -m guardia evaluate --lexical
```

A execução mais recente grava `reports/retrieval_metrics.json`. Preserve cópias ao comparar modos. Hit@4, MRR e recall de páginas medem recuperação, não qualidade da resposta.

Com chave e créditos configurados, a avaliação de LLM consome duas chamadas por caso:

```bash
python -m guardia evaluate-llm --limit 5
```

O CSV `reports/llm_human_review.csv` exporta novos pares com **notas vazias** para revisão. A entrega também contém uma [rubrica preenchida](reports/llm_rubric_review.csv) de dez respostas reais, preservadas em snapshot, com acertos, falhas e justificativas. Autoria: **Codex, revisão documental por IA, não cega**, sem equivalência a avaliação humana independente ou clínica.

Com RAG, as cinco respostas trouxeram evidências, mas três apresentaram citações literais parciais e duas deixaram pontos relevantes de fora. Sem RAG, as cinco se abstiveram adequadamente por falta de documentos. A [análise completa](docs/revisao_respostas.md) explica as notas e separa utilidade de abstenção segura. A presença de uma citação não prova sustentação integral da afirmação. [Método de avaliação](docs/avaliacao_llm.md).

## Azure opcional

Não é requisito do enunciado da Fase 5. Para testar OCR de ficha fictícia, configure em `.env`:

```dotenv
AZURE_DOCUMENT_ENDPOINT=https://seu-recurso.cognitiveservices.azure.com/
AZURE_DOCUMENT_KEY=sua_chave_azure
```

Na tela “Ler ficha”, selecione Azure e autorize o envio. O adaptador usa `prebuilt-read`, até duas páginas e 4 MiB, com timeouts. A leitura local usa pypdf e **não é OCR**. Nenhum teste simulado é apresentado como execução na nuvem.

## Testes e comandos

```bash
python -m pytest --cov=guardia --cov-report=term-missing
ruff check .
ruff format --check .
python -m guardia train        # refaz o experimento de ML
python -m guardia index        # reconstrói índice e avalia recuperação
python -m guardia demo         # caso fictício pausado para revisão
python -m guardia report       # PDF dos resultados salvos
```

Cada teste descreve o comportamento protegido. A suíte roda sem rede, chave ou GPU, reproduz o treinamento em pasta temporária e exercita a interface com Streamlit AppTest. Os testes de nuvem simulados verificam contratos e não provam qualidade real. GitHub Actions executa a suíte em Linux após o push; confira o resultado da automação.

## Estrutura e limites

```text
app.py                 interface Streamlit em Python
src/guardia/           pacote compartilhado com Colab
tests/                 testes documentados
notebooks/             notebook completo em primeira pessoa
data/raw/              CSV UCI; PDFs baixados fora do Git
data/knowledge/        corpus público e proveniência
data/evaluation.json   perguntas e páginas de referência
artifacts/             modelos, índice e cache gerados, fora do Git
reports/               métricas, figuras e relatório PDF
runtime/               bancos e checkpoints locais, fora do Git
docs/                  arquitetura, avaliação, testes e roteiro
```

Regex reduz alguns identificadores, mas **não garante anonimização**. Relato redigido, perguntas, respostas e revisão ficam nos bancos e checkpoints. Eventos técnicos não incluem prompt bruto. Não há autenticação institucional, criptografia própria do banco ou certificação LGPD. A instalação destina-se à demonstração local com casos fictícios, sem exposição à internet ou uso de prontuários reais.

[Roteiro do vídeo de até 15 minutos](docs/roteiro_video.md) e [rastreabilidade de requisitos e feedbacks](docs/requisitos.md). A gravação do vídeo e a submissão institucional são responsabilidades do grupo.
