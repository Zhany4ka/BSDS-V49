import contextlib
import io
import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.ChecksumEncoder import ChecksumEncoder, MASK32


def ror(value, count):
    return ((value >> count) | (value << (32 - count))) & MASK32


def capture_stdout(function):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        function()
    return output.getvalue()


class ChecksumIntegerTests(unittest.TestCase):
    def test_int8_weights(self):
        encoder = ChecksumEncoder()
        encoder.writeInt8(1)
        self.assertEqual(encoder.getCheckSum(), 12)
        encoder = ChecksumEncoder()
        encoder.writeInt8(-1)
        self.assertEqual(encoder.getCheckSum(), 10)

    def test_int16_weight(self):
        encoder = ChecksumEncoder()
        encoder.writeInt16(0x1234)
        self.assertEqual(encoder.getCheckSum(), 0x1234 + 19)

    def test_int24_uses_masked_value_once(self):
        encoder = ChecksumEncoder()
        encoder.writeInt24(0x123456)
        self.assertEqual(encoder.getCheckSum(), 0x123456 + 21)

        encoder = ChecksumEncoder()
        encoder.writeInt24(-1)
        self.assertEqual(encoder.getCheckSum(), (0xFFFFFF + 21) & MASK32)

    def test_int24_accumulates_with_previous_state(self):
        encoder = ChecksumEncoder()
        encoder.writeInt(5)
        before = encoder.getCheckSum()
        encoder.writeInt24(0x010203)
        expected = ((0x010203 & 0xFFFFFF) + ror(before, 31) + 21) & MASK32
        self.assertEqual(encoder.getCheckSum(), expected)

    def test_valid_values_do_not_warn(self):
        encoder = ChecksumEncoder()
        output = capture_stdout(lambda: (
            encoder.writeInt8(-128), encoder.writeInt8(127),
            encoder.writeInt16(-32768), encoder.writeInt16(32767),
            encoder.writeInt24(-0x800000), encoder.writeInt24(0x7FFFFF),
        ))
        self.assertEqual(output, "")

    def test_out_of_range_values_report_the_member_and_value(self):
        cases = (
            ("writeInt8", 128), ("writeInt8", -129),
            ("writeInt16", 0x8000), ("writeInt16", -0x8001),
            ("writeInt24", 0x800000), ("writeInt24", -0x800001),
        )
        for method, value in cases:
            encoder = ChecksumEncoder()
            output = capture_stdout(lambda m=method, v=value: getattr(encoder, m)(v))
            with self.subTest(method=method, value=value):
                self.assertIn(method, output)
                self.assertIn(str(value), output)


if __name__ == "__main__":
    unittest.main()
