"""An outage does not stop the listener, and a client that stops ends the process."""
from threading import Event
from time import sleep
from unittest.mock import patch

import pytest
from hivemind_bus_client.exceptions import HandshakeNotComplete
from hivemind_bus_client.message import HiveMessage, HiveMessageType
from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus
from pyee import EventEmitter

from hivemind_voice_satellite import service

UTTERANCE = Message("ovos.utterance.handle", {"utterances": ["hi"]})


class Bus:
    """The HiveMind client as the listener uses it."""
    stopping = False

    def __init__(self):
        self.handshake_event = Event()
        self.handshake_event.set()
        self.internal_bus = FakeBus()
        self.emitter = EventEmitter()
        self.sent, self.fail = [], None
        self.local = []
        self.internal_bus.on("message", lambda m: self.local.append(Message.deserialize(m)))

    def on(self, event, handler):
        self.internal_bus.on(event, handler)

    def emit(self, message):
        if self.fail:
            raise self.fail
        self.sent.append(message)


class StopsWhenRefused(Bus):
    """A client that reports a refusal and then stops for good."""

    def refuse(self, reason):
        self.emitter.emit("auth_rejected", reason)
        sleep(0.1)  # the client closes after its listeners return
        self.stopping = True


def satellite(bus, ends=None):
    """The real VoiceClient around ``bus``, without the listener's plugins."""
    def listener(self, *args, bus, **kwargs):
        self.bus = bus

    with patch.object(service.OVOSDinkumVoiceService, "__init__", listener), \
            patch.object(service, "setup_locale"), \
            patch.object(service, "_keep_configuration_sync_local"):
        service.VoiceClient(bus, on_error=(ends if ends is not None else []).append)
    return bus


@pytest.fixture
def bus():
    return satellite(Bus())


def test_nothing_is_sent_without_a_session_but_local_handlers_hear_it(bus):
    bus.handshake_event.clear()
    bus.fail = AssertionError("emit() waits 10 s here")

    with patch.object(service.LOG, "warning") as warning:
        bus.emit(Message("recognizer_loop:record_begin"))
        bus.emit(Message("recognizer_loop:record_end"))

    assert [m.msg_type for m in bus.local] == ["recognizer_loop:record_begin",
                                              "recognizer_loop:record_end"]
    assert warning.call_count == 1  # one for the outage


def test_each_outage_is_logged_once(bus):
    with patch.object(service.LOG, "warning") as warning:
        for up in (False, False, True, False):
            bus.handshake_event.set() if up else bus.handshake_event.clear()
            bus.emit(Message("recognizer_loop:record_begin"))

    assert warning.call_count == 2


def test_a_lost_question_plays_the_error_sound(bus):
    bus.handshake_event.clear()

    bus.emit(UTTERANCE)

    played = [m.data["uri"] for m in bus.local if m.msg_type == "mycroft.audio.play_sound"]
    assert len(played) == 1 and played[0].endswith("error.mp3")


@pytest.mark.parametrize("error", [HandshakeNotComplete("x"), RuntimeError("x"), ValueError("x")])
def test_a_link_that_drops_during_emit_does_not_raise(error):
    def drop(message):
        bus.handshake_event.clear()
        raise error

    bus = Bus()
    bus.emit = drop
    satellite(bus)

    bus.emit(Message("recognizer_loop:record_begin"))


@pytest.mark.parametrize("error", [BrokenPipeError(32, "Broken pipe"), HandshakeNotComplete("x")])
def test_a_send_that_fails_before_the_event_is_cleared_does_not_raise(error):
    def drop(message):
        raise error

    bus = Bus()
    bus.emit = drop
    satellite(bus)

    bus.emit(Message("recognizer_loop:record_begin"))  # must not raise

def test_other_errors_are_not_hidden(bus):
    bus.fail = ValueError("not the link")

    with pytest.raises(ValueError, match="not the link"):
        bus.emit(Message("recognizer_loop:record_begin"))


def test_protocol_messages_are_not_held_back(bus):
    bus.handshake_event.clear()
    hello = HiveMessage(HiveMessageType.HELLO, payload={})

    bus.emit(hello)

    assert bus.sent == [hello]


def test_a_client_that_stops_after_a_refusal_ends_the_process_without_speech(monkeypatch):
    monkeypatch.setattr(service, "CLIENT_STOP_GRACE", 0.5)
    ends = []
    bus = satellite(StopsWhenRefused(), ends)

    bus.refuse("invalid api key")
    sleep(1)

    assert ends == ["invalid api key"]


def test_a_refused_client_that_keeps_trying_does_not_end_the_process(monkeypatch):
    monkeypatch.setattr(service, "CLIENT_STOP_GRACE", 0.05)
    ends = []
    bus = satellite(Bus(), ends)

    bus.emitter.emit("auth_rejected", "invalid api key")
    sleep(0.5)

    assert ends == []


def test_a_client_refused_before_the_listener_starts_ends_the_process():
    bus, ends = Bus(), []
    bus.stopping = True

    satellite(bus, ends)

    assert len(ends) == 1
