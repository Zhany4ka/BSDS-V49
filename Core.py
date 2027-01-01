"""Entry point for the BSDS-V49 development server."""

import Configuration
from Classes import CommandLine
from Classes.ServerConnection import ServerConnection
from Classes.ServerLog import configure, get_logger

logger = get_logger("core")


def main(argv=None):
    settings = CommandLine.parse_args(argv)
    Configuration.settings.update(settings)
    configure(Configuration.settings["LogLevel"])

    host = Configuration.settings["Host"]
    port = Configuration.settings["Port"]
    if not CommandLine.isLoopbackHost(host):
        logger.warning(
            "listening on non-loopback interface %s:%s; use this only on a trusted network",
            host, port,
        )
    logger.info("starting BSDS-V49 server on %s:%s", host, port)
    try:
        ServerConnection((host, port))
    except KeyboardInterrupt:
        logger.info("shutdown requested")
    except OSError as error:
        logger.error("cannot listen on %s:%s: %s", host, port, error)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
