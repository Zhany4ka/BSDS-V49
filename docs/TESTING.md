# Testing

The test-suite exercises the pure-Python parts of the server with the
standard library `unittest` runner. It does not need a game client, a
database, CSV assets or a listening socket.

## Requirements

- Python 3.10 or newer (the suite is checked on Python 3.10, 3.12 and 3.14)
- No third-party packages

## Running the suite

From the repository root:

```powershell
python -m unittest discover -s tests -t . -v
```

Run one module while working on a component:

```powershell
python -m unittest tests.test_bytestream_vint -v
```

The same commands are executed in CI on Linux and Windows.

## What is covered

| Area | Examples |
| --- | --- |
| Wire format | integer reads/writes, bit-packed booleans, strings, byte arrays, compressed strings, VInt/VLong round trips and limits |
| Checksums | `ChecksumEncoder` accumulation, enable/disable snapshot, comparisons against a 32-bit reference model |
| Crypto | `Nonce` derivation and increments, a simulated client/server handshake, regular packet encryption/decryption |
| Protocol metadata | 7-byte message header, message factory registry, command registry, direction checks |
| Game logic | `Player` default state, client/default data isolation, command payload codecs |
| Data loaders | CSV helpers and asset loaders against small temporary fixture files |
| Networking | connection framing, timeout/cleanup paths and accept-loop behaviour using fake sockets |

## What is not covered

There is no automated end-to-end test against a real Brawl Stars client:
the client binaries are not part of this repository and are not
redistributed here. Network tests replace sockets with in-memory fakes and
therefore do not prove behaviour under real latency or malformed client
traffic beyond the cases listed above.

`Classes/TweetnaclCrypto/setup.py` is a legacy C-extension build script
that is not used by the pure-Python server; it is excluded from the import
smoke test because it imports the removed `distutils` module.

## Conventions

- Tests import server modules through the repository root on `sys.path`
  (`tests/support.py` takes care of this).
- Temporary files live in `tempfile.TemporaryDirectory()`; no fixtures are
  written into the repository.
- No test opens an external network connection or embeds a private address.
- Assertions use protocol-level values (bytes, field dictionaries) rather
  than object identity where possible.
