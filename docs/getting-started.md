# Get a satellite connected

<!-- agent-hint
covers: the path from an empty machine to a voice satellite connected to a local hivemind-core
source: hivemind_voice_satellite/__main__.py, pyproject.toml
generated: no
verify: grep -q 'allow ovos.utterance.handle --allow recognizer_loop:utterance' docs/getting-started.md && grep -q 'app_name="voice-sat"' hivemind_voice_satellite/__main__.py
see: configuration.md
-->

This page starts a server, adds a client for the satellite, stores the identity on the device and connects.
The server and the satellite can be the same machine. In that case, use `127.0.0.1` as the server address.
Both need Python 3.11 or later.

## 1. Install the server

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow hivemind-core
```

The server needs no audio plugin, because the satellite sends text.

`hivemind-core` sends the text to an OpenVoiceOS message bus at `127.0.0.1:8181`. To get answers, run
[OpenVoiceOS](https://github.com/OpenVoiceOS/ovos-core) with its skills on the server machine. The satellite connects
without it.

## 2. Add a client

A new client may send nothing until you permit message types. The satellite sends the command as
`ovos.utterance.handle`. Permit the older name `recognizer_loop:utterance` too.

```bash
hivemind-core add-client --name my-voice-sat \
    --allow ovos.utterance.handle --allow recognizer_loop:utterance
```

The output ends with these lines:

```text
Node ID: 1
Friendly Name: my-voice-sat
Access Key: <access_key>
Password: <password>
Allowed Message Types: ovos.utterance.handle, recognizer_loop:utterance
```

## 3. Start the server

```bash
hivemind-core listen
```

The server listens on port 5678. The log ends with `ws listener started`.

## 4. Install the satellite

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow "HiveMind-voice-sat[linux]"
```

On macOS, use the `mac` extra. The ALSA plugin builds `pyalsaaudio` from source. On Debian and Raspberry Pi OS, install
`build-essential` and `libasound2-dev` first.

## 5. Store the identity

Use the app name `voice-sat`. `hivemind-voice-sat` reads the identity of that name.

```bash
hivemind-client --app voice-sat set-identity \
  --key <access_key> --password <password> --host <server_address>
```

The last line of the output is:

```text
identity saved: /home/<user>/.config/hivemind/voice-sat/_identity.json
```

## 6. Run

```bash
hivemind-voice-sat
```

These lines show a good start. The first start downloads a wake word model, so the device needs network access.

```text
protocol v3 Noise session established (pattern=XXpsk2)
Loaded the Wake Word hey_mycroft_vosk with module ovos-ww-plugin-vosk
HiveMind Voice Satellite is ready.
```

Before these lines, the log can show errors for wake word plugins that are not installed. The satellite then loads the
Vosk fallback. See [Configuration](configuration.md).

Say "hey mycroft" and then a command. The log shows `Raw transcription:` with the text. When OpenVoiceOS answers, the
log shows `Speak:` and the device plays the answer.

The log can also show `HiveMind hub denied 'mycroft.volume.get'` and similar lines. The satellite sends its local
events to the server too, and the server refuses them. The voice commands work.

---
[Home](index.md) · [Next →](configuration.md)
