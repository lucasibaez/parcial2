from fastapi import APIRouter, Depends
from sqlmodel import select, Session

from app.db import get_session
from app.models.formas_pago import FormaPago

router = APIRouter(
    prefix="/formas-pago",
    tags=["Formas Pago"]
)


@router.get("/habilitadas")
def listar_formas_pago_habilitadas(
    session: Session = Depends(get_session)
):

    statement = (
        select(FormaPago)
        .where(FormaPago.habilitado == True)
    )

    formas_pago = session.exec(statement).all()

    return formas_pago