# Histórico

## Não lançado
- O CSV avançado rejeita registros com largura divergente e cabeçalhos vazios; aspas estruturalmente inválidas encerram o processamento sem sobrescrever o relatório anterior.

## 0.1.0
- Medianas de latências finitas grandes não transbordam na interpolação.
- Escores não representáveis são rejeitados, sem relatório parcial.
- Validação rejeita controles C1 e Unicode incompleto nos campos de identidade.
- Pacote fonte reproduzível e regressões de integridade.
