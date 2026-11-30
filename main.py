"""API e interface de demonstração."""
import os
import secrets
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from database import DEFAULT_DB, inicializar
from service import registrar, consultar, RegraNegocio, NaoEncontrado, Conflito

PASTA = Path(__file__).parent

class Movimento(BaseModel):
    conta: int
    tipo: str
    valor: str = Field(max_length=30)
    chave: str = Field(min_length=1, max_length=100)


def criar_app(caminho=DEFAULT_DB, chave_api=None):
    @asynccontextmanager
    async def lifespan(app):
        if not (chave_api or os.getenv('BANCO_CHAVE')):
            raise RuntimeError('Defina a variável de ambiente BANCO_CHAVE.')
        inicializar(caminho)
        yield

    app = FastAPI(title='BancoMov', lifespan=lifespan)
    app.mount('/static', StaticFiles(directory=PASTA / 'static'), name='static')

    def autorizar(x_chave: str = Header(default='')):
        esperada = chave_api or os.getenv('BANCO_CHAVE', '')
        if not esperada or not secrets.compare_digest(x_chave.encode(), esperada.encode()):
            raise HTTPException(401, 'Chave de acesso inválida.')

    @app.exception_handler(RegraNegocio)
    async def erro_regra(request, exc):
        codigo = 404 if isinstance(exc, NaoEncontrado) else 409 if isinstance(exc, Conflito) else 400
        return JSONResponse({'detail': str(exc)}, status_code=codigo)

    @app.exception_handler(sqlite3.Error)
    async def erro_banco(request, exc):
        return JSONResponse({'detail': 'Banco indisponível. Tente novamente com a mesma chave de operação.'},
                            status_code=503, headers={'Retry-After': '3'})

    @app.get('/', include_in_schema=False)
    def inicio():
        return FileResponse(PASTA / 'static' / 'index.html')

    @app.get('/api/clientes/{cliente}/saldo', dependencies=[Depends(autorizar)])
    def saldo(cliente: int, ate: datetime | None = None):
        return consultar(caminho, cliente, ate)

    @app.post('/api/movimentacoes', dependencies=[Depends(autorizar)])
    def movimentar(dados: Movimento):
        movimento, repetida = registrar(caminho, dados.conta, dados.tipo, dados.valor, dados.chave)
        return JSONResponse({'movimentacao': movimento, 'repetida': repetida}, status_code=200 if repetida else 201)

    return app

app = criar_app()
