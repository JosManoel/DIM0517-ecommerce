"""Entidades Produto, Produto Destaque e Produto Importado da camada de serviço."""

from dataclasses import dataclass
from decimal import Decimal

# Tipos de produto aceitos no cadastro (versão 1.1).
TIPO_NORMAL = "NORMAL"
TIPO_DESTAQUE = "DESTAQUE"
TIPO_IMPORTADO = "IMPORTADO"

# Pontuação de popularidade de um produto destaque recém-cadastrado.
POPULARIDADE_INICIAL = 10

# Unidades vendidas de um produto destaque para ganhar 1 ponto de popularidade.
UNIDADES_POR_PONTO = 10

# Tipos aceitos no cadastro.
TIPOS_ACEITOS = (TIPO_NORMAL, TIPO_DESTAQUE, TIPO_IMPORTADO)


@dataclass
class Product:
    """Produto da loja.

    Os atributos são código, preço e estoque, com os mesmos nomes dos campos da API.
    O tipo é fixo para cada classe e não é um campo do produto.
    """

    tipo = TIPO_NORMAL

    codigo: int
    preco: Decimal
    estoque: int = 0


@dataclass
class FeaturedProduct(Product):
    """Produto destaque: além dos atributos do produto, tem uma pontuação de popularidade.

    Começa com 10 pontos e ganha 1 ponto a cada 10 unidades vendidas.
    """

    tipo = TIPO_DESTAQUE

    popularidade: int = POPULARIDADE_INICIAL


@dataclass
class ImportedProduct(Product):
    """Produto importado: os mesmos atributos do produto original.

    É o único tipo que sofre o reajuste percentual de preço.
    """

    tipo = TIPO_IMPORTADO