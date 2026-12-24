"""A satellite that the server refuses ends only when its client stopped.

A real hivemind-core server refuses the key of a satellite that was connected.
A client that stops for good leaves the satellite deaf, so the process ends and
a service manager starts it again. A client that keeps trying brings the
satellite back by itself, so the process stays.
"""
import time

import pytest
from hivemind_bus_client.client import HiveMessageBusClient
from ovos_bus_client.message import Message

from hivemind_voice_satellite import VoiceClient, service

from test_satellite_hivemind_e2e import (
    FakeMicrophone, FakeSTT, FakeVAD, _host_port, _server_with_satellite, _test_identity,
)

pytestmark = pytest.mark.timeout(60)

ALLOWED = ["recognizer_loop:utterance"]


class KeepsTrying(HiveMessageBusClient):
    """A client that a refusal does not stop, whatever the release does."""

    def close(self, *args, **kwargs):
        if not self.on_receive_thread():
            super().close(*args, **kwargs)


def _wait(predicate, timeout=20.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return False


class Satellite:
    """The real VoiceClient on a real client, without audio hardware."""

    def __init__(self, url, key, client):
        host, port = _host_port(url)
        self.bus = client(key=key, password="sat-pass", identity=_test_identity(),
                          host=host, port=port, useragent=key, self_signed=False)
        self.refusals, self.ends, self.spoken = [], [], []
        self.bus.emitter.on("auth_rejected", self.refusals.append)
        self.bus.connect(site_id="test-site")
        self.bus.on_mycroft("speak", lambda m: self.spoken.append(m.data["utterance"]))
        self.voice = VoiceClient(bus=self.bus, mic=FakeMicrophone(), stt=FakeSTT(),
                                 vad=FakeVAD(), on_error=self.ends.append)


@pytest.fixture
def server(monkeypatch):
    # a short wait between two attempts, also after a refusal
    monkeypatch.setattr("hivemind_bus_client.client.REFUSED_RETRY_INTERVAL", 10,
                        raising=False)
    monkeypatch.setattr("hivemind_bus_client.client.random.uniform", lambda *_: 0.02)
    monkeypatch.setattr(service, "CLIENT_STOP_GRACE", 0.5, raising=False)
    builder, master = _server_with_satellite(ALLOWED)
    yield master
    builder.stop_all()


@pytest.fixture
def connect(server):
    started = []

    def start(key, client=HiveMessageBusClient):
        if key != "sat-key":
            server.register_satellite(key, password="sat-pass", allowed_types=ALLOWED)
        started.append(Satellite(server.network_protocol.url, key, client))
        return started[-1]

    yield start
    for one in started:
        one.bus.close()


def _refuse(server, satellite):
    """Delete the key of a connected satellite, then drop its connection."""
    server.revoke_satellite("sat-key")
    satellite.bus.close_connection()


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="HiveMind-voice-sat#118")
def test_a_client_that_keeps_trying_brings_the_satellite_back(server, connect):
    satellite, other = connect("sat-key", KeepsTrying), connect("other-key")

    _refuse(server, satellite)
    assert _wait(lambda: len(satellite.refusals) >= 3), satellite.refusals
    time.sleep(1)  # longer than the time that a client gets to stop
    assert satellite.ends == []

    server.register_satellite("sat-key", password="sat-pass", allowed_types=ALLOWED)
    assert _wait(satellite.bus.handshake_event.is_set)
    satellite.bus.emit(Message("recognizer_loop:utterance", {"utterances": ["hello"]}))
    injected = server.agent_protocol.last_injected
    assert _wait(lambda: injected("recognizer_loop:utterance"))
    arrived = injected("recognizer_loop:utterance")
    server.emit_on_bus(arrived.reply("speak", {"utterance": "only for the first"}))
    assert _wait(lambda: satellite.spoken == ["only for the first"])
    assert other.spoken == [] and other.ends == []


def test_the_process_ends_only_when_the_installed_client_stopped(server, connect):
    satellite = connect("sat-key")

    _refuse(server, satellite)
    assert _wait(lambda: satellite.refusals)
    time.sleep(1.5)

    assert set(satellite.ends) == ({"invalid api key"} if satellite.bus.stopping else set())
