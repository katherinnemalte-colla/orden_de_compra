from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.conexion import Conexion
from app.plantillas import BASE
from app.routers import pedidos, vistas, notificaciones
import logging 
from pathlib import Path
app = FastAPI(title="Orden de compra")
BASE_DIR = Path(__file__).resolve().parent

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static"
)
CARPETA_LOGS = BASE_DIR / "logs"

CARPETA_LOGS.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.FileHandler(
            CARPETA_LOGS / "aplicacion.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ],
    force=True
)
app.include_router(vistas.router)   # pantalla (HTML con Jinja2)
app.include_router(pedidos.router)  # API JSON (/api/pedidos), útil para los servicios PHP
app.include_router(notificaciones.router)

@app.get("/salud")
def salud():
    return Conexion.probar()

@app.middleware("http")
async def sin_cache(request, call_next):
    resp = await call_next(request)
    if resp.headers.get("content-type", "").startswith("text/html"):
        resp.headers["Cache-Control"] = "no-store"
    return resp