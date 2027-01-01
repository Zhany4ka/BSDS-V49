import unittest
from unittest import mock

from tests.support import REPO_ROOT  # noqa: F401

import Configuration
import Core


def settings(**overrides):
    return Configuration.validate_settings(overrides)


class CoreMainTests(unittest.TestCase):
    def call_main(self, settings_result, connection_side_effect=None):
        with mock.patch.object(Configuration, "settings", dict(Configuration.settings)), \
                mock.patch.object(Core.CommandLine, "parse_args", return_value=settings_result) as parse, \
                mock.patch.object(Core, "configure") as configure, \
                mock.patch.object(Core, "ServerConnection", side_effect=connection_side_effect) as server:
            result = Core.main(["--ignored"])
            final_settings = dict(Configuration.settings)
        return result, parse, configure, server, final_settings

    def test_starts_server_with_configured_address(self):
        result, parse, configure, server, final_settings = self.call_main(
            settings(Host="127.0.0.1", Port=9555, LogLevel="DEBUG")
        )
        self.assertEqual(result, 0)
        server.assert_called_once_with(("127.0.0.1", 9555))
        configure.assert_called_once_with("DEBUG")
        self.assertEqual(final_settings["Port"], 9555)

    def test_applies_all_parsed_settings(self):
        result, _, configure, server, final_settings = self.call_main(
            settings(Host="0.0.0.0", Port=1234, IdleTimeoutSeconds=2.5, PrintEnabled=False, LogLevel="WARNING")
        )
        self.assertEqual(result, 0)
        self.assertEqual(final_settings["Host"], "0.0.0.0")
        self.assertEqual(final_settings["IdleTimeoutSeconds"], 2.5)
        self.assertIs(final_settings["PrintEnabled"], False)
        configure.assert_called_once_with("WARNING")
        server.assert_called_once_with(("0.0.0.0", 1234))

    def test_warns_when_binding_non_loopback_interface(self):
        with self.assertLogs("bsds.core", level="WARNING") as captured:
            result, _, _, _, _ = self.call_main(settings(Host="0.0.0.0"))
        self.assertEqual(result, 0)
        self.assertIn("non-loopback", "\n".join(captured.output))

    def test_loopback_binding_has_no_security_warning(self):
        with self.assertNoLogs("bsds.core", level="WARNING"):
            result, _, _, _, _ = self.call_main(settings(Host="127.0.0.1"))
        self.assertEqual(result, 0)

    def test_keyboard_interrupt_is_clean_shutdown(self):
        with self.assertLogs("bsds.core", level="INFO") as captured:
            result, _, _, _, _ = self.call_main(settings(), connection_side_effect=KeyboardInterrupt())
        self.assertEqual(result, 0)
        self.assertIn("shutdown requested", "\n".join(captured.output))

    def test_listen_error_is_reported_and_nonzero(self):
        with self.assertLogs("bsds.core", level="ERROR") as captured:
            result, _, _, _, _ = self.call_main(
                settings(LogLevel="ERROR"),
                connection_side_effect=OSError("address in use"),
            )
        self.assertEqual(result, 1)
        self.assertIn("cannot listen", "\n".join(captured.output))
        self.assertIn("address in use", "\n".join(captured.output))

    def test_import_does_not_start_server(self):
        self.assertTrue(callable(Core.main))
        self.assertTrue(hasattr(Core, "ServerConnection"))


if __name__ == "__main__":
    unittest.main()
