# Contrato da API

Base local: `http://127.0.0.1:8000`. Todas as rotas financeiras exigem o cabeçalho `X-Chave`, configurado na variável `BANCO_CHAVE`. A interface e a documentação Swagger são públicas localmente, mas não contêm os dados financeiros sem acesso autorizado.

| Método | Rota | Função |
|---|---|---|
| GET | `/` | Interface web |
| GET | `/docs` | Documentação automática |
| GET | `/api/clientes/1/saldo` | Saldo atual consolidado e por conta |
| GET | `/api/clientes/1/saldo?ate=2026-11-29T18:00:00Z` | Saldo histórico (data inclusiva com fuso) |
| POST | `/api/movimentacoes` | Crédito ou débito |

Exemplo de corpo JSON para o POST:

```json
{"conta": 101, "tipo": "credito", "valor": "100.00", "chave": "demonstracao-001"}
```

Use `credito` ou `debito` e envie o valor como texto decimal com ponto. A chave identifica uma intenção, não a sessão. Enviar o mesmo corpo com a mesma chave retorna o lançamento original. Para um novo lançamento, use outra chave. A resposta inclui `movimentacao` com `id`, `conta_id`, `tipo`, `centavos`, `registrado_em` (UTC), `chave`, e um campo `repetida`.

A consulta retorna `cliente`, `ate`, `contas` (com `id` e `saldo_centavos`), `saldo_centavos` consolidado e `extrato` (até 50 registros). Exemplo para uma base com apenas o crédito anterior: `saldo_centavos` = 10000, isto é, R$ 100,00.

Códigos HTTP: 200 consulta ou reenvio idempotente; 201 novo lançamento; 400 regra de entrada inválida; 401 acesso negado; 404 conta/cliente inexistente; 409 saldo insuficiente ou chave em conflito; 422 formato inválido; 503 falha temporária do banco. Um 503 não é confirmação de que uma operação não ocorreu: reutilize a mesma chave. Não exponha a API local à internet.
