import unittest
from decimal import Decimal

from src.api.app import create_app
from src.service import InMemoryProductRepository, ProductService


class ImportedProductRoutesTest(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryProductRepository()
        self.client = create_app(ProductService(self.repository)).test_client()

    def register(self, codigo, preco, tipo=None):
        body = {"codigo": codigo, "preco": preco}
        if tipo is not None:
            body["tipo"] = tipo
        return self.client.post("/loja/produto", json=body)

    def reajuste(self, body):
        return self.client.put("/loja/produto/reajuste", json=body)

    def preco(self, codigo):
        return self.repository.get(codigo).preco

    def test_register_imported_returns_only_codigo_preco_and_estoque(self):
        response = self.register(1, 10.0, "IMPORTADO")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json(), {"codigo": 1, "preco": 10.0, "estoque": 0})

    def test_reajuste_example_from_spec_returns_200_with_the_imported_list(self):
        self.register(1, 200.0, "IMPORTADO")

        response = self.reajuste({"taxa": 10.5})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [{"codigo": 1, "preco": 221.0, "estoque": 0}])

    def test_reajuste_without_imported_products_returns_200_and_empty_list(self):
        self.register(1, 100.0)

        response = self.reajuste({"taxa": 10})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])

    def test_reajuste_changes_only_imported_products(self):
        self.register(1, 100.0)
        self.register(2, 100.0, "DESTAQUE")
        self.register(3, 100.0, "IMPORTADO")

        self.reajuste({"taxa": 10})

        self.assertEqual(self.preco(1), Decimal("100"))
        self.assertEqual(self.preco(2), Decimal("100"))
        self.assertEqual(self.preco(3), Decimal("110.00"))

    def test_invalid_taxa_returns_400_and_keeps_prices(self):
        self.register(1, 100.0, "IMPORTADO")
        invalid_bodies = [{}, {"taxa": None}, {"taxa": "abc"}, {"taxa": True}, {"taxa": -100.01}]

        for body in invalid_bodies:
            with self.subTest(body=body):
                self.assertEqual(self.reajuste(body).status_code, 400)
                self.assertEqual(self.preco(1), Decimal("100"))

    def test_missing_body_returns_400_and_keeps_prices(self):
        self.register(1, 100.0, "IMPORTADO")

        response = self.client.put("/loja/produto/reajuste")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.preco(1), Decimal("100"))


if __name__ == "__main__":
    unittest.main()