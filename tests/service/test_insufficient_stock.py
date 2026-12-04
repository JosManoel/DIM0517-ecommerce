import unittest
from decimal import Decimal

from src.service import (
    InMemoryProductRepository,
    InsufficientStockError,
    Product,
    ProductService,
)


class InsufficientStockTest(unittest.TestCase):
    """Bug 1 (#40): a saída e a venda não podem deixar o estoque negativo."""

    def setUp(self):
        self.repository = InMemoryProductRepository()
        self.service = ProductService(self.repository)
        self.repository.add(Product(codigo=123, preco=Decimal("59.90"), estoque=5))
        self.repository.add(Product(codigo=456, preco=Decimal("69.90"), estoque=0))

    def test_error_has_message_and_details(self):
        with self.assertRaises(InsufficientStockError) as ctx:
            self.service.remove_stock(123, 6)

        self.assertEqual(str(ctx.exception), "Estoque insuficiente para o produto 123")
        self.assertEqual(ctx.exception.codigo, 123)
        self.assertEqual(ctx.exception.disponivel, 5)
        self.assertEqual(ctx.exception.solicitado, 6)

    def test_remove_stock_from_product_with_zero_stock_raises(self):
        with self.assertRaises(InsufficientStockError):
            self.service.remove_stock(456, 1)

        self.assertEqual(self.repository.get(456).estoque, 0)

    def test_sale_reports_first_product_without_stock_and_changes_nothing(self):
        with self.assertRaises(InsufficientStockError) as ctx:
            self.service.register_sale(
                [{"codigo": 456, "quantidade": 1}, {"codigo": 123, "quantidade": 6}]
            )

        self.assertEqual(ctx.exception.codigo, 456)
        self.assertEqual(self.repository.get(123).estoque, 5)
        self.assertEqual(self.repository.get(456).estoque, 0)


if __name__ == "__main__":
    unittest.main()
