# Arquitetura funcional e decisões

O produto é um painel local para o profissional examinar dados de saúde e evidências de acolhimento. A classificação numérica não avalia violência: o relato é organizado por uma LLM com consulta documental e revisão humana.

## Camadas

- **Interface (`app.py`):** coleta, apresentação, upload de ficha, autorização de envio à API e formulários de revisão. Não treina modelos a cada atendimento.
- **Domínio (`domain.py`):** esquema Pydantic e conversão explícita de unidades. Rejeita campos extras, nulos, infinitos, pressão incoerente e valores fora do contrato de demonstração.
- **ML (`ml.py`):** artefato do modelo escolhido por validação agrupada, SHAP para esse modelo e Isolation Forest ajustado só no treino. Entrada fora da faixa de treino é bloqueio, não diagnóstico.
- **Evidências (`rag.py`):** corpus público com proveniência e página, FAISS e BM25 combinados por RRF. As duas dimensões de evidência são recuperadas separadamente no atendimento.
- **Geração (`llm.py`):** prompt LangChain e OpenAI com schema Pydantic. O modo extrativo tem indicação de que não utiliza LLM. Falha real não dispara fallback silencioso.
- **Orquestração (`workflow.py`):** StateGraph com checkpoint SQLite. Validação, classificação, recuperação, geração, conferência e revisão têm responsabilidades separadas.
- **Persistência (`storage.py`):** SQLite com SQL parametrizado. A aplicação salva o estado redigido; a trilha técnica contém etapa e provedor, sem relato bruto.

## Grafo executado

```mermaid
stateDiagram-v2
    [*] --> classificar
    classificar --> recuperar
    recuperar --> gerar
    gerar --> verificar
    verificar --> revisar
    revisar --> [*]: retomada humana registrada
```

O nó `revisar` executa `interrupt()` de verdade. O estado é salvo com `thread_id` igual ao UUID do atendimento. Uma nova instância de `Service` consegue retomar o mesmo checkpoint. A revisão aceita somente `aprovar` ou `rejeitar`, identificador do revisor e observação obrigatória. Havendo bloqueios, a aprovação é recusada também no backend.

O rascunho e as fontes ficam visíveis para conferência. Uma resposta com bloqueios é retida e só aparece em área de inspeção. Aprovar significa concluir a revisão acadêmica; não libera alta, prescrição ou encaminhamento automático.

## Decisões e alternativas

| Escolha | Motivo e consequência |
|---|---|
| Streamlit em Python | Uma única linguagem para a entrega; formulários e visualizações sem frontend JavaScript próprio |
| Pacote compartilhado | Colab, CLI, Docker e painel importam a mesma lógica |
| SQLite | Instalação local simples, sem servidor externo; não é solução multiusuário institucional |
| LangGraph | Pausa real e persistente; evitar apenas escrever “aguarda revisão” e seguir a execução |
| RAG local híbrido | Embeddings gratuitos localmente; termos exatos e busca semântica se complementam |
| OpenAI via Responses | API real, saída estruturada e modelo configurável; custo e dependência de conexão explícitos |
| Sem fine-tuning | Não obrigatório na fase; priorizamos corpus, avaliação e segurança verificável |
| Azure somente OCR | Utilização específica do material estudado; não condiciona o restante da aplicação |
| Sem escore fundido de saúde e violência | Um score numérico não deve apagar o relato nem sugerir uma probabilidade de violência inexistente |

## Fronteiras de dados

```mermaid
flowchart LR
    UI[Interface local] --> CORE[Pacote Python local]
    CORE --> DB[SQLite e checkpoints locais]
    CORE --> RAG[Corpus e embeddings locais]
    CORE -->|somente modo OpenAI autorizado| API[API OpenAI]
    UI -->|ficha fictícia e autorização específica| OCR[Azure OCR opcional]
```

O corpus do RAG é público. As fichas não são adicionadas a ele. A redução por regex não garante anonimização. Dados redigidos permanecem nos bancos e checkpoints; só use casos fictícios. `store=False` desativa armazenamento para recuperação de respostas na API OpenAI, sem prometer retenção zero por parte do provedor.

## Implantação de demonstração

Docker executa como usuário sem privilégios. O Compose expõe somente localhost e mantém volumes para artefatos e runtime. O container gera modelos e índice quando ausentes, depois inicia Streamlit. Segredos entram por variáveis de ambiente, não são copiados na imagem.

Não há autenticação institucional, gestão de perfis, criptografia própria do banco, fila distribuída ou política jurídica de retenção. São limites intencionais e documentados para um protótipo local acadêmico; esses pontos precisam de projeto próprio antes de qualquer implantação assistencial.
