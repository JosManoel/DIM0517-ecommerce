import unittest
from decimal import Decimal

from src.api.app import create_app
from src.service import InMemoryProductRepository, Product, ProductService


class InsufficientStockRouteTest(unittest.TestCase):
    """Bug 1 (#40): estoque insuficiente responde 409 Conflict e não altera nada."""

    def setUp(self):
        self.repository = InMemoryProductRepository()
        self.repository.add(Product(codigo=123, preco=Decimal("59.90"), estoque=5))
        self.repository.add(Product(codigo=456, preco=Decimal("69.90"), estoque=0))
        self.client = create_app(ProductService(self.repository)).test_client()

    def test_remove_stock_from_zero_stock_returns_409(self):
        response = self.client.put("/loja/produto/456/saida", json={"quantidade": 1})

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json(), {"erro": "Estoque insuficiente para o produto 456"})
        self.assertEqual(self.repository.get(456).estoque, 0)

    def test_sale_with_repeated_codigo_above_stock_returns_409(self):
        response = self.client.post(
            "/loja/venda",
            json={"itens": [{"codigo": 123, "quantidade": 3}, {"codigo": 123, "quantidade": 3}]},
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json(), {"erro": "Estoque insuficiente para o produto 123"})
        self.assertEqual(self.repository.get(123).estoque, 5)


if __name__ == "__main__":
    unittest.main()
