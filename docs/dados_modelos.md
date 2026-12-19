# Dados, experimentos e limites

## Base real

Maternal Health Risk, Ahmed (2020), DOI 10.24432/C5DP5D, UCI, CC BY 4.0. CSV versionado com atribuição; sem necessidade de autorização de prontuários reais para a demonstração. Coleta em Bangladesh, fora da população brasileira.

O CSV distribuído tem 1014 linhas, apesar de a página do repositório informar 1013. Identificamos 562 repetições exatas excedentes, 416 perfis únicos e 35 perfis com rótulos divergentes. São seis variáveis e três rótulos: `low risk`, `mid risk`, `high risk`.

| Variável | Unidade UCI | Interface |
|---|---|---|
| Age | anos | anos |
| SystolicBP / DiastolicBP | mmHg | mmHg |
| BS | mmol/L | mg/dL, dividido pelo fator aproximado 18 |
| BodyTemp | °F | °C, convertido por C × 9/5 + 32 |
| HeartRate | bpm | bpm |

Rótulos de risco não são evolução clínica observada. O modelo não é validado para prever mortalidade, pré-eclâmpsia, complicações futuras ou ocorrência de violência.

## Tratamento

1. Validar colunas, tipos, ausência de nulos e domínio dos rótulos.
2. Retirar repetições exatas, mantendo transparência sobre o tamanho efetivo da base.
3. Retirar frequência cardíaca inferior a 20 e pressão sistólica não superior à diastólica. Não transformar o valor 7 em 70 sem evidência da fonte.
4. Preservar extremos plausíveis e rótulos divergentes. Não usar IQR como justificativa automática para eliminar quem mais precisa de atenção.
5. Construir grupos pelos seis valores numéricos, sem olhar o rótulo.

**Não existe identificador de paciente ou data.** Grupos por perfil evitam perfis iguais nas duas partições, mas não garantem independência por mulher, centro de saúde ou período. Essa limitação é mantida no relatório.

## Desenho experimental

Seed 42. Um fold de `StratifiedGroupKFold(n_splits=5)` fica reservado como teste. Os outros dados passam por validação interna em quatro folds agrupados. Imputação e StandardScaler ficam no Pipeline e são ajustados dentro de cada fold. Não há SMOTE fora de fold nem avaliação em duplicatas já vistas.

- **DummyClassifier:** classe majoritária, referência mínima de comparação.
- **Regressão Logística balanceada:** modelo linear, regularização comparada por validação.
- **Random Forest balanceada:** relações não lineares, comparação de profundidade e tamanho mínimo de folha.

A seleção é por **F1 macro da validação**, para evitar esconder uma das três classes. O teste é consultado depois da escolha e apresenta precisão, recall e F1 por classe. O recall de `high risk` é discutido separadamente: falso negativo pode omitir um caso importante, enquanto falso positivo pode aumentar encaminhamentos desnecessários. O rótulo da UCI não equivale a uma recomendação de encaminhamento.

O intervalo percentil de 95% usa 300 reamostragens por perfil no teste. Ele expressa incerteza amostral condicional ao modelo escolhido; não incorpora toda a incerteza de seleção, rotulagem ou mudança de população.

## Explicabilidade e anomalias

SHAP usa o modelo efetivamente selecionado e uma amostra de fundo do treino. Contribuições não são causas clínicas. O Isolation Forest aprende no treino e sinaliza combinações atípicas; atipicidade não é sinônimo de gravidade. Faixas fora da distribuição são bloqueios à aprovação da análise, não números corrigidos silenciosamente.

## Reproduzir e revisar

```bash
python -m guardia train
python -m guardia report
```

`reports/metrics.json` registra SHA-256 do CSV, seed, tamanhos e sobreposição de partições, parâmetros escolhidos, métricas e intervalo. `artifacts/split.json` preserva índices da base tratada. Gráficos e PDF são produzidos por código; não se deve copiar manualmente métricas antigas para as conclusões.

O parte de dados e modelos do notebook completo discute distribuições, medianas por classe, correlações e erros observados. Uma diferença entre grupos não demonstra causalidade. Ausência de informação não é evidência de ausência de doença.
