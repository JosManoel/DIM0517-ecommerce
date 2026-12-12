from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from ..exceptions import InsufficientStockError
from ..models.product import (
    TIPO_DESTAQUE,
    TIPO_IMPORTADO,
    UNIDADES_POR_PONTO,
    FeaturedProduct,
    ImportedProduct,
    Product,
)
from ..models.sale import Sale, SaleItem
from ..repositories.product_repository import InMemoryProductRepository
from ..validators import (
    validate_codigo,
    validate_estoque_inicial,
    validate_itens,
    validate_preco,
    validate_quantidade,
    validate_taxa,
    validate_tipo,
)


class ProductService:
    """Ponto de entrada da camada de serviço para as operações com produtos.

    Não depende da API: pode ser chamado direto, por exemplo em testes.
    """

    def __init__(self, repository: InMemoryProductRepository | None = None) -> None:
        self._repository = repository if repository is not None else InMemoryProductRepository()

    def register_product(self, codigo, preco, tipo=None, estoque=None) -> Product:
        """Cadastrar Produto: registra um produto novo.

        O tipo é opcional: sem ele, o produto é NORMAL. O DESTAQUE começa com
        10 pontos de popularidade. O IMPORTADO tem os mesmos atributos do NORMAL.
        O estoque inicial também é opcional: sem ele, o produto começa com estoque 0.

        Lança InvalidDataError se o código, o preço, o tipo ou o estoque forem inválidos e
        ProductAlreadyExistsError se o código já estiver cadastrado.
        Nos dois casos, nada é alterado.
        """
        codigo = validate_codigo(codigo)
        preco = validate_preco(preco)
        tipo = validate_tipo(tipo)
        estoque = validate_estoque_inicial(estoque)
        if tipo == TIPO_DESTAQUE:
            product = FeaturedProduct(codigo=codigo, preco=preco, estoque=estoque)
        elif tipo == TIPO_IMPORTADO:
            product = ImportedProduct(codigo=codigo, preco=preco, estoque=estoque)
        else:
            product = Product(codigo=codigo, preco=preco, estoque=estoque)
        self._repository.add(product)
        return product

    def get_stock(self, codigo) -> Product:
        """Consultar Estoque: retorna o produto com o estoque atual.

        Lança InvalidDataError se o código for inválido e
        ProductNotFoundError se o produto não estiver cadastrado.
        """
        codigo = validate_codigo(codigo)
        return self._repository.get(codigo)

    def add_stock(self, codigo, quantidade) -> Product:
        """Entrada de Estoque: acrescenta uma quantidade ao estoque do produto.

        Lança InvalidDataError se o código ou a quantidade forem inválidos e
        ProductNotFoundError se o produto não estiver cadastrado.
        Nos dois casos, nada é alterado.
        """
        codigo = validate_codigo(codigo)
        quantidade = validate_quantidade(quantidade)
        product = self._repository.get(codigo)
        product.estoque += quantidade
        return product

    def remove_stock(self, codigo, quantidade) -> Product:
        """Saída de Estoque: subtrai uma quantidade do estoque do produto.

        Lança InvalidDataError se o código ou a quantidade forem inválidos,
        ProductNotFoundError se o produto não estiver cadastrado e
        InsufficientStockError se a quantidade for maior que o estoque.
        Em qualquer caso de erro, nada é alterado.
        """
        codigo = validate_codigo(codigo)
        quantidade = validate_quantidade(quantidade)
        product = self._repository.get(codigo)
        if quantidade > product.estoque:
            raise InsufficientStockError(codigo, product.estoque, quantidade)
        product.estoque -= quantidade
        return product

    def register_sale(self, itens) -> Sale:
        """Venda: baixa o estoque de todos os itens e calcula o total, de forma atômica.

        Recebe uma lista de dicionários com codigo e quantidade.

        *Códigos repetidos são aceitos, e o estoque é conferido pela soma das quantidades.
        *Cada 10 unidades vendidas de um produto destaque dão 1 ponto de popularidade.

        Lança InvalidDataError se a lista ou algum item for inválido,
        ProductNotFoundError se algum produto não estiver cadastrado e
        InsufficientStockError se faltar estoque para algum produto.
        Em qualquer caso de erro, nada é alterado.
        """
        pares = validate_itens(itens)

        solicitado: dict[int, int] = {}
        for codigo, quantidade in pares:
            solicitado[codigo] = solicitado.get(codigo, 0) + quantidade

        products = {codigo: self._repository.get(codigo) for codigo in solicitado}
        for codigo, quantidade in solicitado.items():
            if quantidade > products[codigo].estoque:
                raise InsufficientStockError(codigo, products[codigo].estoque, quantidade)

        sale_items = tuple(
            SaleItem(
                codigo=codigo,
                quantidade=quantidade,
                subtotal=products[codigo].preco * quantidade,
                estoque=products[codigo].estoque - solicitado[codigo],
            )
            for codigo, quantidade in pares
        )
        sale = Sale(total=sum((item.subtotal for item in sale_items), Decimal("0")), itens=sale_items)

        for codigo, quantidade in solicitado.items():
            product = products[codigo]
            product.estoque -= quantidade
            if isinstance(product, FeaturedProduct):
                product.popularidade += quantidade // UNIDADES_POR_PONTO
        return sale

    def adjust_imported_prices(self, taxa) -> list[Product]:
        """Reajuste: aplica a taxa percentual ao preço de todos os produtos importados.

        O novo preço é arredondado em duas casas (200,00 com taxa 10,5 = 221,00).
        Produtos NORMAL e DESTAQUE não são alterados. Devolve os importados com os
        novos preços (lista vazia se não houver nenhum).

        Lança InvalidDataError se a taxa for ausente, não numérica ou menor que -100.
        Nesse caso, nenhum preço é alterado.
        """
        taxa = validate_taxa(taxa)
        importados = [
            product for product in self._repository.list_all() if isinstance(product, ImportedProduct)
        ]
        novos_precos = [
            (product.preco * (Decimal(100) + taxa) / Decimal(100)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            for product in importados
        ]
        for product, novo_preco in zip(importados, novos_precos):
            product.preco = novo_preco
        return importados