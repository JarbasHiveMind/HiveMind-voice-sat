"""The core bus endpoint for the Qt5 GUI clients.

A satellite has no ovos-messagebus. The clients connect to
ws://<host>:8181/core for the handshake (``mycroft.gui.connected``, then
``mycroft.gui.port`` from the adapter) and for the system events; the port is
fixed in mycroft-gui, only the host is configurable. They listen for the legacy names of the messages
that the OVOS spec renamed, so every renamed message is also sent to them under
its legacy name.
"""
import asyncio
import threading

from ovos_bus_client.message import Message
from ovos_spec_tools.messages import MIGRATION_MAP
from tornado.httpserver import HTTPServer
from tornado.netutil import bind_sockets
from tornado.web import Application
from tornado.websocket import WebSocketHandler

LEGACY_NAMES = {spec.value: legacy for legacy, spec in MIGRATION_MAP.items()}
PORT = 8181


def start_relay(bus, host: str, on_connect=None):
    """Relay between the GUI clients on host:8181 and bus, in a daemon thread.

    Raises OSError when the address is in use. Returns a function that stops the relay."""
    sockets = bind_sockets(PORT, address=host)
    clients = set()
    loop = asyncio.new_event_loop()

    class CoreBusRelay(WebSocketHandler):
        def check_origin(self, origin):
            return True

        def open(self):
            clients.add(self)
            if on_connect:
                on_connect()

        def on_close(self):
            clients.discard(self)

        def on_message(self, message):
            bus.emit(Message.deserialize(message))

    def to_clients(serialized):
        message = Message.deserialize(serialized) if isinstance(serialized, str) else serialized
        frames = [message.serialize()]
        if message.msg_type in LEGACY_NAMES:
            frames.append(Message(LEGACY_NAMES[message.msg_type], message.data,
                                  message.context).serialize())
        for client in list(clients):
            for frame in frames:
                loop.call_soon_threadsafe(client.write_message, frame)

    bus.on("message", to_clients)
    server = None

    def serve():
        nonlocal server
        asyncio.set_event_loop(loop)
        server = HTTPServer(Application([("/core", CoreBusRelay)]))
        server.add_sockets(sockets)
        loop.run_forever()

    def shut_down():  # in the loop thread, which runs only after serve() made the server
        for client in list(clients):
            client.close()
        server.stop()
        loop.stop()

    def stop():
        bus.remove("message", to_clients)
        loop.call_soon_threadsafe(shut_down)

    threading.Thread(target=serve, daemon=True, name="qt5-gui-relay").start()
    return stop
