# Run the satellite as a service

<!-- agent-hint
covers: how to start hivemind-voice-sat at boot, and Raspberry Pi notes
source: hivemind_voice_satellite/__main__.py, pyproject.toml
generated: no
verify: grep -q 'hivemind-voice-sat = "hivemind_voice_satellite.__main__:connect"' pyproject.toml && grep -q 'ExecStart=.*/hivemind-voice-sat' docs/deployment.md
see: troubleshooting.md
-->

This page starts the satellite at boot.

## systemd user service

Store the identity as the same user first. Do not put the password in the unit file. Create
`~/.config/systemd/user/hivemind-voice-sat.service` and change the path to your virtual environment. For a server with
a self-signed certificate, add `--selfsigned` to `ExecStart`.

```ini
[Unit]
Description=HiveMind voice satellite
After=sound.target

[Service]
ExecStart=%h/voice-sat/.venv/bin/hivemind-voice-sat
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
```

```bash
systemctl --user enable hivemind-voice-sat
systemctl --user start hivemind-voice-sat
loginctl enable-linger "$USER"
journalctl --user -u hivemind-voice-sat -f
```

`enable-linger` starts user services at boot.

## Raspberry Pi

Python 3.11 or later is necessary. When the system Python is older, `uv venv --python 3.11` gets one. The default
plugins do STT and TTS on public servers. Local STT and TTS models use more CPU and memory.

`arecord -l` lists input devices and `aplay -l` lists output devices. The user that runs the satellite must have access
to the sound devices, usually through the `audio` group. To select a microphone, see
[Configuration](configuration.md). To make card 1 the ALSA default for output and input, create `~/.asoundrc`. When the
microphone is on another card, set its `device` in [Configuration](configuration.md):

```
pcm.!default { type hw; card 1; }
ctl.!default { type hw; card 1; }
```

---
[← GUI host](gui.md) · [Home](index.md) · [Next →](troubleshooting.md)
