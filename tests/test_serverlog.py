import logging
import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes import ServerLog


class ServerLogTests(unittest.TestCase):
    def tearDown(self):
        logger = logging.getLogger(ServerLog.ROOT_LOGGER_NAME)
        for handler in list(logger.handlers):
            logger.removeHandler(handler)
            handler.close()
        logger.setLevel(logging.NOTSET)
        logger.propagate = True

    def test_root_and_component_logger_names(self):
        self.assertEqual(ServerLog.get_logger().name, "bsds")
        self.assertEqual(ServerLog.get_logger("connection").name, "bsds.connection")
        self.assertEqual(ServerLog.get_logger("bsds.connection").name, "bsds.connection")
        self.assertIs(ServerLog.get_logger("connection"), ServerLog.get_logger("connection"))

    def test_configure_sets_level_and_single_handler(self):
        logger = ServerLog.configure("DEBUG")
        self.assertEqual(logger.level, logging.DEBUG)
        self.assertEqual(len(logger.handlers), 1)
        self.assertFalse(logger.propagate)
        handler = logger.handlers[0]
        ServerLog.configure("WARNING")
        self.assertEqual(logger.level, logging.WARNING)
        self.assertEqual(len(logger.handlers), 1)
        self.assertIs(logger.handlers[0], handler)
        self.assertFalse(logger.propagate)

    def test_configure_accepts_numeric_level(self):
        logger = ServerLog.configure(logging.ERROR)
        self.assertEqual(logger.level, logging.ERROR)

    def test_configure_rejects_unknown_level(self):
        with self.assertRaises(ValueError):
            ServerLog.configure("NOT-A-LEVEL")

    def test_component_records_are_visible(self):
        ServerLog.configure("INFO")
        logger = ServerLog.get_logger("connection")
        with self.assertLogs(ServerLog.ROOT_LOGGER_NAME, level="INFO") as captured:
            logger.info("connected")
        self.assertEqual(captured.records[0].name, "bsds.connection")
        self.assertEqual(captured.records[0].getMessage(), "connected")

    def test_default_format_contains_level_and_name(self):
        self.assertIn("%(levelname)s", ServerLog.DEFAULT_FORMAT)
        self.assertIn("%(name)s", ServerLog.DEFAULT_FORMAT)
        self.assertIn("%(message)s", ServerLog.DEFAULT_FORMAT)


if __name__ == "__main__":
    unittest.main()
