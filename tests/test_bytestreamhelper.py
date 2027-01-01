import unittest

from tests.support import make_stream, stream_bytes

from Classes.ByteStreamHelper import ByteStreamHelper
from Classes.Logic.LogicLong import LogicLong


class DataReferenceTests(unittest.TestCase):
    def test_roundtrip_non_zero_high(self):
        stream = make_stream()
        stream.writeDataReference(8, 16)
        self.assertEqual(bytes(stream.messagePayload), b"\x08\x10")
        decoded = make_stream(bytes(stream.messagePayload))
        self.assertEqual(decoded.readDataReference(), [8, 16])
        self.assertEqual(decoded.getOffset(), 2)

    def test_zero_high_is_null_reference(self):
        stream = make_stream()
        stream.writeDataReference(0)
        self.assertEqual(bytes(stream.messagePayload), b"\x00")
        self.assertIsNone(make_stream(b"\x00").readDataReference())

    def test_non_zero_high_zero_low(self):
        stream = make_stream()
        stream.writeDataReference(5, 0)
        self.assertEqual(make_stream(bytes(stream.messagePayload)).readDataReference(), [5, 0])


class IntListTests(unittest.TestCase):
    def test_roundtrip_including_negative_values(self):
        values = [0, 1, -1, 63, -64, 8192, -8192, 0x7FFFFFFF, -0x80000000]
        stream = make_stream()
        stream.encodeIntList(values)
        self.assertEqual(make_stream(bytes(stream.messagePayload)).decodeIntList(), values)

    def test_empty_list(self):
        stream = make_stream()
        stream.encodeIntList([])
        self.assertEqual(bytes(stream.messagePayload), b"\x00")
        self.assertEqual(make_stream(b"\x00").decodeIntList(), [])

    def test_negative_length_is_rejected(self):
        stream = make_stream(b"\x7f")
        with self.assertRaises(ValueError):
            stream.decodeIntList()


class LogicLongListTests(unittest.TestCase):
    def test_logic_long_roundtrip(self):
        value = LogicLong(12345, -6789)
        stream = make_stream()
        stream.encodeLogicLong(value)
        decoded = make_stream(bytes(stream.messagePayload)).decodeLogicLong()
        self.assertIsInstance(decoded, LogicLong)
        self.assertEqual((decoded.high, decoded.low), (12345, -6789))

    def test_decode_logic_long_fills_existing_object(self):
        target = LogicLong()
        stream = make_stream()
        stream.writeVInt(5)
        stream.writeVInt(7)
        result = make_stream(bytes(stream.messagePayload)).decodeLogicLong(target)
        self.assertIs(result, target)
        self.assertEqual((target.high, target.low), (5, 7))

    def test_none_encodes_as_zero(self):
        stream = make_stream()
        stream.encodeLogicLong(None)
        self.assertEqual(bytes(stream.messagePayload), b"\x00\x00")

    def test_list_roundtrip(self):
        values = [LogicLong(0, 1), LogicLong(5, -1), LogicLong(-10, 0x7FFFFFFF)]
        stream = make_stream()
        stream.encodeLogicLongList(values)
        decoded = make_stream(bytes(stream.messagePayload)).decodeLogicLongList()
        self.assertEqual([(x.high, x.low) for x in decoded],
                         [(x.high, x.low) for x in values])

    def test_empty_list(self):
        stream = make_stream()
        stream.encodeLogicLongList([])
        self.assertEqual(bytes(stream.messagePayload), b"\x00")
        self.assertEqual(make_stream(b"\x00").decodeLogicLongList(), [])

    def test_negative_list_length_is_rejected(self):
        with self.assertRaises(ValueError):
            make_stream(b"\x7f").decodeLogicLongList()


class CompressedHelperTests(unittest.TestCase):
    def test_compress_decompress_roundtrip(self):
        value = b"helper payload " * 40
        stream = make_stream()
        ByteStreamHelper.compress(stream, value)
        self.assertEqual(stream.getOffset(), len(stream_bytes(stream)))
        decoded = ByteStreamHelper.decompress(make_stream(stream_bytes(stream)))
        self.assertEqual(decoded, value)

    def test_decompress_large_payload(self):
        value = __import__("random").Random(5).randbytes(2500)
        stream = make_stream()
        ByteStreamHelper.compress(stream, value)
        self.assertEqual(
            ByteStreamHelper.decompress(make_stream(stream_bytes(stream))),
            value,
        )

    def test_decompress_invalid_short_length(self):
        payload = b"\x00\x00\x00\x02\x00\x00\x00\x00"
        self.assertEqual(ByteStreamHelper.decompress(make_stream(payload)), b"")


if __name__ == "__main__":
    unittest.main()
