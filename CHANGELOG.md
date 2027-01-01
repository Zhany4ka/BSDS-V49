# Changelog

This file summarises the maintenance changes made on top of the original
BSDS-V49 fork. It is grouped by area rather than by individual commit.

## Wire format and checksums

- Correct 32-bit masking in `CPPDefs` rotate helpers and in every
  `ChecksumEncoder` accumulator; checksums no longer grow beyond 32 bits.
- `ChecksumEncoder.writeBytes` now mixes in the byte-array marker and length;
  string checksums use UTF-8 byte lengths and distinguish null from empty;
  `equals()` compares effective checksums; `resetCheckSum()` clears both the
  live value and the disabled-state snapshot.
- `ChecksumEncoder.writeLongLong` accepts packed integers and `LogicLong`
  objects. `LogicLong` no longer uses `@overload` stubs that broke static
  getters; constructors, packing and signed helpers work.
- `readVInt` returns signed values, decodes through a single loop and rejects
  overlong encodings; `writeVInt` emits canonical minimal encodings and rejects
  out-of-range values; VInt/VLong size helpers have correct boundaries.
- `readStringReference` returns the complete reference (not one byte);
  `readBytesWithoutLength` exists; `writeBytes` validates its length argument;
  `writeHexa` validates decoded length; `writeStringReference(None)` works.
- Strings return text (`str`) on invalid data; a `-1` length is treated as
  null without a warning; compressed strings handle >1000-byte payloads and
  track their offsets; null compressed markers are quiet.
- Truncated reads raise `StreamUnderflowError` with offset information.
- `ByteStream` uses a mutable `bytearray` payload. Measured on Python 3.14.6:
  4000 `writeInt` calls dropped from 0.68 s to 0.006 s and 4000 `writeBoolean`
  calls from 2.25 s to 0.006 s in a local benchmark.
- `ByteStreamHelper` logic-long, list and compressed helpers were repaired.

## Crypto

- `Crypto.decryptClient` strips the 32-byte secretbox padding/authenticator
  prefix from regular packets, so decrypted payloads reach the message parser
  intact.
- Malformed or tampered handshakes/packets and encryption before a completed
  handshake raise `CryptoError` instead of producing garbage.
- `Nonce` validates key and nonce lengths, wraps increments modulo 2^192, and
  keeps its deterministic BLAKE2b derivation.
- The pure-Python TweetNaCl `Int.__int__` implementation returns a plain
  `int`, removing the Python 3.14 deprecation warning.

## Runtime, configuration and logging

- The server binds `127.0.0.1` by default and warns when a non-loopback
  interface is requested. New CLI flags: `--host`, `--port`, `--idle-timeout`,
  `--no-print`, `--log-level`, `--version`.
- `Configuration.validate_settings()` rejects unknown keys and invalid types
  and normalises values. Defaults now include host, port, idle timeout and log
  level.
- `ServerConnection` calls `listen()` once, logs lifecycle events, logs with
  the `bsds.server` logger and closes the listening socket when the accept loop
  ends or when `bind()`/`listen()` itself fails.
- `Connection` reassembles fragmented headers/payloads, treats EOF as a
  disconnect, enforces the configured socket timeout, logs errors and always
  removes the player and closes the socket in one cleanup path, including when
  crypto initialization fails.
- `ClientsManager` is protected by an `RLock`; `GetAll()` returns a snapshot.
- `MessageManager`, `Messaging`, the message factory and command manager use
  the stdlib logging facade instead of printing tracebacks or lifecycle noise.

## Player and messages

- `Player` copies all mutable defaults per instance (IDs, skins, brawlers,
  pins, thumbnails); new accounts use `secrets` for non-zero ids and a
  40-character token. Default tables live in one module and are shared by the
  player and the purchase-offer command.
- Command avatar-name payloads include the server command id; unknown/unusable
  commands no longer abort later commands in a turn; the purchase-offer
  command accepts the crypto context used by the turn executor.
- Fixed decoder bugs: duplicate `DeviceVerifierResponse` key, `LoginOk`
  optional flag field names, `GetPlayerProfileMessage` integer iteration,
  `LogicBattlePlayerMap` stream argument, `LobbyInfoMessage` decoded fields,
  `AvailableServerCommandMessage` offset tracking and unsupported-command
  error. Removed an unconditional battle payload hex dump.
- The Brawl TV channel list message is a working, registered `PiranhaMessage`.

## Assets

- Added `Classes/Files/CsvTable.py` with module-relative paths, UTF-8 BOM
  handling, header skipping and stable row ids. Cards, characters, locations,
  pins, thumbnails, regions and skins loaders use it, accept an `assets_dir`
  override, handle short rows and no longer print debug output. Skin lookups
  were rewritten (the old nested-reader implementation was broken).

## Tests and documentation

- Added a stdlib `unittest` suite covering streams, checksums, crypto
  handshake/session (with a simulated client), registries, messages, player
  state, CSV loaders, networking (fake sockets and a real socketpair),
  configuration, CLI, logging and the full encrypted connection flow. The
  compile check covers every Python source in the repository, not only
  `Classes/`.
- Added `scripts/run_tests.py`, architecture/protocol/configuration/testing/
  troubleshooting/security/development docs, and refreshed the README.
- Replaced a hardcoded LAN address in the README with instructions; hygiene
  tests now reject private IPv4 addresses, local absolute paths and
  secret-like assignments in repository text files and check relative
  documentation links.
