from __future__ import annotations

from datetime import datetime
from typing import Optional, Any

from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.worksheet import Worksheet

from src.core.models import Item, Movimento
from src.infra.file_lock import FileLock


ITENS_SHEET = "Itens"
MOV_SHEET = "Movimentacoes"

ITENS_HEADERS = ["id", "nome", "descricao", "estoque", "preco"]
MOV_HEADERS = [
    "timestamp", "tipo", "ean", "qnt", "estoque_antes", "estoque_depois", "observacoes", "vendedor"
]


class ExcelRepo:
    def __init__(self, path_xlsx: str):
        self.path_xlsx = path_xlsx
        self.lock_path = f"{path_xlsx}.lock"

    # ---------- Public API ----------
    def ensure_file(self) -> None:
        try:
            load_workbook(self.path_xlsx)
            return
        except FileNotFoundError:
            pass

        wb = Workbook()
        ws0 = wb.active
        ws0.title = ITENS_SHEET
        self._write_headers(ws0, ITENS_HEADERS)

        ws_mov = wb.create_sheet(MOV_SHEET)
        self._write_headers(ws_mov, MOV_HEADERS)

        wb.save(self.path_xlsx)

    def get_item_by_ean(self, ean: str) -> Optional[Item]:
        ean = self._norm_ean(ean)
        wb = load_workbook(self.path_xlsx)
        ws = wb[ITENS_SHEET]
        row = self._find_row_by_id(ws, ean)
        if row is None:
            return None
        return self._row_to_item(ws, row)

    def add_item(self, ean: str, nome: str, descricao: str, estoque_inicial: int = 0, preco: float = 0.0) -> Item:
        ean = self._norm_ean(ean)
        if estoque_inicial < 0:
            raise ValueError("Estoque inicial não pode ser negativo.")
        if preco < 0:
            raise ValueError("Preço não pode ser negativo.")

        with FileLock(self.lock_path):
            wb = load_workbook(self.path_xlsx)
            ws = wb[ITENS_SHEET]

            if self._find_row_by_id(ws, ean) is not None:
                raise ValueError("Já existe um item com esse EAN (id).")

            ws.append([ean, nome, descricao, int(estoque_inicial), float(preco)])
            wb.save(self.path_xlsx)

        return Item(id=ean, nome=nome, descricao=descricao, estoque=int(estoque_inicial), preco=float(preco))

    def apply_movement(self, tipo: str, ean: str, qnt: int, observacoes: str = "", vendedor: Optional[str] = None) -> Item:
        tipo = tipo.upper().strip()
        if tipo not in ("ENTRADA", "SAIDA"):
            raise ValueError("Tipo inválido. Use ENTRADA ou SAIDA.")
        if qnt <= 0:
            raise ValueError("Quantidade deve ser maior que zero.")

        ean = self._norm_ean(ean)

        with FileLock(self.lock_path):
            wb = load_workbook(self.path_xlsx)
            ws_itens = wb[ITENS_SHEET]
            ws_mov = wb[MOV_SHEET]

            row = self._find_row_by_id(ws_itens, ean)
            if row is None:
                raise ValueError("Item não encontrado para este EAN.")

            item = self._row_to_item(ws_itens, row)
            antes = int(item.estoque)

            if tipo == "ENTRADA":
                depois = antes + int(qnt)
            else:
                depois = antes - int(qnt)
                if depois < 0:
                    raise ValueError(f"Estoque insuficiente. Atual: {antes}, tentativa de saída: {qnt}")

            # Atualiza estoque
            estoque_col = self._col_index(ws_itens, "estoque")
            ws_itens.cell(row=row, column=estoque_col).value = depois

            # Log
            mov = Movimento(
                timestamp=datetime.now(),
                tipo=tipo,
                ean=ean,
                qnt=int(qnt),
                estoque_antes=antes,
                estoque_depois=depois,
                observacoes=observacoes,
                vendedor=vendedor
            )
            ws_mov.append([
                mov.timestamp, mov.tipo, mov.ean, mov.qnt, mov.estoque_antes,
                mov.estoque_depois, mov.observacoes, mov.vendedor
            ])

            wb.save(self.path_xlsx)

        return self.get_item_by_ean(ean)

    # ---------- Helpers ----------
    def _write_headers(self, ws: Worksheet, headers: list[str]) -> None:
        ws.append(headers)
        ws.freeze_panes = "A2"

    def _norm_ean(self, ean: str) -> str:
        ean = (ean or "").strip()
        return ean.replace("\n", "").replace("\r", "")

    def _col_index(self, ws: Worksheet, header_name: str) -> int:
        headers = [c.value for c in ws[1]]
        try:
            return headers.index(header_name) + 1
        except ValueError:
            raise RuntimeError(f"Cabeçalho '{header_name}' não encontrado na aba {ws.title}.")

    def _find_row_by_id(self, ws: Worksheet, ean_id: str) -> Optional[int]:
        id_col = self._col_index(ws, "id")
        for r in range(2, ws.max_row + 1):
            val = ws.cell(row=r, column=id_col).value
            if val is None:
                continue
            if str(val).strip() == ean_id:
                return r
        return None

    def _row_to_item(self, ws: Worksheet, row: int) -> Item:
        def get(name: str) -> Any:
            return ws.cell(row=row, column=self._col_index(ws, name)).value

        estoque_val = get("estoque")
        preco_val = get("preco")

        return Item(
            id=str(get("id")),
            nome=str(get("nome") or ""),
            descricao=str(get("descricao") or ""),
            estoque=int(estoque_val) if estoque_val is not None else 0,
            preco=float(preco_val) if preco_val is not None else 0.0,
        )
