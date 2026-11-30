# Validação

## Requisitos funcionais e técnicos

| Requisito | Implementação |
|---|---|
| Registro de créditos e débitos | `registrar` em `service.py` e `POST /api/movimentacoes` |
| Saldo consolidado por cliente em determinado momento | `consultar` em `service.py` e `GET /api/clientes/{cliente}/saldo?ate=...` |
| Consistência, concorrência e falhas | Transações, chave única por operação, rollback, WAL e resposta HTTP 503 |
| Alta demanda e disponibilidade | Proposta de produção em [ARQUITETURA.md](ARQUITETURA.md), seções 6 e 8 |
| Segurança | Chave de acesso, validação e SQL parametrizado; controles de produção na seção 7 de arquitetura |
| Manutenção | Separação em módulos, documentação da API e testes automatizados |

## Testes automatizados

| Teste automatizado | O que comprova |
|---|---|
| `test_consolidado` | Soma duas contas de um cliente e não inclui outro cliente |
| `test_historico` | Posição antes e depois dos lançamentos, inclusive na data de referência |
| `test_valores_invalidos` | Rejeita valores inválidos, negativos e fora do limite |
| `test_saldo_insuficiente` | Impede débito sem saldo |
| `test_idempotencia` | Não duplica uma operação e rejeita reutilização da chave com outros dados |
| `test_debitos_concorrentes` | Dois débitos concorrentes não podem gastar o mesmo saldo |
| `test_reenvios_concorrentes` | Cinco reenvios simultâneos geram um único lançamento |
| `test_rollback` | Falha simulada após INSERT desfaz a transação |
| `test_persistencia` | Lançamentos continuam no arquivo após reinicialização do banco |
| `test_api_e_interface` | API, entrega de HTML/CSS/JS, autorização, respostas e movimentações |
| `test_indisponibilidade` | Falha simulada de armazenamento retorna 503 sem detalhes internos |
| `test_saldo_independente_do_limite_do_extrato` | 55 lançamentos entram no saldo, mesmo exibindo 50 no extrato |
| `test_regras_de_conta_e_tipo` | Conta inexistente e tipo inválido não geram lançamentos |

## Resultado

Ambiente: Linux, Python 3.13.5, FastAPI 0.128.2, HTTPX 0.28.1 e Uvicorn 0.48.0, com SQLite local.

- Compilação Python com `-W error`: sem erros ou avisos reportados.
- Testes automatizados: 13 aprovados, 0 falhas e 0 erros.
- Sintaxe JavaScript: validada com `node --check static/app.js`.
- Servidor HTTP: inicialização, carregamento da página e três movimentações validadas; saldo consolidado de R$ 110,00 (crédito de R$ 100, débito de R$ 25 e crédito de R$ 35 em outra conta do mesmo cliente).

Os testes da API usam HTTPX com ASGITransport e uma base temporária, sem iniciar um servidor HTTP. A entrega dos arquivos estáticos é verificada, mas não há teste automatizado das interações no navegador. Não foi realizada validação local em Windows/Python 3.14.

## Limitações

O SQLite permite um escritor por vez; o tratamento de falhas com HTTP 503 não garante disponibilidade contínua. Não foram realizados testes de carga em escala bancária, de failover ou de recuperação com PostgreSQL. A infraestrutura e os controles de segurança de produção são propostas descritas na arquitetura, não componentes implantados. A chave compartilhada e os dados fictícios destinam-se à execução local.
