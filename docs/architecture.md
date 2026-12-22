# How the satellite works

<!-- agent-hint
covers: the services in the satellite process and the messages on the wire
source: hivemind_voice_satellite/__main__.py, hivemind_voice_satellite/service.py
generated: no
verify: grep -q 'class VoiceClient(OVOSDinkumVoiceService)' hivemind_voice_satellite/service.py && grep -q 'VoiceClient' docs/architecture.md
see: gui.md
-->

This page tells which services run in the process and what goes between the satellite and the server.

```mermaid
flowchart LR
    M[Microphone] --> V[VAD] --> W[Wake word] --> S[STT]
    S -- ovos.utterance.handle --> H[hivemind-core]
    H -- speak --> T[TTS] --> P[Speaker]
```

## Services

| Service | Task |
| :--- | :--- |
| `VoiceClient` (`service.py`) | The `ovos-dinkum-listener` service. It does not open a local message bus. It uses the HiveMind connection. |
| `PlaybackService` (`ovos-audio`) | TTS and media playback |
| `GUIHost` (`gui.py`) | Optional display, see [GUI host](gui.md) |
| `PHAL` | Optional hardware plugins, when `ovos-PHAL` is installed |

`VoiceClient` passes `validate_source=False`, so the services accept messages that come from the server.
A `configuration.patch` from the satellite does not leave the device.

## Messages

The command goes out as a `HiveMessage` of type `bus` with `ovos.utterance.handle`. The answer comes back as a `speak`
message, and `ovos-audio` does TTS.

The listener and audio services use the HiveMind connection as their bus. Thus their local events also go to the server,
for example `recognizer_loop:wakeword` and `mycroft.volume.get`. The server refuses the types that the client entry does
not permit and answers `hive.policy.denied`. The satellite writes a warning. When the refused message is a command, it
also plays an error sound.

## Connection

`hivemind-bus-client` does the handshake, pins the server key at the first connection and connects again after a lost
connection. When the listener fails, the process exits with status 1, so that a service manager can restart it.

---
[← Configuration](configuration.md) · [Home](index.md) · [Next →](gui.md)
