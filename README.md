# HiveMind Voice Satellite

<!-- agent-hint
covers: what HiveMind-voice-sat is, how to install it and connect it to hivemind-core
source: hivemind_voice_satellite/__main__.py, hivemind_voice_satellite/service.py, pyproject.toml
generated: no
verify: grep -q 'hivemind-client --app voice-sat set-identity' README.md && grep -q 'app_name="voice-sat"' hivemind_voice_satellite/__main__.py
see: docs/index.md
-->

[![Ask DeepWiki](https://deepwiki.com/badge.svg)](https://deepwiki.com/JarbasHiveMind/HiveMind-voice-sat)

`HiveMind-voice-sat` is a voice satellite that runs the OpenVoiceOS listener and audio service on the device. It detects
speech and the wake word, does speech-to-text (STT) and text-to-speech (TTS), and exchanges text with a
[HiveMind](https://github.com/JarbasHiveMind/HiveMind-core) server. The server runs the intent.

| Satellite | VAD | Wake word | STT | TTS |
| :--- | :--- | :--- | :--- | :--- |
| [hivemind-mic-satellite](https://github.com/JarbasHiveMind/hivemind-mic-satellite) | satellite | server | server | server |
| [HiveMind-voice-relay](https://github.com/JarbasHiveMind/HiveMind-voice-relay) | satellite | satellite | server | server |
| **HiveMind-voice-sat** | satellite | satellite | satellite | satellite |

"Satellite" means that the plugin runs in the satellite program. A plugin can call a remote service. The default STT and
TTS plugins of voice-sat call public servers.

With offline STT and TTS plugins, no audio leaves the device. See [Configuration](docs/configuration.md).

## Install

Python 3.11 or later is necessary. The extra selects the microphone plugin: `linux` (ALSA) or `mac` (SoundDevice).

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow "HiveMind-voice-sat[linux]"
```

## Quickstart

The server is `hivemind-core` with an agent behind it. The default agent is OpenVoiceOS, with its message bus and its
skills on the server machine. Without skills, a command gets no answer.

On the server, in its own folder:

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow hivemind-core
hivemind-core add-client --name my-voice-sat \
    --allow ovos.utterance.handle --allow recognizer_loop:utterance
hivemind-core listen
```

On the satellite, with the access key and password that `add-client` printed:

```bash
hivemind-client --app voice-sat set-identity --key <access_key> --password <password> --host <server_address>
hivemind-voice-sat
```

## Documentation

| Page | Content |
| :--- | :--- |
| [Getting started](docs/getting-started.md) | From an empty machine to a connected satellite |
| [Configuration](docs/configuration.md) | Command options, identity file, plugins, offline setup |
| [Architecture](docs/architecture.md) | What runs on the device and what goes over the network |
| [GUI host](docs/gui.md) | Show the GUI of the skills on the satellite |
| [Deployment](docs/deployment.md) | systemd service and Raspberry Pi notes |
| [Troubleshooting](docs/troubleshooting.md) | Error messages and their repairs |
| [Testing](docs/testing.md) | Tests and CI |
| [HiveMind community docs: Voice Satellite](https://jarbashivemind.github.io/HiveMind-community-docs/satellites/voice-sat/) | The voice satellite in the HiveMind documentation |

## License

Apache-2.0. See [LICENSE](LICENSE).
