from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_session
from app.services.pedido_service import PedidoService

from app.schemas.pedido import PedidoCreate, PedidoRead
from app.schemas.detalle_pedido import DetallePedidoCreate

from app.core.dependencies import get_current_user

router = APIRouter(
    prefix="/pedidos",
    tags=["Pedidos"]
)

service = PedidoService()


# =========================================================
# CREAR PEDIDO
# =========================================================
@router.post("/", response_model=PedidoRead)
def crear_pedido(
    data: PedidoCreate,
    session: Session = Depends(get_session),
    user=Depends(get_current_user)
):
    return service.crear_pedido(session, data, user)


# =========================================================
# LISTAR PEDIDOS
# =========================================================
@router.get("/", response_model=list[PedidoRead])
def listar_pedidos(
    session: Session = Depends(get_session),
    user=Depends(get_current_user)
):
    pedidos = service.listar_pedidos(session, user)

    # 🔧 FIX CRÍTICO: evitar crash de validación Pydantic
    for p in pedidos:
        if hasattr(p, "detalles") and p.detalles:
            for d in p.detalles:
                d.nombre_snapshot = d.nombre_snapshot or ""
                d.precio_snapshot = d.precio_snapshot or 0
                d.subtotal_snapshot = d.subtotal_snapshot or 0
                d.personalizacion = d.personalizacion or []

    return pedidos


# =========================================================
# OBTENER PEDIDO
# =========================================================
@router.get("/{pedido_id}", response_model=PedidoRead)
def obtener_pedido(
    pedido_id: int,
    session: Session = Depends(get_session),
    user=Depends(get_current_user)
):

    pedido = service.obtener_pedido(session, pedido_id, user)

    if not pedido:
        raise HTTPException(
            status_code=404,
            detail="Pedido no encontrado o no autorizado"
        )

    return pedido


# =========================================================
# CAMBIAR ESTADO
# =========================================================
@router.patch("/{pedido_id}/estado")
def cambiar_estado_pedido(
    pedido_id: int,
    nuevo_estado: str,
    session: Session = Depends(get_session),
    user=Depends(get_current_user)
):

    pedido = service.obtener_pedido(session, pedido_id, user)

    if not pedido:
        raise HTTPException(
            status_code=404,
            detail="Pedido no encontrado o no autorizado"
        )

    return service.cambiar_estado(
        session,
        pedido_id,
        nuevo_estado,
        user
    )


# =========================================================
# HISTORIAL
# =========================================================
@router.get("/{pedido_id}/historial")
def ver_historial_pedido(
    pedido_id: int,
    session: Session = Depends(get_session),
    user=Depends(get_current_user)
):

    historial = service.obtener_historial(
        session,
        pedido_id,
        user
    )

    if historial is None:
        raise HTTPException(
            status_code=404,
            detail="Pedido no encontrado o no autorizado"
        )

    return historial


# =========================================================
# AGREGAR DETALLE
# =========================================================
@router.post("/{pedido_id}/detalles", response_model=PedidoRead)
def agregar_detalle(
    pedido_id: int,
    data: DetallePedidoCreate,
    session: Session = Depends(get_session),
    user=Depends(get_current_user)
):

    try:
        return service.agregar_detalle(
            session,
            pedido_id,
            data,
            user
        )

    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )