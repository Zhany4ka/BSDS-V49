import unittest

from tests.support import make_stream

from Classes.Errors import StreamUnderflowError


class DestroyedStreamTests(unittest.TestCase):
    def test_primitive_reads_after_destroy_raise_underflow(self):
        actions = {
            "readByte": lambda stream: stream.readByte(),
            "readInt8": lambda stream: stream.readInt8(),
            "readInt16": lambda stream: stream.readInt16(),
            "readInt24": lambda stream: stream.readInt24(),
            "readInt": lambda stream: stream.readInt(),
            "readIntLittleEndian": lambda stream: stream.readIntLittleEndian(),
            "readShort": lambda stream: stream.readShort(),
            "readLong": lambda stream: stream.readLong(),
            "readLongLong": lambda stream: stream.readLongLong(),
            "readBoolean": lambda stream: stream.readBoolean(),
            "readBytes": lambda stream: stream.readBytes(1),
            "readBytesWithoutLength": lambda stream: stream.readBytesWithoutLength(),
            "readString": lambda stream: stream.readString(),
            "readStringReference": lambda stream: stream.readStringReference(),
            "readCompressedString": lambda stream: stream.readCompressedString(),
            "readVInt": lambda stream: stream.readVInt(),
            "readVLong": lambda stream: stream.readVLong(),
            "getDataPointer": lambda stream: stream.getDataPointer(),
        }
        for name, action in actions.items():
            with self.subTest(action=name):
                stream = make_stream(b"\x00\x01\x02\x03")
                stream.destroy()
                with self.assertRaises(StreamUnderflowError):
                    action(stream)

    def test_boolean_read_after_destroy_reports_the_same_error_as_other_reads(self):
        stream = make_stream(b"\x01")
        stream.destroy()
        with self.assertRaises(StreamUnderflowError) as caught:
            stream.readBoolean()
        self.assertIn("boolean", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
