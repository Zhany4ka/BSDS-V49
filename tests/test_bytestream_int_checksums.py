import unittest

from tests.support import make_stream, stream_bytes


class SizedIntEncodingTests(unittest.TestCase):
    def test_int8_wire_representation(self):
        stream = make_stream()
        stream.writeInt8(0xFE)
        self.assertEqual(stream_bytes(stream), b"\xfe")
        self.assertEqual(make_stream(b"\xfe").readInt8(), 0xFE)

    def test_int16_wire_representation(self):
        stream = make_stream()
        stream.writeInt16(0x1234)
        self.assertEqual(stream_bytes(stream), b"\x12\x34")
        self.assertEqual(make_stream(b"\x12\x34").readInt16(), 0x1234)

    def test_int24_wire_representation(self):
        stream = make_stream()
        stream.writeInt24(0x010203)
        self.assertEqual(stream_bytes(stream), b"\x01\x02\x03")
        self.assertEqual(make_stream(b"\x01\x02\x03").readInt24(), 0x010203)

    def test_signed_inputs_are_truncated_to_wire_width(self):
        stream = make_stream()
        stream.writeInt8(-1)
        stream.writeInt16(-1)
        stream.writeInt24(-1)
        self.assertEqual(stream_bytes(stream), b"\xff\xff\xff\xff\xff\xff")

    def test_checksums_use_the_matching_encoder_weights(self):
        cases = (
            ("writeInt8", 5, 5 + 11),
            ("writeInt16", 0x1234, 0x1234 + 19),
            ("writeInt24", 0x123456, 0x123456 + 21),
        )
        for method, value, expected in cases:
            with self.subTest(method=method):
                stream = make_stream()
                getattr(stream, method)(value)
                self.assertEqual(stream.getCheckSum(), expected)

    def test_checksum_accumulates_with_prior_state(self):
        stream = make_stream()
        stream.writeInt(7)
        before = stream.getCheckSum()
        stream.writeInt8(5)
        from Classes.ChecksumEncoder import MASK32
        ror = ((before >> 31) | (before << 1)) & MASK32
        self.assertEqual(stream.getCheckSum(), (ror + 5 + 11) & MASK32)

    def test_read_methods_advance_offsets(self):
        stream = make_stream(b"\x01\x02\x03\x04\x05\x06")
        self.assertEqual(stream.readInt8(), 1)
        self.assertEqual(stream.readInt16(), 0x0203)
        self.assertEqual(stream.readInt24(), 0x040506)
        self.assertTrue(stream.isAtEnd())


if __name__ == "__main__":
    unittest.main()
