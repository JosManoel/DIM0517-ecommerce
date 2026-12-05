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


class RegisterImportedProductTest(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryProductRepository()
        self.service = ProductService(self.repository)

    def test_registers_imported_product_with_zero_stock(self):
        product = self.service.register_product(1, Decimal("200.00"), "IMPORTADO")

        self.assertIsInstance(product, ImportedProduct)
        self.assertEqual(product.tipo, "IMPORTADO")
        self.assertEqual(product.codigo, 1)
        self.assertEqual(product.preco, Decimal("200.00"))
        self.assertEqual(product.estoque, 0)

    def test_imported_product_has_only_the_original_attributes(self):
        product = self.service.register_product(1, 10.0, "IMPORTADO")

        self.assertEqual(set(vars(product)), {"codigo", "preco", "estoque"})


class AdjustImportedPricesTest(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryProductRepository()
        self.service = ProductService(self.repository)

    def preco(self, codigo):
        return self.repository.get(codigo).preco

    def test_spec_example_200_with_10_5_percent_gives_221(self):
        self.service.register_product(1, Decimal("200.00"), "IMPORTADO")

        result = self.service.adjust_imported_prices(10.5)

        self.assertEqual(self.preco(1), Decimal("221.00"))
        self.assertEqual([product.preco for product in result], [Decimal("221.00")])

    def test_adjusts_every_imported_product(self):
        self.service.register_product(1, Decimal("100.00"), "IMPORTADO")
        self.service.register_product(2, Decimal("50.00"), "IMPORTADO")

        result = self.service.adjust_imported_prices(10)

        self.assertEqual(self.preco(1), Decimal("110.00"))
        self.assertEqual(self.preco(2), Decimal("55.00"))
        self.assertEqual([product.codigo for product in result], [1, 2])

    def test_negative_taxa_reduces_the_price(self):
        self.service.register_product(1, Decimal("200.00"), "IMPORTADO")

        self.service.adjust_imported_prices(-10)

        self.assertEqual(self.preco(1), Decimal("180.00"))

    def test_taxa_of_minus_100_is_accepted_and_zeroes_the_price(self):
        self.service.register_product(1, Decimal("200.00"), "IMPORTADO")

        self.service.adjust_imported_prices(-100)

        self.assertEqual(self.preco(1), Decimal("0.00"))

    def test_rounds_half_up_to_two_decimal_places(self):
        self.service.register_product(1, Decimal("0.10"), "IMPORTADO")

        self.service.adjust_imported_prices(5)

        self.assertEqual(self.preco(1), Decimal("0.11"))

    def test_normal_and_featured_products_keep_their_prices(self):
        self.service.register_product(1, Decimal("100.00"))
        self.service.register_product(2, Decimal("100.00"), "DESTAQUE")
        self.service.register_product(3, Decimal("100.00"), "IMPORTADO")

        self.service.adjust_imported_prices(10)

        self.assertIs(type(self.repository.get(1)), Product)
        self.assertIsInstance(self.repository.get(2), FeaturedProduct)
        self.assertEqual(self.preco(1), Decimal("100.00"))
        self.assertEqual(self.preco(2), Decimal("100.00"))
        self.assertEqual(self.preco(3), Decimal("110.00"))

    def test_without_imported_products_returns_empty_list(self):
        self.service.register_product(1, Decimal("100.00"))

        result = self.service.adjust_imported_prices(10)

        self.assertEqual(result, [])
        self.assertEqual(self.preco(1), Decimal("100.00"))

    def test_invalid_taxa_raises_and_keeps_every_price(self):
        self.service.register_product(1, Decimal("100.00"), "IMPORTADO")
        self.service.register_product(2, Decimal("50.00"), "IMPORTADO")
        invalid_values = [None, "abc", "10", True, -100.01, -101, float("nan"), float("inf")]

        for taxa in invalid_values:
            with self.subTest(taxa=taxa):
                with self.assertRaises(InvalidDataError):
                    self.service.adjust_imported_prices(taxa)
                self.assertEqual(self.preco(1), Decimal("100.00"))
                self.assertEqual(self.preco(2), Decimal("50.00"))


if __name__ == "__main__":
    unittest.main()