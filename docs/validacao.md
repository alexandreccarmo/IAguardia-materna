# Validação realizada

Data de referência: 19/12/2026. Ambiente local: macOS arm64, Python 3.12.16. Evidências de software não equivalem a validação clínica.

## Verificações executadas

- Suíte local: **56 testes aprovados**, cobertura de linhas do pacote Python de **96.4%**. Cobertura não mede validade clínica nem qualidade semântica das respostas.
- Docker Linux arm64: imagem construída com PyTorch somente CPU; **49 testes aprovados na imagem validada antes da inclusão da rubrica documental**. Preparação automática concluída, painel saudável e endpoint local de saúde respondendo HTTP 200. Os volumes persistem entre reinicializações.
- Ruff e `pip check`: aprovados.
- Notebook único `Guardia_AI_completo.ipynb`: reúne dados e modelos, RAG e avaliação e fluxo com revisão humana. A sequência completa, agora com 18 blocos Python incluindo a rubrica, foi executada em kernel Jupyter local, de cima para baixo, com 56 testes aprovados. O link e a preparação do Colab estão disponíveis no README; a execução na conta do grupo foi confirmada pelo usuário, conforme registro abaixo.
- Colab: o usuário confirmou que o notebook completo executou até o final na sua conta após disponibilizar o diretório `src` na sessão. Esse ajuste está incorporado à célula de preparação versionada. Não foi importada uma cópia das saídas dessa execução do Colab; as saídas versionadas provêm da validação local.
- OpenAI real: chamada concluída com gpt-6.1-terra. O modelo inicialmente considerado gpt-5-mini não estava mais disponível; a configuração foi corrigida e o modelo ativo foi testado.
- Fluxo completo real: ML + FAISS/BM25 + OpenAI + persistência executados com caso fictício; quatro fontes; sem bloqueio de citação; status pendente de revisão humana, como previsto. Evidência: `reports/end_to_end_validation.json`.
- Azure: adaptador e contrato testados com cliente simulado; serviço real não executado por ausência de credenciais. Não há claim de OCR na nuvem validado.
- PDF: gerado dos resultados e inspecionado visualmente em páginas renderizadas.

## Resultados observados

Modelo selecionado: random_forest. F1 macro de teste: 0.628. Recall high risk: 0.773. Nenhum perfil observado cruza treino e teste; independência por paciente não é verificável.

Recuperação híbrida em 20 perguntas de desenvolvimento: Hit@4 0.950, MRR 0.808. BM25 isolado atingiu Hit@4 0,950 e MRR 0,825, superior na ordenação desta amostra. Não alegamos ganho da busca híbrida.

A primeira execução real de cinco pares com/sem RAG reteve duas respostas com RAG por identificador de documento em vez de trecho. Ajustamos o contexto e o prompt para tornar o identificador inequívoco. A execução anterior foi preservada. Na segunda execução, as cinco respostas com RAG passaram no contrato de citação; as cinco sem RAG declararam insuficiência de evidências. Uma revisão documental por IA, não cega, preencheu posteriormente uma rubrica separada para as dez respostas desse snapshot: três respostas com RAG têm citações literais parciais e duas têm cobertura incompleta. Não foram encontrados fatos contraditos pelas páginas consultadas; isso não mede validade clínica. A comparação não prova superioridade geral do RAG. A exportação original preserva campos vazios para uma revisão humana independente.

## Pendências da entrega acadêmica

- Revisão humana independente da rubrica documental por IA: recomendada para confirmar ou contestar as notas; ainda não realizada. A análise documental com notas, referências e justificativas está concluída.
- Validar Azure real se o grupo decidir apresentar OCR na nuvem.
- Salvar as saídas da execução do grupo que serão usadas na entrega; novas respostas geradas exigem uma nova rubrica, sem reutilizar notas do snapshot.
- Gravar e publicar o vídeo de até 15 minutos e submeter os links na plataforma institucional.
