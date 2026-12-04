#!/bin/sh
# Run the real browser, Vite, FastAPI and all their children with loopback-only IP egress.
# For other platforms, the same Playwright test checks browser HTTP and WebSocket destinations.
set -eu
cd "$(dirname "$0")/.."
if [ ! -x /usr/bin/sandbox-exec ]; then
  echo 'This OS-level run requires macOS sandbox-exec.' >&2
  exit 2
fi
policy='(version 1)(allow default)(deny network-outbound)(allow network-outbound (remote ip "localhost:*"))(allow network-outbound (remote unix-socket))'
/usr/bin/sandbox-exec -p "$policy" .venv/bin/python - <<'PY'
import errno
import socket

with socket.socket() as probe:
    probe.settimeout(1)
    status = probe.connect_ex(("192.0.2.1", 443))
    if status not in (errno.EPERM, errno.EACCES):
        raise SystemExit(f"Expected OS-level egress denial, received errno {status}")
    print(f"Reserved external IP probe denied (errno {status}).", flush=True)
PY
cd frontend
exec /usr/bin/sandbox-exec -p "$policy" npm run e2e -- "$@" --reporter=line
