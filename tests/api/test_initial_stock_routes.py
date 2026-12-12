import unittest

from src.api.app import create_app
from src.service import InMemoryProductRepository, ProductService


class InitialStockRoutesTest(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryProductRepository()
        self.client = create_app(ProductService(self.repository)).test_client()

    def test_registers_with_positive_initial_stock(self):
        response = self.client.post(
            "/loja/produto",
            json={"codigo": 123, "preco": 59.90, "tipo": "NORMAL", "estoque": 20},
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.get_json(), {"codigo": 123, "preco": 59.9, "estoque": 20}
        )
        stock_response = self.client.get("/loja/produto/123/estoque")
        self.assertEqual(stock_response.status_code, 200)
        self.assertEqual(stock_response.get_json(), {"codigo": 123, "estoque": 20})

    def test_registers_destaque_and_importado_with_initial_stock(self):
        destaque = self.client.post(
            "/loja/produto",
            json={"codigo": 2, "preco": 10.0, "tipo": "DESTAQUE", "estoque": 15},
        )
        importado = self.client.post(
            "/loja/produto",
            json={"codigo": 3, "preco": 10.0, "tipo": "IMPORTADO", "estoque": 30},
        )

        self.assertEqual(destaque.status_code, 201)
        self.assertEqual(
            destaque.get_json(),
            {
                "codigo": 2,
                "preco": 10.0,
                "estoque": 15,
                "tipo": "DESTAQUE",
                "popularidade": 10,
            },
        )
        self.assertEqual(importado.status_code, 201)
        self.assertEqual(
            importado.get_json(), {"codigo": 3, "preco": 10.0, "estoque": 30}
        )

    def test_registers_with_explicit_zero_initial_stock(self):
        response = self.client.post(
            "/loja/produto", json={"codigo": 123, "preco": 59.90, "estoque": 0}
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.get_json(), {"codigo": 123, "preco": 59.9, "estoque": 0}
        )

    def test_defaults_to_zero_when_estoque_is_omitted(self):
        response = self.client.post(
            "/loja/produto", json={"codigo": 123, "preco": 59.90}
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.get_json(), {"codigo": 123, "preco": 59.9, "estoque": 0}
        )

    def test_negative_initial_stock_returns_400_and_registers_nothing(self):
        for estoque in (-1, -20):
            with self.subTest(estoque=estoque):
                response = self.client.post(
                    "/loja/produto",
                    json={"codigo": 123, "preco": 59.90, "estoque": estoque},
                )
                self.assertEqual(response.status_code, 400)

        self.assertEqual(self.repository.list_all(), [])
        self.assertEqual(self.client.get("/loja/produto/123/estoque").status_code, 404)

    def test_invalid_initial_stock_type_returns_400_and_registers_nothing(self):
        for estoque in ("20", "abc", 2.5, True, False, [], {}):
            with self.subTest(estoque=estoque):
                response = self.client.post(
                    "/loja/produto",
                    json={"codigo": 123, "preco": 59.90, "estoque": estoque},
                )
                self.assertEqual(response.status_code, 400)

        self.assertEqual(self.repository.list_all(), [])
        self.assertEqual(self.client.get("/loja/produto/123/estoque").status_code, 404)


if __name__ == "__main__":
    unittest.main()
