import unittest
import zlib

from tests.support import make_stream


class ChecksumSideEffectTests(unittest.TestCase):
    def test_write_long_does_not_change_checksum(self):
        stream = make_stream()
        stream.writeInt(5)
        before = stream.getCheckSum()
        stream.writeLong(0x11223344, 0x55667788)
        self.assertEqual(stream.getCheckSum(), before)

    def test_write_int_little_endian_does_not_change_checksum(self):
        stream = make_stream()
        stream.writeInt(5)
        before = stream.getCheckSum()
        stream.writeIntLittleEndian(0x11223344)
        self.assertEqual(stream.getCheckSum(), before)

    def test_write_compressed_string_mixes_only_its_length_prefix(self):
        stream = make_stream()
        data = b"compress me " * 20
        stream.writeCompressedString(data)
        compressed_size = len(zlib.compress(data))
        expected = (compressed_size + 4) + 9
        self.assertEqual(stream.getCheckSum(), expected)

    def test_write_vlong_changes_checksum(self):
        stream = make_stream()
        stream.writeVLong(1, 2)
        self.assertNotEqual(stream.getCheckSum(), 0)

    def test_write_little_endian_keeps_offset_in_sync(self):
        stream = make_stream()
        stream.writeIntLittleEndian(0x11223344)
        self.assertEqual(stream.getOffset(), 4)
        self.assertEqual(bytes(stream.messagePayload), b"\x44\x33\x22\x11")

    def test_write_long_keeps_offset_in_sync(self):
        stream = make_stream()
        stream.writeLong(0x11223344, 0x55667788)
        self.assertEqual(stream.getOffset(), 8)
        self.assertEqual(len(stream.messagePayload), 8)


if __name__ == "__main__":
    unittest.main()
