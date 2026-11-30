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

Na versão antiga, se optar por manter o `TestClient` com o Starlette que solicita `httpx2`, substitua a linha `httpx>=0.27,<1` por `httpx2` no `requirements-dev.txt`. Versões antigas do Starlette ainda podem precisar de `httpx`; não misture as instruções de versões diferentes.

**Nesta versão revisada, não é necessário instalar `httpx2`.** Os testes da API usam `httpx.AsyncClient` com `ASGITransport` diretamente, sem importar `fastapi.testclient` ou `starlette.testclient`. Assim, a dependência `httpx` continua no `requirements-dev.txt`, mas não passa pelo caminho que gera o aviso. Atualize o projeto inteiro (principalmente `tests/test_banco.py`) em vez de alterar apenas a dependência. Execute:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -W error -m compileall -q main.py database.py service.py tests
.\.venv\Scripts\python.exe -W error -m unittest discover -s tests -v
```

Não retire `-W error` para esconder o warning. Caso ainda apareça `starlette.testclient` no traceback, confira se está executando o arquivo de testes da versão atualizada. Se houver conflito de instalação, extraia o ZIP revisado em uma pasta nova e crie um novo `.venv` seguindo as instruções iniciais.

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

## Publicar no GitHub

Crie um repositório público novo em <https://github.com/new>, por exemplo `BancoMov`, sem README inicial. Na pasta extraída, execute (com Git instalado):

```bash
 git init
 git add .
 git commit -m "Implementa protótipo BancoMov e documentação de arquitetura"
 git branch -M main
 git remote add origin https://github.com/SEU-USUARIO/BancoMov.git
 git push -u origin main
```

Substitua `SEU-USUARIO` pelo seu usuário. Se o Git solicitar, autentique-se na sua conta e configure nome/e-mail de autoria. Confirme que o repositório está público, os documentos aparecem e o workflow de testes passa na aba Actions. Abra o endereço do repositório em uma janela anônima para verificar que o professor consegue acessá-lo sem login. Envie o link do repositório, conforme as instruções do professor. O prazo anotado no enunciado é 06/12 às 16h. Não publique chaves reais, arquivos de banco, ambientes virtuais ou dados de clientes.

## Limites

O SQLite e a chave de acesso única foram escolhidos para facilitar a demonstração. O projeto não implementa alta disponibilidade do banco, autenticação individual, auditoria administrativa completa, backups automáticos ou integração com um sistema contábil. Essas são necessidades da evolução para produção, não funcionalidades que alegamos já entregar.
