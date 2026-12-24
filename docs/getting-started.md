# Getting Started

## Prerequisites

**Hardware**

- A microphone accessible to the OS (USB, 3.5 mm, or built-in).
- A speaker or headphone output for TTS playback.
- Enough compute to run STT and TTS models locally. A Raspberry Pi 4 (4 GB) is the practical minimum; Pi 5 or any x86 machine is comfortable.

**Software**

- Python 3.11 or later.
- A running [HiveMind-core](https://github.com/JarbasHiveMind/HiveMind-core) instance (the "hive") reachable from this device.

---

## Install

```bash
pip install --pre HiveMind-voice-sat
```

HiveMind-voice-sat is published as pre-releases, so pass `--pre`. Without it, pip
installs the last stable release, 2.0.1, with an older OVOS listener and audio stack
(ovos-dinkum-listener 0.5.0, ovos-audio 1.2.0) that does not match these docs. With
uv, the same install is `uv pip install --prerelease=allow HiveMind-voice-sat`.

**Linux** — adds ALSA and SoundDevice microphone backends:

```bash
pip install --pre "HiveMind-voice-sat[linux]"
```

**macOS:**

```bash
pip install --pre "HiveMind-voice-sat[mac]"
```

Default plugins installed alongside the core package:

| Role | Default plugin |
|------|---------------|
| VAD | `ovos-vad-plugin-silero` |
| Wakeword | `ovos-ww-plugin-vosk` |
| STT | `ovos-stt-plugin-server` |
| TTS | `ovos-tts-plugin-server` |

You can swap any of these — see [Configuration](configuration.md).

---

## Pairing: get an access key from the hive

On the machine running **HiveMind-core**, add a client entry and note the credentials it prints:

```bash
hivemind-core add-client --name my-voice-sat
```

Example output:

```
Access Key : abc123...
Password   : def456...
```

These two values identify this satellite to the hive. Keep them. The server does not store them after display, but you can re-list them with `hivemind-core list-clients`.

---

## First run

Pass the credentials and host directly on the command line:

```bash
hivemind-voice-sat \
  --host <hive-host-or-ip> \
  --key abc123... \
  --password def456... \
  --port 5678
```

Or store the identity once so you do not repeat the flags:

```bash
hivemind-client set-identity \
  --host <hive-host-or-ip> \
  --key abc123... \
  --password def456...

hivemind-voice-sat   # reads ~/.config/hivemind/_identity.json
```

If neither credentials nor an identity file are present, the satellite pairs by sound. It hears the pairing password, plays its access key, and hears the address of the server. The [hivemind-ggwave quickstart](https://github.com/JarbasHiveMind/hivemind-ggwave#quickstart) has the steps for the server.

This pairing needs two programs on the satellite: `ggwave-rx` hears the sound, and `ggwave-cli` plays it. The server needs both programs too. Do these steps on each of the two machines.

[Build both programs from the source of ggwave](https://github.com/ggerganov/ggwave#building), because its Python package does not contain them. In the build steps, use `cmake .. -DBUILD_SHARED_LIBS=OFF` instead of `cmake ..`. Then copy both programs from `build/bin` to `~/.local/bin`. If you use another directory, add it to the `PATH`.

You can then delete the build directory. Without the `-DBUILD_SHARED_LIBS=OFF` option, you must keep it: the copied programs do not start without it, and the satellite waits with no error.

If a program is missing, the output shows `ggwave-rx not found` or `ggwave-cli not found`, and the satellite stops with `NodeIdentity not set`. Build and copy the program, or give the credentials as shown above.

---

## Verify it works

1. Watch the log output. A successful connection prints:

   ```
   HiveMind Voice Satellite alive.
   HiveMind Voice Satellite is ready.
   ```

2. Say your wakeword (default: *Hey Mycroft*). You should hear a chime.
3. Ask a question: *"What time is it?"* The hive processes the utterance and the satellite speaks the response.

If you see connection errors, consult [Troubleshooting](troubleshooting.md).

---

## Next steps

- Swap STT/TTS/wakeword plugins: [Configuration](configuration.md)
- Run as a system service: [Deployment](deployment.md)
- Understand the data flow: [Architecture](architecture.md)

---
[Home](index.md) · [Configuration →](configuration.md)
