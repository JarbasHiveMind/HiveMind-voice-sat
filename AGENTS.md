# AGENTS.md: HiveMind-voice-sat

## Purpose

A voice satellite that runs the OVOS listener (VAD, wake word, STT) and audio service (TTS) on the device, and uses the
HiveMind connection as its message bus.

## Map

| Path | Content |
| :--- | :--- |
| `hivemind_voice_satellite/__main__.py` | The `hivemind-voice-sat` command |
| `hivemind_voice_satellite/service.py` | `VoiceClient`, a subclass of `OVOSDinkumVoiceService` |
| `hivemind_voice_satellite/gui.py`, `gui_relay.py` | Optional GUI host |
| `tests/`, `tests/e2e/` | Unit tests and end-to-end tests with a real `hivemind-core` |
| `docs/` | User and contributor pages, start at `docs/index.md` |

## Set up and test

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow -e '.[e2e]'
pytest tests/
```

## Rules

- The identity name is `voice-sat` (`tests/test_identity_app_name.py`).
- `VoiceClient._connect_to_bus` does nothing on purpose. The HiveMind client is the bus.
- A configuration patch must not leave the device (`tests/test_launcher_configuration_bind.py`).
- A listener failure ends the process (`tests/test_exit_on_unrecoverable.py`).
- A link outage does not stop the listener. A refusal ends the process only when the client stopped
  (`tests/test_link_outage.py`, `tests/e2e/test_refused_satellite.py`).
- Do not add audio streaming to the server. Use HiveMind-voice-relay or hivemind-mic-satellite for that.
- Pin a floor (`>=`), with an upper bound only at a major version. Keep all metadata in `pyproject.toml`. Use no
  lockfile and no install from git.
- Do not edit `version.py` or `CHANGELOG.md`.
- Branch from `dev` and open a draft PR into `dev`.
