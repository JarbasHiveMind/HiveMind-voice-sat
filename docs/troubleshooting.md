# Troubleshooting

<!-- agent-hint
covers: the error messages of a satellite that does not start, connect or answer
source: hivemind_voice_satellite/__main__.py, hivemind_voice_satellite/service.py
generated: no
verify: grep -q 'NodeIdentity not set' docs/troubleshooting.md && grep -q 'NodeIdentity not set' hivemind_voice_satellite/__main__.py
see: testing.md
-->

Find the message that you see.

## `ggwave-rx not found`, then `RuntimeError: NodeIdentity not set`

The satellite has no identity. The last message names a command without `--app`. That command fails on a new device.
Use this one:

```bash
hivemind-client --app voice-sat set-identity --key <access_key> --password <password> --host <server_address>
```

## `protocol v3 Noise handshake FAILED`

The password is not the password of this client on the server. The satellite tries again and does not stop. Store the
correct password with `set-identity`. After 5 failures in 60 seconds, the server refuses more attempts from that
access key until the period ends.

## `client Noise static key contradicts the pinned key`

The server pins the key of the first device that uses an access key. A different device, or a device with a new home
directory, gets this message. Add a new client for it, or clear the pin on the server:

```bash
hivemind-core reset-noise-pin <node_id>
```

## The server key changed

The satellite pins the server key at the first connection. After a new installation of the server, run:

```bash
hivemind-client --app voice-sat forget-server
```

## `CERTIFICATE_VERIFY_FAILED`

The server has a self-signed certificate. Start the satellite with `--selfsigned`.

## `HiveMind hub denied 'ovos.utterance.handle'` and an error sound

The client entry does not permit the command. On the server:

```bash
hivemind-core allow-msg ovos.utterance.handle recognizer_loop:utterance <node_id>
```

Denials of other types, such as `mycroft.volume.get`, do not stop voice commands.

## `ImportError: Wake Word ... failed to load`

The configuration names a wake word plugin that is not installed. When the log then shows `Loaded the Wake Word`, the
fallback works. See [Configuration](configuration.md). The Vosk plugin downloads its model on the first start, so give
the device network access for that start.

## `TypeError: 'NoneType' object is not callable` at start

No microphone plugin is installed. Install the `linux` or `mac` extra.

## A device with no audio hardware

`ovos-microphone-plugin-files` reads WAV files in place of a microphone. Install it, make the folder
`~/file_microphone` before you start the satellite, and select the plugin:

```bash
uv pip install --prerelease=allow ovos-microphone-plugin-files
mkdir -p ~/file_microphone
```

```json
{"listener": {"microphone": {"module": "ovos-microphone-plugin-files"}}}
```

The plugin reads each file that you put in the folder, and then deletes it.

## No wake word, no reaction

1. Say the wake word of `listener.wake_word`. The default is "hey mycroft".
2. Make sure that you installed the `linux` or `mac` extra. The base package has no microphone plugin.
3. Record a test and examine the level with `alsamixer`:

```bash
arecord -d 3 -f cd test.wav && aplay test.wav
```

## `STT request to ... failed`

The default STT plugin calls public servers. Make sure that the device has network access, or use an offline plugin.

## No sound

1. Examine the output device with `speaker-test -t wav -c 2`.
2. Examine the log for TTS errors.

## More log detail

Set `{"log_level": "DEBUG"}` in `mycroft.conf`.

---
[← Deployment](deployment.md) · [Home](index.md) · [Next →](testing.md)
