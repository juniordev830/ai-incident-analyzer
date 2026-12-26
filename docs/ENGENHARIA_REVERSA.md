# Engenharia reversa e estudo — AI Incident Analyzer

## Objetivo e fluxo

Análise de padrões de latência por serviço. incident_cli.py adapta CSV e JSONL ao motor. incident_engine.py organiza eventos, rejeições e incidentes para o relatório. input_files.py compartilha a leitura local limitada com o analisador legado, validando o descritor antes de carregar a entrada UTF-8.

**Tecnologias identificadas** · Python.

**Revisão de referência** · `71d4da3bc142`.

## Mapa do código

| Caminho | Papel de leitura | Símbolos selecionados |
| --- | --- | --- |
| [input_files.py](../input_files.py) | Leitura local limitada | `open_input` |
| [analyzer.py](../analyzer.py) | Implementação | `analyze`, `read_latency_csv`, `main` |
| [incident_cli.py](../incident_cli.py) | Implementação | `parser`, `read_csv`, `reject_nonstandard_json_number`, `reject_duplicate_json_fields`, `read_jsonl`, `read_input`, `render`, `safe_write`, `run` |
| [incident_engine.py](../incident_engine.py) | Implementação | `AnalysisConfig`, `AnalysisConfig.validate`, `Event`, `Rejection`, `Incident`, `AnalysisReport`, `AnalysisReport.as_dict`, `AnalysisReport.severity_counts`, `AnalysisReport.has_incidents` |

## Configuração e referências

Referências existentes: [docs/GUIA_DE_VALIDACAO.md](GUIA_DE_VALIDACAO.md).

## Roteiro de estudo e desenvolvimento

1. Comece pelo fluxo descrito acima e localize seus pontos de entrada no mapa. Acompanhe uma entrada válida até a transformação ou a resposta.
2. Abra um teste relacionado ao fluxo e descreva qual regra ele protege. Compare o tratamento esperado para entradas válidas, inválidas e nos limites.
3. Ao adicionar uma regra, determine qual módulo controla o dado e cubra o caso nesse nível. Em seguida, confira o efeito no comando, na API ou na interface de entrada.

**Pergunta de entrevista**

Como um grupo de amostras muito pequeno afeta a utilidade de um escore z?

## Testes versionados

Arquivos para começar a leitura dos cenários de teste: [tests/test_analyzer.py](../tests/test_analyzer.py), [tests/test_incident_cli.py](../tests/test_incident_cli.py), [tests/test_incident_engine.py](../tests/test_incident_engine.py), [tests/test_strict_jsonl.py](../tests/test_strict_jsonl.py), [tests/test_threshold_cli.py](../tests/test_threshold_cli.py).

Os comandos e versões de runtime usados no CI ficam em [.github/workflows/ci.yml](../.github/workflows/ci.yml).

[Voltar ao README](../README.md).
