from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class Item:
    id:str #vamos utilizar o Ean como id
    nome:str
    descricao:str
    estoque:int
    preco:float


@dataclass
class Movimento:
    timestamp:datetime
    tipo:str # "ENTRADA" \ "SAIDA"
    ean: str
    qnt: int
    estoque_antes: int
    estoque_depois: int
    observacoes: str
    vendedor:Optional[str] = None