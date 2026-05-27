from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from app.schemas.categoria import CategoriaRead
from app.schemas.ingrediente import IngredienteRead


# =========================
# CREATE PRODUCTO
# =========================
class ProductoCreate(BaseModel):
    nombre: str
    descripcion: Optional[str] = None
    precio_base: float
    stock_cantidad: int

    imagenes_url: Optional[List[str]] = None

    disponible: bool = True

    categorias: List[dict] = []
    ingredientes: List[dict] = []


# =========================
# UPDATE PRODUCTO
# =========================
class ProductoUpdate(BaseModel):
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    precio_base: Optional[float] = None
    stock_cantidad: Optional[int] = None

    imagenes_url: Optional[List[str]] = None

    disponible: Optional[bool] = None

    categorias: Optional[List[dict]] = None
    ingredientes: Optional[List[dict]] = None


# =========================
# READ PRODUCTO
# =========================
class ProductoRead(BaseModel):

    id: int

    nombre: str
    descripcion: Optional[str] = None

    precio_base: float
    stock_cantidad: int

    disponible: bool

    imagenes_url: Optional[List[str]] = None

    categorias: List[CategoriaRead] = []
    ingredientes: List[IngredienteRead] = []

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# =========================
# RESPONSE LISTADO
# =========================
class ProductoListResponse(BaseModel):

    total: int
    offset: int
    limit: int

    items: List[ProductoRead]


# =========================
# STOCK UPDATE
# =========================
class ProductoUpdateStock(BaseModel):
    cantidad: int