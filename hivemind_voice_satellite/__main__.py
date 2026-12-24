from threading import Event

import click
from hivemind_bus_client import HiveMessageBusClient
from hivemind_bus_client.identity import NodeIdentity
from hivemind_ggwave import GGWaveSlave
from ovos_audio.service import PlaybackService
from ovos_config import Configuration
from ovos_utils import wait_for_exit_signal
from ovos_utils.log import init_service_logger, LOG

from hivemind_voice_satellite import VoiceClient
from hivemind_voice_satellite.gui import start_gui_host
from hivemind_voice_satellite.service import _keep_configuration_sync_local


@click.command(help="connect to HiveMind")
@click.option("--host", help="hivemind host", type=str, default="")
@click.option("--key", help="Access Key", type=str, default="")
@click.option("--password", help="Password for key derivation", type=str, default="")
@click.option("--port", help="HiveMind port number", type=int, required=False)
@click.option("--selfsigned", help="accept self signed certificates", is_flag=True)
@click.option("--siteid", help="location identifier for message.context", type=str, default="")
def connect(host, key, password, port, selfsigned, siteid):
    init_service_logger("HiveMind-voice-sat")

    identity = NodeIdentity(app_name="voice-sat")
    password = password or identity.password
    key = key or identity.access_key
    siteid = siteid or identity.site_id or "unknown"
    host = host or identity.default_master
    port = port or identity.default_port or 5678

    if not password:
        LOG.info("starting hivemind-ggwave, waiting for audio password")
        try:

            ggwave = GGWaveSlave(key=key)  # reuse existing key

            ready = Event()

            def handle_complete(message):
                nonlocal identity, password, key, host, ready
                # this application has no file of its own, so reload() raises;
                # a new identity reads the shared file that pairing saved
                identity = NodeIdentity(app_name="voice-sat")
                password = identity.password
                host = identity.default_master
                key = identity.access_key
                LOG.info(f"will connect to: {host}")
                ready.set()

            ggwave.bus.on("hm.ggwave.identity_updated",
                          handle_complete)
            ggwave.start()

            ready.wait()

            ggwave.stop()

        except Exception as e:
            LOG.exception("hivemind-ggwave failed to start")

    if not key or not password or not host:
        raise RuntimeError("NodeIdentity not set, please pass key/password/host or "
                           "call 'hivemind-client --app voice-sat set-identity'")

    if not host.startswith("ws://") and not host.startswith("wss://"):
        host = "ws://" + host

    if not host.startswith("ws"):
        LOG.error("Invalid host, please specify a protocol")
        LOG.error(f"ws://{host} or wss://{host}")
        exit(1)

    # connect to hivemind
    # identity= too: without it the client builds NodeIdentity() and presents
    # the shared Noise and RSA keys under this application's access key
    bus = HiveMessageBusClient(key=key,
                               password=password,
                               port=port,
                               host=host,
                               useragent="VoiceSatelliteV0.3.0",
                               self_signed=selfsigned,
                               identity=identity)
    bus.connect(site_id=siteid)

    # create Audio Output interface (TTS/Music)
    audio = PlaybackService(bus=bus, validate_source=False)
    audio.daemon = True
    audio.start()

    # ovos-gui for the display, when the gui extra is installed and enabled
    gui = start_gui_host(bus, Configuration().get("gui", {}))

    # STT listener thread
    service = VoiceClient(bus=bus)
    service.daemon = True
    service.start()

    try:
        from ovos_PHAL.service import PHAL
        phal = PHAL(bus=bus)
        phal.start()
    except ImportError:
        print("PHAL is not available")
        phal = None

    # Configuration.bus is process-global and the last bind wins. Bind the
    # configuration sync to the internal bus again after every service has
    # started, so a service that bound it to the HiveMind client cannot send
    # configuration.patch to the server.
    _keep_configuration_sync_local(bus)

    wait_for_exit_signal()

    service.stop()
    audio.shutdown()
    if phal:
        phal.shutdown()
    if gui:
        gui.shutdown()


if __name__ == '__main__':
    connect()
