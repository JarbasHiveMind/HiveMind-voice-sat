# Configure the satellite

<!-- agent-hint
covers: command options, the identity file and the plugins of HiveMind-voice-sat
source: hivemind_voice_satellite/__main__.py, pyproject.toml
generated: no
verify: for o in key password host port siteid selfsigned; do grep -q "\-\-$o" docs/configuration.md && grep -q "click.option(\"--$o\"" hivemind_voice_satellite/__main__.py || exit 1; done
see: architecture.md
-->

This page lists the settings of the satellite.

## Command options

Each option is optional. Without it, the satellite reads the value from the identity file. The identity file does not
store `--selfsigned`, so give that option on each start.

| Option | Default | Effect |
| :--- | :--- | :--- |
| `--key` | identity file | Access key |
| `--password` | identity file | Password |
| `--host` | identity file | Server address. `ws://` is added when you give no scheme. |
| `--port` | identity file, or 5678 | Server port |
| `--selfsigned` | off | Accept a self-signed TLS certificate |
| `--siteid` | identity file, or `unknown` | Site of this satellite |

## Identity file

`hivemind-client --app voice-sat set-identity` writes `~/.config/hivemind/voice-sat/_identity.json`. It takes `--key`,
`--password`, `--host`, `--port` and `--siteid`. If that file does not exist, the satellite reads an existing shared
file, `~/.config/hivemind/_identity.json`.

## Pairing by sound

With no password, the satellite starts [hivemind-ggwave](https://github.com/JarbasHiveMind/hivemind-ggwave) and waits
for sound. It hears the pairing password, plays its access key, and hears the address of the server. Thus each of the
two machines needs a microphone and a speaker, and must hear the other.

The satellite and the server each need two programs: `ggwave-rx` hears the sound, and `ggwave-cli` plays it.
[Build both programs from the source of ggwave](https://github.com/ggerganov/ggwave#building), because its Python
package does not contain them. In the build steps, use `cmake .. -DBUILD_SHARED_LIBS=OFF` instead of `cmake ..`. Then
copy both programs from `build/bin` to `~/.local/bin`, or to another directory on the `PATH`. Without that option, the
copied programs need the build directory. If you delete it, they do not start, and the satellite waits with no error.

If a program is missing, the log shows `ggwave-rx not found` or `ggwave-cli not found`, and the satellite stops with
`NodeIdentity not set`. Build and copy the program, or store the identity with `set-identity`.

`hivemind-core` does not start the pairing. A script on the server does. [Pair a
satellite](https://github.com/JarbasHiveMind/hivemind-ggwave/blob/dev/docs/pairing.md) in the hivemind-ggwave docs has
that script and all the steps:

1. Make sure that `~/.config/hivemind/voice-sat/_identity.json` does not exist on the satellite. If it exists, the
   satellite does not read the identity from the pairing.
2. On the server, run the script in the Python environment of `hivemind-core`, as the same user. The script plays the
   password again and again.
3. Start `hivemind-voice-sat` on the satellite. If the server does not use port 5678, add `--port <port>` on each
   start, because the pairing does not save the port.
4. A client that the pairing adds has no permissions. The script logs the `hivemind-core allow-msg` command with the
   node ID. Run it on the server.
5. Stop the script with Ctrl+C.

The satellite saves the identity to the shared file and connects.

## OpenVoiceOS configuration

The satellite reads `~/.config/mycroft/mycroft.conf`. The listener is
[ovos-dinkum-listener](https://github.com/OpenVoiceOS/ovos-dinkum-listener) and the audio service is
[ovos-audio](https://github.com/OpenVoiceOS/ovos-audio).

| Setting | Key | Default |
| :--- | :--- | :--- |
| Microphone plugin | `listener.microphone.module` | `ovos-microphone-plugin-alsa` |
| VAD plugin | `listener.VAD.module` | `ovos-vad-plugin-silero` |
| Wake word | `listener.wake_word`, with its entry in `hotwords` | `hey_mycroft` |
| STT plugin | `stt.module` | `ovos-stt-plugin-server` |
| TTS plugin | `tts.module` | `ovos-tts-plugin-server` |

## Wake word

The default entry `hotwords.hey_mycroft` names `ovos-ww-plugin-precise-onnx`. The satellite package installs
`ovos-ww-plugin-vosk` and not that plugin. An entry can name a fallback in `fallback_ww`. In the OpenVoiceOS default
configuration, the chain for `hey_mycroft` ends at `hey_mycroft_vosk`. To use the default model, install the plugin:

```bash
uv pip install --prerelease=allow ovos-ww-plugin-precise-onnx
```

To select the Vosk entry directly, without the errors of the chain for this wake word:

```json
{"listener": {"wake_word": "hey_mycroft_vosk"}}
```

Do not change only the `module` of `hotwords.hey_mycroft`. The entry keeps the `model` of the precise-onnx plugin, and
the Vosk plugin cannot load that model.

## Microphone

To select an ALSA input device (`arecord -l` lists them):

```json
{
  "listener": {
    "microphone": {
      "module": "ovos-microphone-plugin-alsa",
      "ovos-microphone-plugin-alsa": {"device": "plughw:1,0"}
    }
  }
}
```

## Offline setup

The default STT and TTS plugins send audio and text to public servers. For processing on the device, install local
plugins:

```bash
uv pip install --prerelease=allow ovos-stt-plugin-fasterwhisper ovos-tts-plugin-piper
```

The Piper plugin also needs the program `espeak-ng`. On Debian and Raspberry Pi OS, install the package `espeak-ng`.

```json
{
  "stt": {
    "module": "ovos-stt-plugin-fasterwhisper",
    "ovos-stt-plugin-fasterwhisper": {"model": "small"}
  },
  "tts": {
    "module": "ovos-tts-plugin-piper",
    "ovos-tts-plugin-piper": {"voice": "en_US-lessac-medium"}
  }
}
```

Local speech models need more CPU and memory. They download their files on first use. The newest releases of
these two plugins do not go with the `gui` extra, see [GUI host](gui.md#install).

## Listening without a wake word

```json
{"listener": {"continuous_listen": true}}
```

## Optional parts

| Part | How to enable it |
| :--- | :--- |
| PHAL (hardware such as LEDs and buttons) | Install `ovos-PHAL` |
| Audio transformers (before STT) | Name the plugin in `audio_transformers` |
| Dialog and TTS transformers (before and after TTS) | Name the plugin in `dialog_transformers` or `tts_transformers` |
| G2P visemes | Set `g2p.module` |
| Media playback | Install an ovos-audio backend plugin |
| GUI | See [GUI host](gui.md) |

The server side can run its own transformers. Enable each plugin on one side only.

---
[← Getting started](getting-started.md) · [Home](index.md) · [Next →](architecture.md)
