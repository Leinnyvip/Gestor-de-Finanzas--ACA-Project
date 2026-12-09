from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import crear_base_datos
from routers import auth, categorias, movimientos, dashboard

app = FastAPI(title="API Gestor de Finanzas - Proyecto ACA")
crear_base_datos()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(categorias.router)
app.include_router(movimientos.router)
app.include_router(dashboard.router)