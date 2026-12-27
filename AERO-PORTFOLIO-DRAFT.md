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
- Version: Service Launcher v1.1.1; commit hash stamped at publish.
