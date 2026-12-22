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
After=network-online.target sound.target

[Service]
ExecStart=%h/.venv/bin/hivemind-voice-sat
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

Raspberry Pi OS needs Python 3.11 or later. With the default server plugins for STT and TTS, a small board is enough for
the speech services. Local STT and TTS models need a faster board.

`arecord -l` lists input devices and `aplay -l` lists output devices. The user that runs the satellite must have access
to the sound devices, usually through the `audio` group. To select a microphone, see
[Configuration](configuration.md). To make card 1 the ALSA default output, create `~/.asoundrc`:

```
pcm.!default { type hw; card 1; }
ctl.!default { type hw; card 1; }
```

---
[← GUI host](gui.md) · [Home](index.md) · [Next →](troubleshooting.md)
