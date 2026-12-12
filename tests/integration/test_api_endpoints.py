"""Testes de integração da API REST da versão 1.0.

Rodam contra a API já no ar (por exemplo, o container Docker do Workflow 5),
e não contra a camada de serviço. O endereço vem da variável de ambiente
API_BASE_URL (ex.: http://127.0.0.1:5000). Sem ela, os testes são pulados,
para não quebrar a execução geral dos testes unitários.
"""

import itertools
import os
import time
import unittest

try:
    import requests
except ImportError:  # pragma: no cover
    requests = None

API_BASE_URL = os.environ.get("API_BASE_URL", "").rstrip("/")
TIMEOUT = 5

# Códigos únicos por execução: a API guarda os produtos em memória e pode
# receber várias execuções dos testes sem ser reiniciada.
_codigos = itertools.count(time.time_ns() // 1000)


def novo_codigo() -> int:
    return next(_codigos)


@unittest.skipUnless(
    API_BASE_URL and requests is not None,
    "defina API_BASE_URL (ex.: http://127.0.0.1:5000) para rodar os testes de integração",
)
class ApiTestCase(unittest.TestCase):
    """Base dos testes: espera a API subir e oferece atalhos para cada endpoint."""

    @classmethod
    def setUpClass(cls):
        limite = time.time() + 30
        while True:
            try:
                requests.get(f"{API_BASE_URL}/loja/produto/1/estoque", timeout=TIMEOUT)
                return
            except requests.exceptions.ConnectionError:
                if time.time() > limite:
                    raise
                time.sleep(1)

    def cadastrar(self, codigo, preco=10.0):
        resposta = requests.post(
            f"{API_BASE_URL}/loja/produto",
            json={"codigo": codigo, "preco": preco},
            timeout=TIMEOUT,
        )
        self.assertEqual(resposta.status_code, 201)
        return resposta

    def consultar(self, codigo):
        return requests.get(f"{API_BASE_URL}/loja/produto/{codigo}/estoque", timeout=TIMEOUT)

    def entrada(self, codigo, quantidade):
        return requests.put(
            f"{API_BASE_URL}/loja/produto/{codigo}/entrada",
            json={"quantidade": quantidade},
            timeout=TIMEOUT,
        )

    def saida(self, codigo, quantidade):
        return requests.put(
            f"{API_BASE_URL}/loja/produto/{codigo}/saida",
            json={"quantidade": quantidade},
            timeout=TIMEOUT,
        )

    def vender(self, itens):
        return requests.post(f"{API_BASE_URL}/loja/venda", json={"itens": itens}, timeout=TIMEOUT)

    def estoque_de(self, codigo) -> int:
        resposta = self.consultar(codigo)
        self.assertEqual(resposta.status_code, 200)
        return resposta.json()["estoque"]

    def cadastrar_com_estoque(self, codigo, preco, estoque):
        self.cadastrar(codigo, preco)
        self.assertEqual(self.entrada(codigo, estoque).status_code, 200)


class CadastrarProdutoTest(ApiTestCase):
    def test_cadastra_produto_com_estoque_zero(self):
        codigo = novo_codigo()

        resposta = self.cadastrar(codigo, 59.90)

        self.assertEqual(resposta.json(), {"codigo": codigo, "preco": 59.90, "estoque": 0})

    def test_codigo_repetido_retorna_409(self):
        codigo = novo_codigo()
        self.cadastrar(codigo)

        resposta = requests.post(
            f"{API_BASE_URL}/loja/produto",
            json={"codigo": codigo, "preco": 20.0},
            timeout=TIMEOUT,
        )

        self.assertEqual(resposta.status_code, 409)

    def test_dados_invalidos_retornam_400_e_nao_cadastram(self):
        codigo = novo_codigo()
        corpos_invalidos = [
            {"codigo": codigo},
            {"preco": 10.0},
            {"codigo": "abc", "preco": 10.0},
            {"codigo": 2.5, "preco": 10.0},
            {"codigo": codigo, "preco": "abc"},
            {"codigo": codigo, "preco": -1},
        ]

        for corpo in corpos_invalidos:
            with self.subTest(corpo=corpo):
                resposta = requests.post(
                    f"{API_BASE_URL}/loja/produto", json=corpo, timeout=TIMEOUT
                )
                self.assertEqual(resposta.status_code, 400)

        self.assertEqual(self.consultar(codigo).status_code, 404)


class ConsultarEstoqueTest(ApiTestCase):
    def test_retorna_o_estoque_atual(self):
        codigo = novo_codigo()
        self.cadastrar_com_estoque(codigo, 10.0, 15)

        resposta = self.consultar(codigo)

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json(), {"codigo": codigo, "estoque": 15})

    def test_produto_inexistente_retorna_404(self):
        self.assertEqual(self.consultar(novo_codigo()).status_code, 404)

    def test_produto_inexistente_retorna_mensagem_de_erro(self):
        codigo = novo_codigo()

        resposta = self.consultar(codigo)

        self.assertEqual(resposta.json(), {"erro": f"Produto {codigo} não encontrado"})

    def test_codigo_invalido_retorna_400(self):
        cadastrado = str(novo_codigo())
        self.cadastrar(int(cadastrado))
        codigos_invalidos = [
            "abc",
            "2.5",
            "0",
            "-10",
            f"{cadastrado[:1]}_{cadastrado[1:]}",
            f"+{cadastrado}",
            f"%20{cadastrado}",
            f"{cadastrado}%20",
            "%D9%A1%D9%A0",
        ]
        for codigo in codigos_invalidos:
            with self.subTest(codigo=codigo):
                self.assertEqual(self.consultar(codigo).status_code, 400)


