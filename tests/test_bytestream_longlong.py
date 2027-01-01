import unittest

from tests.support import make_stream, stream_bytes

from Classes.ByteStream import ByteStream
from Classes.ChecksumEncoder import ChecksumEncoder, MASK32
from Classes.Logic.LogicLong import LogicLong


def ror(value, count):
    value &= MASK32
    return ((value >> count) | (value << (32 - count))) & MASK32


class LongCodecTests(unittest.TestCase):
    def test_writeLong_and_readLong_roundtrip(self):
        stream = make_stream()
        stream.writeLong(0x12345678, 0x9ABCDEF0)
        self.assertEqual(stream_bytes(stream), b"\x12\x34\x56\x78\x9a\xbc\xde\xf0")
        decoded = make_stream(stream_bytes(stream))
        self.assertEqual(decoded.readLong(), [0x12345678, 0x9ABCDEF0])
        self.assertEqual(decoded.getOffset(), 8)

    def test_readLong_accepts_output_object(self):
        target = LogicLong()
        decoded = make_stream(b"\x00\x00\x00\x01\x00\x00\x00\x02").readLong(target)
        self.assertEqual(decoded, [1, 2])
        self.assertEqual((target.high, target.low), (1, 2))

    def test_writeLongLong_packed_int_roundtrip(self):
        cases = ((0, 1), (1, 0), (0x12345678, 0x9ABCDEF0), (0xFFFFFFFF, 0xFFFFFFFF))
        for high, low in cases:
            with self.subTest(high=high, low=low):
                packed = LogicLong.toLong(high, low)
                stream = make_stream()
                stream.writeLongLong(packed)
                self.assertEqual(
                    stream_bytes(stream),
                    high.to_bytes(4, "big") + low.to_bytes(4, "big"),
                )
                self.assertEqual(make_stream(stream_bytes(stream)).readLongLong(), packed)

    def test_writeLongLong_logic_long_roundtrip(self):
        value = LogicLong(0x01020304, 0x05060708)
        stream = make_stream()
        stream.writeLongLong(value)
        self.assertEqual(stream_bytes(stream), b"\x01\x02\x03\x04\x05\x06\x07\x08")
        self.assertEqual(make_stream(stream_bytes(stream)).readLongLong(), value.getLong())

    def test_writeLongLong_accepts_both_representations_equally(self):
        value = LogicLong(0x01020304, 0x05060708)
        from_object = make_stream()
        from_object.writeLongLong(value)
        from_int = make_stream()
        from_int.writeLongLong(value.getLong())
        self.assertEqual(stream_bytes(from_object), stream_bytes(from_int))

    def test_writeLongLong_matches_checksum_reference(self):
        for value in (LogicLong(0x01020304, 0x05060708), LogicLong(0xFFFFFFFF, 0xFFFFFFFF), 1, -1):
            with self.subTest(value=value):
                encoder = ChecksumEncoder()
                encoder.writeLongLong(value)
                high, low = ChecksumEncoder._logicLongParts(value)
                expected = (low + ror(high + ror(0, 31) + 67, 31) + 91) & MASK32
                self.assertEqual(encoder.getCheckSum(), expected)

    def test_writeLongLong_rejects_other_types(self):
        with self.assertRaises(TypeError):
            ChecksumEncoder().writeLongLong("not a long")


if __name__ == "__main__":
    unittest.main()
