# Rastreabilidade do enunciado e dos feedbacks

Referência: `POSTECH - HACKA IADT - Secretaria - Fase 5.pdf`, fornecido pelo grupo. Esta matriz descreve implementação e evidência, sem declarar que testes de software equivalem à validação clínica.

| Exigência | Implementação | Evidência de revisão |
|---|---|---|
| Saúde e segurança da mulher em um cenário principal | Atendimento fictício à gestante com dados estruturados e relato | Interface e parte de fluxo do notebook completo |
| Explorar e preparar uma base relacionada ao tema | UCI Maternal Health Risk real; auditoria de repetição, conflito e unidade | Parte de dados e modelos do notebook completo, `data.py`, relatório |
| Treinar pelo menos dois modelos | Regressão Logística e Random Forest; baseline adicional | `ml.py`, `reports/metrics.json` |
| Comparar métricas e discutir erros | Métricas por classe, F1 macro, recall high risk e matrizes | Relatório gerado e parte de dados e modelos do notebook completo |
| Interpretação do resultado | SHAP do modelo selecionado | `explain`, botão da interface e teste |
| Integração com LLM | OpenAI real por LangChain e Responses API | `llm.py`, teste real registrado separadamente |
| RAG | Documentos oficiais com página, E5, FAISS e BM25 | Parte de RAG do notebook completo e proveniência |
| LangChain ou LangGraph no fluxo principal | Ambos; LangGraph com interrupção persistente | `workflow.py`, teste de retomada por nova instância |
| Apoio ao profissional, sem decisão automática | Revisão obrigatória; backend bloqueia aprovação com problemas | Testes de workflow e interface |
| Registros das análises | SQLite, checkpoints e eventos técnicos | Tela de histórico e auditoria |
| Aplicação executável | Streamlit em Python | README, AppTest e teste Docker registrado |
| Dockerfile | Imagem Python e Compose local | Dockerfile e compose.yaml |
| Fonte e treinamento reproduzíveis | Pacote, CLI, CSV atribuído e notebooks | Repositório e instruções |
| README com problema, arquitetura e resultados | Fluxograma, módulos, comandos e links de evidência | README e docs |
| Relatório técnico PDF | Geração automática a partir das métricas | `reports/relatorio_tecnico.pdf` |
| Vídeo de até 15 minutos | Roteiro preparado | Gravação e publicação pelo grupo ainda precisam ser feitas |

## Feedbacks incorporados

| Fase anterior | Ponto de melhoria | Tratamento nesta entrega |
|---|---|---|
| Fase 1 | Exploração e discussão superficiais | Auditoria quantitativa, comparação de medianas, correlação, análise de erro e limitações; relatório derivado da execução |
| Fase 2 | Ausência de documentação arquitetural e de testes | README com fluxo, decisões e responsabilidades; docs de arquitetura e testes; testes com docstrings |
| Fase 3 | Avaliação mais voltada ao formato e poucos exemplos variados | Separação entre recuperação, contrato e semântica; 20 perguntas de saúde e segurança; rubrica preenchida de dez respostas com/sem RAG, com acertos e falhas. Revisão documental por IA explicitamente atribuída; diversidade adversarial real e revisão humana independente permanecem limitadas |
| Fase 4 | Dependência de dados sintéticos e falta de evidência real | ML treinado e avaliado com base real; documento e embeddings reais; casos fictícios restritos à demonstração, sem alegar validação clínica |

## Diferenciais com escopo controlado

OCR Azure é opcional e não substitui conferência manual. Detecção de atipicidade e explicabilidade aparecem como apoio à qualidade dos dados. Não incluímos vídeo, biomarcadores vocais, fine-tuning, algoritmos genéticos ou múltiplos agentes porque não são exigências desta fase e não resolveriam as lacunas centrais de avaliação.
