# Dedicated portfolio entry draft — Aero Launcher overhaul
Status: DRAFT, not published. Publish after Andrew's live test, per workflow
(repo/version/commit stamp on listing; maintenance entry only if site change).

Title idea: "Aero Launcher — a Windows 7 desktop for 48 home services"

Story beats:
- The Service Launcher already held 48 tailnet services with fuzzy +
  semantic search; Andrew loves Windows 7 Aero and asked for an overhaul
  "like never seen before": a full Aero glass desktop on the Mac —
  desktop shortcuts, taskbar with pins, glowing Start orb, Start menu
  with pinned + most-used, live type-to-search (fuzzy + AI semantic).
- Phone-in-phone: on iPhone it becomes an Android-style home screen
  (iPhone status bar on top): 4-column app grid, swipe pages, fixed
  pinned dock, classic ||| ○ ◁ nav, Awake at far right.
- The peak feature: recents are real. Services open as keep-alive
  instances inside the shell; backgrounding hides, never destroys.
  ONEFIVE Jukebox keeps playing while Koi Pond is in the foreground —
  impossible before. Tap ||| to return to live instances; ✕ kills one.
- Embed audit: probed all 48 services for frame blockers; 47 embed
  cleanly, only the HP printer firmware (SAMEORIGIN) opens in a tab.
- Pins, most-used, recents, icon positions persist server-side on the
  NUC, shared between Mac desktop and phone.
- Honest limits: browser memory with many instances, iOS Safari may
  throttle background audio (live test verdict), ACE-Step/MusicGen
  only online when their Mac launchers run.
- Credit: Andrew's vision + design calls (Aero, phone-in-phone, real
  recents, Jukebox+Koi test); Muse implementation/verification.
- Version: Service Launcher v1.1.8; commit hash stamped at publish.

- Fidelity iterations (Andrew live-testing against real Windows 7,
  Dec 27): supplied Harmony wallpaper as desktop+phone background
  (personal tailnet asset; portfolio shots need CSS scene/blur),
  taskbar corrected from Vista to Win7 (40px bar, orb and buttons
  same height flush, flat inactive pins vs bright-glass open/active
  buttons per reference closeup), tray clock/icon/Start proportions,
  fake phone status bar removed (iOS already has one; search at top),
  Awake moved to upper-right, mobile open/close app animations,
  emoji icons center-center aligned.
- Task Manager: right-click the taskbar for a Win7-style Task
  Manager showing real NUC stats — Applications lists live Aero
  instances (Switch To / End Task), Processes shows top NUC
  processes read-only, Performance draws the signature green CPU
  history graph on black with memory/per-core/uptime/network.
- Dock shortcut on the Mac (squircle icon) replaced MyApps, ending
  the Accessibility remove/re-add cycle on every rebuild — the web
  shell can change fifty times, the Dock .command never does.
- Orb + drag (Dec 27): Start orb redrawn as glossy glass sphere
  with four-color wavy flag and hover glow bloom; window dragging
  made transform/rAF-based with an iframe shield after a loading
  Router page made drags stick — loading apps now show a truthful
  in-window spinner instead of looking frozen.
- Start menu restructured to true Win7: Pinned/Most-used with
  breathing room, All Services > at the bottom of the left pane,
  < Back to return, search from either view.

### Round 6 (Dec 27, 2026): wavy flag orb, real window resizing
Andrew: the orb "still doesn't look like the Windows 7 icon" — flat
squares in a blue circle. Redrawn with true wavy bezier panes,
per-pane gradients and gloss inside a clear glass sphere, matching his
taskbar reference; the same flag artwork now fills the macOS Dock
squircle. Windows gained Win7 edge/corner resize handles (the native
CSS resize grip was tiny and the iframe stole it), with per-app
size/position remembered server-side. The Router window could be
side-scrolled because the TP-Link page is wider than the window; the
shell now clips horizontal overflow and Router opens wide enough to fit.

## Round 7 (Dec 27, 2026, late morning)
- Drag-release shake fixed: window geometry now commits under
  `transition:none` with a forced reflow before the dragging class drops,
  so left/top maximize-transition can't animate the window back toward
  its old spot (seen on Subscription Tracker and Level, incl. diagonal).
- Desktop icons on a real grid: snap to nearest cell, drop-on-occupied
  swaps, unsaved icons fill first free cells — no more empty slot where
  a dragged icon used to live.
- Cmd/Ctrl+W closes the foreground app, then most-recently-used order;
  nothing open = browser tab closes as usual. (Cross-origin app frames
  keep their own keystrokes — honest limit.)
- App-not-webpage pass begins: Subscription Tracker and Level lose
  their in-app titles/subtitles and fill the window; Level renamed
  from all-caps "LEVEL" and its readout rows are fixed-height so the
  bubble never jumps when status text changes. Audit of remaining
  services' headers prepared for Andrew to prioritize.

## Round 8 (Dec 27, 2026): shell focus, Aero Peek, process Info
- Iframe focus curse fixed: clicking inside a window behind the
  foreground one now brings it forward, not just its title bar. The
  shell watches iframe focus/blur plus activeElement changes (clicks
  inside cross-origin app frames never reach the shell document), and
  blurs a stale frame when another window is raised so the next click
  always registers. Phone instances included.
