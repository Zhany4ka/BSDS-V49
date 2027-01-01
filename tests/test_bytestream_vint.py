import random
import unittest

from tests.support import encode_vint, make_stream, stream_bytes


VINT_BOUNDARIES = (
    0, 1, 63, 64, 8191, 8192, 1048575, 1048576, 134217727, 134217728,
    0x7FFFFFFF,
    -1, -63, -64, -8191, -8192, -1048575, -1048576, -134217727,
    -134217728, -0x80000000,
)


class VIntDecodeTests(unittest.TestCase):
    def test_known_positive_encodings(self):
        cases = {
            b"\x00": 0,
            b"\x01": 1,
            b"\x3f": 63,
            b"\x80\x01": 64,
            b"\xbf\x7f": 8191,
            b"\x80\x80\x01": 8192,
            b"\xbf\xff\xff\xff\x0f": 0x7FFFFFFF,
        }
        for payload, expected in cases.items():
            with self.subTest(payload=payload.hex()):
                self.assertEqual(make_stream(payload).readVInt(), expected)

    def test_known_negative_encodings_are_signed(self):
        cases = {
            b"\x7f": -1,
            b"\x41": -63,
            b"\xc0\x7f": -64,
            b"\xc0\x80\x7f": -8192,
            b"\xff\xff\xff\xff\x0f": -1,
            b"\xc0\x80\x80\x80\x0f": -134217728,
            b"\xc0\x80\x80\x80\x00": -0x80000000,
            b"\xff\xff\xff\xff\x7f": -1,
        }
        for payload, expected in cases.items():
            with self.subTest(payload=payload.hex()):
                self.assertEqual(make_stream(payload).readVInt(), expected)

    def test_negative_results_are_never_returned_as_unsigned(self):
        for value in (-1, -63, -64, -8192, -1048576, -134217728, -0x80000000):
            decoded = make_stream(encode_vint(value)).readVInt()
            self.assertLess(decoded, 0, value)

    def test_roundtrip_boundaries(self):
        for value in VINT_BOUNDARIES:
            with self.subTest(value=value):
                stream = make_stream()
                stream.writeVInt(value)
                decoded = make_stream(stream_bytes(stream)).readVInt()
                self.assertEqual(decoded, value)

    def test_roundtrip_random_values(self):
        generator = random.Random(20260101)
        for _ in range(2000):
            value = generator.randint(-0x80000000, 0x7FFFFFFF)
            stream = make_stream()
            stream.writeVInt(value)
            decoded = make_stream(stream_bytes(stream)).readVInt()
            self.assertEqual(decoded, value)

    def test_offset_advances_by_consumed_bytes(self):
        for value in (0, 64, -1, -64, 8192, -134217728, 0x7FFFFFFF):
            stream = make_stream()
            stream.writeVInt(value)
            size = len(stream_bytes(stream)) + 1
            stream = make_stream(stream_bytes(stream) + b"\x2a")
            self.assertEqual(stream.readVInt(), value)
            self.assertEqual(stream.getOffset(), size - 1)
            self.assertEqual(stream.readByte(), 0x2A)

    def test_bit_offset_is_reset(self):
        stream = make_stream(b"\x80\x01")
        stream.setOffset(0, 5)
        stream.readVInt()
        self.assertEqual(stream.getBitOffset(), 0)

    def test_overlong_vint_is_rejected(self):
        stream = make_stream(b"\x80\x80\x80\x80\x80\x01")
        with self.assertRaises(ValueError):
            stream.readVInt()

    def test_truncated_vint_raises_stream_underflow(self):
        from Classes.Errors import StreamUnderflowError

        stream = make_stream(b"\x80")
        with self.assertRaises(StreamUnderflowError):
            stream.readVInt()


class VLongTests(unittest.TestCase):
    def test_roundtrip(self):
        cases = ((0, 1), (1, 0), (5, 4181497), (-1, -1), (0x7FFFFFFF, -0x80000000))
        for high, low in cases:
            with self.subTest(high=high, low=low):
                stream = make_stream()
                stream.writeVLong(high, low)
                decoded = make_stream(stream_bytes(stream)).readVLong()
                self.assertEqual(decoded, [high, low])

    def test_roundtrip_random_values(self):
        generator = random.Random(11)
        for _ in range(500):
            high = generator.randint(-0x80000000, 0x7FFFFFFF)
            low = generator.randint(-0x80000000, 0x7FFFFFFF)
            stream = make_stream()
            stream.writeVLong(high, low)
            self.assertEqual(make_stream(stream_bytes(stream)).readVLong(), [high, low])


if __name__ == "__main__":
    unittest.main()
