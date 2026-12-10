# services/correo_pedido_service.py
import os
from jinja2 import Environment, FileSystemLoader
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType

env = Environment(loader=FileSystemLoader("templates"))

conf = ConnectionConfig(
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_FROM=os.getenv("MAIL_FROM"),
    MAIL_PORT=int(os.getenv("MAIL_PORT", 587)),
    MAIL_SERVER=os.getenv("MAIL_SERVER"),
    MAIL_STARTTLS=True,
    MAIL_SSL_TLS=False,
    USE_CREDENTIALS=True,
)

URL_ORDEN = "https://www.intranet.cialta.com/comprasmp/orden.php?pedido="


class CorreoPedidoService:
    def __init__(self, repo):
        self.repo = repo

    async def enviar_solicitud_aprobacion(
        self, numero_pedido: int, solicitado_por: str, destinatarios: list[str]
    ):
        lineas = self.repo.obtener_detalle(numero_pedido)
        if not lineas:
            raise ValueError("No se encontró información para enviar.")

        cab = lineas[0]
        html = env.get_template("correos/solicitud_aprobacion.html").render(
            pedido=numero_pedido,
            proveedor=cab["nmbre_prvdor"],
            fecha_pedido=cab["fcha_pddo"],
            fecha_pactada=cab["fcha_pctda"],
            solicitado_por=solicitado_por,
            lineas=lineas,
            ruta=f"{URL_ORDEN}{numero_pedido}",
        )

        mensaje = MessageSchema(
            subject=f"Solicitud de Aprobación de compra No. {numero_pedido}",
            recipients=destinatarios,
            body=html,
            subtype=MessageType.html,
        )
        await FastMail(conf).send_message(mensaje)