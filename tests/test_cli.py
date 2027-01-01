import contextlib
import io
import unittest
from unittest import mock

from tests.support import REPO_ROOT  # noqa: F401

import Configuration
from Classes import CommandLine


class HostClassificationTests(unittest.TestCase):
    def test_loopback_addresses(self):
        for host in ("127.0.0.1", "127.0.0.2", "127.255.255.254", "localhost", "LOCALHOST", "::1"):
            with self.subTest(host=host):
                self.assertTrue(CommandLine.isLoopbackHost(host))

    def test_public_and_wildcard_addresses(self):
        for host in ("0.0.0.0", "192.0.2.10", "::", "example.com", "", None, 123):
            with self.subTest(host=host):
                self.assertFalse(CommandLine.isLoopbackHost(host))


class ParseArgsTests(unittest.TestCase):
    def parse(self, argv):
        return CommandLine.parse_args(argv)

    def test_no_arguments_returns_current_validated_settings(self):
        result = self.parse([])
        self.assertEqual(result, Configuration.validate_settings(dict(Configuration.settings)))

    def test_default_listen_address_is_loopback(self):
        result = self.parse([])
        self.assertEqual(result["Host"], "127.0.0.1")
        self.assertTrue(CommandLine.isLoopbackHost(result["Host"]))

    def test_all_flags_are_applied(self):
        result = self.parse([
            "--host", "0.0.0.0", "--port", "9444", "--idle-timeout", "3.5",
            "--no-print", "--log-level", "debug",
        ])
        self.assertEqual(result["Host"], "0.0.0.0")
        self.assertEqual(result["Port"], 9444)
        self.assertEqual(result["IdleTimeoutSeconds"], 3.5)
        self.assertIs(result["PrintEnabled"], False)
        self.assertEqual(result["LogLevel"], "DEBUG")

    def test_partial_flags_keep_other_current_values(self):
        result = self.parse(["--port", "1234"])
        self.assertEqual(result["Port"], 1234)
        self.assertEqual(result["Host"], Configuration.settings["Host"])
        self.assertEqual(result["LogLevel"], Configuration.settings["LogLevel"])

    def test_parse_does_not_mutate_module_settings(self):
        before = dict(Configuration.settings)
        self.parse(["--host", "0.0.0.0", "--port", "9444", "--no-print"])
        self.assertEqual(Configuration.settings, before)

    def test_programmatic_settings_are_used_as_base(self):
        with mock.patch.dict(
            Configuration.settings,
            {"Host": "127.0.0.1", "Port": 8000, "PrintEnabled": False},
        ):
            result = self.parse(["--port", "8001"])
        self.assertEqual(result["Port"], 8001)
        self.assertIs(result["PrintEnabled"], False)

    def test_boundary_ports_are_accepted(self):
        self.assertEqual(self.parse(["--port", "1"])["Port"], 1)
        self.assertEqual(self.parse(["--port", "65535"])["Port"], 65535)

    def test_invalid_port_is_reported_as_usage_error(self):
        for value in ("0", "65536", "-1", "abc"):
            with self.subTest(value=value):
                stderr = io.StringIO()
                with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as caught:
                    self.parse(["--port", value])
                self.assertEqual(caught.exception.code, 2)
                self.assertIn("port", stderr.getvalue().lower())

    def test_invalid_idle_timeout_is_reported(self):
        for value in ("0", "-1", "nan", "inf", "-inf"):
            with self.subTest(value=value):
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                    self.parse(["--idle-timeout", value])
                self.assertEqual(caught.exception.code, 2)

    def test_invalid_host_is_reported(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            self.parse(["--host", "  "])
        self.assertEqual(caught.exception.code, 2)

    def test_unknown_log_level_is_rejected(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            self.parse(["--log-level", "TRACE"])
        self.assertEqual(caught.exception.code, 2)

    def test_unknown_option_is_rejected(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            self.parse(["--does-not-exist"])
        self.assertEqual(caught.exception.code, 2)

    def test_version_flag(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout), self.assertRaises(SystemExit) as caught:
            self.parse(["--version"])
        self.assertEqual(caught.exception.code, 0)
        self.assertEqual(stdout.getvalue().strip(), CommandLine.VERSION_STRING)

    def test_help_flag(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout), self.assertRaises(SystemExit) as caught:
            self.parse(["--help"])
        self.assertEqual(caught.exception.code, 0)
        self.assertIn("--idle-timeout", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
