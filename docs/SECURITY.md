# Security notes

BSDS-V49 is a development and local-testing server. Treat it like a debug
tool, not like a public game service.

## What the server does not have

- No account authentication, authorisation or anti-cheat. Any client that can
  reach the port can attempt to use the session it creates.
- No TLS. The game handshake (NaCl secretbox) protects packet payloads from
  casual inspection and tampering, but it is not a substitute for transport
  security and it does not authenticate a player to the server.
- No rate limiting beyond the idle timeout and no fuzzing guarantees beyond
  the bounds checks and tests listed in [TESTING.md](TESTING.md).
- No encrypted or authenticated storage: player data is in memory only.

## Network exposure

- The default listen address is `127.0.0.1`, so the server is not reachable
  from other machines unless you ask for it.
- `--host 0.0.0.0` binds every IPv4 interface and logs a warning. Use it only
  on a trusted local network (for example a home lab) and only for the time
  you need it.
- Do not forward the port on a router, do not expose it through a public
  tunnel or a public reverse proxy, and do not run it on a shared/public
  network.
- The operating-system firewall should still block the port from untrusted
  networks.

## Client modifications

The client instructions in the README require patching a downloaded APK/IPA.
Only use client builds and asset files from sources you trust; patching and
installing third-party modified apps is at your own risk and may violate the
game's terms of service.

## Secrets and privacy

- Never commit `.env` files, tokens, credentials, private keys or personal
  data. `.gitignore` already excludes `.env*`, SQLite files and Python
  caches.
- The server logs player ids and names when packet field dumps are enabled
  (`PrintEnabled`, CLI `--no-print`) and logs connection addresses at `INFO`.
  Treat log files as personal data; do not share them publicly.
- Debug dumps use the console encoding and fall back to ASCII escapes when a
  character cannot be represented.
- If you find a credential or private address committed in the repository
  history, report it to the maintainer and rotate the credential. Do not
  repeat the value in issues, chat logs or commit messages.

## Reporting

This is a hobby/educational project with no security response team. If you
find a problem, open a private report to the repository owner rather than
posting exploit details publicly.
