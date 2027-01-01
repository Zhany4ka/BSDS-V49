"""Small logging facade used by the server modules.

Modules log under names below ``bsds`` (for example ``bsds.connection``), which
keeps library output configurable and lets tests capture it with
``unittest.TestCase.assertLogs``.
"""

import logging

ROOT_LOGGER_NAME = "bsds"
DEFAULT_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def get_logger(name=None):
    """Return the server logger, optionally under a component suffix."""
    if not name:
        return logging.getLogger(ROOT_LOGGER_NAME)
    if name.startswith(ROOT_LOGGER_NAME + "."):
        return logging.getLogger(name)
    return logging.getLogger(f"{ROOT_LOGGER_NAME}.{name}")


def configure(level="INFO", stream=None):
    """Configure the server logger once and return it.

    ``level`` accepts the usual logging level names or numeric levels.  The
    root ``bsds`` logger does not propagate to the application root logger so
    the server's formatting is used instead of a host application's handlers.
    """
    logger = logging.getLogger(ROOT_LOGGER_NAME)
    logger.setLevel(level)
    if not logger.handlers:
        handler = logging.StreamHandler(stream)
        handler.setFormatter(logging.Formatter(DEFAULT_FORMAT))
        logger.addHandler(handler)
    logger.propagate = False
    return logger
