import unittest
from decimal import Decimal

from src.service import (
    InMemoryProductRepository,
    InvalidDataError,
    Product,
    ProductService,
)


class InvalidValuesTest(unittest.TestCase):
    """Bug 2 (#41): preço >= 0 no cadastro e quantidade > 0 nas movimentações, sem alterar dados em erro."""

    def setUp(self):
        self.repository = InMemoryProductRepository()
        self.service = ProductService(self.repository)
        self.repository.add(Product(codigo=123, preco=Decimal("59.90"), estoque=15))
        self.repository.add(Product(codigo=456, preco=Decimal("69.90"), estoque=8))

    def _snapshot(self):
        return [
            (p.codigo, p.preco, p.estoque)
            for p in sorted(self.repository.list_all(), key=lambda item: item.codigo)
        ]

    def test_register_product_accepts_zero_price(self):
        product = self.service.register_product(789, 0)

        self.assertEqual(product.codigo, 789)
        self.assertEqual(product.preco, Decimal("0"))
        self.assertEqual(product.estoque, 0)
        self.assertIs(self.repository.get(789), product)

    def test_register_product_rejects_negative_price_and_changes_nothing(self):
        before = self._snapshot()

        for preco in (-1, -0.01, Decimal("-0.01"), Decimal("-59.90")):
            with self.subTest(preco=preco):
                with self.assertRaises(InvalidDataError):
                    self.service.register_product(789, preco)
                self.assertIsNone(self.repository.find(789))
                self.assertEqual(self._snapshot(), before)

    def test_add_stock_rejects_zero_or_negative_quantity_and_changes_nothing(self):
        before = self._snapshot()

        for quantidade in (0, -1, -10):
            with self.subTest(quantidade=quantidade):
                with self.assertRaises(InvalidDataError):
                    self.service.add_stock(123, quantidade)
                self.assertEqual(self._snapshot(), before)

    def test_remove_stock_rejects_zero_or_negative_quantity_and_changes_nothing(self):
        before = self._snapshot()

        for quantidade in (0, -1, -10):
            with self.subTest(quantidade=quantidade):
                with self.assertRaises(InvalidDataError):
                    self.service.remove_stock(123, quantidade)
                self.assertEqual(self._snapshot(), before)

    def test_register_sale_rejects_zero_or_negative_quantity_and_changes_nothing(self):
        before = self._snapshot()

        for quantidade in (0, -1, -10):
            with self.subTest(quantidade=quantidade):
                with self.assertRaises(InvalidDataError):
                    self.service.register_sale(
                        [
                            {"codigo": 123, "quantidade": 2},
                            {"codigo": 456, "quantidade": quantidade},
                        ]
                    )
                self.assertEqual(self._snapshot(), before)


if __name__ == "__main__":
    unittest.main()
