# Service Launcher
Andrew's idea (Dec 14, 2026): one mobile-friendly, installable launcher for every persistent Tailscale service, replacing a static notes list.
- Registry: registry.json single source of truth.
- Dynamic hostnames resolved from `tailscale status --json` on the NUC, so renames don't break links.
- Server-side health checks, white sheen + start instructions when offline, filter by type, iframe viewer with ✕ return, PWA Add to Home Screen.
- Run: python3 server.py -> 127.0.0.1:8112, Tailscale Serve :8462.
