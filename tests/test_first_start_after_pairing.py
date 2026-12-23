"""The first start connects with the credentials that the pairing by sound saved."""
from threading import Thread
from unittest.mock import patch

from click.testing import CliRunner
from hivemind_bus_client.identity import NodeIdentity
from json_database import JsonConfigXDG
from ovos_utils.fakebus import FakeBus, Message
from ovos_utils.xdg_utils import xdg_config_home

from hivemind_voice_satellite import __main__ as satellite


class PairedSlave:
    """GGWaveSlave without audio: the host arrives as soon as it listens."""

    def __init__(self, key=None):
        self.bus = FakeBus()

    def start(self):
        # what GGWaveSlave.handle_host saves, then what it emits
        identity = NodeIdentity(identity_file=JsonConfigXDG(
            "_identity", subfolder="hivemind", xdg_folder=str(xdg_config_home())))
        identity.password = "paired-password"
        identity.access_key = "paired-key"
        identity.default_master = "ws://192.0.2.7"
        identity.save()
        Thread(target=self.bus.emit, daemon=True,
               args=(Message("hm.ggwave.identity_updated"),)).start()

    def stop(self):
        pass


def test_first_start_after_pairing_connects(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    with patch.object(satellite, "GGWaveSlave", PairedSlave), \
            patch.object(satellite, "init_service_logger"), \
            patch.object(satellite, "HiveMessageBusClient",
                         side_effect=SystemExit(0)) as client:
        start = Thread(target=CliRunner().invoke, args=(satellite.connect, []),
                       daemon=True)
        start.start()
        start.join(timeout=20)

    assert not start.is_alive(), "the start waits for the pairing for ever"
    credentials = client.call_args.kwargs
    assert credentials["key"] == "paired-key"
    assert credentials["password"] == "paired-password"
    assert credentials["host"] == "ws://192.0.2.7"
