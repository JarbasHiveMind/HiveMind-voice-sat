"""The GUI host: ovos-gui on the satellite's internal bus."""
import sys
import threading

import pytest
from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus

from hivemind_voice_satellite import gui

SATELLITE_SESSION = "satellite-session-uuid"
SKILL = "ovos-skill-weather.openvoiceos"


class FakeHive:
    """The parts of HiveMessageBusClient that the GUI host uses."""

    def __init__(self):
        self.internal_bus = FakeBus()
        self.session_id = SATELLITE_SESSION
        self.connected_event = threading.Event()
        self.connected_event.set()
        self.sent = []

    def emit(self, message):
        self.sent.append(message)
        self.internal_bus.emit(message)


class SpyAdapter:
    def __init__(self, config, bus=None):
        self.config = config
        self.bus = bus
        self.activated = []

    def on_namespace_activated(self, skill_id, session_id="default"):
        self.activated.append((skill_id, session_id))


@pytest.fixture
def host(monkeypatch):
    ovos_gui_namespace = pytest.importorskip("ovos_gui.namespace")
    opm_gui = pytest.importorskip("ovos_plugin_manager.gui")
    assert hasattr(opm_gui, "OVOSGUIAdapterFactory")
    created = {}

    def create_all(bus=None, config=None):
        created["bus"], created["config"] = bus, config
        return [SpyAdapter(config.get("ovos-legacy-mycroft-gui", {}), bus=bus)]

    monkeypatch.setattr(opm_gui.OVOSGUIAdapterFactory, "create_all", staticmethod(create_all))
    import hivemind_voice_satellite.gui_relay as relay
    monkeypatch.setattr(relay, "start_relay", lambda bus, host, on_connect=None: lambda: None)
    hive = FakeHive()
    config = {"satellite": {"enabled": True},
              "adapters": {"ovos-legacy-mycroft-gui": {"homescreen_weather": False}}}
    started = gui.start_gui_host(hive, config)
    assert isinstance(started.namespace_manager, ovos_gui_namespace.NamespaceManager)
    return started, hive, created


def page_show_from_master():
    return Message("gui.page.show",
                   {"page_names": ["SYSTEM_TextFrame"], "index": 0, "__idle": 30},
                   {"skill_id": SKILL, "session": {"session_id": SATELLITE_SESSION}})


def test_host_starts_namespace_manager_with_the_configured_adapters(host):
    started, hive, created = host
    assert created["config"] == {"ovos-legacy-mycroft-gui": {"homescreen_weather": False}}
    assert created["bus"] is started.bus
    assert len(started.namespace_manager.adapters) == 1
    assert started.namespace_manager.adapters[0].config == {"homescreen_weather": False}


def test_gui_message_from_master_reaches_the_display_session(host):
    started, hive, _ = host
    # hivemind-bus-client puts each BUS message from the master on the internal bus
    hive.internal_bus.emit(page_show_from_master())
    assert started.adapters[0].activated == [(SKILL, "default")]
    assert started.namespace_manager.is_namespace_active(SKILL, "default")


def test_page_event_goes_to_the_master_in_the_satellite_session(host):
    started, hive, _ = host
    hive.internal_bus.emit(page_show_from_master())
    hive.sent.clear()  # ovos-gui reports the page that it showed
    started.bus.emit(Message(f"{SKILL}.refresh", {}, {"session": {"session_id": "default"}}))
    assert [m.msg_type for m in hive.sent] == [f"{SKILL}.refresh"]
    assert hive.sent[0].context["session"]["session_id"] == SATELLITE_SESSION


def test_every_display_message_goes_to_the_master_and_stays_local(host):
    started, hive, _ = host
    local = []
    hive.internal_bus.on("gui.clear.namespace", local.append)
    started.bus.emit(Message("gui.clear.namespace", {}, {"skill_id": SKILL}))
    assert len(local) == 1
    assert [m.msg_type for m in hive.sent] == ["gui.clear.namespace"]


def test_shell_action_goes_to_the_master_in_the_satellite_session(host):
    started, hive, _ = host
    started.bus.emit(Message("mycroft.stop", {}, {"session": {"session_id": "default"}}))
    assert [m.msg_type for m in hive.sent] == ["mycroft.stop"]
    assert hive.sent[0].context["session"]["session_id"] == SATELLITE_SESSION


def test_page_event_after_the_namespace_left_still_goes_to_the_master(host):
    started, hive, _ = host
    started.bus.emit(Message(f"{SKILL}.gui.page_gained_focus", {}, {"session": {"session_id": "default"}}))
    assert [m.msg_type for m in hive.sent] == [f"{SKILL}.gui.page_gained_focus"]


def test_alive_checks_are_answered(host):
    _, hive, _ = host
    answers = {}
    for t in ("mycroft.gui_service.is_alive", "mycroft.skills.is_alive"):
        hive.internal_bus.on(f"{t}.response", lambda m, t=t: answers.__setitem__(t, m.data["status"]))
        hive.internal_bus.emit(Message(t))
    assert answers == {"mycroft.gui_service.is_alive": True, "mycroft.skills.is_alive": True}


def test_disabled_host_starts_nothing():
    hive = FakeHive()
    assert gui.start_gui_host(hive, {"adapters": {"x": {}}}) is None
    assert gui.start_gui_host(hive, {"satellite": {"enabled": False}}) is None
    assert hive.internal_bus.ee.listeners("gui.page.show") == []


def test_host_without_the_extra_starts_nothing(monkeypatch):
    monkeypatch.setitem(sys.modules, "ovos_gui.namespace", None)
    hive = FakeHive()
    assert gui.start_gui_host(hive, {"satellite": {"enabled": True}}) is None
    assert hive.internal_bus.ee.listeners("gui.page.show") == []


def test_relay_sends_the_legacy_name_of_a_renamed_message():
    pytest.importorskip("tornado")
    from hivemind_voice_satellite.gui_relay import LEGACY_NAMES
    assert LEGACY_NAMES["ovos.listener.record.ended"] == "recognizer_loop:record_end"


class DisconnectedHive(FakeHive):
    """HiveMessageBusClient raises before the local delivery when the link is down."""

    def __init__(self):
        super().__init__()
        self.connected_event.clear()

    def emit(self, message):
        raise RuntimeError("Can not send messages before opening the websocket connection")


def test_display_works_while_the_master_is_unreachable():
    hive = DisconnectedHive()
    bus = gui.SatelliteGUIBus(hive)
    local = []
    hive.internal_bus.on("mycroft.gui_service.is_alive.response", local.append)
    bus.emit(Message("mycroft.gui_service.is_alive.response", {"status": True}))
    assert len(local) == 1
