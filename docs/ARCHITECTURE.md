# Architecture

BSDS-V49 is a small multi-threaded TCP server. Each accepted client gets one
thread and one player profile; packets are decoded into dictionaries, handled
by message classes and answered with encoded messages.

## Startup

1. `Core.main()` parses command-line flags with `Classes.CommandLine`.
2. `Configuration.validate_settings()` merges them with the defaults in
   [Configuration.py](../Configuration.py) and validates every value. The
   resulting dictionary is stored in `Configuration.settings`.
3. `Classes.ServerLog.configure()` sets the `bsds` logger level and format.
4. `ServerConnection((host, port))` binds the socket, calls `listen()` once
   and enters the accept loop. Binding a non-loopback interface logs a
   warning first.
5. Every accepted socket becomes a `Connection` thread
   (`daemon=True`). The listening socket is closed when the accept loop ends
   or when the process receives Ctrl+C.

## Connection thread

`Classes/Connection.py` owns the network loop for one client:

1. Set the socket timeout from `IdleTimeoutSeconds`.
2. Read exactly 7 header bytes (`Messaging.HEADER_SIZE`).
3. Read exactly the payload length declared in the header.
4. Pass the payload through `Crypto.decryptClient(packet_id, payload)`.
5. Hand the plaintext to `MessageManager.receiveMessage(...)`.
6. Repeat until EOF, a timeout, a malformed encrypted packet or an
   unrecoverable error. `Connection.close()` then removes the player from
   `ClientsManager` (only if the registered socket is this connection) and
   closes the socket.

A truncated header or payload is treated as a disconnect, not as an empty
packet. `StreamUnderflowError` from a decoder is handled by the message
dispatcher's error boundary.

## Message flow

`Classes/MessageManager.py` is the dispatch boundary:

- `LogicLaserMessageFactory.createMessageByType(id, payload)` returns a
  message object, or `None` for ids whose class is only a string placeholder
  in the registry.
- Messages with `isServerToClient() == True` are server-to-client classes;
  receiving one here calls `encode()` (used only by debugging/tools).
- Client-to-server messages call `decode()`, store the resulting fields in
  `message.fields`, then call
  `execute(calling_instance, fields, cryptoInit)`.
- After every packet with id greater than 10100 (even if its class is only a
  placeholder or the id is unknown), a `LobbyInfoMessage` (23457) is sent to
  update the client's lobby display.

`Classes/Messaging.py` builds the outgoing frame. `sendMessage()` creates the
message, calls `encode(fields[, player])`, encrypts the payload with
`Crypto.encryptServer()`, writes the 7-byte header and calls
`socket.send()`. Send failures are logged and reported as `False`.

Message classes live under `Classes/Packets/`:

- `PiranhaMessage` extends `ByteStream` and stores `messageBuffer` plus a
  `fields` dictionary.
- Client messages implement `decode()` (no arguments, returns a dict) and
  `execute(message, calling_instance, fields, cryptoInit)`.
- Server messages implement `encode(fields[, player])` and return their own
  payload through the inherited `ByteStream` buffer.
- Every class reports its numeric id and version via `getMessageType()` and
  `getMessageVersion()`.

## Crypto handshake

`Classes/Crypto.py` implements the v49 handshake with TweetNaCl primitives:

1. `ClientHello` (10100) and server `ServerHello` (20100) are plaintext.
2. The client's `LoginMessage` (10101) starts with its 32-byte X25519 public
   key, followed by a secretbox payload. The server derives its key pair,
   computes the precomputed box key and opens the login with a BLAKE2b nonce
   over `clientKey || serverPublicKey`.
3. The login plaintext is `24-byte prefix || 24-byte nonce || payload`. The
   extracted nonce seeds the server-to-client direction.
4. `LoginOk` (20104) is encrypted with a nonce derived from that nonce plus
   both public keys. Its plaintext carries the server-to-client nonce, the
   32-byte shared key and the actual message.
5. Regular packets use XSalsa20-Poly1305 with the shared key. Each direction
   increments its nonce by two for every packet.

`docs/PROTOCOL.md` describes the layout in more detail. Tests in
`tests/test_crypto_session.py` run the whole exchange against a simulated
client implemented with the same primitives.

## Commands

Client turns (`EndClientTurnMessage`, 14102) contain a count followed by
command payloads. `LogicCommandManager.commandsList` maps command ids to
classes or string placeholders:

- Implemented commands subclass `LogicCommand` or `LogicServerCommand` and
  implement `decode(calling_instance)`, optional `encode(fields)` and
  `execute(calling_instance, fields, cryptoInit)`.
- Commands without a class are skipped; commands without `execute` are
  ignored without aborting later commands in the same turn.
- Available server commands (24111) are the reverse path:
  `AvailableServerCommandMessage.encode` writes the command id and delegates
  the rest to the command's `encode`.

## Player state and registry

`Classes/Instances/Classes/Player.py` creates one profile per `Connection`.
Mutable defaults come from `Classes/Instances/PlayerDefaults.py` and are
copied in `__init__`, so separate connections cannot affect each other.
New accounts use `secrets` for ids and the 40-character session token.

`Classes/ClientsManager.py` maps the low player id to the socket. It is
protected by an `RLock` and `GetAll()` returns a snapshot, because connection
threads add and remove entries concurrently. `GetCount()` feeds
`LobbyInfoMessage`.

## Wire format and checksums

`Classes/ByteStream.py` is the shared reader/writer for all packet fields.
`Classes/ChecksumEncoder.py` implements the 32-bit checksum mixed into
writes; `Classes/CPPDefs.py` supplies width-correct rotate helpers. The
stream stores a mutable `bytearray` so appends are amortised O(1). Truncated
reads raise `Classes.Errors.StreamUnderflowError` with offset details.

`Classes/ByteStreamHelper.py` adds composite values (data references, int
lists, logic-long lists, compressed strings).

## Asset tables

`Classes/Files/CsvTable.py` reads the two-header supercell CSV layout, skips
rows without a name and yields `(index, row)` pairs; the index is the logical
table id. Loaders under `Classes/Files/Classes/` accept an `assets_dir`
argument. The CSV assets themselves are not part of this repository.

## Out of scope

- No persistent database: player state is in memory for one connection.
- No authentication, anti-cheat, matchmaking or battle simulation.
- Only the messages registered as classes are handled; the rest are skipped.
