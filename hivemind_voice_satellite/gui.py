"""The GUI host of the satellite (GUI-1).

The skills run on the HiveMind master and send their GUI messages
(``gui.page.show``, ``gui.value.set``, ...) to the satellite over HiveMind. The
host runs the ovos-gui ``NamespaceManager`` on the satellite's internal bus,
with the GUI adapter plugins that are installed, so the display of the
satellite shows those pages.

Needs the ``gui`` extra. Configuration, in ``mycroft.conf``::

    "gui": {
        "satellite": {"enabled": true, "core_bus_host": "127.0.0.1"},
        "adapters": {"ovos-legacy-mycroft-gui": {}}
    }
"""
from typing import Callable, List, Optional

from hivemind_bus_client import HiveMessageBusClient
from ovos_bus_client.message import Message
from ovos_utils.log import LOG

#: The session of the display. The Qt5 client does not send a session_id, so
#: the GUI adapters give it the session "default".
DISPLAY_SESSION = "default"

#: Messages from the display that go to the master, in addition to the page
#: events of the skill namespaces.
TO_MASTER = frozenset({"gui.interaction",
                       "ovos.common_play.search", "ovos.common_play.play_search",
                       "ovos.common_play.skills.get"})


class SatelliteGUIBus:
    """The bus of ovos-gui and of the adapters on a satellite.

    Messages stay on the internal bus, except the answers of the display to a
    skill: those go to the master. The satellite session and the display
    session are the same screen, so the bus maps one to the other.
    """

    def __init__(self, hive: HiveMessageBusClient):
        self.hive = hive
        self.internal = hive.internal_bus
        self.namespace_manager = None
        self._wrapped = {}

    def _skill_namespaces(self) -> set:
        manager = self.namespace_manager
        if manager is None:
            return set()
        return {name for sid in manager.get_all_sessions()
                for name in manager.get_session(sid).loaded_namespaces}

    def _goes_to_master(self, msg_type: str) -> bool:
        # the adapters keep their own pages (home screen, settings) off the
        # ovos-gui stack, so each namespace there belongs to a skill on the master
        return msg_type in TO_MASTER or any(
            msg_type.startswith(f"{name}.") for name in self._skill_namespaces())

    def _with_session(self, message: Message, old: str, new: str) -> Message:
        session = message.context.get("session") or {}
        if session.get("session_id") != old:
            return message
        message = Message(message.msg_type, message.data, dict(message.context))
        message.context["session"] = {**session, "session_id": new}
        return message

    def emit(self, message: Message):
        if self._goes_to_master(message.msg_type):
            # HiveMessageBusClient.emit also emits on the internal bus
            self.hive.emit(self._with_session(message, DISPLAY_SESSION, self.hive.session_id))
        else:
            self.internal.emit(message)

    def on(self, msg_type: str, handler: Callable):
        def to_display(message):
            if isinstance(message, str):  # the "message" event carries the serialized form
                return handler(message)
            return handler(self._with_session(message, self.hive.session_id, DISPLAY_SESSION))
        self._wrapped[(msg_type, handler)] = to_display
        self.internal.on(msg_type, to_display)

    def remove(self, msg_type: str, handler: Callable):
        self.internal.remove(msg_type, self._wrapped.pop((msg_type, handler), handler))

    def __getattr__(self, name):
        return getattr(self.internal, name)


class GUIHost:
    """ovos-gui, the GUI adapters and the core bus endpoint of the Qt5 client."""

    def __init__(self, hive: HiveMessageBusClient, config: dict):
        from ovos_gui.namespace import NamespaceManager
        from ovos_plugin_manager.gui import OVOSGUIAdapterFactory
        from hivemind_voice_satellite.gui_relay import start_relay

        self.hive = hive
        self.bus = SatelliteGUIBus(hive)
        self.adapters: List = OVOSGUIAdapterFactory.create_all(
            bus=self.bus, config=config.get("adapters", {}))
        self.namespace_manager = NamespaceManager(self.bus, adapters=self.adapters)
        self.bus.namespace_manager = self.namespace_manager
        self._answer_alive_checks()
        host = config.get("satellite", {}).get("core_bus_host", "127.0.0.1")
        self.stop_relay = start_relay(self.bus, host, on_connect=self._answer_all)
        LOG.info(f"GUI host ready with {len(self.adapters)} adapter(s)")

    def _answer(self, msg_type: str):
        # ovos-shell keeps its splash screen until both checks are answered
        connected = self.hive.connected_event.is_set()
        status = True if msg_type == "mycroft.gui_service.is_alive" else connected
        self.bus.emit(Message(f"{msg_type}.response", {"status": status}))
        if connected:
            # ovos-shell shows its loading indicator until this arrives
            self.bus.emit(Message("ovos.shell.status.ok"))

    def _answer_all(self):
        for msg_type in ("mycroft.gui_service.is_alive", "mycroft.skills.is_alive"):
            self._answer(msg_type)

    def _answer_alive_checks(self):
        for msg_type in ("mycroft.gui_service.is_alive", "mycroft.skills.is_alive"):
            self.hive.internal_bus.on(msg_type, lambda _, t=msg_type: self._answer(t))

    def shutdown(self):
        self.stop_relay()


def start_gui_host(hive: HiveMessageBusClient, config: dict) -> Optional[GUIHost]:
    """Start the GUI host when ``gui.satellite.enabled`` is true in ``config``.

    ``config`` is the ``gui`` section of ``mycroft.conf``. Returns None when the
    host is disabled or the ``gui`` extra is not installed."""
    if not config.get("satellite", {}).get("enabled", False):
        return None
    try:
        return GUIHost(hive, config)
    except ImportError as e:
        LOG.error(f"GUI host is enabled but the 'gui' extra is not installed: {e}")
        return None
