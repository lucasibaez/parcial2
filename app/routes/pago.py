from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.db import get_session
from app.services.pago_service import PagoService

router = APIRouter(prefix="/pagos", tags=["Pagos"])

pago_service = PagoService()


# =========================================================
# CREAR PAGO
# =========================================================
@router.post("/")
def crear_pago(pedido_id: int, session: Session = Depends(get_session), user=Depends(lambda: None)):
    return pago_service.crear_pago(session, pedido_id, user)


# =========================================================
# LISTAR PAGOS DE UN PEDIDO
# =========================================================
@router.get("/pedido/{pedido_id}")
def listar_pagos(pedido_id: int, session: Session = Depends(get_session)):
    from app.repositorios.pago_repository import PagoRepository

    repo = PagoRepository(session)
    return repo.listar_por_pedido(pedido_id)


# =========================================================
# CAMBIAR ESTADO DE PAGO (SIMULACIÓN)
# =========================================================
@router.put("/{pago_id}/estado")
def cambiar_estado_pago(
    pago_id: int,
    estado: str,
    session: Session = Depends(get_session)
):
    from app.repositorios.pago_repository import PagoRepository

    repo = PagoRepository(session)

    pago = repo.obtener_por_id(pago_id)

    if not pago:
        return {"error": "Pago no encontrado"}

    repo.actualizar_estado(pago, estado)

    session.commit()
    session.refresh(pago)

    return {
        "id": pago.id,
        "estado": pago.mp_status,
        "detalle": pago.mp_status_detail
    }