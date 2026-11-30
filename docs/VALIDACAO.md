# Conferência do enunciado

O desafio exige uma solução Python para movimentações financeiras e consulta de saldo consolidado, com justificativa das decisões arquiteturais. O professor permite escolher estrutura e tecnologias; não exige microsserviços, interface gráfica, banco específico nem implantação de infraestrutura de produção. A interface web é um complemento. O protótipo não é um sistema bancário certificado.

## 1. Requisitos de negócio

| Requisito do enunciado | Evidência | Situação |
|---|---|---|
| Registrar movimentações (créditos e débitos) nas contas de clientes | `service.py`, `POST /api/movimentacoes`, interface, testes de consolidado e saldo insuficiente | Implementado e testado |
| Consultar posição consolidada de um cliente em determinado momento | `consultar` em `service.py`, `GET /api/clientes/{cliente}/saldo?ate=...`, consulta histórica na interface | Implementado e testado |
| Operar de forma confiável diante de instabilidade, alta demanda e falhas parciais | Transações, WAL, índice, chave única, timeout e resposta 503; Arquitetura §§ 5, 6 e 8 | Consistência e falhas locais testadas; alta disponibilidade e escala bancária propostas, não demonstradas em produção |

## 2. Decisões técnicas esperadas

| Ponto pedido | Onde está explicado | Situação |
|---|---|---|
| Estrutura (aplicações, camadas, módulos) | [Arquitetura](ARQUITETURA.md) § 2 e diagrama do protótipo | Documentado e implementado |
| Tecnologias, frameworks, padrões e justificativas | Arquitetura §§ 2–4: monólito, FastAPI, SQLite, SQL, histórico de lançamentos e alternativas | Documentado |
| Consistência de dados, concorrência e falhas | Arquitetura §§ 4–5: ACID, BEGIN IMMEDIATE, idempotência, rollback, UTC | Documentado e testado localmente |
| Alta demanda e indisponibilidade parcial | Arquitetura §§ 6 e 8: balanceamento, PostgreSQL, replicação, failover, trade-offs e testes necessários | Proposta documentada; não implantada |
| Proteção de dados sensíveis | Arquitetura § 7: controle local, acesso individual/TLS/criptografia na evolução | Proteção básica implementada; controles bancários propostos |
| Documentação para manutenção por outra pessoa | README, arquitetura, modelo de dados, contrato da API, testes, limitações | Incluída no projeto |

## 3. Requisitos obrigatórios de entrega

| Requisito | Evidência | Situação |
|---|---|---|
| Implementação em Python | `main.py`, `service.py`, `database.py` | Implementado |
| Código em repositório público no GitHub | Instruções de publicação no README | Pendente de publicação |
| README com instruções claras para executar localmente | Windows/PowerShell, Linux/macOS, demonstração e solução de problemas | Incluído |
| Toda documentação dentro do repositório | README e pasta `docs/` | Arquivos incluídos; publicação pendente |
| Código-fonte sem erros e warnings | `compileall` e `unittest` com `-W error` | Validado no ambiente abaixo; repetir no computador de entrega |

## 4. Evidências da revisão

Ambiente efetivamente usado: Linux, Python 3.13.5, FastAPI 0.128.2, Starlette 0.50.0, HTTPX 0.28.1, Uvicorn 0.48.0 e SQLite local. Node.js 22.16.0 foi usado apenas para verificar a sintaxe do JavaScript; não é requisito de execução.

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

Comandos executados:

```bash
python -W error -m compileall -q main.py database.py service.py tests
python -W error -m unittest discover -s tests -v
node --check static/app.js
```

Resultado: compilação sem avisos/erros reportados; 13 testes aprovados, zero falhas e zero erros; sintaxe JavaScript aprovada. Os testes da API utilizam HTTPX diretamente com ASGITransport, executando o ciclo de vida da aplicação e um banco temporário. Não utilizam o TestClient do Starlette, evitando o caminho que gera o warning sobre httpx2. O README também registra a correção para a versão anterior.

## 5. Limites e verificações antes da entrega

- A revisão não foi executada em Windows/Python 3.14. O workflow prevê Windows e Linux com Python 3.12, 3.13 e 3.14, mas só será executado quando publicado. Confira o resultado local e na aba Actions.
- A entrega dos arquivos da interface pela API e a sintaxe JavaScript foram verificadas; não houve teste completo de interação em navegador. Execute a demonstração do README.
- Não foram realizados benchmark bancário, teste de infraestrutura distribuída, auditoria de segurança ou validação PostgreSQL. O SQLite permite um escritor por vez; o 503 é uma falha controlada, não disponibilidade contínua.
- A chave compartilhada é apenas para demonstração, sem autenticação individual. Os dados são fictícios. Não exponha o servidor à internet.
- A publicação em repositório público é obrigatória e não pode ser considerada concluída apenas com um ZIP.

Conclusão: os tópicos de arquitetura solicitados estão documentados. As funcionalidades principais do protótipo foram verificadas. A publicação pública, a validação no ambiente de entrega e a demonstração visual continuam pendentes. Não há garantia de nota ou de adequação a produção bancária real.
