import zlib

from Classes.ByteStreamHelper import ByteStreamHelper
from Classes.ChecksumEncoder import ChecksumEncoder
from Classes.Logic.LogicStringUtil import LogicStringUtil
from Classes.Debugger import Debugger
from Classes.Errors import StreamUnderflowError
from Classes.Logic.LogicLong import LogicLong


class ByteStream(ChecksumEncoder):
    def __init__(self, messageBuffer, unknown=0):
        super().__init__()
        # A mutable buffer keeps appends amortised O(1).  The previous
        # bytes-backed implementation copied the entire payload for every
        # write (list(payload) + bytes(list)), which is quadratic for the
        # large home-data messages.
        self.messagePayload = bytearray(messageBuffer or b"")
        self.bitoffset = 0
        self.offset = 0
        self.length = len(self.messagePayload)

    def clear(self, length=0):
        """Drop all payload bytes and reset read/write state.

        ``length`` is accepted for backwards compatibility with callers that
        passed a capacity hint; buffers always start empty now.
        """
        self.messagePayload = bytearray()
        self.bitoffset = 0
        self.offset = 0
        self.length = 0

    def destroy(self):
        self.messagePayload = None
        self.bitoffset = 0
        self.offset = 0
        self.length = 0

    def ensureCapacity(self, length):
        """Zero-pad the buffer so *length* bytes fit after the current offset."""
        if length < 0:
            raise ValueError(f"capacity length must not be negative: {length}")
        required = self.offset + length
        if len(self.messagePayload) < required:
            self.messagePayload.extend(bytes(required - len(self.messagePayload)))
        self.length = len(self.messagePayload)

    def writeHexa(self, data, length=None):
        """Append bytes decoded from a hex string.

        Whitespace and dashes are ignored and an optional ``0x`` prefix is
        accepted.  When ``length`` is supplied it must match the number of
        decoded bytes, so ``offset`` can never drift from the buffer size.
        """
        self.bitoffset = 0
        if not data:
            if length not in (None, 0):
                raise ValueError(f"hex data is empty but length {length} was requested")
            return
        text = data[2:] if data.startswith('0x') else data
        decoded = bytes.fromhex(''.join(text.split()).replace('-', ''))
        if length is not None and length != len(decoded):
            raise ValueError(
                f"hex length mismatch: declared {length}, decoded {len(decoded)} bytes"
            )
        self.messagePayload.extend(decoded)
        self.offset += len(decoded)

    def getBitOffset(self):
        return self.bitoffset

    def getByteArray(self):
        return self.messagePayload

    def getCapacityIncrement(self):
        return 100

    def getDataPointer(self):
        self._require(1)
        return self.messagePayload[self.offset]

    def getLength(self):
        length = self.length
        if self.length <= self.offset:
            length = self.offset
        return length

    def getOffset(self):
        return self.offset

    @staticmethod
    def getVIntSizeInBytes(value):
        """Return the canonical encoded size of a signed 32-bit VInt."""
        if not -0x80000000 <= value <= 0x7FFFFFFF:
            raise ValueError(f"VInt value out of 32-bit range: {value}")
        if value < 0:
            if value >= -64:
                return 1
            elif value >= -8192:
                return 2
            elif value >= -1048576:
                return 3
            elif value >= -134217728:
                return 4
            else:
                return 5
        else:
            if value < 64:
                return 1
            elif value < 8192:
                return 2
            elif value < 1048576:
                return 3
            elif value < 134217728:
                return 4
            else:
                return 5

    @staticmethod
    def getVLongSizeInBytes(value):
        """Return the encoded size of a signed 64-bit VLong.

        Sizes grow by seven payload bits per extra byte, starting with a
        six-bit first byte.  The helper describes the 64-bit varint layout;
        ``writeVLong``/``readVLong`` on this stream serialise a pair of VInts
        instead, as required by the game protocol.
        """
        if not -(1 << 63) <= value <= (1 << 63) - 1:
            raise ValueError(f"VLong value out of 64-bit range: {value}")
        if value < 0:
            if value >= -(1 << 6):
                return 1
            elif value >= -(1 << 13):
                return 2
            elif value >= -(1 << 20):
                return 3
            elif value >= -(1 << 27):
                return 4
            elif value >= -(1 << 34):
                return 5
            elif value >= -(1 << 41):
                return 6
            elif value >= -(1 << 48):
                return 7
            elif value >= -(1 << 55):
                return 8
            elif value >= -(1 << 62):
                return 9
            else:
                return 10
        else:
            if value < (1 << 6):
                return 1
            elif value < (1 << 13):
                return 2
            elif value < (1 << 20):
                return 3
            elif value < (1 << 27):
                return 4
            elif value < (1 << 34):
                return 5
            elif value < (1 << 41):
                return 6
            elif value < (1 << 48):
                return 7
            elif value < (1 << 55):
                return 8
            elif value < (1 << 62):
                return 9
            else:
                return 10

    def isAtEnd(self):
        return len(self.messagePayload) <= self.offset

    @staticmethod
    def isByteStream():
        return True

    @staticmethod
    def isCheckSumOnlyMode():
        return False

    def _require(self, count):
        """Raise a descriptive error if *count* bytes cannot be read."""
        end = self.offset + count
        if count < 0 or end > len(self.messagePayload):
            available = len(self.messagePayload) - self.offset
            raise StreamUnderflowError(
                f"cannot read {count} byte(s) at offset {self.offset}: "
                f"{available} available"
            )

    def readBoolean(self):
        bitoffset = self.bitoffset
        offset = self.offset + (8 - bitoffset >> 3)
        if offset <= 0 or offset > len(self.messagePayload):
            raise StreamUnderflowError(
                f"cannot read a boolean at offset {self.offset}, bit offset {bitoffset}"
            )
        self.offset = offset
        self.bitoffset = bitoffset + 1 & 7
        return (1 << (bitoffset & 31) & self.messagePayload[offset - 1]) != 0

    def readByte(self):
        self._require(1)
        self.bitoffset = 0
        result = self.messagePayload[self.offset]
        self.offset += 1
        return result

    def readBytes(self, length, max=1000):
        self.bitoffset = 0
        if (length & 0x80000000) != 0:
            if length != -1:
                Debugger.warning("Negative readBytes length encountered.")
        elif length <= max:
            self._require(length)
            result = self.messagePayload[self.offset:self.offset + length]
            self.offset += length
            return bytes(result)
        else:
            Debugger.warning("readBytes too long array, max", max)
        return b''

    def readBytesLength(self):
        self._require(4)
        self.bitoffset = 0
        result = (self.messagePayload[self.offset] << 24)
        result += (self.messagePayload[self.offset + 1] << 16)
        result += (self.messagePayload[self.offset + 2] << 8)
        result += (self.messagePayload[self.offset + 3])
        self.offset += 4
        return result

    def readBytesWithoutLength(self):
        """Read a length-prefixed byte array, as emitted by ``writeBytes``.

        Unlike :meth:`readBytes`, the caller does not supply the length: it
        is read from the stream first.  A stored length of ``-1`` represents
        a missing array and yields empty bytes.
        """
        length = self.readInt()
        if length == 0xFFFFFFFF:
            return b''
        return self.readBytes(length)

    def readInt8(self):
        self._require(1)
        self.bitoffset = 0
        result = (self.messagePayload[self.offset])
        self.offset += 1
        return result

    def readInt16(self):
        self._require(2)
        self.bitoffset = 0
        result = (self.messagePayload[self.offset] << 8)
        result += (self.messagePayload[self.offset + 1])
        self.offset += 2
        return result

    def readInt24(self):
        self._require(3)
        self.bitoffset = 0
        result = (self.messagePayload[self.offset] << 16)
        result += (self.messagePayload[self.offset + 1] << 8)
        result += (self.messagePayload[self.offset + 2])
        self.offset += 3
        return result

    def readInt(self):
        self._require(4)
        self.bitoffset = 0
        result = (self.messagePayload[self.offset] << 24)
        result += (self.messagePayload[self.offset + 1] << 16)
        result += (self.messagePayload[self.offset + 2] << 8)
        result += (self.messagePayload[self.offset + 3])
        self.offset += 4
        return result

    def readIntLittleEndian(self):
        self._require(4)
        self.bitoffset = 0
        result = (self.messagePayload[self.offset])
        result += (self.messagePayload[self.offset + 1] << 8)
        result += (self.messagePayload[self.offset + 2] << 16)
        result += (self.messagePayload[self.offset + 3] << 24)
        self.offset += 4
        return result

    def readLong(self, logicLong=None):
        if not logicLong:
            logicLong = LogicLong(0, 0)
        logicLong.decode(self)
        return [logicLong.high, logicLong.low]

    def readLongLong(self):
        self._require(8)
        self.bitoffset = 0
        high = (self.messagePayload[self.offset] << 24)
        high += (self.messagePayload[self.offset + 1] << 16)
        high += (self.messagePayload[self.offset + 2] << 8)
        high += (self.messagePayload[self.offset + 3])
        self.offset += 4
        low = (self.messagePayload[self.offset] << 24)
        low += (self.messagePayload[self.offset + 1] << 16)
        low += (self.messagePayload[self.offset + 2] << 8)
        low += (self.messagePayload[self.offset + 3])
        self.offset += 4
        return LogicLong.toLong(high, low)

    def readShort(self):
        self._require(2)
        self.bitoffset = 0
        result = (self.messagePayload[self.offset] << 8)
        result += (self.messagePayload[self.offset + 1])
        self.offset += 2
        return result

    @staticmethod
    def _signedLength(value):
        """Interpret a 32-bit length prefix as a signed integer."""
        return value - 0x100000000 if value & 0x80000000 else value

    def readString(self, max=900000):
        self._require(4)
        self.bitoffset = 0
        length = (self.messagePayload[self.offset] << 24)
        length += (self.messagePayload[self.offset + 1] << 16)
        length += (self.messagePayload[self.offset + 2] << 8)
        length += (self.messagePayload[self.offset + 3])
        self.offset += 4
        length = ByteStream._signedLength(length)
        if length <= -1:
            if length != -1:
                Debugger.warning("Negative String length encountered.")
            return ''
        elif length > max:
            Debugger.warning(f"Too long String encountered, length {length}, max {max}")
            return ''
        self._require(length)
        result = bytes(self.messagePayload[self.offset:self.offset + length]).decode('utf-8')
        self.offset += length
        return result

    def readStringReference(self, max=900000):
        self._require(4)
        self.bitoffset = 0
        length = (self.messagePayload[self.offset] << 24)
        length += (self.messagePayload[self.offset + 1] << 16)
        length += (self.messagePayload[self.offset + 2] << 8)
        length += (self.messagePayload[self.offset + 3])
        self.offset += 4
        length = ByteStream._signedLength(length)
        if length <= -1:
            if length != -1:
                Debugger.warning("Negative String length encountered.")
            return ''
        elif length > max:
            Debugger.warning(f"Too long String encountered, length {length}, max {max}")
            return ''
        self._require(length)
        result = bytes(self.messagePayload[self.offset:self.offset + length]).decode('utf-8')
        self.offset += length
        return result

    def readVInt(self):
        """Decode a signed 32-bit variable-length integer.

        The first byte carries six payload bits and two flags: ``0x40``
        marks a negative value and ``0x80`` says that another byte follows.
        Every continuation byte contributes seven more bits.  The value is
        sign-extended from the number of bytes actually consumed and returned
        as a signed Python integer.
        """
        self.bitoffset = 0
        data = self.messagePayload
        offset = self.offset
        self._require(1)
        first = data[offset]
        value = first & 0x3F
        negative = (first & 0x40) != 0
        self.offset = offset + 1
        current = first
        consumed = 1
        shift = 6
        while current & 0x80:
            if consumed >= 5:
                raise ValueError("VInt is longer than 5 bytes")
            self._require(1)
            current = data[self.offset]
            self.offset += 1
            consumed += 1
            value |= (current & 0x7F) << shift
            shift += 7
        if negative:
            if consumed == 5:
                # Five-byte values use 31 payload bits; the sign bit is
                # implicit in the marker rather than in the last group.
                value |= 0x80000000
            else:
                value |= (-1) << shift
        value &= 0xFFFFFFFF
        if value & 0x80000000:
            value -= 0x100000000
        return value

    def readVLong(self):
        result = []
        result.append(self.readVInt())
        result.append(self.readVInt())
        return result

    def removeByteArray(self):
        self.messagePayload = bytearray()
        self.offset = 0
        self.bitoffset = 0
        self.length = 0

    def reset(self):
        self.length = 0
        self.offset = 0

    def resetOffset(self):
        self.offset = 0
        self.bitoffset = 0

    def rewind(self):
        self.bitoffset = 0
        length = self.length
        if self.length <= self.offset:
            length = self.offset
        self.offset = 0
        self.length = length

    def setOffset(self, offset, bitoffset):
        self.offset = offset
        self.bitoffset = bitoffset

    def skip(self, bytes_to_skip):
        self.bitoffset = 0
        self.offset = self.offset + bytes_to_skip

    def writeBoolean(self, value):
        ChecksumEncoder.writeBoolean(self, value & 1)
        if self.bitoffset == 0:
            self.messagePayload.append(0)
            self.offset += 1
        if (value & 1) != 0:
            self.messagePayload[self.offset - 1] |= 1 << (self.bitoffset & 7)
        self.bitoffset = (self.bitoffset + 1) & 7

    def writeByte(self, value):
        ChecksumEncoder.writeByte(self, value)
        self.bitoffset = 0
        self.messagePayload.append(value & 0xFF)
        self.offset += 1

    def writeBytes(self, value, length=None):
        """Write a 32-bit length prefix followed by raw bytes.

        ``None`` is serialised as the ``-1`` null marker.  ``length`` is
        optional and, when given, must describe the supplied buffer exactly;
        otherwise the stream would advertise a size it does not contain.
        """
        if value is None:
            ChecksumEncoder.writeBytes(self, None, 0)
            self.bitoffset = 0
            ByteStream.writeIntToByteArray(self, -1)
            return
        if not isinstance(value, (bytes, bytearray, memoryview)):
            raise TypeError(f"writeBytes expects bytes-like data, got {type(value).__name__}")
        value = bytes(value)
        if length is None:
            length = len(value)
        if not isinstance(length, int) or length < 0 or length > 0x7FFFFFFF:
            raise ValueError(f"invalid byte array length: {length!r}")
        if length != len(value):
            raise ValueError(
                f"byte array length mismatch: declared {length}, actual {len(value)}"
            )
        ChecksumEncoder.writeBytes(self, value, length)
        self.bitoffset = 0
        ByteStream.writeIntToByteArray(self, length)
        self.messagePayload.extend(value)
        self.offset += length

    def writeInt8(self, value):
        ChecksumEncoder.writeInt8(self, value)
        self.bitoffset = 0
        self.messagePayload.append(value & 0xFF)
        self.offset += 1

    def writeInt16(self, value):
        ChecksumEncoder.writeInt16(self, value)
        self.bitoffset = 0
        self.messagePayload.extend(((value >> 8) & 0xFF, value & 0xFF))
        self.offset += 2

    def writeInt24(self, value):
        ChecksumEncoder.writeInt24(self, value)
        self.bitoffset = 0
        self.messagePayload.extend(
            ((value >> 16) & 0xFF, (value >> 8) & 0xFF, value & 0xFF)
        )
        self.offset += 3

    def writeInt(self, value):
        ChecksumEncoder.writeInt(self, value)
        ByteStream.writeIntToByteArray(self, value)

    def writeIntLittleEndian(self, value):
        self.bitoffset = 0
        self.messagePayload.extend(
            (value & 0xFF, (value >> 8) & 0xFF, (value >> 16) & 0xFF, (value >> 24) & 0xFF)
        )
        self.offset += 4

    def writeIntToByteArray(self, value):
        self.bitoffset = 0
        self.messagePayload.extend(
            ((value >> 24) & 0xFF, (value >> 16) & 0xFF, (value >> 8) & 0xFF, value & 0xFF)
        )
        self.offset += 4

    def writeLongLong(self, longlong):
        ChecksumEncoder.writeLongLong(self, longlong)
        self.bitoffset = 0
        high, low = ChecksumEncoder._logicLongParts(longlong)
        ByteStream.writeIntToByteArray(self, high)
        ByteStream.writeIntToByteArray(self, low)

    def writeLong(self, high, low):
        self.writeIntToByteArray(high)
        self.writeIntToByteArray(low)

    def writeShort(self, value):
        ChecksumEncoder.writeShort(self, value)
        self.bitoffset = 0
        self.messagePayload.extend(((value >> 8) & 0xFF, value & 0xFF))
        self.offset += 2

    def _writeStringBytes(self, value, method_name):
        if value is None:
            ByteStream.writeIntToByteArray(self, -1)
            return
        str_bytes = LogicStringUtil.getBytes(value)
        str_length = LogicStringUtil.getByteLength(str_bytes)
        if str_length < 900001:
            ByteStream.writeIntToByteArray(self, str_length)
            self.messagePayload.extend(str_bytes)
            self.offset += str_length
        else:
            Debugger.warning(f"ByteStream::{method_name} invalid string length {str_length}")
            ByteStream.writeIntToByteArray(self, -1)

    def writeString(self, value=None):
        ChecksumEncoder.writeString(self, value)
        self.bitoffset = 0
        self._writeStringBytes(value, "writeString")

    def writeStringReference(self, value=None):
        ChecksumEncoder.writeStringReference(self, value)
        self.bitoffset = 0
        self._writeStringBytes(value, "writeStringReference")

    def writeVInt(self, data):
        self.bitoffset = 0
        if isinstance(data, str):
            data = int(data)
        value = int(data)
        size = ByteStream.getVIntSizeInBytes(value)
        if value >= 0:
            remaining = value
            first = remaining & 0x3F
            if size > 1:
                first |= 0x80
        else:
            if size == 5:
                remaining = value & 0x7FFFFFFF
            else:
                remaining = value & ((1 << (6 + 7 * (size - 1))) - 1)
            first = (value & 0x3F) | 0x40
            if size > 1:
                first |= 0x80
        final = bytearray([first])
        remaining >>= 6
        for index in range(1, size):
            byte = remaining & 0x7F
            remaining >>= 7
            if index < size - 1:
                byte |= 0x80
            final.append(byte)
        self.offset += size
        self.messagePayload.extend(final)

    def writeVLong(self, high, low):
        ChecksumEncoder.writeVLong(self, high, low)
        self.bitoffset = 0
        self.writeVInt(high)
        self.writeVInt(low)

    def writeCompressedString(self, data):
        self.bitoffset = 0
        if data is None:
            data = b''
        compressedText = zlib.compress(data)
        self.writeInt(len(compressedText) + 4)
        self.writeIntLittleEndian(len(data))
        self.messagePayload.extend(compressedText)
        self.offset += len(compressedText)

    def readCompressedString(self):
        data_length = self.readInt()
        self.readIntLittleEndian()
        if data_length < 4:
            return b''
        # Compressed strings routinely exceed the default readBytes limit, so
        # use the maximum payload size accepted by the 24-bit frame header.
        compressed = self.readBytes(data_length - 4, max=0xFFFFFF)
        if not compressed:
            return b''
        return zlib.decompress(compressed)

    #region ByteStreamHelper lazy call

    def readDataReference(self):
        return ByteStreamHelper.readDataReference(self)

    def writeDataReference(self, high=0, low=-1):
        ByteStreamHelper.writeDataReference(self, high, low)

    def decodeIntList(self):
        return ByteStreamHelper.decodeIntList(self)

    def encodeIntList(self, intList):
        ByteStreamHelper.encodeIntList(self, intList)

    def decodeLogicLong(self, logicLong=None):
        return ByteStreamHelper.decodeLogicLong(self, logicLong)

    def encodeLogicLong(self, logicLong):
        ByteStreamHelper.encodeLogicLong(self, logicLong)

    def decodeLogicLongList(self):
        return ByteStreamHelper.decodeLogicLongList(self)

    def encodeLogicLongList(self, logicLongList):
        ByteStreamHelper.encodeLogicLongList(self, logicLongList)

    #endregion