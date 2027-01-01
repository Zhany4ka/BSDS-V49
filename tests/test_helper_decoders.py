import unittest

from tests.support import make_stream, stream_bytes

from Classes.ChronosTextEntry import ChronosTextEntry
from Classes.Logic.LogicBattlePlayerMap import LogicBattlePlayerMap


class ChronosTextEntryTests(unittest.TestCase):
    def test_decode_reads_id_and_referenced_text(self):
        stream = make_stream()
        stream.writeInt(42)
        stream.writeStringReference("hello")
        decoded = ChronosTextEntry.decode(make_stream(stream_bytes(stream)))
        self.assertEqual(decoded, [42, "hello"])

    def test_decode_utf8_reference(self):
        stream = make_stream()
        stream.writeInt(7)
        stream.writeStringReference("héllo")
        self.assertEqual(ChronosTextEntry.decode(make_stream(stream_bytes(stream))), [7, "héllo"])

    def test_truncated_input_raises_underflow(self):
        from Classes.Errors import StreamUnderflowError

        with self.assertRaises(StreamUnderflowError):
            ChronosTextEntry.decode(make_stream(b"\x00\x00\x00\x01\x00\x00"))


class LogicBattlePlayerMapTests(unittest.TestCase):
    def test_decode_reads_packed_map_id(self):
        stream = make_stream()
        stream.writeVInt(5)
        stream.writeVInt(6)
        fields = {}
        result = LogicBattlePlayerMap.decode(make_stream(stream_bytes(stream)), fields)
        self.assertIs(result, fields)
        self.assertIn("MapID", fields)
        self.assertEqual((fields["MapID"].high, fields["MapID"].low), (5, 6))

    def test_decode_does_not_require_unrelated_fields(self):
        stream = make_stream()
        stream.writeVInt(0)
        stream.writeVInt(1)
        fields = {}
        LogicBattlePlayerMap.decode(make_stream(stream_bytes(stream)), fields)
        self.assertEqual(fields["MapID"].high, 0)
        self.assertEqual(fields["MapID"].low, 1)

    def test_method_works_without_instance(self):
        stream = make_stream()
        stream.writeVInt(1)
        stream.writeVInt(2)
        fields = {}
        LogicBattlePlayerMap().decode(make_stream(stream_bytes(stream)), fields)
        self.assertEqual(fields["MapID"].low, 2)


if __name__ == "__main__":
    unittest.main()
