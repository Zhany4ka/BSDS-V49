import unittest

from tests.support import REPO_ROOT  # noqa: F401

import Configuration


class ConfigurationTests(unittest.TestCase):
    def test_defaults(self):
        defaults = Configuration.validate_settings()
        self.assertEqual(defaults["Host"], "127.0.0.1")
        self.assertEqual(defaults["Port"], 9339)
        self.assertIs(defaults["DisableNagle"], True)
        self.assertIs(defaults["PrintEnabled"], True)
        self.assertEqual(defaults["IdleTimeoutSeconds"], 7.0)
        self.assertEqual(defaults["LogLevel"], "INFO")
        self.assertEqual(defaults, Configuration.DEFAULT_SETTINGS)

    def test_module_settings_is_valid(self):
        validated = Configuration.validate_settings(dict(Configuration.settings))
        self.assertEqual(validated, Configuration.validate_settings())

    def test_partial_override_merges_defaults(self):
        result = Configuration.validate_settings({"Port": 9444})
        self.assertEqual(result["Port"], 9444)
        self.assertEqual(result["Host"], "127.0.0.1")
        self.assertEqual(result["LogLevel"], "INFO")

    def test_input_is_not_mutated(self):
        values = {"Port": 9444, "LogLevel": "debug"}
        Configuration.validate_settings(values)
        self.assertEqual(values, {"Port": 9444, "LogLevel": "debug"})

    def test_returns_a_fresh_dictionary(self):
        first = Configuration.validate_settings()
        second = Configuration.validate_settings()
        self.assertIsNot(first, second)
        first["Port"] = 1
        self.assertEqual(second["Port"], 9339)

    def test_normalises_host_and_log_level(self):
        result = Configuration.validate_settings({"Host": " 0.0.0.0 ", "LogLevel": "debug"})
        self.assertEqual(result["Host"], "0.0.0.0")
        self.assertEqual(result["LogLevel"], "DEBUG")

    def test_idle_timeout_is_converted_to_float(self):
        result = Configuration.validate_settings({"IdleTimeoutSeconds": 3})
        self.assertEqual(result["IdleTimeoutSeconds"], 3.0)
        self.assertIsInstance(result["IdleTimeoutSeconds"], float)

    def test_unknown_keys_are_rejected(self):
        with self.assertRaises(ValueError) as caught:
            Configuration.validate_settings({"PrintEnable": False})
        self.assertIn("PrintEnable", str(caught.exception))

    def test_non_dict_is_rejected(self):
        with self.assertRaises(TypeError):
            Configuration.validate_settings([("Port", 1)])

    def test_boolean_settings_require_bool(self):
        for key in ("DisableNagle", "PrintEnabled"):
            for value in (0, 1, "true", None):
                with self.subTest(key=key, value=value):
                    with self.assertRaises(ValueError):
                        Configuration.validate_settings({key: value})

    def test_port_validation(self):
        for value in (0, -1, 65536, "9339", 9339.0, True, None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    Configuration.validate_settings({"Port": value})
        for value in (1, 65535, 9339):
            self.assertEqual(Configuration.validate_settings({"Port": value})["Port"], value)

    def test_host_validation(self):
        for value in ("", "   ", None, 123):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    Configuration.validate_settings({"Host": value})

    def test_idle_timeout_validation(self):
        for value in (0, -1, -0.5, "7", True, None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    Configuration.validate_settings({"IdleTimeoutSeconds": value})

    def test_non_finite_idle_timeouts_are_rejected(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError) as caught:
                    Configuration.validate_settings({"IdleTimeoutSeconds": value})
                self.assertIn("IdleTimeoutSeconds", str(caught.exception))

    def test_log_level_validation(self):
        for value in ("", "TRACE", "verbose", 10, None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    Configuration.validate_settings({"LogLevel": value})

    def test_all_documented_log_levels_are_accepted(self):
        for level in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
            self.assertEqual(
                Configuration.validate_settings({"LogLevel": level.lower()})["LogLevel"],
                level,
            )


if __name__ == "__main__":
    unittest.main()
