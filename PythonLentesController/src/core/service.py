from __future__ import annotations
from typing import Optional

from src.core.models import Item
from src.infra.excel_repo import ExcelRepo


class EstoqueService:
    def __init__(self, repo: ExcelRepo):
        self.repo = repo

    def consultar(self, ean: str) -> Optional[Item]:
        return self.repo.get_item_by_ean(ean)

    def cadastrar(self, ean: str, nome: str, descricao: str, estoque_inicial: int = 0, preco: float = 0.0) -> Item:
        return self.repo.add_item(ean=ean, nome=nome, descricao=descricao, estoque_inicial=estoque_inicial, preco=preco)

    def entrada(self, ean: str, qnt: int, observacoes: str = "", vendedor: Optional[str] = None) -> Item:
        return self.repo.apply_movement("ENTRADA", ean, qnt, observacoes=observacoes, vendedor=vendedor)

    def saida(self, ean: str, qnt: int, observacoes: str = "", vendedor: Optional[str] = None) -> Item:
        return self.repo.apply_movement("SAIDA", ean, qnt, observacoes=observacoes, vendedor=vendedor)
