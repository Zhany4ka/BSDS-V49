import random
import unittest

from tests.support import make_stream, stream_bytes

from Classes.Logic.LogicLong import LogicLong


def random_text(rng):
    alphabet = "abcXYZ019 _-é😀"
    return "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 12)))


class MixedFieldRoundTripTests(unittest.TestCase):
    def make_operations(self, rng):
        operations = []
        for _ in range(20):
            kind = rng.choice([
                "int", "intle", "short", "byte", "int8", "int16", "int24",
                "bool", "string", "stringref", "bytes", "compressed",
                "dataref", "intlist", "longlong", "logiclonglist",
            ])
            if kind == "int":
                value = rng.randrange(-0x80000000, 0x80000000)
                operations.append((kind, value))
            elif kind == "intle":
                operations.append((kind, rng.randrange(-0x80000000, 0x80000000)))
            elif kind == "short":
                operations.append((kind, rng.randrange(0, 65536)))
            elif kind == "byte":
                operations.append((kind, rng.randrange(0, 256)))
            elif kind == "int8":
                operations.append((kind, rng.randrange(-0x80, 0x80)))
            elif kind == "int16":
                operations.append((kind, rng.randrange(-0x8000, 0x8000)))
            elif kind == "int24":
                operations.append((kind, rng.randrange(-0x800000, 0x800000)))
            elif kind == "bool":
                operations.append((kind, bool(rng.getrandbits(1))))
            elif kind == "string":
                operations.append((kind, None if rng.randrange(6) == 0 else random_text(rng)))
            elif kind == "stringref":
                operations.append((kind, random_text(rng)))
            elif kind == "bytes":
                value = None if rng.randrange(6) == 0 else rng.randbytes(rng.randrange(0, 20))
                operations.append((kind, value))
            elif kind == "compressed":
                operations.append((kind, rng.randbytes(rng.randrange(0, 60))))
            elif kind == "dataref":
                high = rng.choice([0, rng.randrange(1, 50), rng.randrange(-1000, -1)])
                low = rng.randrange(-1000, 1000)
                operations.append((kind, (high, low)))
            elif kind == "intlist":
                operations.append((kind, [rng.randrange(-100000, 100000) for _ in range(rng.randrange(0, 6))]))
            elif kind == "longlong":
                operations.append((kind, rng.randrange(-(1 << 63), 1 << 63)))
            elif kind == "logiclonglist":
                operations.append((kind, [
                    LogicLong(rng.randrange(-10000, 10000), rng.randrange(-10000, 10000))
                    for _ in range(rng.randrange(0, 4))
                ]))
        return operations

    def write_operations(self, operations):
        stream = make_stream()
        for kind, value in operations:
            if kind == "int":
                stream.writeInt(value)
            elif kind == "intle":
                stream.writeIntLittleEndian(value)
            elif kind == "short":
                stream.writeShort(value)
            elif kind == "byte":
                stream.writeByte(value)
            elif kind == "int8":
                stream.writeInt8(value)
            elif kind == "int16":
                stream.writeInt16(value)
            elif kind == "int24":
                stream.writeInt24(value)
            elif kind == "bool":
                stream.writeBoolean(value)
            elif kind == "string":
                stream.writeString(value)
            elif kind == "stringref":
                stream.writeStringReference(value)
            elif kind == "bytes":
                stream.writeBytes(value)
            elif kind == "compressed":
                stream.writeCompressedString(value)
            elif kind == "dataref":
                stream.writeDataReference(*value)
            elif kind == "intlist":
                stream.encodeIntList(value)
            elif kind == "longlong":
                stream.writeLongLong(value)
            elif kind == "logiclonglist":
                stream.encodeLogicLongList(value)
        return stream

    def read_and_check(self, operations, payload):
        stream = make_stream(payload)
        for kind, value in operations:
            with self.subTest(kind=kind):
                if kind == "int":
                    self.assertEqual(stream.readInt(), value & 0xFFFFFFFF)
                elif kind == "intle":
                    self.assertEqual(stream.readIntLittleEndian(), value & 0xFFFFFFFF)
                elif kind == "short":
                    self.assertEqual(stream.readShort(), value)
                elif kind == "byte":
                    self.assertEqual(stream.readByte(), value)
                elif kind == "int8":
                    self.assertEqual(stream.readInt8(), value & 0xFF)
                elif kind == "int16":
                    self.assertEqual(stream.readInt16(), value & 0xFFFF)
                elif kind == "int24":
                    self.assertEqual(stream.readInt24(), value & 0xFFFFFF)
                elif kind == "bool":
                    self.assertIs(stream.readBoolean(), value)
                elif kind == "string":
                    self.assertEqual(stream.readString(), "" if value is None else value)
                elif kind == "stringref":
                    self.assertEqual(stream.readStringReference(), value)
                elif kind == "bytes":
                    expected = b"" if value is None else value
                    self.assertEqual(stream.readBytesWithoutLength(), expected)
                elif kind == "compressed":
                    self.assertEqual(stream.readCompressedString(), value)
                elif kind == "dataref":
                    high, low = value
                    expected = None if high == 0 else [high, low]
                    self.assertEqual(stream.readDataReference(), expected)
                elif kind == "intlist":
                    self.assertEqual(stream.decodeIntList(), value)
                elif kind == "longlong":
                    self.assertEqual(stream.readLongLong(), value)
                elif kind == "logiclonglist":
                    decoded = stream.decodeLogicLongList()
                    self.assertEqual(
                        [(item.high, item.low) for item in decoded],
                        [(item.high, item.low) for item in value],
                    )
        self.assertTrue(stream.isAtEnd())

    def test_random_mixed_sequences_roundtrip(self):
        rng = random.Random(20260101)
        for iteration in range(40):
            with self.subTest(iteration=iteration):
                operations = self.make_operations(rng)
                stream = self.write_operations(operations)
                payload = stream_bytes(stream)
                self.assertEqual(stream.getOffset(), len(payload))
                self.assertEqual(stream.getLength(), len(payload))
                self.read_and_check(operations, payload)


if __name__ == "__main__":
    unittest.main()
