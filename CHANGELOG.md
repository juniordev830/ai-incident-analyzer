# Histórico

## Não lançado
- Mudanças de metadados durante a leitura ou troca detectável do caminho abortam a análise antes de substituir relatórios anteriores.
- A saída de relatório recusa destinos especiais e múltiplos links físicos, preserva mudanças concorrentes detectadas e evita caminhos privados em falhas de E/S.
- A leitura compartilhada rejeita entradas especiais, links simbólicos finais e UTF-8 inválido; o limite de 20 MiB vale também no comando legado e nos leitores CSV/JSONL, sem expor caminhos na mensagem de leitura.
- O CSV avançado rejeita registros com largura divergente e cabeçalhos vazios; aspas estruturalmente inválidas encerram o processamento sem sobrescrever o relatório anterior.

## 0.1.0
- Medianas de latências finitas grandes não transbordam na interpolação.
- Escores não representáveis são rejeitados, sem relatório parcial.
- Validação rejeita controles C1 e Unicode incompleto nos campos de identidade.
- Pacote fonte reproduzível e regressões de integridade.
