# Configure the satellite

<!-- agent-hint
covers: command options, the identity file and the plugins of HiveMind-voice-sat
source: hivemind_voice_satellite/__main__.py, ovos-dinkum-listener
generated: no
verify: for o in key password host port siteid selfsigned; do grep -q "\-\-$o" docs/configuration.md && grep -q "click.option(\"--$o\"" hivemind_voice_satellite/__main__.py || exit 1; done
see: architecture.md
-->

This page lists the settings of the satellite.

## Command options

Each option is optional. Without it, the satellite reads the value from the identity file.

| Option | Default | Effect |
| :--- | :--- | :--- |
| `--key` | identity file | Access key |
| `--password` | identity file | Password |
| `--host` | identity file | Server address. `ws://` is added when you give no scheme. |
| `--port` | identity file, or 5678 | Server port |
| `--selfsigned` | off | Accept a self-signed TLS certificate |
| `--siteid` | identity file, or `unknown` | Site of this satellite |

## Identity file

`hivemind-client --app voice-sat set-identity` writes `~/.config/hivemind/voice-sat/_identity.json`.
If that file does not exist, the satellite reads an existing shared file, `~/.config/hivemind/_identity.json`.

With no password, the satellite starts [hivemind-ggwave](https://github.com/JarbasHiveMind/hivemind-ggwave) and waits
for an identity sent as sound. This needs the `ggwave-rx` program.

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

The default entry `hotwords.hey_mycroft` names `ovos-ww-plugin-precise-onnx`. The package installs
`ovos-ww-plugin-vosk`, not that plugin. The satellite loads the Vosk fallback after some errors in the log. To use the
default model, install `ovos-ww-plugin-precise-onnx`. To use Vosk without the errors:

```json
{"hotwords": {"hey_mycroft": {"module": "ovos-ww-plugin-vosk"}}}
```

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
uv pip install --prerelease=allow ovos-stt-plugin-faster-whisper ovos-tts-plugin-piper
```

```json
{
  "stt": {
    "module": "ovos-stt-plugin-faster-whisper",
    "ovos-stt-plugin-faster-whisper": {"model": "small"}
  },
  "tts": {
    "module": "ovos-tts-plugin-piper",
    "ovos-tts-plugin-piper": {"voice": "en_US-lessac-medium"}
  }
}
```

Local speech models need more CPU and memory. They download their files on first use.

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
