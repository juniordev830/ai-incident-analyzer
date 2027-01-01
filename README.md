# AI Incident Analyzer

**Navegação** · [Estado](#estado) · [Como executar](#como-executar) · [Testes](#testes) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

Detector estatístico de anomalias de latência a partir de CSV de logs (`service,latency_ms`), com baseline por serviço e escore z. **Este MVP usa estatística descritiva, não modelo de IA treinado**.

## Mapa da arquitetura

<!-- mapa-arquitetura: referencia-2026-12-17 -->

A [CLI avançada](incident_cli.py) analisa registros locais com métodos estatísticos, sem modelo treinado. O [comando original](analyzer.py) mantém seu detector
próprio e compartilha com a CLI avançada a [leitura local limitada e verificada antes e depois da leitura](input_files.py).

```mermaid
flowchart TD
  subgraph MAPA["Fluxo do projeto"]
    A("Latências em CSV ou JSONL<br/>examples/latencies.csv")
    B("CLI avançada e leitura<br/>incident_cli.py")
    C("Validação, baseline finito e incidentes<br/>incident_engine.py")
    D("Seleção de formato, contagens agregadas e células Markdown literais<br/>incident_cli.py e incident_engine.py")
    E("Terminal ou publicação de relatório validada<br/>JSON, JSON agregado, resumo, Markdown ou SARIF")
    A -->|"alimenta"| B
    %% import-map:start
    MOD_0("Módulo local<br/>analyzer.py")
    MOD_1("Módulo local<br/>input_files.py")
    MOD_0 -->|"importa"| MOD_1
    B -->|"importa"| C
    B -->|"importa"| MOD_1
    %% import-map:end
    C -->|"devolve análise para"| D
    D -->|"emite"| E
  end
  classDef card fill:#f1f3ff,stroke:#8b80ad,color:#222440
  classDef output fill:#e6f4ea,stroke:#82a993,color:#20362b
  class A,B,C,D card
  class E output
  style MAPA fill:#e4e8fb,stroke:#9b8cba,color:#232642
```

As setas **importa** são geradas a partir dos imports Python locais. Para
atualizá-las, execute `python tools/update_architecture.py`; com `--check`,
o comando verifica o mapa sem gravar. O GitHub Actions verifica divergências
nos PRs. Na `main`, todo push confere o mapa para não perder uma atualização
quando um commit posterior não altera código. Se houver diferença, disponibiliza
o patch e tenta abrir um PR separado, sem alterar diretamente a `main`.
O restante do diagrama é mantido manualmente.


## Estado

**MVP funcional / projeto inicial de portfólio.** Implementa o núcleo descrito abaixo, mas não é produto pronto para produção.

## Como executar

Use Python 3.12, a versão validada no CI. Os dois comandos usam apenas a
biblioteca padrão e processam arquivos locais.

```bash
python analyzer.py examples/latencies.csv
python analyzer.py examples/latencies.csv --threshold 2.3
```

Use `--threshold` para definir o escore z mínimo. O padrão é 2,5 e o valor deve ser positivo e finito. Ajustar o limiar altera a sensibilidade e deve ser validado com dados representativos.

### Primeiro diagnóstico com dados fictícios

O CSV de exemplo tem oito medições de um serviço fictício: sete próximas a
100 ms e uma de 1.000 ms. Execute:

```bash
python incident_cli.py examples/latencies.csv --format summary
```

O resumo deve mostrar `Accepted: 8`, `Rejected: 0` e `Critical: 1`. A
linha `[CRITICAL]` aponta a oitava medição (o cabeçalho não é um registro
de dados). Por padrão, o comando sai com código 0: ele relata o incidente,
mas não trata sua presença como falha de uma política.

Para transformar o mesmo diagnóstico num controle automatizado de latência,
rode o comando abaixo. No exemplo, o código esperado é 3, e o resumo
continua disponível. O código 2 indicaria erro de entrada ou configuração,
não um incidente detectado.

```bash
status=0
python incident_cli.py examples/latencies.csv --format summary --fail-on critical || status=$?
printf 'Código de saída: %s\n' "$status"
```

Use somente dados sintéticos nesse exercício. O limiar e a classificação do
exemplo não definem uma política adequada para serviços reais.

## Testes

```bash
python -m unittest discover -s tests -v
```

O GitHub Actions executa os testes automaticamente em pushes e pull requests.

## Segurança e limitações

Não recebe telemetria remota. Use somente logs autorizados, sem PII; o aplicativo não anonimiza os campos. Z-score pode falhar com tendências, picos e distribuição assimétrica; precisa de janela temporal e validação antes de alertas reais.

## Evolução planejada

Integrar coleta OpenTelemetry, Isolation Forest ou modelos apropriados, precisão/recall e dashboard de incidentes.

---
Projeto de Engenharia de Software mantido na conta [juniordev830](https://github.com/juniordev830).

## Guia para contribuir

Veja o [roteiro de testes e manutenção](docs/GUIA_DE_VALIDACAO.md) para validar mudanças com comandos e cenários específicos deste projeto.

### Validação do CSV de entrada

O arquivo deve ter cabeçalho contendo as colunas `service` e `latency_ms`. Cabeçalhos ausentes, vazios ou com colunas obrigatórias faltando são rejeitados com erro de CLI, em vez de produzir relatório vazio que poderia ser interpretado como ausência de incidentes. Registros com valores individuais inválidos continuam descartados pelo analisador conforme as regras existentes.

## Análise avançada de incidentes

O comando original `analyzer.py` permanece compatível. Para análise avançada,
utilize `incident_cli.py`, sem dependências externas:

```bash
python incident_cli.py examples/latencies.csv --method mad --min-samples 5
python incident_cli.py examples/latencies.csv --method iqr --format summary
python incident_cli.py examples/latencies.csv --format aggregate-json
python incident_cli.py examples/latencies.csv --format coverage-json
python incident_cli.py examples/latencies.csv --format ordering-json
python incident_cli.py examples/latencies.csv --method zscore --format markdown
python incident_cli.py examples/latencies.csv --format sarif --output report.sarif
python incident_cli.py examples/latencies.csv --fail-on critical
python incident_cli.py events.jsonl --input-format jsonl --cooldown-seconds 60
```

O formato optativo `aggregate-json` mostra apenas contagens de entradas, aceitas, filtradas, rejeitadas por motivo e incidentes por severidade, supressões e quantidade de serviços. Omite configuração, nomes de serviços, linhas, latências, IDs e timestamps individuais. Mantém filtros, validação, códigos de saída e gravação segura; não altera a entrada. Contagens de grupos pequenos ainda podem permitir inferências: não garante anonimização.

Use `coverage-json` para distinguir ausência de incidentes de falta de amostras prévias. O relatório separa linhas aceitas em aquecimento (até `--min-samples` por serviço) e avaliadas (incluindo ocorrências suprimidas pelo cooldown), e conta serviços com e sem avaliação. Também informa linhas filtradas/rejeitadas, sem revelar nomes, identificadores ou latências. Os filtros e a política de saída `--fail-on` continuam vigentes; a cobertura mede observações avaliadas, não precisão nem cobertura de testes. Não é garantia de anonimato.

O formato `ordering-json` diagnostica a cobertura temporal: conta linhas aceitas com e sem timestamp válido e separa serviços e linhas que usam ordem cronológica daqueles que usam a ordem de entrada. Um único timestamp ausente faz todo o serviço usar a ordem de entrada. Não expõe timestamps, nomes nem detalhes individuais. Mantém validação, filtros e `--fail-on`; não certifica a ordem real dos eventos nem garante anonimização.


O SARIF aponta para a primeira linha física de cada registro CSV, mesmo quando o arquivo tem linhas vazias ou campos entre aspas que ocupam várias linhas. O número do registro no JSON continua independente da formatação do CSV.

O resumo em Markdown mostra, no topo, as contagens de incidentes críticos e avisos. Elas correspondem a `severity_counts` no JSON e não incluem alertas suprimidos pelo cooldown.

Os dados podem conter `service,latency_ms,timestamp,request_id`. As duas primeiras
colunas são obrigatórias. `timestamp` é ISO 8601 com fuso horário e é opcional.
Para JSONL, cada linha deve ser um objeto com os mesmos campos. Linhas inválidas
são contabilizadas por motivo sem imprimir o conteúdo sensível; `--strict`
interrompe na primeira linha inválida. No CSV avançado, registros com número de campos diferente do cabeçalho são rejeitados como `invalid_row` (inclusive quando faltam campos opcionais); valores opcionais vazios continuam aceitos. Cabeçalhos com colunas vazias e erros estruturais de aspas encerram o processamento com código 2, sem substituir um relatório existente. Campos válidos entre aspas, incluindo multilinhas, mantêm a localização original no SARIF.

O motor usa **somente amostras anteriores** à observação para construir a
referência de latência de cada serviço. Para fluxos inteiramente datados,
ordena as observações por instante; nos demais casos mantém a ordem de entrada.
Os métodos disponíveis são desvio absoluto mediano (`mad`), desvio-padrão
(`zscore`) e intervalo interquartil (`iqr`). A janela móvel evita
que dados muito antigos dominem a referência. O cooldown reduz
alertas repetidos de um mesmo serviço, sem descartar amostras do histórico.

O relatório contém contagens de entradas aceitas, rejeitadas e excluídas pelo filtro de serviço, percentis P50,
P95 e P99, tendência entre metades do fluxo, incidentes com IDs estáveis,
pontuação, severidade e localização no arquivo para integração SARIF.

O campo `filtered_rows` no JSON conta apenas linhas válidas excluídas por
`--service`. O mesmo valor aparece no resumo de terminal e no Markdown.
Linhas inválidas são contabilizadas como rejeitadas, mesmo com o filtro ativo.

**Códigos de saída:** `0` = processamento válido sem violar a política;
`2` = entrada ou configuração inválida; `3` = incidente igual ou superior
à severidade configurada em `--fail-on`. `--fail-on none` é o padrão.

**Segurança:** processamento exclusivamente local e leitura dos arquivos
fornecidos; não há conexão de rede, coleta remota, execução de comandos ou
aprendizado de máquina. Os relatórios incluem nomes de serviços e métricas,
portanto revise-os antes de publicar. Os dois comandos limitam a entrada a
20 MiB efetivamente lidos. O comando legado aceita até 100 mil registros; a
CLI avançada usa esse padrão e permite configurar `--max-rows` até 1 milhão. Arquivos no limite de bytes são aceitos se forem válidos;
arquivos maiores, ausentes, diretórios, FIFOs e links simbólicos no último
componente são rejeitados com código 2. Dados UTF-8 inválidos também são
rejeitados antes da análise, sem reproduzir caminhos ou bytes inválidos na
mensagem de erro da leitura. Para o comando avançado, a falha preserva o
relatório anterior. Use um arquivo real em um diretório confiável: a
leitura compara identidade, tamanho e horários do descritor e do caminho
quando disponíveis; mudanças detectadas abortam a análise sem produzir
um relatório parcial. Essas verificações não são uma trava de arquivo: não
garantem detectar todas as alterações concorrentes, especialmente se os
metadados não mudarem, nem a integridade de diretórios ancestrais.
Na CLI avançada, `--output` aceita um caminho novo ou um arquivo regular
existente sem múltiplos links físicos. Recusa links simbólicos, FIFOs,
diretórios e outros destinos especiais sem substituí-los. Antes da troca
atômica, o programa confere novamente a identidade e os metadados do destino;
alterações concorrentes detectadas interrompem a gravação. Falhas de E/S
na escrita ou limpeza geram diagnóstico genérico sem caminhos privados.
Para caminhos inicialmente ausentes, a publicação usa um link físico exclusivo
no mesmo diretório: se outro escritor criar o destino após a conferência, ele
é preservado e a operação falha. O sistema de arquivos deve aceitar links
físicos. Para arquivos existentes, a conferência não é atômica com a
substituição: mantenha o diretório confiável e evite gravações simultâneas
no mesmo relatório.

O detector não substitui uma plataforma de observabilidade: distribuições
multimodais, dados ausentes e mudanças de carga podem gerar falsos alertas.

A cobertura automatizada inclui parsing, estatísticas, janelas causais,
ordenamento temporal, cooldown, severidade, filtros, JSON/Markdown/SARIF,
CLI e escrita atômica de relatórios.

## Proteção dos relatórios e contagens agregadas

O analisador rejeita nomes de serviço e identificadores de requisição que contenham caracteres de controle (incluindo novas linhas, tabulações e sequências de escape). Isso reduz o risco de forjar linhas no relatório de terminal. Entradas inválidas são contabilizadas por motivo, sem reproduzir o texto rejeitado. O JSON avançado também fornece `severity_counts` com as contagens de incidentes `critical` e `warning`. São melhorias de segurança e observabilidade do processamento offline, não detecção por IA treinada.

O detector legado agora valida os tipos dos registros, rejeita latências booleanas, nomes de serviços vazios ou com caracteres de controle e limita a 100.000 entradas tanto a API quanto a leitura CSV. Esse limite evita que arquivos enormes sejam apresentados como relatórios inofensivos.

## Código e roteiro de estudo

Como um grupo de amostras muito pequeno afeta a utilidade de um escore z? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

## Integridade numérica e pacote fonte 0.1.0

Medianas de latências não negativas são calculadas por interpolação sem somar
dois valores extremos. Escores que ultrapassam o intervalo finito retornam
erro (código 2), preservando o relatório anterior. JSON e SARIF não permitem
NaN ou infinito. Controles C0/C1 e Unicode incompleto são rejeitados em nomes
e identificadores. As saídas ainda podem identificar serviços. O relatório Markdown apresenta
os nomes como texto literal nas duas tabelas: pontuação ASCII é codificada
(e o separador de colunas é escapado), evitando interpretá-la como links,
HTML ou formatação. O JSON mantém os nomes originais. Isso não é uma garantia
geral de sanitização HTML: use diretórios e renderizadores confiáveis.

```bash
python tools/package_source.py
python tools/verify_source.py
python tools/benchmark.py
```

O ZIP reproduzível inclui fontes, testes, documentação e exemplo existente,
sem runtime, dados pessoais ou dependências instaladas. A verificação compara
duas gerações e executa a suíte e ambos os comandos após extração independente,
inclusive a política de severidade e a preservação da entrada. Para reverter,
use o commit anterior em pasta separada. Não há licença autoral declarada;
o pacote serve à validação privada pelo mantenedor, não à redistribuição comercial.

Medição local Python 3.12, Linux, depois de uma rodada de aquecimento, mediana
de três execuções do motor, sem I/O: 10 / 1.000 / 5.000 linhas sintéticas,
respectivamente 0,066 / 6,971 / 35,760 ms. Não é SLA nem avaliação em produção.
Veja [o histórico](CHANGELOG.md).
