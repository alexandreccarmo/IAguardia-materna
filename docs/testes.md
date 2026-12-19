# Testes documentados

Os testes explicam em docstrings o comportamento protegido e utilizam fixtures locais. O professor não precisa de chave, rede ou GPU para executá-los.

```bash
python -m pytest -q
python -m pytest --cov=guardia --cov-report=term-missing
ruff check .
ruff format --check .
```

No Docker: `docker compose run --rm guardia python -m pytest -q`.

## Organização

| Arquivo | Comportamento protegido |
|---|---|
| `test_data_ml.py` | Contrato da base, conversão de unidades, nulos e infinitos, auditoria, tratamento, perfis sem sobreposição, treinamento isolado, SHAP do modelo escolhido e métricas por classe |
| `test_rag_llm.py` | Trechos com proveniência, acentuação, filtro por domínio, FAISS real com vetores determinísticos de teste, referências inventadas, citações inexistentes, sinalização de prescrição e erro real de provedor |
| `test_workflow_storage.py` | Interrupção real do grafo, retomada por nova instância, revisão obrigatória, bloqueio de aprovação, SQL parametrizado, upsert e redução de identificadores antes do checkpoint |
| `test_ocr_report_ui.py` | Limites de upload, leitura local, contrato do SDK Azure, PDF de resultados e jornada pela interface Streamlit com revisão |
| `test_delivery.py` | Notebooks Python válidos e documentados, aquisição do CSV sem rede e exportação de avaliação humana sem notas inventadas |

## O que é real e o que é simulado

- O treinamento nos testes usa o CSV público real e gera artefatos em uma pasta temporária; não usa o `.joblib` existente na máquina do autor.
- O LangGraph e seus checkpoints SQLite são reais. O teste reabre o serviço antes de retomar a revisão.
- O FAISS é real no teste de contrato. O encoder desse teste é determinístico e inventado, sem pretensão de medir qualidade semântica. A avaliação com E5 real é registrada separadamente.
- A interface é executada por `streamlit.testing.v1.AppTest`. Só rede e carregamento do índice são substituídos nesse teste, para manter a suíte offline.
- OpenAI e Azure têm clientes simulados nos testes unitários. Isso comprova tratamento de chamadas e falhas, não geração ou OCR na nuvem.
- Perguntas de avaliação de recuperação são autorais e verificadas contra páginas declaradas. Não são casos reais de pacientes.

## Regressões que queremos impedir

1. O mesmo perfil entrar no treino e no teste, inclusive com rótulo divergente.
2. Converter glicemia ou temperatura duas vezes, ou aceitar NaN como medida.
3. Exibir uma citação que nunca foi recuperada ou não aparece na evidência.
4. Aprovar uma resposta bloqueada apenas porque o frontend permitiu o clique.
5. Afirmar que houve revisão humana sem realmente pausar a execução.
6. Persistir um identificador reconhecido antes de aplicar redução de dados.
7. Substituir uma API indisponível por uma resposta simulada sem avisar.
8. Entregar notebook com código sem explicação anterior.

## Limites

Cobertura de linhas não mede qualidade clínica, fundamentação semântica, resistência completa a prompt injection ou anonimização. Alguns caminhos dependem de testes de integração e revisão humana. Não há objetivo de fabricar 100% de cobertura com testes que apenas repetem a implementação. Os resultados efetivamente obtidos estão em [validacao.md](validacao.md).
