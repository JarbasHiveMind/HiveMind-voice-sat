# Troubleshooting

<!-- agent-hint
covers: the error messages of a satellite that does not start, connect or answer
source: hivemind_voice_satellite/__main__.py, hivemind_voice_satellite/service.py
generated: no
verify: grep -q 'NodeIdentity not set' docs/troubleshooting.md && grep -q 'NodeIdentity not set' hivemind_voice_satellite/__main__.py
see: testing.md
-->

Find the message that you see.

## `ggwave-rx not found`, then `RuntimeError: NodeIdentity not set`

The satellite has no password, and the pairing by sound cannot start. The same applies to `ggwave-cli not found`.
To pair by sound, build the program and copy it, see [Pairing by sound](configuration.md#pairing-by-sound). To connect
without the pairing, store the identity:

```bash
hivemind-client --app voice-sat set-identity --key <access_key> --password <password> --host <server_address>
```

`RuntimeError: NodeIdentity not set` alone means that the access key or the server address is absent. If it comes after
a pairing by sound, the satellite has its own identity file and does not read the identity from the pairing. Store the
password, the access key and the server address with `set-identity`.

## `protocol v3 Noise handshake FAILED`

The password is not the password of this client on the server. The satellite tries again. By default, after 5 failures
in 60 seconds, the server refuses more attempts from that access key until the period ends, and the reason is then
`too many failed handshakes`. Stop the satellite, store the correct password with the
[`set-identity` command](getting-started.md#5-store-the-identity), wait one minute and start the satellite.

If the server logs `client Noise static key contradicts the pinned key`, the password is not the cause. See
[that section](#client-noise-static-key-contradicts-the-pinned-key).

## `HiveMind refused this identity`

The text after the colon gives the reason. For a reason about a Noise key or failed handshakes, see the other sections
on this page. For `invalid api key`, run `hivemind-core list-clients` on the server and compare the access keys. The
table cuts long keys. To copy a key, use `hivemind-core export-clients`, which prints the full keys and passwords.

- The server does not have the key: [add a client](getting-started.md#2-add-a-client). To keep the key and the password
  of the satellite, give them with `--access-key` and `--password`. If you do not give them, stop the satellite, store
  the new key and password with the [`set-identity` command](getting-started.md#5-store-the-identity) and start the
  satellite.
- The satellite has a different key: stop the satellite, store the correct key with the
  [`set-identity` command](getting-started.md#5-store-the-identity) and start the satellite.

After a repair on the server, examine the satellite process. If it exited, start it. The
[systemd service](deployment.md) does that by itself. If it runs, it tries again by itself in a few minutes.

A new installation of the server usually has a new server key. The satellite then does not connect after you add the
client, and its log shows `server Noise static key CHANGED`. Do the steps in
[that section](#server-noise-static-key-changed).

## `client Noise static key contradicts the pinned key`

The server pins the key of the first device that uses an access key. The server logs this message when a different
device, or a device with a new home directory, uses that access key. [Add a new client](getting-started.md#2-add-a-client) for the
device, stop the satellite, store the new key and password with the
[`set-identity` command](getting-started.md#5-store-the-identity) and start the satellite. Or keep the client and clear
the pin on the server:

```bash
hivemind-core reset-noise-pin <node_id>
```

If the satellite process exited after `too many failed handshakes`, wait one minute before you start it.

## `server Noise static key CHANGED`

The satellite pins the server key at the first connection, and it does not connect when the key is different. When you
did not install the server again, another machine can be at that address. After a new installation of the server, stop
the satellite, run this command on it and start it again:

```bash
hivemind-client --app voice-sat forget-server
```

## `CERTIFICATE_VERIFY_FAILED`

The server has a self-signed certificate. Start the satellite with `--selfsigned`. A TLS server needs a `wss://`
address in `--host` or in the identity file.

## `hivemind-core denied 'ovos.utterance.handle'` and an error sound

The warning gives a code in parentheses, then a reason.

With `code=acl_disallowed_type`, the client entry does not permit the command. On the server:

```bash
hivemind-core allow-msg ovos.utterance.handle recognizer_loop:utterance <node_id>
```

With `code=backend_unavailable`, the server cannot reach its OpenVoiceOS message bus. Start the message bus.

Denials of other types, such as `mycroft.volume.get`, do not stop voice commands.

## `no link to HiveMind: messages are dropped until it is back`

The connection to the server is down. The satellite drops each command, plays the error sound and connects again. Make
sure that the server runs and that the network is up.

## A command gets no answer and no error

The server can have a message bus and no OpenVoiceOS behind it. Start OpenVoiceOS with its skills on the server
machine. When OpenVoiceOS runs and no skill or fallback skill matches the command, the satellite plays an error sound.

The error sound is an MP3 file. When the log shows `Can't find player for`, install `mpg123` on the satellite.

## `ImportError: Wake Word ... failed to load`

The configuration names a wake word plugin that is not installed. When the log then shows
`Loading hotword: hey_mycroft with engine:`, the fallback works. When it shows `Failed to load hotword: hey_mycroft`
with no such line after it, no wake word is active. See [Configuration](configuration.md#wake-word). The Vosk plugin
downloads its model on the first start, so give the device network access for that start.

## `TypeError: 'NoneType' object is not callable` at start

The satellite cannot load a microphone plugin. When the satellite stops with this error, install the `linux` or `mac`
extra. With the SoundDevice plugin only, the log shows this error for the ALSA plugin first. The satellite then loads
the SoundDevice plugin and runs.

## A device with no audio hardware

`ovos-microphone-plugin-files` reads WAV files in place of a microphone. Install it, make the folder
`~/file_microphone` before you start the satellite, and select the plugin:

```bash
uv pip install --prerelease=allow ovos-microphone-plugin-files
mkdir -p ~/file_microphone
```

```json
{"listener": {"microphone": {"module": "ovos-microphone-plugin-files"}}}
```

The plugin reads each file that you put in the folder, and then deletes it. It does not change the sample rate, so use
16 kHz WAV files.

## No wake word, no reaction

1. Say the wake word of `listener.wake_word`. The default is "hey mycroft".
2. Make sure that you installed the `linux` or `mac` extra. The base package has no microphone plugin.
3. Record a test and examine the level with `alsamixer`:

```bash
arecord -d 3 -f cd test.wav && aplay test.wav
```

## `STT request to ... failed`

The default STT plugin calls public servers. Make sure that the device has network access, or use an offline plugin.

## No sound

1. Examine the output device with `speaker-test -t wav -c 2`.
2. Examine the log for TTS errors.

## More log detail

Set `{"log_level": "DEBUG"}` in `mycroft.conf`.

---
[← Deployment](deployment.md) · [Home](index.md) · [Next →](testing.md)