- Taskbar hover previews (Win7 Aero Peek): hovering an open app's
  taskbar button shows a glass preview card (icon, title, running /
  minimized / foreground state at the window's real aspect ratio);
  hovering the card peeks the actual live window forward — even from
  minimized — while every other window becomes a transparent outline.
  An X appears on the card to close that window; clicking the card
  switches/restores. Honest limit: the card thumbnail is a scaled
  representation, not a live miniature — a true live thumbnail would
  need a second copy of the app (reloading it; Jukebox would restart)
  or screenshot capture that cross-origin frames block. Peek itself
  is fully live because it uses the real window element.
- Task Manager Processes: right-click a process for a Win7 context
  menu with Info, opening a closable Aero sub-window with live NUC
  process details (name, PID, command line, user, CPU, memory,
  runtime, parent, threads, state) from a read-only /proc endpoint.
  Deliberately no End Process anywhere in Processes or Info;
  Applications tab End Task for Aero apps stays.
- Task Manager bottom status tile (Processes / CPU Usage / Physical
  Memory) centered.

Dec 27, 2026 — ClearCast v1.1.0 (5788f2f): cured the "broken window" resize bug (Leaflet map never re-synced to its container; now ResizeObserver + invalidateSize on every resize/maximize/rotation), removed the in-app service-name header since the shell window title names it, and replaced the centered 680px phone column with an edge-to-edge grid — two-column dashboard on desktop with the radar stretching to fill, multi-column outlook on wide screens, single column preserved on phone. Radar data and controls unchanged.

Dec 27, 2026 — Password Studio v1.1.0 (commit 2435f0f): auto light/dark theme, in-app title removed, Single/Batch/OpenPuff panels side by side in one full-window desktop view (Single only on narrow screens), toggleable special-character pills and symbol-set pills, and generation only from each panel's New button. Andrew reported the dark-only narrow-column layout; Muse rebuilt and verified it.

Dec 27, 2026 — exact orb flag (v1.1.15): Andrew supplied a Vista/7 orb reference; Muse hand-traced the four wavy panes off the blue sphere (color masking alone grabbed sphere pixels under the blue pane), composited the extracted flag onto the shell glass sphere with gloss/shadow, hover/pressed glow preserved. Personal tailnet tribute asset — not for public portfolio screenshots. Same flag in the Mac Dock squircle icon.

Dec 27, 2026 — Aero app-ification wave 1 (10 services, re-capture verified same day; draft only, not published): the audit's worst offenders lose their in-app name headers (the Aero window title already names them) and fill maximized windows instead of floating as phone-width columns — Fishing App/FishDepth v2.4.0 (eebb55e, also fixed the "API KEY REQUIRED" watermarked map tiles, the audit's only blocker), Private PDF & Image Toolkit v2.1.0 (f7fcc7b), AI File Indexer v1.5.1 (4669b03, phone search overflow fixed), Windows VM v1.0.3 (03bb0d0, phone-rotate tip now phone-only), Compass v1.3.0 (df6ae8d, dial scales, desktop orientation-permission prompt gone), Snow Globe v1.11.0 (3984f8f, globe scales; desktop "Enable shake" motion prompt still showing in re-capture — live check owed), Podcast Queue v1.0.2 (76fcc97, phone search overflow fixed), QR Studio v1.0.4 (2454000, phone tabs wrap instead of overflowing), Duino-Coin Miner v1.0.3 (53f896f), Volume Flashlight v1.0.1 (b4b3393). Verified by re-capturing all 10 at desktop/maximized/phone with the audit harness and comparing against the pre-fix shots: 9 pass, 1 partial (Snow Globe shake prompt), no regressions. Full report: ~/workspace/aero-audit/AUDIT-2026-12-27.md §6 on Muse's VM.

Dec 27, 2026 — Aero app-ification wave 2 (10 more services, re-capture verified same day; draft only, not published): the next batch from the audit loses in-app name headers and fills maximized windows — Bird ID v1.0.3 (7c0cfbb, record card fills the window), Blood Pressure Tracker v1.1.6 (a3ec254, phone Print card shrunk to a button), Cell Radar v1.3.1 (8cf89bd, radar disc scales to window height, desktop orientation prompt gone), Cert Flashcard Trainer v1.1.1 (2725962, sidebar nav on desktop instead of the phone tab bar), Custom Charades v1.2.0 (038f421, deck grid fills maximized), Decibel Meter v1.3.0 (b06ee60, gauges scale maximized, phone regains time/chrono), Hitster Replacement v1.4.0 (addbea7, scanner + controls side by side), PaceRadar v1.0.0 (f55b06a, new private repo; grant banner shrunk to a compact enable button, camera frame fills maximized), Package Tracker v1.0.2 (6ed3cb9, order cards in a full-width grid), Porch Camera v0.4.6 (8481fa0, layout only — video dominates, controls as a rail/compact stack; access gates verified unchanged, tailnet admin view only in capture). Verified by re-capturing all 10 at desktop/maximized/phone with the audit harness and comparing against the pre-fix shots: 10 pass, 0 partial, no regressions; leftovers are cosmetic (status/telemetry strips, empty pre-action placeholders, headless camera/mic states needing a live check). Combined waves 1+2: 19 of 20 pass outright, Snow Globe's desktop shake prompt the only open item. Full report: ~/workspace/aero-audit/AUDIT-2026-12-27.md §7 on Muse's VM.
