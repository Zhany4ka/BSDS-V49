# Protocol and wire format

This document describes what the server in this repository actually reads and
writes. It is a description of the implementation, not an official Supercell
specification.

## Framing

Every TCP message after the connection is established is:

```
offset  size  field
0       2     message type   (unsigned, big-endian)
2       3     payload length (unsigned, big-endian, 0..0xFFFFFF)
5       2     message version (unsigned, big-endian)
7       n     payload
```

The header is always plaintext. `Classes/Messaging.py` writes the first two
fields and the version; `readHeader()` returns `[messageType, payloadLength]`
and requires at least 7 bytes. The payload is encrypted or plaintext depending
on its message type (see below).

`PiranhaMessage.isServerToClient()` classifies ids in `20000..29999` and
`40000` as server-to-client; ids in `10000..19999`, `30000` and everything
else are treated as client-to-server (unknown ids are never executed because
the factory returns `None`). Command ids use a separate map: `200..499` are
server commands, `500+` are client commands.

## Primitive types

All multi-byte integers are big-endian unless stated otherwise.

| Method | Width | Notes |
| --- | --- | --- |
| `writeByte` / `readByte` | 1 | `readByte` returns 0..255 |
| `writeInt8` / `readInt8` | 1 | signed range checked by the checksum writer; reads are unsigned |
| `writeShort`, `writeInt16` / `readShort`, `readInt16` | 2 | reads return 0..65535 |
| `writeInt24` / `readInt24` | 3 | reads return 0..16777215 |
| `writeInt` / `readInt` | 4 | reads return 0..0xFFFFFFFF |
| `writeIntLittleEndian` / `readIntLittleEndian` | 4 | little-endian variant |
| `writeLong(high, low)` / `readLong` | 8 | two 32-bit integers, high first; `readLong` returns `[high, low]` |
| `writeLongLong(value)` / `readLongLong` | 8 | packed signed 64-bit; `writeLongLong` accepts an int or a `LogicLong` |
| `writeBoolean` / `readBoolean` | 1 bit | booleans are packed least-significant bit first; any other write resets the bit offset |

### Strings

`writeString(value)` and `writeStringReference(value)` both emit a 4-byte
signed length followed by UTF-8 bytes:

- `None` is written as length `-1` and reads back as `""`.
- The empty string is written as length `0`.
- The writer refuses strings of 900001 bytes or more and writes `-1` instead.
- The reader returns `""` for a `-1` length or a length above its `max`
  argument (default 900000) and logs a warning.
- A declared length that runs past the end of the payload raises
  `StreamUnderflowError` instead of returning a partial string.

`writeStringReference` in this codebase has the same wire layout as
`writeString`; it exists because command payloads name the field differently.

### Byte arrays

`writeBytes(value, length=None)` emits a 4-byte signed length followed by the
raw bytes. `None` is written as the `-1` null marker. When `length` is given it
must equal `len(value)` (the method raises `ValueError` before modifying the
stream otherwise). `readBytes(length, max=1000)` reads a raw buffer of an
already-known length; `readBytesWithoutLength()` reads the 4-byte prefix first
and treats `-1` as empty.

`writeCompressedString(data)` / `readCompressedString()` use zlib:

```
int32   compressed length + 4      (includes the second length field)
int32   uncompressed length, little-endian
bytes   zlib stream
```

### VInt (variable-length integer)

`writeVInt(value)` encodes a signed 32-bit value in one to five bytes:

- The first byte holds six payload bits (bits 0..5). Bit `0x40` marks a
  negative value; bit `0x80` marks a following byte.
- Every following byte holds seven payload bits and uses bit `0x80` as its
  continuation flag.
- Negative values are sign-extended from the bytes actually consumed.
- Five-byte negative values carry 31 payload bits; bit 31 is implied by the
  negative marker.

Canonical byte widths are:

| Bytes | Signed range |
| --- | --- |
| 1 | -64 .. 63 |
| 2 | -8192 .. 8191 |
| 3 | -1048576 .. 1048575 |
| 4 | -134217728 .. 134217727 |
| 5 | -2^31 .. 2^31-1 |

`writeVInt` emits the shortest encoding and raises `ValueError` outside the
32-bit range. `readVInt` returns signed Python integers, rejects encodings
longer than five bytes and raises `StreamUnderflowError` for truncated data.

`writeVLong(high, low)` writes two VInts (high, then low); `readVLong()`
returns `[high, low]`. `getVLongSizeInBytes` describes a single 64-bit varint
layout for size calculations; it is not used by the two-VInt stream methods.

### Composite values

- **Data reference**: `writeDataReference(high, low)` writes a VInt `high` and,
  only when `high != 0`, a VInt `low`. A zero high half is a null reference and
  reads as `None`; otherwise `readDataReference()` returns `[high, low]`.
