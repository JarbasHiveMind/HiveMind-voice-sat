# HiveMind-voice-sat documentation

<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o '([a-z0-9-]*\.md)' docs/index.md | tr -d '()' | sort -u)
see: ../README.md
-->

A voice satellite that does wake word, STT and TTS on the device and sends text to hivemind-core.

| Satellite | VAD | Wake word | STT | TTS |
| :--- | :--- | :--- | :--- | :--- |
| [hivemind-mic-satellite](https://github.com/JarbasHiveMind/hivemind-mic-satellite) | satellite | server | server | server |
| [HiveMind-voice-relay](https://github.com/JarbasHiveMind/HiveMind-voice-relay) | satellite | satellite | server | server |
| **HiveMind-voice-sat** | satellite | satellite | satellite | satellite |

"Satellite" means that the plugin runs in the satellite program. A plugin can call a remote service. The default STT and
TTS plugins of voice-sat call public servers.

## Quickstart

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow "HiveMind-voice-sat[linux]"
hivemind-client --app voice-sat set-identity --key <access_key> --password <password> --host <server_address>
hivemind-voice-sat
```

The server part comes first: a client entry with permissions, and an agent that answers. Read
[Getting started](getting-started.md).

## Pages

| Page | What you get there |
| :--- | :--- |
| [Getting started](getting-started.md) | A local server, a client entry, the identity and the first connection |
| [Configuration](configuration.md) | Command options, identity file, plugins and an offline setup |
| [Architecture](architecture.md) | The services in the process and the messages on the wire |
| [GUI host](gui.md) | The display of the satellite: ovos-gui and GUI adapters |
| [Deployment](deployment.md) | A systemd service and Raspberry Pi notes |
| [Troubleshooting](troubleshooting.md) | Error messages and their repairs |
| [Testing](testing.md) | How to run the tests and what CI runs |
