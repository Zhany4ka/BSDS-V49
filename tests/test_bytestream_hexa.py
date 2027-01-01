import unittest

from tests.support import make_stream


class WriteHexaTests(unittest.TestCase):
    def test_writes_hex_bytes_and_tracks_offset(self):
        stream = make_stream()
        stream.writeHexa("0102ff", 3)
        self.assertEqual(bytes(stream.messagePayload), b"\x01\x02\xff")
        self.assertEqual(stream.getOffset(), 3)

    def test_accepts_prefix_whitespace_and_dashes(self):
        stream = make_stream()
        stream.writeHexa("0x01 02-ff", 3)
        self.assertEqual(bytes(stream.messagePayload), b"\x01\x02\xff")
        self.assertEqual(stream.getOffset(), 3)

    def test_length_is_optional(self):
        stream = make_stream()
        stream.writeHexa("0a0b")
        self.assertEqual(bytes(stream.messagePayload), b"\x0a\x0b")
        self.assertEqual(stream.getOffset(), 2)

    def test_appends_after_existing_data(self):
        stream = make_stream()
        stream.writeInt(1)
        stream.writeHexa("fffe", 2)
        self.assertEqual(bytes(stream.messagePayload), b"\x00\x00\x00\x01\xff\xfe")
        self.assertEqual(stream.getOffset(), 6)

    def test_mismatched_length_is_rejected_without_modifying_stream(self):
        stream = make_stream()
        with self.assertRaises(ValueError):
            stream.writeHexa("0102", 3)
        self.assertEqual(bytes(stream.messagePayload), b"")
        self.assertEqual(stream.getOffset(), 0)

    def test_invalid_hex_is_rejected_without_modifying_stream(self):
        stream = make_stream()
        with self.assertRaises(ValueError):
            stream.writeHexa("zz", 1)
        self.assertEqual(bytes(stream.messagePayload), b"")
        self.assertEqual(stream.getOffset(), 0)

    def test_empty_data_is_a_noop(self):
        stream = make_stream()
        stream.writeHexa("", 0)
        stream.writeHexa(None, None)
        self.assertEqual(bytes(stream.messagePayload), b"")
        self.assertEqual(stream.getOffset(), 0)

    def test_empty_data_with_nonzero_length_is_rejected(self):
        with self.assertRaises(ValueError):
            make_stream().writeHexa("", 1)

    def test_hex_write_resets_bit_offset(self):
        stream = make_stream()
        stream.writeBoolean(True)
        stream.writeHexa("ff", 1)
        self.assertEqual(stream.getBitOffset(), 0)


if __name__ == "__main__":
    unittest.main()
