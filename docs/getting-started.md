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
Both need Python 3.11 or later. Each of the two programs gets its own folder and virtual environment.

## 1. Install the server

```bash
mkdir hivemind-server && cd hivemind-server
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow hivemind-core
```

The server needs no audio plugin, because the satellite sends text.

`hivemind-core` sends the text to an OpenVoiceOS message bus at `127.0.0.1:8181`. To get answers, run the message bus
and [OpenVoiceOS](https://github.com/OpenVoiceOS/ovos-core) with its skills on the server machine. The satellite
connects without them. While no message bus answers, the server refuses each command and the satellite plays an error
sound. With a message bus and no OpenVoiceOS, a command gets silence. When OpenVoiceOS runs and no skill or fallback
skill matches the command, the satellite plays an error sound.

## 2. Add a client

A new client may send nothing until you permit message types. The satellite sends the command as
`ovos.utterance.handle`. Permit the older name `recognizer_loop:utterance` too.

```bash
hivemind-core add-client --name my-voice-sat \
    --allow ovos.utterance.handle --allow recognizer_loop:utterance
```

The output has these lines. Keep the node ID, the access key and the password.

```text
Node ID: <node_id>
Admin Privileges: False
Friendly Name: my-voice-sat
Access Key: <access_key>
Password: <password>
Allowed Message Types: ovos.utterance.handle, recognizer_loop:utterance
```

## 3. Start the server

```bash
hivemind-core listen
```

The server listens on port 5678. The log shows `ws listener started`.

## 4. Install the satellite

Use a second terminal, on the satellite machine.

```bash
mkdir voice-sat && cd voice-sat
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow "HiveMind-voice-sat[linux]"
```

The default wake word model needs `ovos-ww-plugin-precise-onnx`, which the satellite package does not install. To use
that model, run `uv pip install --prerelease=allow ovos-ww-plugin-precise-onnx`. Without it, the satellite uses a
fallback, see [Configuration](configuration.md#wake-word).

On macOS, use the `mac` extra. The ALSA plugin builds `pyalsaaudio` from source. On Debian and Raspberry Pi OS, install
`build-essential`, `python3-dev` and `libasound2-dev` first.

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

A good first start has these lines in the log. A later start shows `pattern=KKpsk0` in the first line. The second line
is for the Vosk fallback. The third line shows that the wake word loaded. The first start downloads a wake word model, so
the device needs network access.

```text
protocol v3 Noise session established (pattern=XXpsk2)
Loaded the Wake Word hey_mycroft_vosk with module ovos-ww-plugin-vosk
Loading hotword: hey_mycroft with engine: <engine>
HiveMind Voice Satellite is ready.
```

The log can also show errors for wake word plugins that are not installed. The satellite then loads a fallback.

Say "hey mycroft" and then a command. The log shows `Raw transcription:` with the text. When OpenVoiceOS answers, the
log shows `Speak:` and the device plays the answer.

The log can also show warnings such as `hivemind-core denied 'mycroft.volume.get' (code=acl_disallowed_type)`. The satellite sends
its local events to the server too, and the server refuses them. These refusals do not stop voice commands.

---
[Home](index.md) · [Next →](configuration.md)