class EntradaEstoqueTest(ApiTestCase):
    def test_acrescenta_a_quantidade_ao_estoque(self):
        codigo = novo_codigo()
        self.cadastrar(codigo)

        primeira = self.entrada(codigo, 10)
        segunda = self.entrada(codigo, 15)

        self.assertEqual(primeira.status_code, 200)
        self.assertEqual(primeira.json(), {"codigo": codigo, "estoque": 10})
        self.assertEqual(segunda.json(), {"codigo": codigo, "estoque": 25})

    def test_produto_inexistente_retorna_404(self):
        self.assertEqual(self.entrada(novo_codigo(), 10).status_code, 404)

    def test_quantidade_invalida_retorna_400_e_nao_altera_o_estoque(self):
        codigo = novo_codigo()
        self.cadastrar(codigo)

        for quantidade in ["abc", 2.5, 0, -1, True]:
            with self.subTest(quantidade=quantidade):
                self.assertEqual(self.entrada(codigo, quantidade).status_code, 400)

        self.assertEqual(self.estoque_de(codigo), 0)

    def test_quantidade_ausente_retorna_400(self):
        codigo = novo_codigo()
        self.cadastrar(codigo)

        resposta = requests.put(
            f"{API_BASE_URL}/loja/produto/{codigo}/entrada", json={}, timeout=TIMEOUT
        )

        self.assertEqual(resposta.status_code, 400)


