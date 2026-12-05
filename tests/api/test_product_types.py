import unittest

from src.api.app import create_app
from src.service import InMemoryProductRepository, ProductService


class RegisterTipoRouteTest(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def register(self, **extra):
        return self.client.post("/loja/produto", json={"codigo": 1, "preco": 10.0, **extra})

    def test_without_tipo_response_is_the_same_as_v1_0(self):
        response = self.register()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json(), {"codigo": 1, "preco": 10.0, "estoque": 0})

    def test_explicit_normal_response_is_the_same_as_v1_0(self):
        response = self.register(tipo="NORMAL")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json(), {"codigo": 1, "preco": 10.0, "estoque": 0})

    def test_destaque_response_includes_tipo_and_popularidade(self):
        response = self.register(tipo="DESTAQUE")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.get_json(),
            {"codigo": 1, "preco": 10.0, "estoque": 0, "tipo": "DESTAQUE", "popularidade": 10},
        )

    def test_unknown_tipo_returns_400_and_registers_nothing(self):
        for tipo in ["XYZ", "destaque", 5, True]:
            with self.subTest(tipo=tipo):
                self.assertEqual(self.register(tipo=tipo).status_code, 400)

        self.assertEqual(self.client.get("/loja/produto/1/estoque").status_code, 404)


class FeaturedSaleRouteTest(unittest.TestCase):
    def test_sale_through_the_api_gives_points(self):
        repository = InMemoryProductRepository()
        client = create_app(ProductService(repository)).test_client()
        client.post("/loja/produto", json={"codigo": 1, "preco": 10.0, "tipo": "DESTAQUE"})
        client.put("/loja/produto/1/entrada", json={"quantidade": 100})

        response = client.post("/loja/venda", json={"itens": [{"codigo": 1, "quantidade": 54}]})

        self.assertEqual(response.status_code, 201)
        self.assertEqual(repository.get(1).popularidade, 15)


if __name__ == "__main__":
    unittest.main()