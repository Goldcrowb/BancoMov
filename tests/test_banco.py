import asyncio
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from pathlib import Path
from httpx import ASGITransport, AsyncClient
from database import inicializar, conectar
from service import registrar, consultar, Conflito, RegraNegocio
from main import criar_app

class BancoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / 'teste.db'
        inicializar(self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def mov(self, conta=101, tipo='credito', valor='100.00', chave='a'):
        return registrar(self.db, conta, tipo, valor, chave)

    def test_consolidado(self):
        self.mov()
        self.mov(102, 'credito', '35', 'b')
        self.mov(101, 'debito', '25', 'c')
        self.assertEqual(consultar(self.db, 1)['saldo_centavos'], 11000)
        self.assertEqual(consultar(self.db, 2)['saldo_centavos'], 0)

    def test_historico(self):
        primeiro, _ = self.mov()
        self.mov(101, 'debito', '20', 'b')
        data = datetime.fromisoformat(primeiro['registrado_em'])
        self.assertEqual(consultar(self.db, 1, data)['saldo_centavos'], 10000)
        self.assertEqual(consultar(self.db, 1, data - timedelta(microseconds=1))['saldo_centavos'], 0)
        self.assertEqual(consultar(self.db, 1)['saldo_centavos'], 8000)

    def test_valores_invalidos(self):
        for valor in ['0','-1','0.001','NaN','Infinity','abc','10000001']:
            with self.subTest(valor=valor), self.assertRaises(RegraNegocio):
                self.mov(valor=valor)

    def test_saldo_insuficiente(self):
        with self.assertRaises(Conflito):
            self.mov(tipo='debito')
        self.assertEqual(consultar(self.db, 1)['extrato'], [])

    def test_idempotencia(self):
        a, _ = self.mov()
        b, repetida = self.mov()
        self.assertTrue(repetida)
        self.assertEqual(a, b)
        with self.assertRaises(Conflito):
            self.mov(valor='99')
        self.assertEqual(consultar(self.db, 1)['saldo_centavos'], 10000)

    def test_debitos_concorrentes(self):
        self.mov()
        def debitar(chave):
            try:
                self.mov(tipo='debito', valor='80', chave=chave)
                return True
            except Conflito:
                return False
        with ThreadPoolExecutor(max_workers=2) as pool:
            resultados = list(pool.map(debitar, ['b', 'c']))
        self.assertEqual(sum(resultados), 1)
        self.assertEqual(consultar(self.db, 1)['saldo_centavos'], 2000)

    def test_reenvios_concorrentes(self):
        with ThreadPoolExecutor(max_workers=5) as pool:
            resultados = list(pool.map(lambda _: self.mov()[1], range(5)))
        self.assertEqual(resultados.count(False), 1)
        self.assertEqual(consultar(self.db, 1)['saldo_centavos'], 10000)

    def test_rollback(self):
        # A falha depois de inserir deve desfazer a transação inteira.
        with self.assertRaises(RuntimeError):
            with conectar(self.db) as banco:
                banco.execute("INSERT INTO movimentacoes (conta_id,tipo,centavos,registrado_em,chave) VALUES (101,'credito',100,'2020-01-01T00:00:00.000000+00:00','falha')")
                raise RuntimeError('Falha simulada')
        self.assertEqual(consultar(self.db, 1)['saldo_centavos'], 0)
        self.assertEqual(consultar(self.db, 1)['extrato'], [])

    def test_persistencia(self):
        self.mov()
        inicializar(self.db)
        self.assertEqual(consultar(self.db, 1)['saldo_centavos'], 10000)

    def test_api_e_interface(self):
        async def verificar():
            app = criar_app(self.db, 'teste')
            async with app.router.lifespan_context(app):
                async with AsyncClient(transport=ASGITransport(app=app),
                                       base_url='http://teste') as client:
                    self.assertEqual((await client.get('/')).status_code, 200)
                    self.assertEqual((await client.get('/static/app.js')).status_code, 200)
                    self.assertEqual((await client.get('/static/style.css')).status_code, 200)
                    self.assertEqual((await client.get('/api/clientes/1/saldo')).status_code, 401)
                    h = {'X-Chave': 'teste'}
                    dados = {'conta': 101, 'tipo': 'credito', 'valor': '12.34', 'chave': 'api'}
                    self.assertEqual((await client.post('/api/movimentacoes', json=dados, headers=h)).status_code, 201)
                    self.assertEqual((await client.post('/api/movimentacoes', json=dados, headers=h)).status_code, 200)
                    resposta = await client.get('/api/clientes/1/saldo', headers=h)
                    self.assertEqual(resposta.json()['saldo_centavos'], 1234)
                    self.assertEqual((await client.get('/api/clientes/99/saldo', headers=h)).status_code, 404)
                    self.assertEqual((await client.get('/api/clientes/1/saldo?ate=2026-01-01T00:00:00', headers=h)).status_code, 400)
        asyncio.run(verificar())

    def test_indisponibilidade(self):
        async def verificar():
            app = criar_app(self.db, 'teste')
            async with app.router.lifespan_context(app):
                async with AsyncClient(transport=ASGITransport(app=app),
                                       base_url='http://teste') as client:
                    with conectar(self.db) as banco:
                        banco.execute('DROP TABLE movimentacoes')
                    resposta = await client.get('/api/clientes/1/saldo', headers={'X-Chave': 'teste'})
                    self.assertEqual(resposta.status_code, 503)
                    self.assertNotIn('no such table', resposta.text)
        asyncio.run(verificar())

    def test_saldo_independente_do_limite_do_extrato(self):
        for i in range(55):
            self.mov(valor='1', chave=f'credito-{i}')
        resultado = consultar(self.db, 1)
        self.assertEqual(resultado['saldo_centavos'], 5500)
        self.assertEqual(len(resultado['extrato']), 50)

    def test_regras_de_conta_e_tipo(self):
        from service import NaoEncontrado
        with self.assertRaises(NaoEncontrado):
            self.mov(conta=999)
        with self.assertRaises(RegraNegocio):
            self.mov(tipo='transferencia')
        self.assertEqual(consultar(self.db, 1)['saldo_centavos'], 0)

if __name__ == '__main__':
    unittest.main()
