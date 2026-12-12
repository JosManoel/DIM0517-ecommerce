"""API REST da loja (Flask).

Esta camada só confere o formato do corpo, repassa a chamada para o
ProductService e traduz o resultado (ou a exceção de domínio) para HTTP.
Nenhuma regra de negócio fica aqui: a validação dos valores é do serviço.
"""

from __future__ import annotations

from flask import Flask, jsonify, request

from src.service import (
    DomainError,
    FeaturedProduct,
    InsufficientStockError,
    InvalidDataError,
    ProductAlreadyExistsError,
    ProductNotFoundError,
    ProductService,
    
)

# Mapeamento único: exceção de domínio -> status HTTP.
ERROR_STATUS = {
    InvalidDataError: 400,
    ProductNotFoundError: 404,
    ProductAlreadyExistsError: 409,
    InsufficientStockError: 409,
}


def _read_json_object() -> dict:
    """Lê o corpo da requisição e garante que é um objeto JSON."""
    data = request.get_json(force=True, silent=True)
    if not isinstance(data, dict):
        raise InvalidDataError("Corpo da requisição ausente ou JSON inválido")
    return data


def _parse_codigo(codigo: str) -> int:
    """Converte o código da URL para inteiro (apenas dígitos ASCII, com '-' opcional).

    Com <int:codigo> na rota, o Flask responderia 404 em vez de 400
    quando o código não fosse numérico. Já int() puro aceitaria '_', '+',
    espaços e algarismos Unicode não ASCII.
    """
    digits = codigo.removeprefix("-")
    if not digits or not (digits.isascii() and digits.isdigit()):
        raise InvalidDataError("O código do produto deve ser um número inteiro")
    return int(codigo)


def _product_to_json(product) -> dict:
    # preco sai como número no JSON (e não como texto).
    body = {
        "codigo": product.codigo,
        "preco": float(product.preco),
        "estoque": product.estoque,
    }
    # Só o produto destaque expõe tipo e popularidade; o NORMAL continua igual à v1.0.
    if isinstance(product, FeaturedProduct):
        body["tipo"] = product.tipo
        body["popularidade"] = product.popularidade
    return body


def _stock_to_json(product) -> dict:
    return {
        "codigo": product.codigo,
        "estoque": product.estoque,
    }


def _sale_to_json(sale) -> dict:
    # total e subtotal saem como número no JSON (e não como texto).
    return {
        "total": float(sale.total),
        "itens": [
            {
                "codigo": item.codigo,
                "quantidade": item.quantidade,
                "subtotal": float(item.subtotal),
                "estoque": item.estoque,
            }
            for item in sale.itens
        ],
    }



def create_app(service: ProductService | None = None) -> Flask:
    """Cria a aplicação Flask, com uma única instância de ProductService."""
    app = Flask(__name__)
    product_service = service if service is not None else ProductService()

    @app.errorhandler(DomainError)
    def handle_domain_error(error: DomainError):
        status = ERROR_STATUS.get(type(error), 400)
        return jsonify({"erro": str(error)}), status

    @app.post("/loja/produto")
    def register_product():
        data = _read_json_object()
        product = product_service.register_product(
            data.get("codigo"), data.get("preco"), data.get("tipo"), data.get("estoque")
        )
        return jsonify(_product_to_json(product)), 201

    @app.get("/loja/produto/<codigo>/estoque")
    def get_stock(codigo: str):
        product = product_service.get_stock(_parse_codigo(codigo))
        return jsonify(_stock_to_json(product)), 200

    @app.put("/loja/produto/<codigo>/entrada")
    def add_stock(codigo: str):
        codigo_int = _parse_codigo(codigo)
        data = _read_json_object()
        product = product_service.add_stock(codigo_int, data.get("quantidade"))
        return jsonify(_stock_to_json(product)), 200

    @app.put("/loja/produto/<codigo>/saida")
    def remove_stock(codigo: str):
        codigo_int = _parse_codigo(codigo)
        data = _read_json_object()
        product = product_service.remove_stock(codigo_int, data.get("quantidade"))
        return jsonify(_stock_to_json(product)), 200

    @app.post("/loja/venda")
    def register_sale():
        data = _read_json_object()
        sale = product_service.register_sale(data.get("itens"))
        return jsonify(_sale_to_json(sale)), 201

    @app.put("/loja/produto/reajuste")
    def adjust_prices():
        data = _read_json_object()
        products = product_service.adjust_imported_prices(data.get("taxa"))
        return jsonify([_product_to_json(product) for product in products]), 200

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
