# repos/correo_pedido_repository.py
class CorreoPedidoRepository:
    def __init__(self, conexion):
        self.conexion = conexion

    def obtener_detalle(self, numero_pedido: int) -> list[dict]:
        sql = """
            SELECT a.nmro_pddo, a.orden_cmpra_int, a.idntfccion AS cdgo_prvdor,
                   c.nmbre_prvdor, a.fcha_pddo, a.fcha_pctda, a.lte_int,
                   b.cdgo_plu AS plu, d.nmbre_prdcto, b.tpo_lmpza, b.lclzcion,
                   b.cntdad_pdda, b.prcio_cmpra,
                   CASE WHEN envse = 'GRN' THEN undad ELSE envse END AS unidad
            FROM pddos_prvdor a
            JOIN pddo_prdcto b ON a.nmro_pddo = b.nmro_pddo
            JOIN prvdres c     ON a.idntfccion = c.idntfccion
            JOIN prdctos d     ON b.cdgo_plu = d.cdgo_plu
            WHERE a.nmro_pddo = ? AND a.estdo = 2
            ORDER BY b.cdgo_plu
        """
        return self.conexion.consultar(sql, (numero_pedido,))  # lista de dicts