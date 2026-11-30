"""Regras financeiras, sem dependência da interface web."""
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from database import conectar

class RegraNegocio(ValueError):
    pass

class NaoEncontrado(RegraNegocio):
    pass

class Conflito(RegraNegocio):
    pass


def converter_centavos(valor):
    try:
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", str(valor)):
            raise ValueError
        numero = Decimal(str(valor))
        if not numero.is_finite() or not 0 < numero <= 10000000:
            raise ValueError
        centavos = numero * 100
        if centavos != centavos.to_integral_value():
            raise ValueError
        return int(centavos)
    except (InvalidOperation, ValueError):
        raise RegraNegocio('Informe um valor positivo com até duas casas decimais (máximo R$ 10 milhões).') from None


def data_utc(data=None):
    if data is None:
        data = datetime.now(timezone.utc)
    if data.tzinfo is None or data.utcoffset() is None:
        raise RegraNegocio('Informe o fuso horário na data.')
    return data.astimezone(timezone.utc).isoformat(timespec='microseconds')


def registrar(caminho, conta, tipo, valor, chave):
    if tipo not in ('credito', 'debito'):
        raise RegraNegocio('Tipo de movimentação inválido.')
    if not chave or len(chave) > 100:
        raise RegraNegocio('Chave da operação inválida.')
    centavos = converter_centavos(valor)
    with conectar(caminho) as banco:
        # Reserva a escrita antes de ler o saldo; evita dois débitos sobre o mesmo saldo.
        banco.execute('BEGIN IMMEDIATE')
        anterior = banco.execute('SELECT * FROM movimentacoes WHERE chave = ?', (chave,)).fetchone()
        if anterior:
            if (anterior['conta_id'], anterior['tipo'], anterior['centavos']) != (conta, tipo, centavos):
                raise Conflito('Esta chave já foi usada para outra operação.')
            return dict(anterior), True
        if not banco.execute('SELECT 1 FROM contas WHERE id = ?', (conta,)).fetchone():
            raise NaoEncontrado('Conta não encontrada.')
        saldo = banco.execute('''SELECT COALESCE(SUM(CASE WHEN tipo = 'credito'
            THEN centavos ELSE -centavos END), 0) FROM movimentacoes WHERE conta_id = ?''', (conta,)).fetchone()[0]
        if tipo == 'debito' and centavos > saldo:
            raise Conflito('Saldo insuficiente.')
        if tipo == 'credito' and saldo + centavos > 100000000000:
            raise Conflito('Limite de saldo da demonstração atingido.')
        cursor = banco.execute('''INSERT INTO movimentacoes
            (conta_id, tipo, centavos, registrado_em, chave) VALUES (?, ?, ?, ?, ?)''',
            (conta, tipo, centavos, data_utc(), chave))
        movimento = banco.execute('SELECT * FROM movimentacoes WHERE id = ?', (cursor.lastrowid,)).fetchone()
        return dict(movimento), False


def consultar(caminho, cliente, ate=None):
    limite = data_utc(ate)
    with conectar(caminho) as banco:
        banco.execute('BEGIN')  # Todas as leituras usam o mesmo snapshot.
        pessoa = banco.execute('SELECT * FROM clientes WHERE id = ?', (cliente,)).fetchone()
        if not pessoa:
            raise NaoEncontrado('Cliente não encontrado.')
        contas = banco.execute('''SELECT c.id, COALESCE(SUM(CASE WHEN m.tipo = 'credito'
            THEN m.centavos ELSE -m.centavos END), 0) AS saldo_centavos
            FROM contas c LEFT JOIN movimentacoes m ON m.conta_id = c.id AND m.registrado_em <= ?
            WHERE c.cliente_id = ? GROUP BY c.id ORDER BY c.id''', (limite, cliente)).fetchall()
        extrato = banco.execute('''SELECT m.id, m.conta_id, m.tipo, m.centavos, m.registrado_em
            FROM movimentacoes m JOIN contas c ON c.id = m.conta_id
            WHERE c.cliente_id = ? AND m.registrado_em <= ?
            ORDER BY m.registrado_em DESC, m.id DESC LIMIT 50''', (cliente, limite)).fetchall()
        return {'cliente': dict(pessoa), 'ate': limite, 'contas': [dict(c) for c in contas],
                'saldo_centavos': sum(c['saldo_centavos'] for c in contas),
                'extrato': [dict(m) for m in extrato]}
