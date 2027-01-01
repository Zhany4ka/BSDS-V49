# BSDS-V49

A Python emulator for the Brawl Stars v49 server protocol. This is a fork of
the original [BSDS](https://github.com/CrazorTheCat) with fewer features, meant
for development and local testing. Do not use it for production or to host
games for other people.

Discord link: https://discord.gg/mt4dUxXryh

> **Development server:** the server has no account authentication or
> anti-cheat. By default it only listens on `127.0.0.1` (this computer). Only
> bind it to another interface (`--host 0.0.0.0`) on a trusted local network,
> and never expose it to the public internet. See [docs/SECURITY.md](docs/SECURITY.md).

## Requirements

- Python 3.10 or newer (the unit tests are checked on Python 3.10, 3.12 and 3.14)
- No third-party Python packages
- A patched game client (optional, for actually playing)

## Quick start

```powershell
python Core.py
```

The server listens on `127.0.0.1:9339`. To let another device on your trusted
local network connect, bind an interface explicitly:

```powershell
python Core.py --host 0.0.0.0
```

The server logs a warning whenever it binds a non-loopback interface.

### Command-line options

| Option | Meaning |
| --- | --- |
| `--host HOST` | Interface to bind; default `127.0.0.1` |
| `--port PORT` | TCP port; default `9339` |
| `--idle-timeout SECONDS` | Close a connection after this much silence |
| `--no-print` | Disable decoded packet field dumps |
| `--log-level LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL` |
| `--version` | Print the server version |

Defaults live in [Configuration.py](Configuration.py); see
[docs/CONFIGURATION.md](docs/CONFIGURATION.md) for validation rules and details.

## Connecting a client

### iOS client

1. Download the client and extract it: https://www.mediafire.com/file/gam7nfj9j0w0qo4/BSDSV49.ipa/file
2. Go to `Payload/Brawl Stars.app/` in your file manager and open a terminal there.
3. Locate `ipPatcher.py`, open it in a text editor and find the `patched_ip` variable on its first line.
4. Set it to the IPv4 address of the machine running the server (`127.0.0.1` when the client is on that same machine).
5. With the client directory as the working directory, run `python ipPatcher.py`.
6. Save the changes and compile the app back to IPA format.
7. Install the client using your favourite app installer and start it.

### Android client

1. Download the APK: https://www.mediafire.com/file/lfzi7ofnqgvppa0/project-bsds-v49.apk/file
2. Download an APK editor of your choice.
3. Decompile the APK and open `lib/armeabi-v7a/libkagenay.c.so` in a text editor.
4. Edit the `redirectHost` value and set it to the IPv4 address of the machine running the server. Use `127.0.0.1` when the client and server run on the same device.
5. To find the server machine's local IPv4 address on Windows, open a command prompt, run `ipconfig` and use the IPv4 address of the active network adapter. Only share it with devices you trust.
6. Compile the APK with the changes, install it and start it.

### Optional steps (Android)

- Change `redirectPort` if you want a different port. The server port must match (`python Core.py --port PORT`).
- Set `hideBSDSSettings` to `true` if you do not want the BSDS settings in the client.

## Project layout

| Path | Purpose |
| --- | --- |
| `Core.py` | Entry point: parse options, configure logging, accept connections |
| `Configuration.py` | Validated server settings |
| `Classes/ByteStream.py`, `Classes/ChecksumEncoder.py`, `Classes/CPPDefs.py` | Wire format and packet checksum primitives |
| `Classes/Crypto.py` | Client/server handshake and payload encryption |
| `Classes/Connection.py`, `Classes/ServerConnection.py`, `Classes/ClientsManager.py` | TCP server, per-client threads, player registry |
| `Classes/Messaging.py`, `Classes/MessageManager.py`, `Classes/Logic/` | Message framing, dispatch, message and command registries |
| `Classes/Packets/` | Client-to-server and server-to-client message classes |
| `Classes/Instances/` | Player profile state and default tables |
| `Classes/Files/` | CSV asset loaders and shared reader |
| `Classes/TweetnaclCrypto/` | Pure-Python TweetNaCl used by the handshake |
| `tests/` | `unittest` suite for the pure-Python components |
| `docs/` | Architecture, protocol, configuration and troubleshooting notes |

## Testing

From the repository root:

```powershell
python -m unittest discover -s tests -t . -v
```

or:

```powershell
python scripts/run_tests.py
```

The suite does not need a game client, CSV assets or a network connection.
See [docs/TESTING.md](docs/TESTING.md) for what is and is not covered.

## Assets

The CSV asset tables (`Classes/Files/assets/csv_logic/*.csv`) are not shipped
with this repository. The loaders in `Classes/Files/Classes/` read them from
that folder by default and accept an `assets_dir` argument so a different
location can be used. The game itself is driven by the packet encoders under
`Classes/Packets/` and does not require the CSV loaders to be present.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Protocol and wire format](docs/PROTOCOL.md)
- [Configuration](docs/CONFIGURATION.md)
- [Testing](docs/TESTING.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Security notes](docs/SECURITY.md)
- [Development guide](docs/DEVELOPMENT.md)

## Credits

- [kagenay](https://github.com/kagenay) — Android client
- [S.B#0056](https://github.com/HaccerCat) — help with crypto and client
- [Vitalik](https://github.com/VitalikObject) — crypto from [OldBrawl](https://github.com/VitalikObject/OldBrawl)
- [Crazor](https://github.com/CrazorTheCat) — original BSDS
