# Validação realizada

Data de referência: 19/12/2026. Ambiente local: macOS arm64, Python 3.12.16. Evidências de software não equivalem a validação clínica.

## Verificações executadas

- Suíte local: **49 testes aprovados**, cobertura de linhas do pacote Python de **96.4%**. Cobertura não mede validade clínica nem qualidade semântica das respostas.
- Docker Linux arm64: imagem construída com PyTorch somente CPU; **49 testes aprovados na imagem final**. Preparação automática concluída, painel saudável e endpoint local de saúde respondendo HTTP 200. Os volumes persistem entre reinicializações.
- Ruff e `pip check`: aprovados.
- Notebook único `Guardia_AI_completo.ipynb`: reúne dados e modelos, RAG e avaliação e fluxo com revisão humana. A sequência completa é validada em kernel Jupyter local, de cima para baixo. A execução na conta Google Colab do grupo continua pendente; o link e a preparação desse ambiente estão disponíveis no README.
- OpenAI real: chamada concluída com gpt-6.1-terra. O modelo inicialmente considerado gpt-5-mini não estava mais disponível; a configuração foi corrigida e o modelo ativo foi testado.
- Fluxo completo real: ML + FAISS/BM25 + OpenAI + persistência executados com caso fictício; quatro fontes; sem bloqueio de citação; status pendente de revisão humana, como previsto. Evidência: `reports/end_to_end_validation.json`.
- Azure: adaptador e contrato testados com cliente simulado; serviço real não executado por ausência de credenciais. Não há claim de OCR na nuvem validado.
- PDF: gerado dos resultados e inspecionado visualmente em páginas renderizadas.

## Resultados observados

Modelo selecionado: random_forest. F1 macro de teste: 0.628. Recall high risk: 0.773. Nenhum perfil observado cruza treino e teste; independência por paciente não é verificável.

Recuperação híbrida em 20 perguntas de desenvolvimento: Hit@4 0.950, MRR 0.808. BM25 isolado atingiu Hit@4 0,950 e MRR 0,825, superior na ordenação desta amostra. Não alegamos ganho da busca híbrida.

A primeira execução real de cinco pares com/sem RAG reteve duas respostas com RAG por identificador de documento em vez de trecho. Ajustamos o contexto e o prompt para tornar o identificador inequívoco. A execução anterior foi preservada. Na segunda execução, as cinco respostas com RAG passaram no contrato de citação; as cinco sem RAG declararam insuficiência de evidências. Essa comparação de desenvolvimento não prova ganho semântico: as notas da rubrica continuam vazias para revisão humana.

## Pendências da entrega acadêmica

- Revisar os pares da LLM com a rubrica e registrar avaliador, notas e justificativas.
- Validar Azure real se o grupo decidir apresentar OCR na nuvem.
- Abrir e revisar os notebooks na conta Colab do grupo depois da publicação dos arquivos.
- Gravar e publicar o vídeo de até 15 minutos e submeter os links na plataforma institucional.
