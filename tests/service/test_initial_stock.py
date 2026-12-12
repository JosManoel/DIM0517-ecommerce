import unittest
from decimal import Decimal

from src.service import (
    FeaturedProduct,
    ImportedProduct,
    InMemoryProductRepository,
    InvalidDataError,
    Product,
    ProductService,
)


class InitialStockTest(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryProductRepository()
        self.service = ProductService(self.repository)

    def test_registers_with_positive_initial_stock_for_each_product_type(self):
        normal = self.service.register_product(1, Decimal("59.90"), "NORMAL", estoque=20)
        destaque = self.service.register_product(2, Decimal("80.00"), "DESTAQUE", estoque=15)
        importado = self.service.register_product(3, Decimal("200.00"), "IMPORTADO", estoque=30)

        self.assertIsInstance(normal, Product)
        self.assertEqual(normal.estoque, 20)
        self.assertIsInstance(destaque, FeaturedProduct)
        self.assertEqual(destaque.estoque, 15)
        self.assertEqual(destaque.popularidade, 10)
        self.assertIsInstance(importado, ImportedProduct)
        self.assertEqual(importado.estoque, 30)
        self.assertEqual(self.service.get_stock(1).estoque, 20)

    def test_registers_with_explicit_zero_initial_stock(self):
        product = self.service.register_product(123, Decimal("59.90"), estoque=0)

        self.assertEqual(product.estoque, 0)
        self.assertEqual(self.repository.get(123).estoque, 0)

    def test_defaults_to_zero_when_initial_stock_is_omitted(self):
        without_tipo = self.service.register_product(123, Decimal("59.90"))
        with_tipo = self.service.register_product(124, Decimal("59.90"), "NORMAL")

        self.assertEqual(without_tipo.estoque, 0)
        self.assertEqual(with_tipo.estoque, 0)

    def test_initial_stock_is_available_for_subsequent_operations(self):
        self.service.register_product(123, Decimal("10.00"), estoque=20)

        self.service.remove_stock(123, 5)
        sale = self.service.register_sale([{"codigo": 123, "quantidade": 15}])

        self.assertEqual(sale.total, Decimal("150.00"))
        self.assertEqual(self.repository.get(123).estoque, 0)

    def test_rejects_negative_initial_stock_and_registers_nothing(self):
        for estoque in (-1, -10, -100):
            with self.subTest(estoque=estoque):
                with self.assertRaises(InvalidDataError):
                    self.service.register_product(123, Decimal("59.90"), estoque=estoque)

        self.assertEqual(self.repository.list_all(), [])

    def test_rejects_invalid_initial_stock_type_and_registers_nothing(self):
        for estoque in ("20", "abc", 2.5, 0.0, True, False, [], {}):
            with self.subTest(estoque=estoque):
                with self.assertRaises(InvalidDataError):
                    self.service.register_product(123, Decimal("59.90"), estoque=estoque)

        self.assertEqual(self.repository.list_all(), [])


if __name__ == "__main__":
    unittest.main()
