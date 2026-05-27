# app/seed.py

from datetime import datetime
from sqlmodel import Session, select

from app.core.security import hash_password

from app.models.rol import Rol
from app.models.usuario import Usuario
from app.models.usuario_rol import UsuarioRol

from app.models.estado_pedido import EstadoPedido
from app.models.formas_pago import FormaPago


# =========================
# ROLES
# =========================
ROLES_INICIALES = [
    {"codigo": "ADMIN", "nombre": "Administrador", "descripcion": "Acceso total sin restricciones"},
    {"codigo": "STOCK", "nombre": "Stock", "descripcion": "Actualiza stock y disponibilidad"},
    {"codigo": "PEDIDOS", "nombre": "Pedidos", "descripcion": "Gestiona y avanza estados de pedidos"},
    {"codigo": "CLIENT", "nombre": "Cliente", "descripcion": "Opera únicamente sobre sus propios datos"},
]


def seed_roles(db: Session):
    for rol_data in ROLES_INICIALES:

        existe = db.exec(
            select(Rol).where(Rol.codigo == rol_data["codigo"])
        ).first()

        if not existe:
            db.add(Rol(**rol_data))

    db.commit()


# =========================
# ESTADOS DE PEDIDO
# =========================
ESTADOS_INICIALES = [
    {"codigo": "PENDIENTE", "descripcion": "Pedido pendiente", "orden": 1, "es_terminal": False},
    {"codigo": "CONFIRMADO", "descripcion": "Pedido confirmado", "orden": 2, "es_terminal": False},
    {"codigo": "EN_PREP", "descripcion": "Preparándose", "orden": 3, "es_terminal": False},
    {"codigo": "EN_CAMINO", "descripcion": "En camino", "orden": 4, "es_terminal": False},
    {"codigo": "ENTREGADO", "descripcion": "Entregado", "orden": 5, "es_terminal": True},
    {"codigo": "CANCELADO", "descripcion": "Cancelado", "orden": 6, "es_terminal": True},
]


def seed_estados_pedido(db: Session):
    for estado in ESTADOS_INICIALES:

        existe = db.exec(
            select(EstadoPedido).where(
                EstadoPedido.codigo == estado["codigo"]
            )
        ).first()

        if not existe:
            db.add(EstadoPedido(**estado))

    db.commit()


# =========================
# FORMAS DE PAGO
# =========================
FORMAS_PAGO_INICIALES = [
    {
        "codigo": "EFECTIVO",
        "descripcion": "Pago en efectivo"
    },
    {
        "codigo": "MERCADOPAGO",
        "descripcion": "Mercado Pago"
    },
    {
        "codigo": "TARJETA",
        "descripcion": "Tarjeta"
    },
    {
        "codigo": "TRANSFERENCIA",
        "descripcion": "transferencia"
    }

]


def seed_formas_pago(db: Session):

    for forma in FORMAS_PAGO_INICIALES:

        existe = db.exec(
            select(FormaPago).where(
                FormaPago.codigo == forma["codigo"]
            )
        ).first()

        if not existe:
            db.add(FormaPago(**forma))

    db.commit()


# =========================
# ADMIN
# =========================
def seed_admin(db: Session):

    admin = db.exec(
        select(Usuario).where(
            Usuario.email == "admin@admin.com"
        )
    ).first()

    if not admin:

        admin = Usuario(
            nombre="Admin",
            apellido="Sistema",
            email="admin@admin.com",
            password_hash=hash_password("admin123")
        )

        db.add(admin)
        db.commit()
        db.refresh(admin)

        db.add(
            UsuarioRol(
                usuario_id=admin.id,
                rol_codigo="ADMIN",
                created_at=datetime.utcnow()
            )
        )

        db.commit()


# =========================
# RUN ALL SEEDS
# =========================
def run_seed(db: Session):

    seed_roles(db)

    seed_estados_pedido(db)

    seed_formas_pago(db)

    seed_admin(db)