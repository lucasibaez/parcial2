from datetime import datetime
from fastapi import HTTPException

from app.core.unit_of_work import UnitOfWork

from app.models.pago import Pago
from app.repositorios.pago_repository import PagoRepository
from app.repositorios.pedido_repository import PedidoRepository


class PagoService:

    def crear_pago(self, session, pedido_id: int, user):

        pedido_repo = PedidoRepository(session)
        pago_repo = PagoRepository(session)

        with UnitOfWork(session):

            pedido = pedido_repo.obtener_por_id(pedido_id)

            if not pedido or pedido.deleted_at:
                raise HTTPException(404, "Pedido no encontrado")

            if pedido.usuario_id != user.id:
                raise HTTPException(403, "No autorizado")

            if pedido.estado_codigo == "CANCELADO":
                raise HTTPException(400, "No se puede pagar un pedido cancelado")

            # =====================================================
            #  ID EMPRESARIAL (idempotencia futura)
            # =====================================================
            external_reference = f"PED-{pedido.id}-{int(datetime.utcnow().timestamp())}"

            # =====================================================
            # CREAR PAGO
            # =====================================================
            pago = Pago(
                pedido_id=pedido.id,
                external_reference=external_reference,
                mp_status="pending",
                transaction_amount=pedido.total,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )

            pago_repo.crear(pago)

            session.flush()

            return {
                "pago_id": pago.id,
                "pedido_id": pedido.id,
                "external_reference": pago.external_reference,
                "estado": pago.mp_status,
                "monto": pago.transaction_amount
            }