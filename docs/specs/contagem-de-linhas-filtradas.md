# Contagem de linhas filtradas

O relatório precisa explicar a diferença entre o número de entradas, as linhas analisadas e as rejeitadas.

- Contar uma linha em `filtered_rows` somente se for válida, mas não corresponder ao filtro de serviço.
- Em JSON, `input_rows = accepted_rows + rejected_rows + filtered_rows`; resumo e Markdown mostram o mesmo valor filtrado.
- Sem filtro, o novo contador é zero. Linhas inválidas continuam rejeitadas independentemente do filtro.
- Não mudar incidentes, SARIF, códigos de saída nem o analisador legado.
