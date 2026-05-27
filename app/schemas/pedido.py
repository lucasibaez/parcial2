from typing import Optional, List
from datetime import datetime
from sqlmodel import SQLModel
from pydantic import ConfigDict
from app.schemas.detalle_pedido import (
    DetallePedidoCreate,
    DetallePedidoRead
)

# 👇 IMPORTANTE: este schema tiene que existir en tu proyecto
from app.schemas.direccion import DireccionRead


# =========================
# PEDIDO CREATE
# =========================
class PedidoCreate(SQLModel):

    direccion_id: int
    forma_pago_codigo: str

    notas: Optional[str] = None

    detalles: List[DetallePedidoCreate]


# =========================
# PEDIDO READ
# =========================
class PedidoRead(SQLModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    usuario_id: int

    
    direccion_id: Optional[int] = None
    direccion: Optional[DireccionRead] = None

    forma_pago_codigo: str
    estado_codigo: str

    subtotal: float
    descuento: float
    costo_envio: float
    total: float

    notas: Optional[str] = None

    created_at: datetime
    updated_at: datetime

    detalles: List[DetallePedidoRead] = []