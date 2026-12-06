import unittest
from decimal import Decimal

from src.api.app import create_app
from src.service import InMemoryProductRepository, Product, ProductService


class InvalidValuesRouteTest(unittest.TestCase):
    """Bug 2 (#41): valores inválidos respondem 400 Bad Request e nenhum dado é alterado."""

    def setUp(self):
        self.repository = InMemoryProductRepository()
        self.repository.add(Product(codigo=123, preco=Decimal("59.90"), estoque=15))
        self.repository.add(Product(codigo=456, preco=Decimal("69.90"), estoque=8))
        self.client = create_app(ProductService(self.repository)).test_client()

    def _snapshot(self):
        return [
            (p.codigo, p.preco, p.estoque)
            for p in sorted(self.repository.list_all(), key=lambda item: item.codigo)
        ]

    def test_register_product_with_zero_price_returns_201(self):
        for codigo, preco in ((789, 0), (790, 0.0)):
            with self.subTest(preco=preco):
                response = self.client.post(
                    "/loja/produto", json={"codigo": codigo, "preco": preco}
                )
                self.assertEqual(response.status_code, 201)
                self.assertEqual(
                    response.get_json(),
                    {"codigo": codigo, "preco": 0.0, "estoque": 0},
                )

    def test_register_product_with_negative_price_returns_400_and_changes_nothing(self):
        before = self._snapshot()

        for preco in (-1, -0.01, -59.90):
            with self.subTest(preco=preco):
                response = self.client.post(
                    "/loja/produto", json={"codigo": 789, "preco": preco}
                )
                self.assertEqual(response.status_code, 400)
                self.assertIsNone(self.repository.find(789))
                self.assertEqual(self._snapshot(), before)

    def test_add_stock_with_zero_or_negative_quantity_returns_400_and_changes_nothing(self):
        before = self._snapshot()

        for quantidade in (0, -1, -10):
            with self.subTest(quantidade=quantidade):
                response = self.client.put(
                    "/loja/produto/123/entrada", json={"quantidade": quantidade}
                )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(self._snapshot(), before)

    def test_remove_stock_with_zero_or_negative_quantity_returns_400_and_changes_nothing(self):
        before = self._snapshot()

        for quantidade in (0, -1, -10):
            with self.subTest(quantidade=quantidade):
                response = self.client.put(
                    "/loja/produto/123/saida", json={"quantidade": quantidade}
                )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(self._snapshot(), before)

    def test_sale_with_zero_or_negative_quantity_returns_400_and_changes_nothing(self):
        before = self._snapshot()

        for quantidade in (0, -1, -10):
            with self.subTest(quantidade=quantidade):
                response = self.client.post(
                    "/loja/venda",
                    json={
                        "itens": [
                            {"codigo": 123, "quantidade": 2},
                            {"codigo": 456, "quantidade": quantidade},
                        ]
                    },
                )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(self._snapshot(), before)


if __name__ == "__main__":
    unittest.main()
