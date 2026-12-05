import unittest

from src.service import (
    FeaturedProduct,
    InMemoryProductRepository,
    InvalidDataError,
    Product,
    ProductNotFoundError,
    ProductService,
)


class RegisterProductTipoTest(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryProductRepository()
        self.service = ProductService(self.repository)

    def test_without_tipo_registers_normal_product(self):
        product = self.service.register_product(1, 10.0)

        self.assertIs(type(product), Product)
        self.assertEqual(product.tipo, "NORMAL")
        self.assertEqual(product.estoque, 0)

    def test_explicit_normal_registers_normal_product(self):
        product = self.service.register_product(1, 10.0, "NORMAL")

        self.assertIs(type(product), Product)
        self.assertEqual(product.tipo, "NORMAL")

    def test_destaque_starts_with_10_points_and_zero_stock(self):
        product = self.service.register_product(1, 10.0, "DESTAQUE")

        self.assertIsInstance(product, FeaturedProduct)
        self.assertEqual(product.tipo, "DESTAQUE")
        self.assertEqual(product.popularidade, 10)
        self.assertEqual(product.estoque, 0)

    def test_unknown_tipo_raises_and_registers_nothing(self):
        for tipo in ["XYZ", "destaque", "", 5, True]:
            with self.subTest(tipo=tipo):
                with self.assertRaises(InvalidDataError):
                    self.service.register_product(1, 10.0, tipo)
                self.assertFalse(self.repository.exists(1))


class FeaturedSalePointsTest(unittest.TestCase):
    """Produto 1 é DESTAQUE com estoque 100 (10 pontos iniciais)."""

    def setUp(self):
        self.repository = InMemoryProductRepository()
        self.service = ProductService(self.repository)
        self.service.register_product(1, 10.0, "DESTAQUE")
        self.service.add_stock(1, 100)

    def sell(self, *quantidades):
        return self.service.register_sale(
            [{"codigo": 1, "quantidade": quantidade} for quantidade in quantidades]
        )

    def popularidade(self):
        return self.repository.get(1).popularidade

    def test_9_units_give_no_point(self):
        self.sell(9)

        self.assertEqual(self.popularidade(), 10)

    def test_10_units_give_1_point(self):
        self.sell(10)

        self.assertEqual(self.popularidade(), 11)

    def test_54_units_give_5_points(self):
        self.sell(54)

        self.assertEqual(self.popularidade(), 15)

    def test_points_accumulate_over_sales(self):
        self.sell(10)
        self.sell(25)

        self.assertEqual(self.popularidade(), 13)

    def test_repeated_items_sum_quantities(self):
        # 6 + 6 = 12 unidades na mesma venda: 1 ponto (e não 0).
        self.sell(6, 6)

        self.assertEqual(self.popularidade(), 11)

    def test_normal_product_has_no_points(self):
        self.service.register_product(2, 10.0)
        self.service.add_stock(2, 100)

        self.service.register_sale([{"codigo": 2, "quantidade": 50}])

        self.assertFalse(hasattr(self.repository.get(2), "popularidade"))

    def test_refused_sale_gives_no_points_and_keeps_stock(self):
        with self.assertRaises(ProductNotFoundError):
            self.service.register_sale(
                [{"codigo": 1, "quantidade": 20}, {"codigo": 999, "quantidade": 1}]
            )

        self.assertEqual(self.popularidade(), 10)
        self.assertEqual(self.repository.get(1).estoque, 100)


if __name__ == "__main__":
    unittest.main()