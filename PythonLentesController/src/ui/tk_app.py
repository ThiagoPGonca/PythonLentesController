from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional

from src.core.service import EstoqueService
from src.core.models import Item


class EstoqueApp(tk.Tk):
    def __init__(self, service: EstoqueService):
        super().__init__()
        self.service = service
        self.title("Controle de Estoque (Protótipo)")
        self.geometry("720x420")

        self.current_item: Optional[Item] = None

        self._build_ui()
        self._set_focus_ean()

    def _build_ui(self):
        # --- Top: EAN scan ---
        frm_top = ttk.Frame(self, padding=10)
        frm_top.pack(fill="x")

        ttk.Label(frm_top, text="EAN (bipe aqui):").pack(side="left")
        self.ean_var = tk.StringVar()
        self.ean_entry = ttk.Entry(frm_top, textvariable=self.ean_var, width=30)
        self.ean_entry.pack(side="left", padx=10)
        self.ean_entry.bind("<Return>", self._on_scan_enter)

        ttk.Button(frm_top, text="Buscar", command=self._buscar_item).pack(side="left")

        ttk.Separator(self).pack(fill="x", padx=10, pady=5)

        # --- Middle: Item details ---
        frm_mid = ttk.Frame(self, padding=10)
        frm_mid.pack(fill="x")

        self.lbl_nome = ttk.Label(frm_mid, text="Nome: -")
        self.lbl_nome.pack(anchor="w")

        self.lbl_desc = ttk.Label(frm_mid, text="Descrição: -")
        self.lbl_desc.pack(anchor="w", pady=(2, 0))

        self.lbl_estoque = ttk.Label(frm_mid, text="Estoque: -")
        self.lbl_estoque.pack(anchor="w", pady=(2, 0))

        self.lbl_preco = ttk.Label(frm_mid, text="Preço: -")
        self.lbl_preco.pack(anchor="w", pady=(2, 0))

        ttk.Separator(self).pack(fill="x", padx=10, pady=5)

        # --- Actions: Entrada / Saida ---
        frm_actions = ttk.Frame(self, padding=10)
        frm_actions.pack(fill="x")

        ttk.Label(frm_actions, text="Quantidade:").grid(row=0, column=0, sticky="w")
        self.qnt_var = tk.StringVar(value="1")
        self.qnt_entry = ttk.Entry(frm_actions, textvariable=self.qnt_var, width=10)
        self.qnt_entry.grid(row=0, column=1, sticky="w", padx=(8, 15))

        ttk.Label(frm_actions, text="Observações:").grid(row=0, column=2, sticky="w")
        self.obs_var = tk.StringVar()
        self.obs_entry = ttk.Entry(frm_actions, textvariable=self.obs_var, width=30)
        self.obs_entry.grid(row=0, column=3, sticky="w", padx=(8, 15))

        ttk.Label(frm_actions, text="Vendedor:").grid(row=0, column=4, sticky="w")
        self.vend_var = tk.StringVar()
        self.vend_entry = ttk.Entry(frm_actions, textvariable=self.vend_var, width=15)
        self.vend_entry.grid(row=0, column=5, sticky="w", padx=(8, 0))

        frm_buttons = ttk.Frame(self, padding=10)
        frm_buttons.pack(fill="x")

        self.btn_entrada = ttk.Button(frm_buttons, text="Entrada", command=self._entrada, state="disabled")
        self.btn_entrada.pack(side="left", padx=(0, 10))

        self.btn_saida = ttk.Button(frm_buttons, text="Saída/Venda", command=self._saida, state="disabled")
        self.btn_saida.pack(side="left", padx=(0, 10))

        self.btn_cadastrar = ttk.Button(frm_buttons, text="Cadastrar Item", command=self._abrir_cadastro, state="disabled")
        self.btn_cadastrar.pack(side="left")

        ttk.Separator(self).pack(fill="x", padx=10, pady=5)

        # --- Log / status ---
        frm_log = ttk.Frame(self, padding=10)
        frm_log.pack(fill="both", expand=True)

        ttk.Label(frm_log, text="Mensagens:").pack(anchor="w")
        self.log = tk.Text(frm_log, height=8)
        self.log.pack(fill="both", expand=True)

        self._log_msg("Sistema iniciado. Bipe/digite um EAN e pressione Enter.")

    # ---------- Events / Actions ----------
    def _on_scan_enter(self, event=None):
        self._buscar_item()

    def _buscar_item(self):
        ean = (self.ean_var.get() or "").strip()
        if not ean:
            return

        try:
            item = self.service.consultar(ean)
            self.current_item = item

            if item is None:
                self._mostrar_item_na_tela(None)
                self._set_buttons(item_found=False)
                self._log_msg(f"Item não encontrado para EAN: {ean}")
            else:
                self._mostrar_item_na_tela(item)
                self._set_buttons(item_found=True)
                self._log_msg(f"Item encontrado: {item.nome} | estoque={item.estoque}")

        except Exception as ex:
            messagebox.showerror("Erro", str(ex))
            self._log_msg(f"Erro ao buscar: {ex}")

        # deixa pronto para o próximo scan
        self._set_focus_ean(select_all=True)

    def _entrada(self):
        if not self.current_item:
            return
        self._movimentar(tipo="ENTRADA")

    def _saida(self):
        if not self.current_item:
            return
        self._movimentar(tipo="SAIDA")

    def _movimentar(self, tipo: str):
        ean = self.current_item.id
        try:
            qnt = int(self.qnt_var.get().strip() or "1")
            obs = (self.obs_var.get() or "").strip()
            vend = (self.vend_var.get() or "").strip() or None

            if tipo == "ENTRADA":
                atualizado = self.service.entrada(ean, qnt, observacoes=obs, vendedor=vend)
                self._log_msg(f"✅ Entrada: +{qnt} | novo estoque={atualizado.estoque}")
            else:
                atualizado = self.service.saida(ean, qnt, observacoes=obs, vendedor=vend)
                self._log_msg(f"✅ Saída: -{qnt} | novo estoque={atualizado.estoque}")

            self.current_item = atualizado
            self._mostrar_item_na_tela(atualizado)

            # limpa campos de operação (opcional)
            self.qnt_var.set("1")
            self.obs_var.set("")
            self.vend_var.set("")

        except Exception as ex:
            messagebox.showerror("Erro", str(ex))
            self._log_msg(f"Erro ao movimentar: {ex}")

        self._set_focus_ean(select_all=True)

    def _abrir_cadastro(self):
        ean = (self.ean_var.get() or "").strip()
        if not ean:
            messagebox.showwarning("Atenção", "Digite/bipe um EAN primeiro.")
            return

        win = tk.Toplevel(self)
        win.title("Cadastrar Item")
        win.geometry("420x230")
        win.transient(self)
        win.grab_set()

        nome_var = tk.StringVar()
        desc_var = tk.StringVar()
        est_var = tk.StringVar(value="0")
        preco_var = tk.StringVar(value="0")

        frm = ttk.Frame(win, padding=10)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text=f"EAN/ID: {ean}").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))

        ttk.Label(frm, text="Nome:").grid(row=1, column=0, sticky="w")
        ttk.Entry(frm, textvariable=nome_var, width=35).grid(row=1, column=1, sticky="w")

        ttk.Label(frm, text="Descrição:").grid(row=2, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(frm, textvariable=desc_var, width=35).grid(row=2, column=1, sticky="w", pady=(8, 0))

        ttk.Label(frm, text="Estoque inicial:").grid(row=3, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(frm, textvariable=est_var, width=10).grid(row=3, column=1, sticky="w", pady=(8, 0))

        ttk.Label(frm, text="Preço:").grid(row=4, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(frm, textvariable=preco_var, width=10).grid(row=4, column=1, sticky="w", pady=(8, 0))

        def salvar():
            try:
                nome = nome_var.get().strip()
                desc = desc_var.get().strip()
                estoque = int(est_var.get().strip() or "0")
                preco = float((preco_var.get().strip() or "0").replace(",", "."))

                if not nome:
                    raise ValueError("Nome é obrigatório.")

                novo = self.service.cadastrar(ean, nome, desc, estoque_inicial=estoque, preco=preco)
                self._log_msg(f"✅ Cadastrado: {novo.nome} | estoque={novo.estoque}")
                self.current_item = novo
                self._mostrar_item_na_tela(novo)
                self._set_buttons(item_found=True)
                win.destroy()
                self._set_focus_ean(select_all=True)

            except Exception as ex:
                messagebox.showerror("Erro", str(ex))

        ttk.Button(frm, text="Salvar", command=salvar).grid(row=5, column=0, pady=15)
        ttk.Button(frm, text="Cancelar", command=win.destroy).grid(row=5, column=1, pady=15, sticky="w")

    # ---------- UI helpers ----------
    def _set_buttons(self, item_found: bool):
        if item_found:
            self.btn_entrada.config(state="normal")
            self.btn_saida.config(state="normal")
            self.btn_cadastrar.config(state="disabled")
        else:
            self.btn_entrada.config(state="disabled")
            self.btn_saida.config(state="disabled")
            self.btn_cadastrar.config(state="normal")

    def _mostrar_item_na_tela(self, item: Optional[Item]):
        if item is None:
            self.lbl_nome.config(text="Nome: -")
            self.lbl_desc.config(text="Descrição: -")
            self.lbl_estoque.config(text="Estoque: -")
            self.lbl_preco.config(text="Preço: -")
            return

        self.lbl_nome.config(text=f"Nome: {item.nome}")
        self.lbl_desc.config(text=f"Descrição: {item.descricao}")
        self.lbl_estoque.config(text=f"Estoque: {item.estoque}")
        self.lbl_preco.config(text=f"Preço: {item.preco}")

    def _log_msg(self, msg: str):
        self.log.insert("end", msg + "\n")
        self.log.see("end")

    def _set_focus_ean(self, select_all: bool = False):
        self.ean_entry.focus_set()
        if select_all:
            self.ean_entry.selection_range(0, "end")