class SaidaEstoqueTest(ApiTestCase):
    def test_subtrai_a_quantidade_do_estoque(self):
        codigo = novo_codigo()
        self.cadastrar_com_estoque(codigo, 10.0, 15)

        resposta = self.saida(codigo, 10)

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json(), {"codigo": codigo, "estoque": 5})

    def test_permite_retirar_o_saldo_exato(self):
        codigo = novo_codigo()
        self.cadastrar_com_estoque(codigo, 10.0, 15)

        resposta = self.saida(codigo, 15)

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json(), {"codigo": codigo, "estoque": 0})

    def test_produto_inexistente_retorna_404(self):
        self.assertEqual(self.saida(novo_codigo(), 10).status_code, 404)

    def test_quantidade_invalida_retorna_400_e_nao_altera_o_estoque(self):
        codigo = novo_codigo()
        self.cadastrar_com_estoque(codigo, 10.0, 15)

        for quantidade in ["abc", 2.5, 0, -1, True]:
            with self.subTest(quantidade=quantidade):
                self.assertEqual(self.saida(codigo, quantidade).status_code, 400)

        self.assertEqual(self.estoque_de(codigo), 15)

    def test_saida_maior_que_o_estoque_retorna_409_e_nao_altera_o_estoque(self):
        codigo = novo_codigo()
        self.cadastrar_com_estoque(codigo, 10.0, 5)

        resposta = self.saida(codigo, 10)

        self.assertEqual(resposta.status_code, 409)
        self.assertIn("Estoque insuficiente", resposta.json()["erro"])
        self.assertEqual(self.estoque_de(codigo), 5)


class VendaTest(ApiTestCase):
    def test_exemplo_da_especificacao(self):
        primeiro, segundo = novo_codigo(), novo_codigo()
        self.cadastrar_com_estoque(primeiro, 59.90, 15)
        self.cadastrar_com_estoque(segundo, 69.90, 8)

        resposta = self.vender(
            [{"codigo": primeiro, "quantidade": 2}, {"codigo": segundo, "quantidade": 1}]
        )

        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(
            resposta.json(),
            {
                "total": 189.70,
                "itens": [
                    {"codigo": primeiro, "quantidade": 2, "subtotal": 119.80, "estoque": 13},
                    {"codigo": segundo, "quantidade": 1, "subtotal": 69.90, "estoque": 7},
                ],
            },
        )

    def test_venda_baixa_o_estoque(self):
        codigo = novo_codigo()
        self.cadastrar_com_estoque(codigo, 10.0, 10)

        self.vender([{"codigo": codigo, "quantidade": 4}])

        self.assertEqual(self.estoque_de(codigo), 6)

    def test_lista_invalida_retorna_400_e_nao_altera_o_estoque(self):
        codigo = novo_codigo()
        self.cadastrar_com_estoque(codigo, 10.0, 5)
        corpos_invalidos = [
            {},
            {"itens": []},
            {"itens": "abc"},
            {"itens": [{"codigo": codigo}]},
            {"itens": [{"codigo": codigo, "quantidade": 0}]},
        ]

        for corpo in corpos_invalidos:
            with self.subTest(corpo=corpo):
                resposta = requests.post(
                    f"{API_BASE_URL}/loja/venda", json=corpo, timeout=TIMEOUT
                )
                self.assertEqual(resposta.status_code, 400)

        self.assertEqual(self.estoque_de(codigo), 5)

    def test_produto_inexistente_retorna_404_e_nao_altera_o_estoque(self):
        codigo = novo_codigo()
        self.cadastrar_com_estoque(codigo, 10.0, 5)

        resposta = self.vender(
            [{"codigo": codigo, "quantidade": 1}, {"codigo": novo_codigo(), "quantidade": 1}]
        )

        self.assertEqual(resposta.status_code, 404)
        self.assertEqual(self.estoque_de(codigo), 5)

    def test_estoque_insuficiente_retorna_409_e_nao_altera_nenhum_estoque(self):
        primeiro, segundo = novo_codigo(), novo_codigo()
        self.cadastrar_com_estoque(primeiro, 10.0, 5)
        self.cadastrar_com_estoque(segundo, 10.0, 1)

        resposta = self.vender(
            [{"codigo": primeiro, "quantidade": 2}, {"codigo": segundo, "quantidade": 3}]
        )

        self.assertEqual(resposta.status_code, 409)
        self.assertEqual(self.estoque_de(primeiro), 5)
        self.assertEqual(self.estoque_de(segundo), 1)


if __name__ == "__main__":
    unittest.main()