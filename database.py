"""Persistência local e criação de dados fictícios para demonstração."""
import sqlite3
from pathlib import Path
from contextlib import contextmanager

DEFAULT_DB = Path(__file__).with_name('bancomov.db')

@contextmanager
def conectar(caminho=DEFAULT_DB):
    banco = sqlite3.connect(caminho, timeout=5)
    banco.row_factory = sqlite3.Row
    try:
        banco.execute('PRAGMA foreign_keys = ON')
        yield banco
        banco.commit()
    except BaseException:
        banco.rollback()
        raise
    finally:
        banco.close()


def inicializar(caminho=DEFAULT_DB):
    with conectar(caminho) as banco:
        banco.execute('PRAGMA journal_mode = WAL')
        banco.executescript('''
            CREATE TABLE IF NOT EXISTS clientes (
                id INTEGER PRIMARY KEY, nome TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS contas (
                id INTEGER PRIMARY KEY,
                cliente_id INTEGER NOT NULL REFERENCES clientes(id)
            );
            CREATE TABLE IF NOT EXISTS movimentacoes (
                id INTEGER PRIMARY KEY,
                conta_id INTEGER NOT NULL REFERENCES contas(id),
                tipo TEXT NOT NULL CHECK(tipo IN ('credito', 'debito')),
                centavos INTEGER NOT NULL CHECK(centavos BETWEEN 1 AND 1000000000),
                registrado_em TEXT NOT NULL,
                chave TEXT NOT NULL UNIQUE
            );
            CREATE INDEX IF NOT EXISTS idx_contas_cliente ON contas(cliente_id);
            CREATE INDEX IF NOT EXISTS idx_mov_conta_data
                ON movimentacoes(conta_id, registrado_em);
            INSERT OR IGNORE INTO clientes VALUES (1, 'Cliente A'), (2, 'Cliente B');
            INSERT OR IGNORE INTO contas VALUES (101, 1), (102, 1), (201, 2);
        ''')
