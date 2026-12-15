# Service Launcher
Andrew's idea (Dec 14, 2026): one mobile-friendly, installable launcher for every persistent Tailscale service, replacing a static notes list.
- Registry: registry.json single source of truth.
- Dynamic hostnames resolved from `tailscale status --json` on the NUC, so renames don't break links.
- Server-side health checks, white sheen + start instructions when offline, filter by type, iframe viewer with ✕ return (no "Open full" — the viewer window is the service window), PWA Add to Home Screen.
- Run: python3 server.py -> 127.0.0.1:8112, Tailscale Serve :8462.
- Version: see VERSION (1.0.2). Screen-awake toggle (classic sun icon, upper-right on the hub and left of the viewer ✕): tap to hold a Wake Lock (`navigator.wakeLock`) from the launcher page so it applies across all services, tap again to release; re-acquires on `visibilitychange`, graceful message where unsupported (Dec 14, 2026). Printer/router relay health checks probe the NUC's own Tailscale IP on :9444/:9445, because the relay binds that IP directly and the NUC cannot reach its own MagicDNS name on those ports (false-offline fix, Dec 14, 2026); user-facing links keep the hostname.
