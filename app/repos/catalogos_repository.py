from decimal import Decimal
from typing import Any
from app.conexion import Conexion


def _entero(v: Any) -> Any:
    """decimal(16,0) llega como Decimal; lo pasamos a int para no mostrar '12.0'."""
    return int(v) if isinstance(v, Decimal) and v == v.to_integral_value() else v


class CatalogosRepository:

    @classmethod
    def _combo(cls, sql: str, params: dict | None = None) -> list[dict]:
        """Ejecuta un SELECT de dos columnas (código, nombre) y concatena ambas."""
        combo = []
        for fila in Conexion.consultar(sql, params):
            codigo, nombre = list(fila.values())[:2]
            codigo = _entero(codigo)
            combo.append({"valor": codigo, "texto": f"{codigo} - {str(nombre or '').strip()}"})
        return combo

    # ---------- combos ----------
    @classmethod
    def proveedores(cls) -> list[dict]:
        return cls._combo("SELECT idntfccion, nmbre_prvdor FROM prvdres where estdo = 1 ORDER BY nmbre_prvdor")

    @classmethod
    def niveles_limpieza(cls) -> list[dict]:
        return cls._combo("SELECT tpo_lmpza, nmbre FROM tpo_lmpza  where estdo = 1 ORDER BY tpo_lmpza")

    @classmethod
    def bodegas(cls) -> list[dict]:
        return cls._combo("SELECT lclzcion, nmbre FROM lclzcnes  where estdo = 1 ORDER BY lclzcion")

    # ---------- consultas por código (validan que existan) ----------
    @classmethod
    def tipo_proveedor(cls, idntfccion: int) -> int | None:
        filas = Conexion.consultar(
            "SELECT tpo_prvdor FROM prvdres WHERE idntfccion = :id", {"id": idntfccion}
        )
        return filas[0]["tpo_prvdor"] if filas else None

    @classmethod
    def producto(cls, cdgo_plu: int) -> dict | None:

        print("PLU recibido:", repr(cdgo_plu))
        print("Tipo:", type(cdgo_plu))

        filas = Conexion.consultar(
            """
            SELECT cdgo_plu, nmbre_prdcto
            FROM prdctos
            WHERE cdgo_plu = :plu
            """,
            {"plu": cdgo_plu}
        )

        print("Resultado SQL:", filas)

        if not filas:
            return None

        return {
            "plu": filas[0]["cdgo_plu"],
            "nombre": str(filas[0]["nmbre_prdcto"] or "").strip()
        }
        
    # ---------- consultas filtros ---------- 

    def buscar_proveedores(self, q: str, limite: int = 20) -> list[dict]:
        sql = """
            SELECT TOP (:limite)
                LTRIM(RTRIM(idntfccion))   AS idntfccion,
                LTRIM(RTRIM(nmbre_prvdor)) AS nmbre_prvdor
            FROM prvdres
            WHERE LTRIM(RTRIM(idntfccion)) LIKE :q
            OR nmbre_prvdor COLLATE Latin1_General_CI_AI LIKE :q
            ORDER BY nmbre_prvdor
        """
        return Conexion.consultar(sql, {"limite": limite, "q": f"%{q}%"})

    def obtener_proveedor(self, codigo: str) -> dict | None:
        sql = """
            SELECT LTRIM(RTRIM(idntfccion))   AS idntfccion,
                LTRIM(RTRIM(nmbre_prvdor)) AS nmbre_prvdor
            FROM prvdres
            WHERE LTRIM(RTRIM(idntfccion)) = :codigo
        """
        filas = Conexion.consultar(sql, {"codigo": codigo})
        return filas[0] if filas else None