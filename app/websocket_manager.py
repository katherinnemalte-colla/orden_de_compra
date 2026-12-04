from fastapi import WebSocket


class ConnectionManager:

    def __init__(self):
        self.conexiones: list[WebSocket] = []

    async def conectar(self, websocket: WebSocket):
        await websocket.accept()
        self.conexiones.append(websocket)

    def desconectar(self, websocket: WebSocket):
        if websocket in self.conexiones:
            self.conexiones.remove(websocket)

    async def notificar_cambio(self, mensaje: dict):
        desconectados = []

        for conexion in self.conexiones.copy():
            try:
                await conexion.send_json(mensaje)
            except Exception:
                desconectados.append(conexion)

        for conexion in desconectados:
            self.desconectar(conexion)


manager = ConnectionManager()