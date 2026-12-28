# Run the tests

<!-- agent-hint
covers: how to run the tests, what they replace and what CI runs
source: tests/, pyproject.toml, .github/workflows/
generated: no
verify: test -f tests/test_smoke.py && test -f tests/e2e/test_satellite_hivemind_e2e.py && grep -q "ignore=tests/e2e" .github/workflows/build_tests.yml
see: index.md
-->

This page is for contributors.

```bash
git clone https://github.com/JarbasHiveMind/HiveMind-voice-sat
cd HiveMind-voice-sat
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow -e '.[e2e]'
pytest tests/
```

| Path | What it examines |
| :--- | :--- |
| `tests/test_smoke.py` | Packaging, version and the command entry point |
| `tests/test_identity_app_name.py` | The identity name and the command in the missing identity error |
| `tests/test_first_start_after_pairing.py` | The first start after a pairing by sound connects |
| `tests/test_ggwave_minimum.py` | The `hivemind-ggwave` requirement refuses the releases that send the access key to a public web service |
| `tests/test_link_outage.py` | An outage does not stop the listener. After a refusal, the process ends only when the client stopped. |
| `tests/test_exit_on_unrecoverable.py` | A listener failure ends the process |
| `tests/test_launcher_configuration_bind.py` | Configuration patches stay on the device |
| `tests/test_audio_namespace_bridge.py` | The server `speak` reaches the `ovos-audio` listener |
| `tests/test_gui_host.py` | The GUI host. The cases that need ovos-gui skip without the `gui` extra. |
| `tests/e2e/test_refused_satellite.py` | A refused satellite against a real `hivemind-core`, with the installed client and with a client that tries again |
| `tests/e2e/` | The satellite against a real `hivemind-core` over a local WebSocket |

The end-to-end tests use [hivescope](https://github.com/JarbasHiveMind/hivescope). They replace the microphone, VAD,
STT and TTS with test objects. No audio device is opened.

| CI workflow | What runs |
| :--- | :--- |
| `build_tests.yml` | `tests/` without `tests/e2e`, Python 3.11 to 3.13 |
| `e2e_tests.yml` | `tests/e2e/` |
| `coverage.yml` | `tests/` with coverage, Python 3.11 |

---
[← Troubleshooting](troubleshooting.md) · [Home](index.md)
