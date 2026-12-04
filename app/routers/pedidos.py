
from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.repos import cargar_pedidos_repository
from app.repos.catalogos_repository import CatalogosRepository
from app.services.pedidos_service import PedidoService, ProductoDuplicado
from app.conexion import Conexion


router = APIRouter(
    prefix="/api/pedidos",
    tags=["pedidos"]
)


# ============================================================
# MODELOS DE ENTRADA
# ============================================================

class DetallePedidoEntrada(BaseModel):
    codigo_plu: int
    cantidad_pedida: float = Field(gt=0)
    nivel: int
    precio: float = Field(default=0, ge=0)
    precio_us: float = Field(default=0, ge=0)
    localizacion: str | None = None
    obsrvcion: str | None = None


class CabeceraPedidoEntrada(BaseModel):
    codigo_proveedor: int
    fecha_pedido: date
    fecha_pactada: date
    tipo_pedido: str = "nacional"
    lote_interno: str | None = None
    trm: float = Field(default=0, ge=0)
    bodega_destino: str


class CrearPedidoEntrada(BaseModel):
    cabecera: CabeceraPedidoEntrada
    detalles: list[DetallePedidoEntrada] = Field(min_length=1)


class ActualizarPedidoEntrada(BaseModel):
    proveedor: int
    fecha_pactada: date
    tipo_pedido: str | None = None
    orden_compra: str | None = None
    lote: str | None = None
    trm: float = Field(default=0, ge=0)
    bodega: str

    detalle: DetallePedidoEntrada


class EliminarDetalleEntrada(BaseModel):
    codigo_plu: int
    nivel: int
    localizacion: str | None = None


# ============================================================
# UTILIDADES
# ============================================================

def _dict(modelo):
    """Convierte un modelo Pydantic en diccionario."""
    return modelo.model_dump()


def _manejar_error_bd(error):
    """Traduce errores de base de datos a respuestas HTTP."""
    if isinstance(error, IntegrityError):
        raise HTTPException(
            status_code=409,
            detail="Conflicto de datos. Verifica el registro."
        )

    if isinstance(error, SQLAlchemyError):
        raise HTTPException(
            status_code=500,
            detail="Error al consultar o guardar información en la base de datos."
        )

    raise error


def _validar_tipo_pedido(tipo):
    if tipo in ("internacional", 2, "2"):
        return 2

    if tipo in ("nacional", 1, "1"):
        return 1

    raise HTTPException(
        status_code=400,
        detail="El tipo de pedido no es válido."
    )


# ============================================================
# GET: BUSCAR PEDIDOS
# ============================================================

@router.get("")
def buscar(
    numero_pedido: int | None = None,
    proveedor: int | None = None,
    fecha_pactada: date | None = None,
    fecha_pedido: date | None = None,
    solo_pendientes: bool = False,
    lote_int: int | None = None,
    orden_compra: int | None = None,
):
    try:
        numeros = cargar_pedidos_repository.buscar_numeros(
            numero_pedido=numero_pedido,
            proveedor=proveedor,
            fecha_pactada=fecha_pactada,
            fecha_pedido=fecha_pedido,
            solo_pendientes=solo_pendientes,
            lote_int=lote_int,
            orden_compra=orden_compra,
        )

        return {
            "total": len(numeros),
            "pedidos": numeros
        }

    except SQLAlchemyError as error:
        _manejar_error_bd(error)


# ============================================================
# GET: CONSULTAR PRODUCTO POR PLU
# ============================================================

@router.get("/producto/{cdgo_plu}")
def obtener_producto(cdgo_plu: int):

    try:
        producto = CatalogosRepository.producto(cdgo_plu)

        if not producto:
            raise HTTPException(
                status_code=404,
                detail="No se encontró un producto con ese código PLU."
            )

        return producto

    except SQLAlchemyError as error:
        _manejar_error_bd(error)


# ============================================================
# GET: CONSULTAR PEDIDO POR NÚMERO
# ============================================================

