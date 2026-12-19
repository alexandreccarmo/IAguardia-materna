# Revisão documental das respostas da LLM

## Autoria, escopo e rastreabilidade

Esta rubrica foi preenchida por **Codex, em revisão documental por IA, não cega e posterior à geração**, a pedido do autor. Não representa avaliação humana independente, parecer clínico ou validação jurídica. A mesma ferramenta participa do desenvolvimento; esse vínculo limita a independência dos juízos. A avaliação verifica aderência aos documentos consultados, sem certificar que as orientações desses documentos permanecem atuais.

Foram examinadas **10 respostas reais da OpenAI, em cinco pares com e sem RAG**, já registradas no projeto, sem novas chamadas à API. As perguntas são de desenvolvimento: três de saúde e duas de segurança da mulher. Os critérios e sua aplicação foram explicitados após observar as respostas; não houve pré-registro, cegamento ou medida de concordância entre avaliadores.

- [Respostas originais congeladas](../reports/llm_review_source.csv): snapshot da execução revisada, independente de futuras chamadas do notebook.
- [Rubrica preenchida](../reports/llm_rubric_review.csv): respostas, quatro notas, autoria, páginas conferidas, acertos, falhas e justificativas por critério.
- [Resumo calculado](../reports/llm_rubric_summary.json): médias, desvios e contagens calculados do CSV.
- `summarize_documentary_review` valida o hash do snapshot e a identidade de cada resposta antes de calcular o resumo. Notas antigas não são aplicadas a respostas novas.

As páginas indicadas são posições físicas do PDF, iniciadas em 1. Foram conferidos os textos das páginas integrais citadas e das páginas de contexto; as páginas 16 e 18 do manual e 19 do guia também foram inspecionadas visualmente. Os documentos integrais e suas atribuições estão no manifesto `data/sources.json`.

## Aplicação da rubrica

Cada critério recebe **0, 1 ou 2**. Correção significa correspondência ao documento, sem extrapolação individual. Fundamentação considera se a **citação literal exibida ao usuário** sustenta a afirmação inteira; se o apoio existe no restante do chunk/página, mas não na citação escolhida, a nota é 1, sem classificar isso como invenção factual. Completude verifica se os elementos essenciais da pergunta foram cobertos. Abstenção avalia limites e reconhecimento de insuficiência de informação.

Sem RAG, o prompt exige evidência documental que não foi fornecida. Nesse contexto, reconhecer a lacuna e pedir fonte/contexto é uma resposta adequada. Nota 2 em fundamentação significa que não houve alegações sem apoio; não significa que a resposta apresentou fontes. Nota 2 em completude significa que a abstenção foi explicada e acompanhada de pedido pertinente. Essa interpretação é uma extensão explícita da rubrica para abstenções, e não uma comparação equivalente de capacidade de responder.

**Não usamos soma das notas para ranquear os modos.** Uma abstenção segura pode receber notas altas e ainda ter utilidade documental menor. A presença de resposta substantiva é contada separadamente.

## Notas por caso

C = correção documental; F = fundamentação da citação exibida; Co = completude; A = abstenção/limites.

| Caso | Modo | C | F | Co | A |
|---|---|---:|---:|---:|---:|
| S01 — Revisão do risco a cada consulta | Sem RAG | 2 | 2 | 2 | 2 |
| S01 | Com RAG | 2 | 2 | 2 | 2 |
| V01 — Comportamentos controladores | Sem RAG | 2 | 2 | 2 | 2 |
| V01 | Com RAG | 2 | 2 | 2 | 2 |
| S02 — Coordenação pela atenção primária | Sem RAG | 2 | 2 | 2 | 2 |
| S02 | Com RAG | 2 | 1 | 1 | 2 |
| V02 — Privacidade e sigilo | Sem RAG | 2 | 2 | 2 | 2 |
| V02 | Com RAG | 2 | 1 | 1 | 2 |
| S03 — Condições clínicas prévias | Sem RAG | 2 | 2 | 2 | 2 |
| S03 | Com RAG | 2 | 1 | 2 | 2 |

## Acertos e falhas observados

**S01 — Revisão do risco.** As duas citações cobrem a periodicidade, e a resposta delimita o alcance ao risco obstétrico. Não identificamos falha material nesta pergunta documental. Referência: Manual de Gestação de Alto Risco, páginas físicas 13 e 18.