- **Int list**: VInt count followed by that many VInts. Negative counts are
  rejected.
- **Logic-long list**: VInt count followed by pairs of VInts (high, low).
- **Logic long**: two 32-bit big-endian integers, high then low.

## Checksums

`ChecksumEncoder` maintains an unsigned 32-bit accumulator. `CPPDefs` rotates
are masked to their native width, so the value never grows beyond 32 bits.
`writeX` methods update the accumulator as follows (all additions are modulo
2^32; `R(x)` is a 32-bit rotate right by 31, equivalent to rotate left by 1):

| Method | Update |
| --- | --- |
| `writeBoolean(v)` | `R(c) + (13 if v else 7)` |
| `writeByte(v)` | `R(c) + v + 11` |
| `writeBytes(value, n)` | `R(c) + (n + 38 if value is not None else 37)` |
| `writeInt8(v)` | `R(c) + v + 11` |
| `writeInt16(v)` | `R(c) + v + 19` |
| `writeInt24(v)` | `R(c) + (v & 0xFFFFFF) + 21` |
| `writeInt(v)` | `R(c) + v + 9` |
| `writeShort(v)` | `R(c) + v + 19` |
| `writeString(v)` | `R(c) + (utf8len(v) + 28 if v is not None else 27)` |
| `writeStringReference(v)` | `R(c) + utf8len(v) + 38` |
| `writeVInt(v)` | `R(c) + v + 33` |
| `writeVLong(h, l)` | `l + R(h + R(c) + 65) + 88` |
| `writeLongLong(v)` | `l + R(h + R(c) + 67) + 91` |

`writeIntLittleEndian` and `writeLong(high, low)` write bytes without updating
the checksum. `enableCheckSum(False)` saves the current value as a snapshot;
while disabled, `getCheckSum()` returns that snapshot and `enableCheckSum(True)`
restores it. `equals()` compares the effective values. `resetCheckSum()` clears
both the live value and the snapshot.

The checksum is an integrity/consistency value for the client, not a
cryptographic MAC.

## Encryption

Packet ids `10100` (ClientHello), `20100` (ServerHello) and `20103`
(LoginFailed) are plaintext. Other packets use NaCl
XSalsa20-Poly1305 secretbox with the key layout below.

Handshake:

1. `ClientHello` may be any plaintext payload.
2. `LoginMessage` (10101) starts with a 32-byte X25519 client public key. The
   server derives its own public key from the fixed private key, computes the
   box key with `crypto_box_beforenm`, and opens the remaining bytes with a
   24-byte BLAKE2b nonce over `clientKey || serverPublicKey`.
3. The login plaintext must be at least 48 bytes:
   `24 bytes padding/prefix || 24-byte server-to-client nonce || payload`.
   The payload is returned to the message dispatcher.
4. `LoginOk` (20104) is encrypted with the secretbox key from step 2 and a
   nonce derived from `server-to-client nonce || clientKey || serverPublicKey`.
   Its plaintext is
   `24-byte client-to-server nonce || 32-byte shared key || payload`.
5. Regular client packets are opened with the shared key. The server
   increments its receive nonce by 2 before opening each packet.
6. Regular server packets are sealed with the shared key after the server
   increments its send nonce by 2. The initial send nonce is the one sent in
   `LoginOk`.

The secretbox functions in `Classes/TweetnaclCrypto/tweetnacl.py` expect a
32-byte zero prefix on open; the server strips it and returns only the
plaintext. Authentication failures raise `CryptoError`; malformed handshakes
and encryption before a completed handshake are rejected the same way. Nonces
are 24 bytes and wrap modulo 2^192 when incremented.

## Initial message exchange

A successful login sends three server messages:

1. `LoginOkMessage` (20104)
2. `OwnHomeDataMessage` (24101)
3. `MyAllianceMessage` (24399)

A `ClientHello` receives `ServerHelloMessage` (20100). `KeepAliveMessage`
(10108) receives `KeepAliveServerMessage` (20108). `GoHomeMessage` (14101) and
`GoHomeFromOfflinePractiseMessage` (14109) receive new home data (24101).
`EndClientTurnMessage` (14102) contains a tick, a checksum and a list of
commands. Message ids in the 10000..19999 range are client-to-server;
server-to-client ids start at 20000.

## Message registry

`LogicLaserMessageFactory.messagesList` maps hundreds of numeric ids to
message classes or to string placeholders. Only classes have encode/decode
logic; placeholder ids are skipped (the factory logs this at debug level). The
same applies to `LogicCommandManager.commandsList`. Tests in
`tests/test_messagefactory.py` and `tests/test_commandmanager.py` keep the
registries, class ids and class names consistent.
