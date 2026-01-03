from __future__ import annotations
from typing import Optional

from src.core.service import EstoqueService


def _ask_int(prompt: str, default: int) -> int:
    raw = input(prompt).strip()
    if raw == "":
        return default
    return int(raw)


def _ask_float(prompt: str, default: float) -> float:
    raw = input(prompt).strip()
    if raw == "":
        return default
    return float(raw.replace(",", "."))


def run_cli(service: EstoqueService):
    print("\n=== Controle de Estoque (Protótipo) ===")
    print("Dica: o leitor de código de barras normalmente 'digita' o EAN e dá Enter.\n")

    while True:
        ean = input("Bipe/digite o EAN (ou 'sair'): ").strip()
        if not ean:
            continue
        if ean.lower() == "sair":
            print("Saindo...")
            return

        item = service.consultar(ean)

        if item is None:
            print("❗ Item não encontrado.")
            op = input("[1] Cadastrar agora  [2] Cancelar: ").strip()
            if op != "1":
                continue

            nome = input("Nome: ").strip()
            descricao = input("Descrição: ").strip()
            estoque_inicial = _ask_int("Estoque inicial (default 0): ", default=0)
            preco = _ask_float("Preço (default 0): ", default=0.0)

            try:
                novo = service.cadastrar(ean, nome, descricao, estoque_inicial=estoque_inicial, preco=preco)
                print(f"✅ Cadastrado: {novo.nome} | estoque={novo.estoque}\n")
            except Exception as ex:
                print(f"Erro ao cadastrar: {ex}\n")
            continue

        print(f"\nItem: {item.nome}")
        print(f"Descrição: {item.descricao}")
        print(f"EAN/ID: {item.id} | Estoque atual: {item.estoque} | Preço: {item.preco}\n")

        op = input("[1] Entrada  [2] Saída/Venda  [3] Voltar: ").strip()
        if op in ("3", ""):
            continue

        try:
            qnt = _ask_int("Quantidade (default 1): ", default=1)
            observacoes = input("Observações (opcional): ").strip()
            vendedor: Optional[str] = input("Vendedor (opcional): ").strip() or None

            if op == "1":
                atualizado = service.entrada(item.id, qnt, observacoes=observacoes, vendedor=vendedor)
                print(f"✅ Entrada registrada. Novo estoque: {atualizado.estoque}\n")
            elif op == "2":
                atualizado = service.saida(item.id, qnt, observacoes=observacoes, vendedor=vendedor)
                print(f"✅ Saída registrada. Novo estoque: {atualizado.estoque}\n")
            else:
                print("Opção inválida.\n")

        except Exception as ex:
            print(f"Erro: {ex}\n")
