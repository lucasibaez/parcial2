from typing import Annotated
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlmodel import Session

from app.db import get_session
from app.core.dependencies import get_current_user
from app.models.producto import Producto

from app.schemas.producto import (
    ProductoCreate,
    ProductoRead,
    ProductoUpdate,
    ProductoUpdateStock,
    ProductoListResponse
)

from app.services.producto import (
    listar_productos_service,
    obtener_producto_service,
    crear_producto_service,
    actualizar_producto_service,
    eliminar_producto_service,
    restaurar_producto_service
)

router = APIRouter(
    prefix="/productos",
    tags=["Productos"]
)

# =========================
# RBAC helper
# =========================
def has_role(user, role: str) -> bool:
    return any(ur.rol.codigo == role for ur in user.usuario_roles)


# =========================
# LISTAR (PUBLICO)
# =========================
@router.get("/", response_model=ProductoListResponse)
def listar_productos(
    nombre: Annotated[str | None, Query()] = None,
    disponible: Annotated[bool | None, Query()] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    session: Session = Depends(get_session),
    user=Depends(get_current_user),
    categoria_id: Annotated[int | None, Query()] = None
):

    # si es CLIENT, forzamos solo disponibles
    if has_role(user, "CLIENT") and not has_role(user, "ADMIN") and not has_role(user, "STOCK"):
        disponible = True

    return listar_productos_service(
        session=session,
        nombre=nombre,
        disponible=disponible,
        offset=offset,
        limit=limit,
        categoria_id=categoria_id
    )


# =========================
# OBTENER POR ID (RBAC CORREGIDO)
# =========================
@router.get("/{producto_id}", response_model=ProductoRead)
def obtener_producto(
    producto_id: int,
    incluir_relaciones: Annotated[bool, Query()] = True,
    session: Session = Depends(get_session),
    user=Depends(get_current_user)
):

    if not any([
        has_role(user, "ADMIN"),
        has_role(user, "STOCK"),
        has_role(user, "CLIENT")
    ]):
        raise HTTPException(
            status_code=403,
            detail="No autorizado"
        )

    return obtener_producto_service(
        session=session,
        producto_id=producto_id,
        incluir_relaciones=incluir_relaciones
    )


# =========================
# CREATE (ADMIN)
# =========================
@router.post("/")
def crear_producto(
    data: ProductoCreate,
    session: Session = Depends(get_session),
    user=Depends(get_current_user)
):
    if not has_role(user, "ADMIN"):
        raise HTTPException(status_code=403, detail="Solo ADMIN")

    return crear_producto_service(session=session, data=data)


# =========================
# UPDATE (ADMIN)
# =========================
@router.put("/{producto_id}")
def actualizar_producto(
    producto_id: int,
    data: ProductoUpdate,
    session: Session = Depends(get_session),
    user=Depends(get_current_user)
):
    if not has_role(user, "ADMIN"):
        raise HTTPException(status_code=403, detail="Solo ADMIN")

    return actualizar_producto_service(
        session=session,
        producto_id=producto_id,
        data=data
    )


# =========================
# DELETE (ADMIN)
# =========================
@router.delete("/{producto_id}")
def eliminar_producto(
    producto_id: int,
    session: Session = Depends(get_session),
    user=Depends(get_current_user)
):
    if not has_role(user, "ADMIN"):
        raise HTTPException(status_code=403, detail="Solo ADMIN")

    return eliminar_producto_service(
        session=session,
        producto_id=producto_id
    )


# =========================
# RESTORE (ADMIN)
# =========================
@router.post("/{producto_id}/restaurar")
def restaurar_producto(
    producto_id: int,
    session: Session = Depends(get_session),
    user=Depends(get_current_user)
):
    if not has_role(user, "ADMIN"):
        raise HTTPException(status_code=403, detail="Solo ADMIN")

    return restaurar_producto_service(
        session=session,
        producto_id=producto_id
    )


# =========================
# STOCK - DISPONIBILIDAD
# =========================
@router.patch("/{producto_id}/disponibilidad")
def actualizar_disponibilidad(
    producto_id: int,
    disponible: bool,
    session: Session = Depends(get_session),
    user=Depends(get_current_user)
):
    if not has_role(user, "STOCK") and not has_role(user, "ADMIN"):
        raise HTTPException(status_code=403, detail="No autorizado")

    producto = session.query(Producto).filter(Producto.id == producto_id).first()

    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    producto.disponible = disponible
    session.commit()
    session.refresh(producto)

    return producto


# =========================
# STOCK - CANTIDAD
# =========================
@router.patch("/{producto_id}/stock")
def actualizar_stock(
    producto_id: int,
    data: ProductoUpdateStock,
    session: Session = Depends(get_session),
    user=Depends(get_current_user)
):
    if not has_role(user, "STOCK") and not has_role(user, "ADMIN"):
        raise HTTPException(status_code=403, detail="No autorizado")

    producto = session.query(Producto).filter(Producto.id == producto_id).first()

    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    nuevo_stock = producto.stock_cantidad + data.cantidad

    if nuevo_stock < 0:
        raise HTTPException(status_code=400, detail="Stock inválido")

    producto.stock_cantidad = nuevo_stock

    session.commit()
    session.refresh(producto)

    return producto