# archivo: app/services/pedido_service.py

from datetime import datetime
from fastapi import HTTPException
from app.models.formas_pago import FormaPago
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.unit_of_work import UnitOfWork

from app.models.pedido import Pedido
from app.models.detalle_pedido import DetallePedido
from app.models.historial_estado_pedido import HistorialEstadoPedido
from app.models.ingrediente import Ingrediente

from app.repositorios.pedido_repository import PedidoRepository
from app.repositorios.producto_repository import ProductoRepository


class PedidoService:

    # =========================================================
    # ROLES
    # =========================================================
    def has_role(self, user, role: str) -> bool:
        return any(
            ur.rol_codigo == role
            for ur in user.usuario_roles
        )

    # =========================================================
    # CREATE PEDIDO
    # =========================================================
    def crear_pedido(self, session, data, user):

        pedido_repo = PedidoRepository(session)
        producto_repo = ProductoRepository(session)
        forma_pago = session.get(FormaPago, data.forma_pago_codigo)

        if not forma_pago:raise HTTPException(
        status_code=404,
        detail="Forma de pago no encontrada"
    )

        if not forma_pago.habilitado: raise HTTPException(
        status_code=400,
        detail="Forma de pago deshabilitada"
    )
        with UnitOfWork(session):
            FORMAS_VALIDAS = ["EFECTIVO", "TRANSFERENCIA"]

            if data.forma_pago_codigo not in FORMAS_VALIDAS:
                raise HTTPException(status_code=400, detail="Forma de pago inválida"  )
            if data.forma_pago_codigo == "EFECTIVO":
               estado_inicial = "PENDIENTE"

            elif data.forma_pago_codigo == "TRANSFERENCIA":    estado_inicial = "PENDIENTE"

            else: estado_inicial = "PENDIENTE"
            pedido = Pedido(
                usuario_id=user.id,
                direccion_id=data.direccion_id,
                forma_pago_codigo=data.forma_pago_codigo,
                estado_codigo=estado_inicial,
                subtotal=0,
                descuento=0,
                costo_envio=50,
                total=50,
                notas=data.notas,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )

            pedido_repo.crear(pedido)
            session.flush()

            pedido_id = pedido.id
            subtotal = 0

            for item in data.detalles:

                producto = producto_repo.obtener_por_id(item.producto_id)
                ingredientes_validos = {i.id for i in producto.ingredientes}
                if not producto or producto.deleted_at:
                    raise HTTPException(404, "Producto no encontrado")

                ingredientes_ids = list(item.personalizacion or [])

                for ing_id in ingredientes_ids:
                    if ing_id not in ingredientes_validos:
                        raise HTTPException(status_code=400,detail=f"Ingrediente {ing_id} no pertenece al producto {producto.id}"
        )

                precio = float(producto.precio_base or 0)
                cantidad = item.cantidad

                detalle = DetallePedido(
                    pedido_id=pedido_id,
                    producto_id=producto.id,
                    nombre_snapshot=producto.nombre or "",
                    precio_snapshot=precio,
                    subtotal_snapshot=precio * cantidad,
                    cantidad=cantidad,
                    personalizacion=ingredientes_ids,
                    created_at=datetime.utcnow()
                )

                session.add(detalle)
                subtotal += detalle.subtotal_snapshot

            pedido.subtotal = subtotal
            pedido.total = subtotal + pedido.costo_envio

            historial = HistorialEstadoPedido(
                pedido_id=pedido_id,
                estado_desde=None,
                estado_hacia="PENDIENTE",
                usuario_id=user.id,
                created_at=datetime.utcnow()
            )

            session.add(historial)
            session.flush()

        statement = (
            select(Pedido)
            .where(Pedido.id == pedido_id)
            .options(
                selectinload(Pedido.detalles),
                selectinload(Pedido.historial)
            )
        )

        pedido_db = session.exec(statement).scalars().first()

        if not pedido_db:
            raise HTTPException(404, "Pedido no encontrado")

        return self._to_dict(pedido_db)

    # =========================================================
    # LISTAR PEDIDOS
    # =========================================================
    def listar_pedidos(self, session, user):

        repo = PedidoRepository(session)

        if self.has_role(user, "ADMIN") or self.has_role(user, "PEDIDOS"):
            pedidos = repo.listar()
        else:
            pedidos = repo.listar(usuario_id=user.id)

        return [self._to_dict(p) for p in pedidos]

    # =========================================================
    # OBTENER PEDIDO
    # =========================================================
    def obtener_pedido(self, session, pedido_id: int, user):

        repo = PedidoRepository(session)

        pedido = repo.obtener_por_id(pedido_id)

        if not pedido or pedido.deleted_at:
            raise HTTPException(404, "Pedido no encontrado")

        pedido.historial.sort(key=lambda h: h.created_at)

        if self.has_role(user, "ADMIN") or self.has_role(user, "PEDIDOS"):
            return self._to_dict(pedido)

        if pedido.usuario_id != user.id:
            raise HTTPException(403, "No autorizado")

        return self._to_dict(pedido)

    # =========================================================
    # CAMBIAR ESTADO
    # =========================================================
    def cambiar_estado(self, session, pedido_id: int, nuevo_estado: str, user):

        repo = PedidoRepository(session)

        pedido = repo.obtener_por_id(pedido_id)

        if not pedido:
            raise HTTPException(404, "Pedido no encontrado")

        if not self.has_role(user, "ADMIN") and not self.has_role(user, "PEDIDOS"):

            if pedido.usuario_id != user.id:
                raise HTTPException(403, "No autorizado")

            if nuevo_estado != "CANCELADO":
                raise HTTPException(
                    status_code=403,
                    detail="El cliente solo puede cancelar pedidos"
                )

        ESTADOS_VALIDOS = {
            "PENDIENTE": ["CONFIRMADO", "CANCELADO"],
            "CONFIRMADO": ["EN_PREP", "CANCELADO"],
            "EN_PREP": ["EN_CAMINO"],
            "EN_CAMINO": ["ENTREGADO"],
            "ENTREGADO": [],
            "CANCELADO": []
        }

        estado_anterior = pedido.estado_codigo

        if nuevo_estado not in ESTADOS_VALIDOS.get(estado_anterior, []):
            raise HTTPException(
                status_code=400,
                detail=f"No se puede cambiar de {estado_anterior} a {nuevo_estado}"
            )

        pedido.estado_codigo = nuevo_estado
        if nuevo_estado == "CONFIRMADO":
    
           for detalle in pedido.detalles: 
               producto = detalle.producto

               if producto.stock_cantidad < detalle.cantidad:           
                   raise HTTPException(
                         status_code=400,
                         detail=f"Stock insuficiente para {producto.nombre}"
            )

               producto.stock_cantidad -= detalle.cantidad

               session.add(producto)
        pedido.updated_at = datetime.utcnow()

        historial = HistorialEstadoPedido(
            pedido_id=pedido.id,
            estado_desde=estado_anterior,
            estado_hacia=nuevo_estado,
            usuario_id=user.id,
            created_at=datetime.utcnow()
        )

        session.add(historial)
        session.add(pedido)
        session.commit()
        session.refresh(pedido)

        return self._to_dict(pedido)

    # =========================================================
    # HISTORIAL
    # =========================================================
    def obtener_historial(self, session, pedido_id: int, user):

        repo = PedidoRepository(session)

        pedido = repo.obtener_por_id(pedido_id)

        if not pedido:
            raise HTTPException(404, "Pedido no encontrado")

        roles = [r.rol_codigo for r in user.usuario_roles]

        if "CLIENT" in roles and pedido.usuario_id != user.id:
            raise HTTPException(403, "No autorizado")

        return repo.obtener_historial(pedido_id)

    # =========================================================
    # SERIALIZADOR FIXED
    # =========================================================
    def _to_dict(self, pedido: Pedido):

        return {
            "id": pedido.id,
            "usuario_id": pedido.usuario_id,
            "direccion_id": pedido.direccion_id,
            "direccion": {
    "id": pedido.direccion.id,
    "usuario_id": pedido.direccion.usuario_id,
    "alias": pedido.direccion.alias,
    "linea1": pedido.direccion.linea1,
    "linea2": pedido.direccion.linea2,
    "ciudad": pedido.direccion.ciudad,
    "provincia": pedido.direccion.provincia,
    "codigo_postal": pedido.direccion.codigo_postal,
    "latitud": pedido.direccion.latitud,
    "longitud": pedido.direccion.longitud,
    "es_principal": pedido.direccion.es_principal
} if pedido.direccion else None,
            "estado_codigo": pedido.estado_codigo,
            "forma_pago_codigo": pedido.forma_pago_codigo,
            "subtotal": pedido.subtotal,
            "descuento": pedido.descuento,
            "costo_envio": pedido.costo_envio,
            "total": pedido.total,
            "notas": pedido.notas,

            "created_at": pedido.created_at,
            "updated_at": pedido.updated_at,

            "detalles": [
                {
                    "id": d.id,
                    "pedido_id": d.pedido_id,
                    "producto_id": d.producto_id,
                    "cantidad": d.cantidad,
                    "nombre_snapshot": d.nombre_snapshot or "",
                    "precio_snapshot": d.precio_snapshot or 0,
                    "subtotal_snapshot": d.subtotal_snapshot or 0,
                    "personalizacion": d.personalizacion or [],
                    "created_at": d.created_at
                }
                for d in (pedido.detalles or [])
            ],

            "historial": [
                {
                    "estado_desde": h.estado_desde,
                    "estado_hacia": h.estado_hacia,
                    "created_at": h.created_at
                }
                for h in (pedido.historial or [])
            ]
        }