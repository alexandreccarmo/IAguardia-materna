# Fontes, atribuição e licenças dos dados

## Maternal Health Risk

Marzia Ahmed (2020). *Maternal Health Risk* [Dataset]. UCI Machine Learning Repository. DOI: [10.24432/C5DP5D](https://doi.org/10.24432/C5DP5D). Licença [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

`raw/maternal_health.csv` reproduz o CSV distribuído pela UCI. O projeto aplica tratamento em memória, registra o hash do arquivo e documenta remoção de repetições e linhas incoerentes. Não modifica silenciosamente o arquivo bruto.

## Documentos oficiais e trechos derivados

Ministério da Saúde (2022). *Manual de Gestação de Alto Risco*. Brasília: Ministério da Saúde. ISBN 978-65-5993-312-9. Licença declarada na página física 4: **Creative Commons Atribuição–NãoComercial–CompartilhaIgual 4.0 Internacional**.

Ministério da Saúde (2025). *Guia prático de cuidado à mulher em situação de violência*, versão preliminar, 1ª edição eletrônica. Licença declarada na página física 3: **Creative Commons Atribuição–NãoComercial–CompartilhaIgual 4.0 Internacional**.

Os recortes textuais de `knowledge/chunks.json` e as citações documentais nas amostras de avaliação mantêm a atribuição e os termos [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). A transformação consiste em extração de texto, normalização de espaços e divisão por página e trecho; nenhum endosso dos autores é sugerido.

URLs originais, edições, páginas selecionadas e hashes estão em `sources.json` e `knowledge/provenance.json`. Os PDFs integrais são obtidos das fontes oficiais e ficam fora do Git. A licença dos dados de terceiros não se estende automaticamente ao código autoral ou às bibliotecas utilizadas.
