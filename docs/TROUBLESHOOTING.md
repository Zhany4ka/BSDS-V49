# Troubleshooting

## The server exits immediately

- `cannot listen on 127.0.0.1:9339: [WinError 10048] ...` or
  `Address already in use`: another process uses the port. Pick another one:
  `python Core.py --port 9444`, and change the client's `redirectPort` to match.
- `Address already in use` when another copy of this server is running: stop
  the other copy first.
- A Python `ModuleNotFoundError` naming a `Classes...` module usually means
  `Core.py` was started from the wrong working directory. Run it from the
  repository root.

## A client on another device cannot connect

The server binds `127.0.0.1` by default, so only the same machine can connect.
On a trusted local network start it with an explicit interface:

```powershell
python Core.py --host 0.0.0.0
```

Then check, in order:

1. The server log contains a warning about the non-loopback interface and a
   `listening for new connections` line.
2. The client's `redirectHost` points at the server machine's local network
   address and `redirectPort` matches the server port.
3. The operating-system firewall allows the chosen port on the private
   network profile.
4. Both devices are on the same network. Do not port-forward the server to the
   internet.

A client running on the same machine as the server can keep `127.0.0.1` as
long as the client also targets the loopback address.

## A connection is closed after a few seconds

`IdleTimeoutSeconds` defaults to 7 seconds. A client that does not send a
complete message within that time is disconnected. Increase it if needed:

```powershell
python Core.py --idle-timeout 30
```

The connection log reports a timeout separately from a normal disconnect.

## A packet is rejected: `rejected packet ... failed secretbox authentication`

The payload could not be decrypted with the current session key. Typical
causes are a modified or corrupted client, a client and server that disagree
about the protocol version, or an interrupted handshake. Restart both sides
and make sure the client matches BSDS v49. The server logs the packet id and
peer address at `WARNING` and closes the connection.

## CSV loaders raise `FileNotFoundError`

The asset tables are not shipped in this repository. By default they are
looked up under `Classes/Files/assets/csv_logic/`. Either place the CSV files
there or call the loader with a directory of your own, for example
`Cards.getStarpowersID(assets_dir)`.

## The tests are slow

`tests/test_crypto_session.py`, `tests/test_crypto_errors.py` and the related
handshake tests use the pure-Python TweetNaCl implementation, so the full
suite can take about a minute. Running a single non-crypto module is fast:

```powershell
python -m unittest tests.test_bytestream_vint -v
```

## `Classes/TweetnaclCrypto/setup.py` is not importable

That file is a legacy build script for a C extension and imports `distutils`,
which was removed in Python 3.12. The server does not use the C extension and
the import smoke test excludes that file. The pure-Python implementation in
`Classes/TweetnaclCrypto/tweetnacl.py` is what the crypto module imports.

## Stopping the server

Press Ctrl+C in the terminal. The accept loop closes the listening socket; the
process exits. Active client threads are daemon threads and are stopped with
the process. Player state lives only in memory, so stopping the server loses
it.
