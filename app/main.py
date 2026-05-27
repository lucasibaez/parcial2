from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import SQLModel, Session

from app.db import engine

# IMPORTA MODELOS
import app.models

# SEED
from app.seed import (
    seed_roles,
    seed_admin,
    seed_estados_pedido,
    seed_formas_pago
)

# ROUTES
from app.routes.producto import router as producto_router
from app.routes.categoria import router as categoria_router
from app.routes.ingrediente import router as ingrediente_router
from app.routes.rol import router as rol_router
from app.routes.usuario import router as usuario_router
from app.routes.auth import router as auth_router
from app.routes.pedido import router as pedidos_router
from app.routes.direccion import router as direccion_router
from app.routes.formas_pago import router as formas_pago_router
# =========================
# FASTAPI APP
# =========================
app = FastAPI(
    title="Parcial API",
    version="1.0.0"
)

# =========================
# CORS CONFIGURATION
# =========================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# OPENAPI / SWAGGER SECURITY (JWT)
# =========================
def custom_openapi():

    if app.openapi_schema:
        return app.openapi_schema

    from fastapi.openapi.utils import get_openapi

    openapi_schema = get_openapi(
        title="Parcial API",
        version="1.0.0",
        routes=app.routes,
    )

    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT"
        }
    }

    for path in openapi_schema["paths"]:

        for method in openapi_schema["paths"][path]:

            openapi_schema["paths"][path][method]["security"] = [
                {"BearerAuth": []}
            ]

    app.openapi_schema = openapi_schema

    return app.openapi_schema


app.openapi = custom_openapi

# =========================
# STARTUP
# =========================
@app.on_event("startup")
def on_startup():

    print("🚀 Creando tablas si no existen...")

    SQLModel.metadata.create_all(engine)

    print("🌱 Ejecutando seed...")

    with Session(engine) as db:

        seed_roles(db)

        seed_estados_pedido(db)

        seed_formas_pago(db)

        seed_admin(db)


# =========================
# ROUTES
# =========================
app.include_router(producto_router)
app.include_router(categoria_router)
app.include_router(ingrediente_router)
app.include_router(rol_router)
app.include_router(usuario_router)
app.include_router(auth_router)
app.include_router(pedidos_router)
app.include_router(direccion_router)
app.include_router(formas_pago_router)
# =========================
# HEALTHCHECK
# =========================
@app.get("/")
def root():

    return {
        "status": "ok"
    }