import random
import unittest

from tests.support import encode_vint, make_stream

from Classes.ByteStream import ByteStream


class CanonicalVIntTests(unittest.TestCase):
    def test_canonical_negative_one_byte_values(self):
        self.assertEqual(encode_vint(-1), b"\x7f")
        self.assertEqual(encode_vint(-63), b"\x41")
        self.assertEqual(encode_vint(-64), b"\x40")
        self.assertEqual(encode_vint(-32), b"\x60")
        self.assertEqual(encode_vint(0), b"\x00")
        self.assertEqual(encode_vint(63), b"\x3f")

    def test_canonical_multi_byte_values(self):
        self.assertEqual(encode_vint(64), b"\x80\x01")
        self.assertEqual(encode_vint(8191), b"\xbf\x7f")
        self.assertEqual(encode_vint(8192), b"\x80\x80\x01")
        self.assertEqual(encode_vint(-65), b"\xff\x7e")
        self.assertEqual(encode_vint(-8192), b"\xc0\x00")
        self.assertEqual(encode_vint(-8193), b"\xff\xff\x7e")
        self.assertEqual(encode_vint(-1), b"\x7f")

    def test_five_byte_negative_encodings(self):
        self.assertEqual(encode_vint(-134217728), b"\xc0\x80\x80\x00")
        self.assertEqual(encode_vint(-0x80000000), b"\xc0\x80\x80\x80\x00")
        self.assertEqual(encode_vint(-1), b"\x7f")
        self.assertEqual(encode_vint(-(1 << 27) - 1), b"\xff\xff\xff\xff\x0e")

    def test_encoded_size_matches_helper_for_boundaries(self):
        boundaries = (
            -0x80000000, -134217728, -134217727, -1048576, -1048575, -8192,
            -8191, -64, -63, -1, 0, 1, 63, 64, 8191, 8192, 1048575, 1048576,
            134217727, 134217728, 0x7FFFFFFF,
        )
        for value in boundaries:
            with self.subTest(value=value):
                encoded = encode_vint(value)
                self.assertEqual(len(encoded), ByteStream.getVIntSizeInBytes(value))
                self.assertEqual(make_stream(encoded).readVInt(), value)

    def test_encoded_size_matches_helper_for_random_values(self):
        generator = random.Random(321)
        for _ in range(1000):
            value = generator.randint(-0x80000000, 0x7FFFFFFF)
            encoded = encode_vint(value)
            self.assertEqual(len(encoded), ByteStream.getVIntSizeInBytes(value), value)
            self.assertEqual(make_stream(encoded).readVInt(), value)

    def test_roundtrip_for_random_values_in_new_encoder(self):
        generator = random.Random(654)
        for _ in range(1000):
            value = generator.randint(-0x80000000, 0x7FFFFFFF)
            self.assertEqual(make_stream(encode_vint(value)).readVInt(), value)

    def test_out_of_range_values_are_rejected(self):
        for value in (0x80000000, -0x80000001, 0x100000000):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    make_stream().writeVInt(value)
                with self.assertRaises(ValueError):
                    ByteStream.getVIntSizeInBytes(value)

    def test_string_input_is_still_accepted(self):
        stream = make_stream()
        stream.writeVInt("1234")
        self.assertEqual(make_stream(bytes(stream.messagePayload)).readVInt(), 1234)

    def test_size_helper_reports_expected_groups(self):
        self.assertEqual(ByteStream.getVIntSizeInBytes(63), 1)
        self.assertEqual(ByteStream.getVIntSizeInBytes(64), 2)
        self.assertEqual(ByteStream.getVIntSizeInBytes(-64), 1)
        self.assertEqual(ByteStream.getVIntSizeInBytes(-65), 2)
        self.assertEqual(ByteStream.getVIntSizeInBytes(134217727), 4)
        self.assertEqual(ByteStream.getVIntSizeInBytes(134217728), 5)
        self.assertEqual(ByteStream.getVIntSizeInBytes(-134217728), 4)
        self.assertEqual(ByteStream.getVIntSizeInBytes(-134217729), 5)


class VLongSizeHelperTests(unittest.TestCase):
    def test_positive_boundaries(self):
        cases = (
            (0, 1), (63, 1), (64, 2), (8191, 2), (8192, 3),
            ((1 << 20) - 1, 3), (1 << 20, 4),
            ((1 << 27) - 1, 4), (1 << 27, 5),
            ((1 << 62) - 1, 9), (1 << 62, 10),
            ((1 << 63) - 1, 10),
        )
        for value, size in cases:
            with self.subTest(value=value):
                self.assertEqual(ByteStream.getVLongSizeInBytes(value), size)

    def test_negative_boundaries(self):
        cases = (
            (-1, 1), (-64, 1), (-65, 2), (-8192, 2), (-8193, 3),
            (-(1 << 20), 3), (-(1 << 20) - 1, 4),
            (-(1 << 62), 9), (-(1 << 62) - 1, 10),
            (-(1 << 63), 10),
        )
        for value, size in cases:
            with self.subTest(value=value):
                self.assertEqual(ByteStream.getVLongSizeInBytes(value), size)

    def test_out_of_range_rejected(self):
        with self.assertRaises(ValueError):
            ByteStream.getVLongSizeInBytes(1 << 63)
        with self.assertRaises(ValueError):
            ByteStream.getVLongSizeInBytes(-(1 << 63) - 1)


if __name__ == "__main__":
    unittest.main()
