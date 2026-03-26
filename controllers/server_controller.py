# app/controllers/server_controller.py

import socket
import threading
import eventlet
import eventlet.wsgi
import socketio
import sys
import os
from typing import Optional
from controllers.scanner_controller import ScannerController

LOCK_PORT = 65432
IP_PERMITIDAS = '127.0.0.1'  # puedes convertir a lista si necesitas múltiples
SERVER_HOST = "127.0.0.1"
SERVER_PORT = 5000


class ServerController:
    def __init__(self, set_indicator_callback: Optional[callable] = None):
        """
        set_indicator_callback(color: str) -> None
        callback opcional que permite a la View cambiar el color del indicador ('green'/'red')
        """
        self.set_indicator_callback = set_indicator_callback

        # Socket de bloqueo para evitar multiples instancias
        self._lock_socket = None

        # Socket.IO server & WSGI app
        self.sio = socketio.Server(async_mode="eventlet", cors_allowed_origins="*", ping_timeout=10, ping_interval=5)
        self.app = socketio.WSGIApp(self.sio)

        # Controllers
        self.scanner_controller = ScannerController(self.sio)

        # Estado del servidor
        self.server_thread = None
        self.server_socket = None
        self.server_running = False

        # Registrar eventos en Socket.IO
        self._register_events()

    # -------------------- Instancia unica (lock) --------------------
    def _check_instance(self):
        """Intenta bind al puerto LOCK_PORT; si falla, otra instancia está corriendo."""
        lock_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            # Bind en localhost únicamente
            lock_socket.bind((SERVER_HOST, LOCK_PORT))
            # Mantener escuchando (no aceptamos conexiones realmente)
            lock_socket.listen(1)
            self._lock_socket = lock_socket
            return True
        except socket.error:
            return False

    # -------------------- Eventos Socket.IO --------------------
    def _register_events(self):
        @self.sio.event
        def connect(sid, environ):
            try:
                ip_cliente = environ.get('REMOTE_ADDR', '')
                # Permitir solo IP_PERMITIDAS (puedes adaptar si quieres lista)
                if IP_PERMITIDAS and ip_cliente != IP_PERMITIDAS:
                    print(f"[ServerController] Conexión denegada desde {ip_cliente} (sid: {sid})")
                    # retornando False en connect de python-socketio no cancela la conexión,
                    # por eso la cerramos explícitamente:
                    try:
                        self.sio.disconnect(sid)
                    except Exception:
                        pass
                    return False
                print(f"[ServerController] Cliente conectado: {sid} desde {ip_cliente}")
                return True
            except Exception as e:
                print(f"[ServerController] Error en connect: {e}")
                return True

        @self.sio.event
        def disconnect(sid):
            print(f"[ServerController] Cliente desconectado: {sid}")

        # Evento que dispara el escaneo: reenvía al ScannerController
        @self.sio.event
        def join_room_scanner(sid, data):
            # data puede contener opciones si quieres
            print(f"[ServerController] Solicitud join_room_scanner desde {sid} - datos: {data}")
            # Ejecutar scan en hilo para no bloquear el loop de eventlet
            threading.Thread(target=self.scanner_controller.scan_request, args=(sid, data), daemon=True).start()

        @self.sio.event
        def respuesta_archivo(sid, data):
            print(f"[ServerController] respuesta_archivo recibido desde {sid}")

        @self.sio.event
        def my_message(sid, data):
            print(f"[ServerController] my_message de {sid}: {data}")
            self.sio.emit('response', {'data': 'Mensaje recibido'}, room=sid)

    # -------------------- Server lifecycle --------------------
    def start_server(self):
        """Inicia el servidor si no está corriendo. Cambia indicador si se pasa el callback."""
        if self.server_running:
            print("[ServerController] El servidor ya está corriendo.")
            return

        # Verificar instancia única
        ok = self._check_instance()
        if not ok:
            print("[ServerController] Ya existe una instancia en ejecución. Abortando inicio.")
            # opcion: lanzar excepción o notificar a View
            if self.set_indicator_callback:
                self.set_indicator_callback("red")
            return

        self.server_running = True
        self.server_thread = threading.Thread(target=self._run_server_thread, daemon=True)
        self.server_thread.start()

        # Actualizar estado en la UI si hay callback
        if self.set_indicator_callback:
            try:
                self.set_indicator_callback("green")
            except Exception:
                pass

        print(f"[ServerController] Servidor iniciado en http://{SERVER_HOST}:{SERVER_PORT}")

    def test_scan(self):
        self.scanner_controller.test_scan()

    def _run_server_thread(self):
        try:
            # eventlet.listen crea un socket compatible para wsgi
            self.server_socket = eventlet.listen((SERVER_HOST, SERVER_PORT))
            # Nota: eventlet.wsgi.server es bloqueante
            eventlet.wsgi.server(self.server_socket, self.app)
        except Exception as e:
            print(f"[ServerController] Error al correr WSGI server: {e}")
        finally:
            self.server_running = False
            print("[ServerController] El servidor ha finalizado.")

    def stop_app(self):
        """Detiene el servidor de forma segura y libera recursos."""
        print("[ServerController] Solicitando parada del servidor...")
        # Cambiar indicador a rojo en UI
        if self.set_indicator_callback:
            try:
                self.set_indicator_callback("red")
            except Exception:
                pass

        # Cerrar socket del server (esto hace que eventlet.wsgi.server termine)
        if self.server_socket:
            try:
                self.server_socket.close()
                print("[ServerController] server_socket cerrado.")
            except Exception as e:
                print(f"[ServerController] Error cerrando server_socket: {e}")

        # Cerrar lock socket para permitir nueva instancia si se reinicia
        if self._lock_socket:
            try:
                self._lock_socket.close()
                print("[ServerController] lock socket liberado.")
            except Exception as e:
                print(f"[ServerController] Error cerrando lock socket: {e}")

        # Forzar desconexión de todos los clientes (opcional)
        try:
            for sid in list(self.sio.manager.rooms.keys()):
                try:
                    self.sio.disconnect(sid)
                except Exception:
                    pass
        except Exception:
            # En versiones de python-socketio la estructura puede variar; no es crítico
            pass

        # Marcar estado
        self.server_running = False
        print("[ServerController] Parada completa. Puedes cerrar la app.")

    # -------------------- Utilidades --------------------
    def is_running(self):
        return self.server_running
