import unittest

from tests.support import make_stream, stream_bytes


class IntegerCodecTests(unittest.TestCase):
    def test_int_roundtrip_unsigned(self):
        for value in (0, 1, 0x01020304, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF):
            with self.subTest(value=value):
                stream = make_stream()
                stream.writeInt(value)
                self.assertEqual(stream_bytes(stream), value.to_bytes(4, "big"))
                self.assertEqual(make_stream(stream_bytes(stream)).readInt(), value)

    def test_int_writes_mask_to_32_bits(self):
        for value in (-1, 0x100000001, -0x80000000):
            with self.subTest(value=value):
                stream = make_stream()
                stream.writeInt(value)
                self.assertEqual(stream_bytes(stream), (value & 0xFFFFFFFF).to_bytes(4, "big"))

    def test_int_little_endian(self):
        stream = make_stream()
        stream.writeIntLittleEndian(0x11223344)
        self.assertEqual(stream_bytes(stream), b"\x44\x33\x22\x11")
        self.assertEqual(make_stream(b"\x44\x33\x22\x11").readIntLittleEndian(), 0x11223344)

    def test_int_little_endian_masks_negative_values(self):
        stream = make_stream()
        stream.writeIntLittleEndian(-1)
        self.assertEqual(stream_bytes(stream), b"\xff\xff\xff\xff")
        self.assertEqual(make_stream(b"\xff\xff\xff\xff").readIntLittleEndian(), 0xFFFFFFFF)

    def test_byte_and_short(self):
        stream = make_stream()
        stream.writeByte(0xAB)
        stream.writeShort(0x1234)
        self.assertEqual(stream_bytes(stream), b"\xab\x12\x34")
        decoded = make_stream(b"\xab\x12\x34")
        self.assertEqual(decoded.readByte(), 0xAB)
        self.assertEqual(decoded.readShort(), 0x1234)

    def test_byte_masks_to_8_bits(self):
        stream = make_stream()
        stream.writeByte(-1)
        stream.writeByte(0x1FF)
        self.assertEqual(stream_bytes(stream), b"\xff\xff")
        self.assertEqual(make_stream(b"\xff").readByte(), 0xFF)

    def test_short_masks_to_16_bits(self):
        stream = make_stream()
        stream.writeShort(-1)
        self.assertEqual(stream_bytes(stream), b"\xff\xff")
        self.assertEqual(make_stream(b"\xff\xff").readShort(), 0xFFFF)

    def test_read_bytes_length(self):
        self.assertEqual(make_stream(b"\x00\x00\x01\x00").readBytesLength(), 256)
        stream = make_stream(b"\x00\x00\x01\x00rest")
        self.assertEqual(stream.readBytesLength(), 256)
        self.assertEqual(stream.getOffset(), 4)

    def test_mixed_integer_offsets(self):
        stream = make_stream()
        stream.writeByte(1)
        stream.writeShort(2)
        stream.writeInt(3)
        self.assertEqual(stream.getOffset(), 7)
        decoded = make_stream(stream_bytes(stream))
        self.assertEqual(decoded.readByte(), 1)
        self.assertEqual(decoded.readShort(), 2)
        self.assertEqual(decoded.readInt(), 3)
        self.assertTrue(decoded.isAtEnd())


class BooleanBitPackingTests(unittest.TestCase):
    def test_single_boolean_is_one_bit_in_a_byte(self):
        stream = make_stream()
        stream.writeBoolean(True)
        self.assertEqual(stream_bytes(stream), b"\x01")
        self.assertEqual(make_stream(b"\x01").readBoolean(), True)
        self.assertEqual(make_stream(b"\x00").readBoolean(), False)

    def test_boolean_sequence_roundtrip(self):
        bits = [True, False, True, True, False, False, False, True, True, False, True]
        stream = make_stream()
        for bit in bits:
            stream.writeBoolean(bit)
        self.assertEqual(len(stream_bytes(stream)), 2)
        decoded = make_stream(stream_bytes(stream))
        self.assertEqual([decoded.readBoolean() for _ in bits], bits)

    def test_write_boolean_masks_value_to_one_bit(self):
        stream = make_stream()
        stream.writeBoolean(2)
        stream.writeBoolean(3)
        stream.writeBoolean(0)
        self.assertEqual(stream_bytes(stream), b"\x02")
        decoded = make_stream(b"\x02")
        self.assertEqual([decoded.readBoolean() for _ in range(3)], [False, True, False])

    def test_boolean_then_integer_alignment(self):
        stream = make_stream()
        stream.writeBoolean(True)
        stream.writeInt(0x01020304)
        self.assertEqual(stream_bytes(stream), b"\x01\x01\x02\x03\x04")
        decoded = make_stream(stream_bytes(stream))
        self.assertTrue(decoded.readBoolean())
        self.assertEqual(decoded.readInt(), 0x01020304)

    def test_integer_then_boolean_alignment(self):
        stream = make_stream()
        stream.writeInt(0x11223344)
        stream.writeBoolean(True)
        self.assertEqual(stream_bytes(stream), b"\x11\x22\x33\x44\x01")
        decoded = make_stream(stream_bytes(stream))
        self.assertEqual(decoded.readInt(), 0x11223344)
        self.assertTrue(decoded.readBoolean())

    def test_reading_boolean_resets_on_byte_read(self):
        stream = make_stream(b"\x03\x00")
        self.assertTrue(stream.readBoolean())
        self.assertTrue(stream.readBoolean())
        self.assertEqual(stream.readByte(), 0)
        self.assertEqual(stream.getBitOffset(), 0)


class ByteArrayReadTests(unittest.TestCase):
    def test_read_bytes_raw(self):
        stream = make_stream(b"abcdef")
        self.assertEqual(stream.readBytes(3), b"abc")
        self.assertEqual(stream.getOffset(), 3)
        self.assertEqual(stream.readBytes(3), b"def")

    def test_read_bytes_returns_empty_for_negative_length(self):
        stream = make_stream(b"abcdef")
        self.assertEqual(stream.readBytes(-1), b"")

    def test_read_bytes_over_limit_returns_empty_and_warns(self):
        stream = make_stream(b"x" * 20)
        import contextlib
        import io

        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(stream.readBytes(20, max=10), b"")
        self.assertIn("readBytes too long array", output.getvalue())

    def test_read_bytes_zero_length(self):
        self.assertEqual(make_stream(b"abc").readBytes(0), b"")


if __name__ == "__main__":
    unittest.main()
