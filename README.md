# BancoMov

Trabalho acadêmico de Engenharia de Software — desafio de arquitetura para um banco digital.

## Objetivo

Propor uma arquitetura para registrar créditos e débitos de clientes e consultar o saldo consolidado em um determinado momento. O código é uma prova de conceito: demonstra as regras mais importantes de forma simples, não um sistema pronto para produção bancária.

## Como a solução foi organizada

```mermaid
flowchart LR
    A[Interface HTML CSS JS] -->|HTTP e JSON| B[API FastAPI]
    B --> C[Serviço Python]
    C --> D[Persistência sqlite3]
    D --> E[(SQLite)]
```

Escolhi um monólito modular com três responsabilidades: apresentação, negócio e persistência. O sistema mantém um histórico de lançamentos e calcula o saldo a partir desse histórico. Assim, a primeira versão não precisa sincronizar duas representações do mesmo saldo.

A proposta para produção, com PostgreSQL, redundância, controle de acesso e monitoramento, está em [docs/ARQUITETURA.md](docs/ARQUITETURA.md). As diferenças entre o que foi implementado e o que foi apenas proposto estão explícitas nesse documento.

## Executar localmente

Pré-requisitos: Python 3.12, 3.13 ou 3.14 e um terminal. A revisão foi testada no Python 3.13.5; o workflow verifica as três versões em Windows e Linux quando for publicado no GitHub. Não é necessário Node.js, Docker ou um servidor de banco separado.

Abra esta pasta no VS Code. No PowerShell do Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip check
$env:BANCO_CHAVE = "demo-banco-local"
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Se o comando `python` não existir, tente `py -3 -m venv .venv` ou instale o Python e marque a opção de adicioná-lo ao PATH.

No Linux/macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
export BANCO_CHAVE="demo-banco-local"
.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Acesse <http://127.0.0.1:8000> no navegador. Informe a mesma chave configurada no terminal (`demo-banco-local` no exemplo), selecione o cliente e clique em Consultar. A chave do exemplo não deve ser utilizada fora da demonstração. O servidor não deve ser exposto à internet.

A documentação automática da API está em <http://127.0.0.1:8000/docs>. Nos endpoints protegidos, preencha o cabeçalho `x-chave` com a chave configurada.

### Demonstração sugerida

O banco é criado automaticamente com clientes e contas fictícios, inicialmente sem movimentações.

| Cliente | Contas |
|---|---|
| Cliente A | 101 e 102 |
| Cliente B | 201 |

1. Registre um crédito de R$ 100 na conta 101.
2. Registre um débito de R$ 25 na conta 101.
3. Registre um crédito de R$ 35 na conta 102.
4. Consulte o Cliente A: o saldo consolidado deve ser R$ 110,00 em uma base inicialmente vazia.
5. Tente debitar R$ 200 da conta 101. O sistema deve rejeitar a operação.
6. Consulte o Cliente B, cujo saldo deve continuar zerado.
7. Consulte uma data anterior aos lançamentos para visualizar a posição histórica. Para distinguir operações feitas muito próximas, use o horário completo retornado pela API (UTC com microssegundos). A interface usa o horário local com precisão de segundos.
8. Reinicie o servidor e consulte novamente. Os dados são mantidos no arquivo `bancomov.db`.

Para reiniciar a demonstração do zero, pare o servidor e apague os arquivos locais `bancomov.db`, `bancomov.db-wal` e `bancomov.db-shm`, se existirem. Isso destrói os dados da demonstração; nunca faça esse procedimento em uma base real.

## Testes

No PowerShell:

```powershell
.\.venv\Scripts\python.exe -W error -m compileall -q main.py database.py service.py tests
.\.venv\Scripts\python.exe -W error -m unittest discover -s tests -v
```

Os testes utilizam uma base temporária e não alteram os dados da demonstração. O parâmetro `-W error` transforma warnings Python em erros. Em Linux/macOS, substitua o executável pelo caminho `.venv/bin/python`.

Resultado esperado nesta revisão: `Ran 13 tests` e `OK`. O comando `compileall` não imprime nada se não encontrar erros com `-q`. Não é necessário iniciar o servidor para rodar os testes.

### Solução de problemas: erro de httpx2 / StarletteDeprecationWarning

Se estiver usando a versão anterior do projeto, pode aparecer este erro ao executar os testes:

```text
ModuleNotFoundError: No module named 'httpx2'
StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
```

O problema vem do `TestClient` de versões mais recentes do Starlette, não das regras financeiras nem especificamente do Python 3.14. O parâmetro `-W error` transforma o aviso em erro e impede até a importação do arquivo de testes. A documentação oficial explica a mudança: <https://starlette.dev/testclient/>.

**Para corrigir a versão anterior**, no PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install httpx2
.\.venv\Scripts\python.exe -W error -m unittest discover -s tests -v
```


### Outros problemas comuns

- `No module named fastapi` ou `httpx`: instale `requirements-dev.txt` usando o Python do ambiente virtual, não o Python global.
- `Defina a variável de ambiente BANCO_CHAVE`: execute `$env:BANCO_CHAVE = "demo-banco-local"` no mesmo terminal antes de iniciar a API.
- Porta 8000 ocupada: encerre o servidor anterior com Ctrl+C ou inicie com `--port 8001` e abra a nova porta.
- HTTP 401: use a mesma chave de acesso configurada no terminal.
- HTTP 503: o banco está indisponível ou ocorreu um erro de armazenamento; não considere a operação concluída nem gere outra chave para uma tentativa com resultado incerto.

## Estrutura dos arquivos

```text
BancoMov_Simples/
├── main.py                  # API, acesso e tratamento de erros
├── service.py               # Regras financeiras
├── database.py              # Banco, tabelas e transações
├── static/
│   ├── index.html           # Página principal
│   ├── style.css            # Visual da página
│   └── app.js               # Requisições à API
├── tests/test_banco.py       # Testes automatizados
├── docs/
│   ├── ARQUITETURA.md        # Principal documento da entrega
│   ├── API.md                # Contrato e exemplos
│   └── VALIDACAO.md          # Requisitos, testes e limitações
├── .github/workflows/tests.yml
├── requirements.txt
├── requirements-dev.txt
├── .gitignore
└── README.md
```

## Documentação e conferência dos requisitos

- [Arquitetura](docs/ARQUITETURA.md): documento principal, incluindo premissas, decisões, alternativas, diagramas, consistência, concorrência, falhas, escala, segurança e proposta de produção.
- [Contrato da API](docs/API.md): rotas, formatos, códigos HTTP e exemplo de movimentação.
- [Validação](docs/VALIDACAO.md): comparação com cada requisito do enunciado, testes, evidências e limites do trabalho.

Para estudar antes da apresentação, comece pelas seções 2, 4, 5 e 6 de Arquitetura e depois execute a demonstração. Os componentes de produção são propostas justificadas, não serviços implantados. A interface web é um complemento à demonstração da arquitetura.


## Limites

O SQLite e a chave de acesso única foram escolhidos para facilitar a demonstração. O projeto não implementa alta disponibilidade do banco, autenticação individual, auditoria administrativa completa, backups automáticos ou integração com um sistema contábil. Essas são necessidades da evolução para produção, não funcionalidades que alegamos já entregar.