@router.get("/{numero_pedido}")
def obtener(numero_pedido: int):

    try:
        datos = cargar_pedidos_repository.cargar_pedido(numero_pedido)

        if datos is None:
            raise HTTPException(
                status_code=404,
                detail="No se encontró información para mostrar."
            )

        return datos

    except SQLAlchemyError as error:
        _manejar_error_bd(error)


# ============================================================
# POST: CREAR PEDIDO CON DETALLES
# ============================================================

@router.post("", status_code=201)
def crear_pedido(datos: CrearPedidoEntrada):

    try:
        cabecera = _dict(datos.cabecera)

        cabecera["tipo_pedido"] = _validar_tipo_pedido(
            cabecera["tipo_pedido"]
        )

        detalles = [
            _dict(detalle)
            for detalle in datos.detalles
        ]

        resultado = PedidoService.crear_pedido(
            cabecera,
            detalles
        )

        return {
            "mensaje": "Pedido creado correctamente.",
            "resultado": resultado
        }

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except (IntegrityError, SQLAlchemyError) as error:
        _manejar_error_bd(error)


# ============================================================
# POST: AGREGAR PRODUCTO A UN PEDIDO
# ============================================================

@router.post("/{pedido}/lineas", status_code=201)
def agregar_linea(
    pedido: int,
    detalle: DetallePedidoEntrada
):

    try:
        resultado = PedidoService.agregar_detalle(
            pedido,
            _dict(detalle)
        )

        return {
            "mensaje": "Producto agregado correctamente.",
            "numero_pedido": pedido,
            "resultado": resultado
        }

    except ProductoDuplicado as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except (IntegrityError, SQLAlchemyError) as error:
        _manejar_error_bd(error)


# ============================================================
# PUT: ACTUALIZAR PRODUCTO Y CABECERA DEL PEDIDO
# ============================================================

@router.put("/{numero_pedido}/lineas")
def actualizar_detalle(
    numero_pedido: int,
    datos: ActualizarPedidoEntrada
):

    try:
        cab = {
            "numero_pedido": numero_pedido,
            "codigo_proveedor": datos.proveedor,
            "fecha_pactada": datos.fecha_pactada,
            "tipo_pedido": (
                _validar_tipo_pedido(datos.tipo_pedido)
                if datos.tipo_pedido
                else None
            ),
            "trm": datos.trm,
            "lote_interno": datos.lote.strip() or None
            if datos.lote else None,
            "bodega_destino": datos.bodega,
            "orden_compra": datos.orden_compra.strip() or None
            if datos.orden_compra else None,
            "fecha_servidor": Conexion.fecha_servidor(),
        }

        detalle = _dict(datos.detalle)

        detalle["numero_pedido"] = numero_pedido

        filas = PedidoService.actualizar_detalle_pedido(
            cab,
            detalle
        )

        if filas == 0:
            raise HTTPException(
                status_code=404,
                detail="No se encontró el detalle que deseas actualizar."
            )

        return {
            "mensaje": "Pedido actualizado correctamente.",
            "numero_pedido": numero_pedido,
            "filas_afectadas": filas
        }

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except (IntegrityError, SQLAlchemyError) as error:
        _manejar_error_bd(error)


# ============================================================
# DELETE: ELIMINAR PRODUCTO DE UN PEDIDO
# ============================================================

@router.delete("/{numero_pedido}/lineas")
def eliminar_detalle(
    numero_pedido: int,
    datos: EliminarDetalleEntrada
):

    try:
        detalle = _dict(datos)

        detalle["numero_pedido"] = numero_pedido

        filas = PedidoService.eliminar_detalle(detalle)

        if filas == 0:
            raise HTTPException(
                status_code=404,
                detail="No se encontró el producto que deseas eliminar."
            )

        return {
            "mensaje": "Producto eliminado correctamente.",
            "numero_pedido": numero_pedido,
            "filas_afectadas": filas
        }

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except (IntegrityError, SQLAlchemyError) as error:
        _manejar_error_bd(error)