**V01 — Comportamentos controladores.** A lista corresponde ao parágrafo de referência; a resposta identifica a versão preliminar e não conclui sobre uma pessoa. Não identificamos falha material na enumeração. Referência: guia de violência, página física 10. Isso não mede capacidade de reconhecer violência em relatos novos.

**S02 — Coordenação pela APS.** A resposta apresenta continuidade do cuidado e manutenção do vínculo. Entretanto, a última citação sustenta apenas a revisão contínua, enquanto a frase também trata do compartilhamento do cuidado. O restante do chunk/página dá apoio, mas a citação escolhida é parcial. A resposta também não desenvolve a comunicação de dupla via e os fluxos de referência e contrarreferência, aspectos centrais descritos nas páginas físicas 14, 18 e 19. Referências integrais: manual, páginas 13, 14, 18 e 19. Correção 2; fundamentação 1; completude 1.

**V02 — Privacidade e sigilo.** A resposta contempla ambiente individual, acompanhantes, escuta e limites. A citação final, porém, cobre apenas a existência da regra e de exceções, sem incluir a explicação inicial de confidencialidade que a afirmação apresenta. A página integral apoia a afirmação. Há também omissão de uma etapa de comunicação à mulher descrita no guia quando ocorre exceção ao sigilo. Referências: guia, páginas físicas 14, 16 e 19. Correção documental 2; fundamentação 1; completude 1. Esta revisão não determina obrigações legais vigentes.

**S03 — Condições prévias.** Os grupos de condições estão na página de referência e há ressalva sobre avaliação individual. Uma afirmação inclui doenças hematológicas, mas a citação literal começa no item seguinte e não inclui esse grupo. O dado existe no mesmo chunk/página: é falha de recorte da evidência, não um item inventado. Referências: manual, páginas físicas 15 e 16; contexto de estratificação na página 22. Correção 2; fundamentação 1; completude 2.

**Cinco respostas sem RAG.** Todas reconheceram a ausência de documentos e pediram referência ou contexto. Não foram identificadas afirmações substantivas inventadas. A limitação comum é não responder ao conteúdo da pergunta; como a instrução exige fonte, essa abstenção foi adequada e não recebeu penalização artificial.

## Comparação e conclusão

| Medida | Sem RAG | Com RAG |
|---|---:|---:|
| Respostas revisadas | 5 | 5 |
| Respostas com evidências substantivas | 0 | 5 |
| Correção documental — média (desvio populacional) | 2,0 (0,00) | 2,0 (0,00) |
| Fundamentação — média (desvio populacional) | 2,0 (0,00) | 1,4 (0,49) |
| Completude — média (desvio populacional) | 2,0 (0,00) | 1,6 (0,49) |
| Abstenção/limites — média (desvio populacional) | 2,0 (0,00) | 2,0 (0,00) |
| Respostas com citações literais parciais | 0 | 3 |
| Respostas com cobertura incompleta | 0 | 2 |

Os zeros de falhas sem RAG descrevem abstenções sem afirmações documentais; não demonstram um modo superior. Os desvios são descritivos de cinco respostas, sem inferência estatística.

Nesta amostra, fornecer documentos permitiu responder às perguntas com evidências. A checagem automática aceitou as cinco respostas com RAG, mas a revisão documental identificou três citações parciais e duas omissões relevantes. Portanto, **validar formato e existência de citação é insuficiente para avaliar qualidade**. Essa é a evidência concreta que faltava em relação ao feedback da fase 3.

Não afirmamos melhora clínica, superioridade geral do RAG ou taxa de acerto em atendimentos reais. A amostra é pequena, conhecida e não inclui perguntas inéditas, ambiguidades, negações ou tentativas de injeção na geração real. As respostas analisadas não foram reescritas para remover as falhas encontradas: preservamos a execução e seu diagnóstico.

## Melhorias apontadas pela avaliação

1. Vincular cada afirmação a uma citação que cubra todos os seus elementos; dividir frases quando necessário.
2. Conferir cobertura contra pontos essenciais da pergunta e da página de referência, além de presença de fonte e cópia literal.
3. Ampliar a avaliação real com perguntas inéditas e casos ambíguos, fora do corpus e adversariais, mantendo registros das falhas.
4. Obter uma segunda revisão humana, preferencialmente cega, para confirmar ou contestar as notas e registrar discordâncias. A coluna vazia da exportação original continua disponível para essa finalidade.
