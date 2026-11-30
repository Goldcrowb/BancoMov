# BancoMov

Sistema de movimentações financeiras desenvolvido em Python.

## Execução local

Requisito: Python 3.12 ou superior (até 3.14). O banco SQLite é criado automaticamente com clientes e contas fictícias.

Abra um terminal na pasta do projeto.

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:BANCO_CHAVE = "demo-banco-local"
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --ws none
```

### Linux/macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
export BANCO_CHAVE="demo-banco-local"
.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000 --ws none
```

Acesse <http://127.0.0.1:8000> e informe a chave `demo-banco-local` no campo de acesso. Selecione um cliente para consultar o saldo ou registrar uma movimentação. Para encerrar o servidor, pressione Ctrl+C.

Documentação interativa da API: <http://127.0.0.1:8000/docs> (cabeçalho `X-Chave` nas rotas financeiras).

## Testes

No PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -W error -m compileall -q main.py database.py service.py tests
.\.venv\Scripts\python.exe -W error -m unittest discover -s tests -v
```

No Linux/macOS, use `.venv/bin/python` no lugar de `.\.venv\Scripts\python.exe`. Os testes utilizam um banco temporário e não precisam do servidor em execução.

## Documentação

- [Arquitetura](docs/ARQUITETURA.md)
- [API](docs/API.md)
- [Validação](docs/VALIDACAO.md)
