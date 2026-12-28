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
    H -- ovos.utterance.speak --> T[TTS] --> P[Speaker]
```

## Services

| Service | Task |
| :--- | :--- |
| `VoiceClient` (`service.py`) | The `ovos-dinkum-listener` service. It does not open a local message bus. It uses the HiveMind connection. |
| `PlaybackService` (`ovos-audio`) | TTS and media playback |
| `GUIHost` (`gui.py`) | Optional display, see [GUI host](gui.md) |
| `PHAL` | Optional hardware plugins, when `ovos-PHAL` is installed |

The listener and the audio service run with `validate_source=False`, so they accept messages that come from the server.
A `configuration.patch` from the satellite does not leave the device.

## Messages

The command goes out as a `HiveMessage` of type `bus` with `ovos.utterance.handle`. The answer comes back as
`ovos.utterance.speak`, and `ovos-audio` does TTS. The internal bus of the satellite gives the answer to the local
listeners of this name and of the legacy name `speak`. Thus an answer that arrives as `speak` also gets TTS.

The listener and audio services use the HiveMind connection as their bus. Thus their local events also go to the server,
for example `recognizer_loop:wakeword` and `mycroft.volume.get`. The server refuses the types that the client entry does
not permit and answers `hive.policy.denied`. The satellite writes a warning. When the refused message is a command, it
also plays an error sound. The server also answers `hive.policy.denied` when it cannot reach its agent.

## Connection

`hivemind-bus-client` does the handshake, pins the server key at the first connection and connects again after a lost
connection.

While the link is down, the satellite drops the messages for the server. Its local services still get them. It writes
one warning for each outage, and it plays the error sound for each lost command.

A start error ends the process, for example an incomplete identity or a microphone plugin that does not load. See
[Troubleshooting](troubleshooting.md).

The process exits with status 1 on purpose in two cases, so that a service manager can restart it:

- The listener fails.
- The client stops for good after a refusal, for example because of the access key or a changed server key. The process
  ends 5 seconds later. While the client tries again by itself, the process continues to run.

---
[← Configuration](configuration.md) · [Home](index.md) · [Next →](gui.md)
