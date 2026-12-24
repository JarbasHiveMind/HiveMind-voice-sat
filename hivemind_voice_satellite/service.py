import os
from threading import Timer

import ovos_dinkum_listener
from hivemind_bus_client.client import HiveMessageBusClient
from ovos_bus_client.message import Message
from ovos_dinkum_listener.service import OVOSDinkumVoiceService
from ovos_utils.log import LOG
from ovos_config import Configuration
from ovos_config.locale import setup_locale

#: Exit status used when the listener reaches a state it cannot recover from,
#: so a supervisor restarts the satellite instead of leaving it deaf.
UNRECOVERABLE = 1

#: Seconds that a refused client gets to stop. It emits ``auth_rejected``
#: before it calls its own ``close()``.
CLIENT_STOP_GRACE = 5.0


def on_ready():
    LOG.info('HiveMind Voice Satellite is ready.')


def on_started():
    LOG.info('HiveMind Voice Satellite started.')


def on_alive():
    LOG.info('HiveMind Voice Satellite alive.')


def on_stopping():
    LOG.info('HiveMind Voice Satellite is shutting down...')


def on_error(e='Unknown'):
    """Report an unrecoverable listener failure and end the process.

    ``OVOSDinkumVoiceService.run`` is a thread body. When the voice loop
    raises, it logs, sets the error status and calls ``stop()``, and the
    process stays alive with no thread reading the microphone. The unit
    still looks healthy to systemd, so nothing restarts it and the
    satellite is deaf until a person notices.

    Ending the process is what makes a restart policy work. ``sys.exit``
    would only unwind this thread, so the exit is unconditional.
    """
    LOG.error(f'HiveMind Voice Satellite failed to launch ({e}).')
    LOG.error('exiting so the service manager can restart the satellite')
    os._exit(UNRECOVERABLE)


def _keep_configuration_sync_local(bus: HiveMessageBusClient):
    """Bind ovos_config's change sync to the satellite's own internal bus.

    Every ``Configuration()[key] = value`` emits ``configuration.patch`` on
    ``Configuration.bus`` to keep other local processes in sync. ovos-audio
    binds that to the HiveMind client, so the patch was sent to the server: the
    server denied it, and before the client ran it raised ValueError. A
    satellite's services share one process, so there is nothing to sync over
    the hive, and a satellite must not patch the server's configuration.

    Handlers stay where they were: the client registers them on
    ``internal_bus`` anyway, and a ``configuration.patch`` the server sends
    down still arrives there. Only the emit stops leaving the device.
    """
    internal = getattr(bus, "internal_bus", None)
    if internal is not None and Configuration.bus is not internal:
        Configuration.set_config_update_handlers(internal)


# A denial of one of these is the silence a user notices: they spoke and
# nothing happened. Denials of the listener's background traffic (volume,
# mic status) are logged only, so they do not sound on every turn.
USER_FACING_TYPES = frozenset({"recognizer_loop:utterance", "ovos.utterance.handle"})
DENIED_SOUND = "snd/error.mp3"


def _denied_sound_uri() -> str:
    """The error sound as an absolute path from ovos-dinkum-listener.

    ovos-audio resolves a bare ``snd/`` URI only against its own ``res``
    directory, which not every ovos-audio release ships, and raises
    FileNotFoundError when it is missing. The listener this satellite
    depends on always carries the file, so send its full path.
    """
    path = os.path.join(os.path.dirname(ovos_dinkum_listener.__file__), "res", DENIED_SOUND)
    return path if os.path.isfile(path) else DENIED_SOUND


def _guard_link(bus: HiveMessageBusClient):
    """Drop messages for the server while the link is down.

    The listener calls ``bus.emit()`` from its own thread, where an error
    stops it and a wait of 10 s for a handshake delays the microphone. Local
    handlers still get a dropped message. A lost question plays the error
    sound. Protocol messages pass: they make the session.
    """
    send = bus.emit
    down = False

    def emit(message, *args, **kwargs):
        nonlocal down
        if not isinstance(message, Message):
            return send(message, *args, **kwargs)
        if bus.handshake_event.is_set():
            try:
                send(message, *args, **kwargs)
                down = False
                return
            except OSError:
                # a socket that drops under the send, or no session. The
                # event can still be set at this moment
                pass
            except (RuntimeError, ValueError):
                if bus.handshake_event.is_set():
                    raise
        else:
            bus.internal_bus.emit(message)
        if not down:
            LOG.warning("no link to HiveMind: messages are dropped until it is back")
            down = True
        if message.msg_type in USER_FACING_TYPES:
            bus.internal_bus.emit(Message("mycroft.audio.play_sound",
                                          {"uri": _denied_sound_uri()}))

    bus.emit = emit


def _exit_when_client_stops(bus: HiveMessageBusClient, on_stopped):
    """A client that stops after a refusal leaves the satellite deaf: end then.

    A client that keeps trying logs the refusal and brings the satellite back
    by itself, so the event alone is no reason to end.
    """
    def check(reason):
        if bus.stopping:
            on_stopped(reason)

    def refused(reason):
        timer = Timer(CLIENT_STOP_GRACE, check, args=(reason,))
        timer.daemon = True
        timer.start()

    bus.emitter.on("auth_rejected", refused)
    check("the client is stopped")


class VoiceClient(OVOSDinkumVoiceService):
    """HiveMind Voice Satellite, but bus is replaced with hivemind connection"""

    def __init__(self, bus: HiveMessageBusClient, on_ready=on_ready, on_error=on_error,
                 on_stopping=on_stopping, on_alive=on_alive,
                 on_started=on_started, watchdog=lambda: None, mic=None, **kwargs):
        _keep_configuration_sync_local(bus)
        _guard_link(bus)
        _exit_when_client_stops(bus, on_error)
        setup_locale()  # read mycroft.conf for default lang/timezone in all modules (eg, lingua_franca)
        # **kwargs is forwarded to OVOSDinkumVoiceService so callers may inject
        # stt / vad / hotwords (e.g. tests passing in-process fakes).
        super().__init__(on_ready, on_error, on_stopping, on_alive, on_started, watchdog, mic,
                         bus=bus, validate_source=False, **kwargs)
        self.bus.on("hive.policy.denied", self.handle_policy_denied)

    def handle_policy_denied(self, message: Message):
        """Tell the user the server refused what the satellite sent.

        HIVEMIND-POLICY-1 §6: the server reports a denial as a BUS message of
        type ``hive.policy.denied`` carrying ``denied_type``, ``code`` and
        ``reason``. ``reason`` is for logs only and is never parsed.

        Every denial is logged at WARNING. A denied user utterance also plays
        the error sound, on the satellite's own bus: sending it to the server
        would only be denied again.
        """
        data = message.data or {}
        denied_type = data.get("denied_type") or "unknown"
        code = data.get("code") or "unknown"
        LOG.warning(f"hivemind-core denied '{denied_type}' (code={code}): "
                    f"{data.get('reason') or 'no reason given'}")
        if denied_type in USER_FACING_TYPES:
            self.bus.internal_bus.emit(Message("mycroft.audio.play_sound",
                                               {"uri": _denied_sound_uri()}))

    def _connect_to_bus(self):
        pass
