from fastapi import APIRouter, Depends, HTTPException, Response, Request
from sqlmodel import Session, select
from datetime import datetime, timedelta
import hashlib
import secrets
from fastapi.responses import JSONResponse
from app.core.dependencies import require_roles, get_current_user
from app.db import get_session
from app.models.usuario import Usuario
from app.models.rol import Rol
from app.models.usuario_rol import UsuarioRol
from app.models.refresh_token import RefreshToken
from app.schemas.roles import AssignRoleRequest
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_token
)
from app.schemas.auth import RegisterRequest, LoginRequest

router = APIRouter(prefix="/auth", tags=["Auth"])


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# =========================================================
# REGISTER
# =========================================================
@router.post("/register")
def register(data: RegisterRequest, db: Session = Depends(get_session)):

    user_exists = db.exec(
        select(Usuario).where(Usuario.email == data.email)
    ).first()

    if user_exists:
        raise HTTPException(status_code=400, detail="Email ya registrado")

    user = Usuario(
        nombre=data.nombre,
        apellido=data.apellido,
        email=data.email,
        password_hash=hash_password(data.password)
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    rol_client = db.exec(
        select(Rol).where(Rol.codigo == "CLIENT")
    ).first()

    db.add(UsuarioRol(
        usuario_id=user.id,
        rol_codigo=rol_client.codigo
    ))

    db.commit()

    return {"message": "Usuario creado"}


# =========================================================
# LOGIN (COOKIE-BASED AUTH FIXED)
# =========================================================
@router.post("/login")
def login(data: LoginRequest, response: Response, db: Session = Depends(get_session)):

    user = db.exec(
        select(Usuario).where(Usuario.email == data.email)
    ).first()

    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Credenciales inválidas")

    access_token = create_access_token({"sub": str(user.id)})

    # ACCESS TOKEN COOKIE
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        max_age=1800,
        samesite="lax",
        secure=False,
        path="/"
    )

    refresh_token = secrets.token_hex(64)
    refresh_hash = hash_token(refresh_token)

    db.add(RefreshToken(
        usuario_id=user.id,
        token_hash=refresh_hash,
        expires_at=datetime.utcnow() + timedelta(days=7)
    ))
    db.commit()

    # REFRESH TOKEN COOKIE
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        max_age=60 * 60 * 24 * 7,
        samesite="lax",
        secure=False,
        path="/"
    )

    return {"message": "Login exitoso"}


# =========================================================
# REFRESH TOKEN
# =========================================================
@router.post("/refresh")
def refresh(request: Request, response: Response, db: Session = Depends(get_session)):

    refresh_token = request.cookies.get("refresh_token")

    if not refresh_token:
        raise HTTPException(status_code=401, detail="No refresh token")

    token_hash = hash_token(refresh_token)

    token_db = db.exec(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    ).first()

    if not token_db:
        raise HTTPException(status_code=401)

    if token_db.revoked_at or token_db.expires_at < datetime.utcnow():
        raise HTTPException(status_code=401)

    token_db.last_used_at = datetime.utcnow()
    db.add(token_db)
    db.commit()

    new_access = create_access_token({"sub": str(token_db.usuario_id)})

    response.set_cookie(
        key="access_token",
        value=new_access,
        httponly=True,
        max_age=1800,
        samesite="lax",
        secure=False,
        path="/"
    )

    return {"message": "Token renovado"}


# =========================================================
# ME
# =========================================================
@router.get("/me")
def me(user=Depends(get_current_user)):
    return {
        "id": user.id,
        "email": user.email,
        "roles": [r.rol_codigo for r in user.usuario_roles]
    }


# =========================================================
# PROTEGIDO
# =========================================================
@router.get("/protegido")
def protegido(user=Depends(get_current_user)):
    return {"ok": True, "user": user.email}


# =========================================================
# SOLO ADMIN
# =========================================================
@router.get("/solo-admin")
def solo_admin(user=Depends(require_roles(["ADMIN"]))):
    return {"ok": True}


# =========================================================
# ASSIGN ROLE
# =========================================================
@router.post("/assign-role")
def assign_role(
    data: AssignRoleRequest,
    db: Session = Depends(get_session),
    admin=Depends(require_roles(["ADMIN"]))
):

    exists = db.exec(
        select(UsuarioRol).where(
            UsuarioRol.usuario_id == data.usuario_id,
            UsuarioRol.rol_codigo == data.rol_codigo
        )
    ).first()

    if exists:
        raise HTTPException(status_code=400)

    db.add(UsuarioRol(
        usuario_id=data.usuario_id,
        rol_codigo=data.rol_codigo,
        asignado_por_id=admin.id
    ))

    db.commit()

    return {"message": "OK"}


# =========================================================
# LOGOUT
# =========================================================
@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_session)):

    refresh_token = request.cookies.get("refresh_token")

    if refresh_token:
        token_hash = hash_token(refresh_token)

        token_db = db.exec(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        ).first()

        if token_db:
            token_db.revoked_at = datetime.utcnow()
            db.add(token_db)
            db.commit()

    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")

    return {"message": "Logout OK"}