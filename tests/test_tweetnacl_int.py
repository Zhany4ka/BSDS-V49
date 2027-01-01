import warnings
import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.TweetnaclCrypto import tweetnacl


class TweetnaclIntConversionTests(unittest.TestCase):
    def classes(self):
        return [tweetnacl.u8, tweetnacl.u32, tweetnacl.u64, tweetnacl.Int]

    def test_int_of_each_type_returns_plain_int_without_warnings(self):
        for cls in self.classes():
            with self.subTest(cls=cls.__name__):
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    value = int(cls(5))
                self.assertIs(type(value), int)
                self.assertEqual(value, 5)
                deprecations = [
                    warning for warning in caught
                    if issubclass(warning.category, DeprecationWarning)
                    and "__int__" in str(warning.message)
                ]
                self.assertEqual(deprecations, [])

    def test_int_of_zero(self):
        for cls in self.classes():
            self.assertEqual(int(cls(0)), 0)

    def test_int_conversion_does_not_change_type(self):
        value = tweetnacl.u8(7)
        self.assertEqual(int(value), 7)
        self.assertIsInstance(value, tweetnacl.u8)

    def test_ceiling_and_floor_still_work(self):
        import math

        for cls in self.classes():
            with self.subTest(cls=cls.__name__):
                self.assertEqual(math.floor(cls(3)), 3)
                self.assertEqual(math.ceil(cls(3)), 3)


if __name__ == "__main__":
    unittest.main()
