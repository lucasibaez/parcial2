from fastapi import Request, HTTPException, Depends
from sqlmodel import Session, select
from sqlalchemy.orm import selectinload

from app.db import get_session
from app.core.security import decode_token

from app.models.usuario import Usuario
from app.models.usuario_rol import UsuarioRol


# =========================
# CURRENT USER
# =========================
def get_current_user(
    request: Request,
    db: Session = Depends(get_session)
):

    token = request.cookies.get("access_token")

    if not token:
        raise HTTPException(status_code=401, detail="No autenticado")

    payload = decode_token(token)

    if not payload:
        raise HTTPException(status_code=401, detail="Token inválido o expirado")

    user_id = payload.get("sub")

    user = db.exec(
        select(Usuario)
        .where(Usuario.id == int(user_id))
        .options(
            selectinload(Usuario.usuario_roles)
        )
    ).first()

    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    return user


# =========================
# ROLE CHECKER (RBAC)
# =========================
def require_roles(allowed_roles: list[str]):

    def role_checker(user=Depends(get_current_user)):

        user_roles = [
            ur.rol_codigo
            for ur in user.usuario_roles
        ]

        has_role = any(
            role in allowed_roles
            for role in user_roles
        )

        if not has_role:
            raise HTTPException(
                status_code=403,
                detail="No autorizado"
            )

        return user

    return role_checker