# Guia de validação — AI Incident Analyzer

## Estado e abrangência

Detector de outliers de latência com estatísticas por serviço; não utiliza um modelo de IA treinado.

## Fontes para revisão

`analyzer.py`, `examples/latencies.csv` e `tests/test_analyzer.py`.

## Comandos de verificação

`python -m unittest discover -s tests -v`; `python analyzer.py examples/latencies.csv --threshold 2.3`.

Os testes automatizados devem ser revisados junto do código. Caso não tenham sido executados, registrar essa limitação no PR.

## Matriz de regressão

Tratar amostras únicas, desvio padrão zero, valores não finitos, limite exato do threshold e serviços com pouca observação.

A fronteira de arquivos deve ser exercitada com dados fictícios:
`python -m unittest discover -s tests -p test_input_files.py -v`.
Verificar a aceitação de 20 MiB exatos, rejeição de 20 MiB + 1, FIFOs
(em sistemas compatíveis), links simbólicos, caminho ausente e UTF-8 inválido
nos dois comandos, sem revelar nome de arquivo ou substituir relatório válido.

A escrita de relatório é testada em `test_incident_cli.py`, com
destinos especiais e aliases físicos, erros de E/S simulados e alteração
concorrente detectada. Verifique que o relatório anterior não seja
substituído nestes casos e que temporários sejam removidos. A verificação
não garante exclusão mútua entre escritores. Para um destino inicialmente
ausente, simule uma criação concorrente após a última conferência: a
publicação exclusiva deve preservar o novo arquivo e limpar o temporário.

## Próximo incremento fundamentado

Adicionar janelas temporais e métricas de avaliação com amostras sintéticas antes de promover alertas como confiáveis.

## Critérios de contribuição

- [ ] Alteração atende comportamento verificável.
- [ ] Foi criada evidência de teste ou procedimento reproduzível.
- [ ] Nenhuma credencial ou dado pessoal foi versionado.
- [ ] O PR identifica claramente o que mudou e o que ainda falta.

### Cobertura da avaliação

`python incident_cli.py examples/latencies.csv --format coverage-json` separa
as linhas aceitas entre aquecimento e avaliação. A primeira observação
avaliável de um serviço vem *depois* de `--min-samples` observações aceitas;
linhas inválidas/filtradas não contam. Um resultado de zero incidentes não
significa que todas as linhas foram avaliadas. O formato não imprime os
serviços, parâmetros ou latências individuais e mantém a política de
`--fail-on`; agregados podem ser sensíveis.

O diagnóstico `--format ordering-json` permite conferir se os serviços foram ordenados cronologicamente ou pela ordem de entrada, sem publicar nomes ou timestamps. As contagens devem reconciliar com as linhas aceitas; filtros, validação estrita e política de saída permanecem ativos.
