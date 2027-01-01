"""Command-line parsing for the development server entry point."""

import argparse
import ipaddress

import Configuration

VERSION_STRING = "BSDS-V49 development server"


def isLoopbackHost(host):
    """Return True when *host* only accepts connections from this machine."""
    if not isinstance(host, str) or not host:
        return False
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def build_parser():
    parser = argparse.ArgumentParser(
        prog="Core.py",
        description="BSDS-V49 development server (local testing only).",
    )
    parser.add_argument(
        "--host",
        help="interface to bind; default is 127.0.0.1, use 0.0.0.0 to accept LAN clients",
    )
    parser.add_argument("--port", type=int, help="TCP port to listen on (default 9339)")
    parser.add_argument(
        "--idle-timeout",
        type=float,
        help="seconds without incoming data before a connection is closed",
    )
    parser.add_argument(
        "--no-print",
        action="store_true",
        help="disable decoded packet field dumps (PrintEnabled=false)",
    )
    parser.add_argument(
        "--log-level",
        type=str.upper,
        choices=("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"),
        help="server log level",
    )
    parser.add_argument("--version", action="version", version=VERSION_STRING)
    return parser


def parse_args(argv=None):
    """Parse CLI options and return a complete validated settings dictionary.

    Current values in ``Configuration.settings`` are used as the base, so a
    launcher or test harness can set defaults programmatically and still let
    command-line flags override them.
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    overrides = {}
    if args.host is not None:
        overrides["Host"] = args.host
    if args.port is not None:
        overrides["Port"] = args.port
    if args.idle_timeout is not None:
        overrides["IdleTimeoutSeconds"] = args.idle_timeout
    if args.no_print:
        overrides["PrintEnabled"] = False
    if args.log_level is not None:
        overrides["LogLevel"] = args.log_level
    try:
        return Configuration.validate_settings({**Configuration.settings, **overrides})
    except (TypeError, ValueError) as error:
        parser.error(str(error))
