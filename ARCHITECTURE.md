# Braille Display Game Library — Architecture

Draft 0.1 | 2026-12-16

This is a conceptual architecture, not a finalized public API or a claim that hardware integration has been demonstrated. See REQUIREMENTS.md for scope and ROADMAP.md for the order of experiments and implementation.

## 1. Design principles

Low-level first; graphics first; developer-controlled timing and game state; native display dimensions; modular subsystems; optional convenience layers. Windows and single-line displays are the V1 implementation targets. Geometry and graphics must not depend on Windows or the shape of a physical device.

## 2. Component relationships

Textual representation of dependencies (arrows point toward the service used):

    Game application (owns logic, loop and state)
      -> Window / input polling
      -> Graphics: Surface, Sprite, Rect, collision
      -> Display: presentation -> cell encoder -> output backend -> screen reader -> hardware
      -> Input: event queue / key state / action mapping <- input sources
      -> Optional text renderer -> translator -> braille cells -> Surface -> Sprite
      -> Optional menus -> input, display, text, speech, settings
      -> Settings registry -> persistence
      -> Audio playback
      -> Speech backend -> screen reader

Screen readers retain hardware drivers and connectivity. Display and braille input backends are separable; a portable output path may not provide raw braille input. Backend selection and capabilities remain hidden behind stable, small public interfaces.

Suggested package boundaries (names are provisional): graphics, display, input, window, text, settings, ui, audio, speech. Do not create subdivisions solely for this diagram.

## 3. Graphics model

### Surface

A rectangular, arbitrary-sized, two-dimensional boolean matrix. The API uses (x, y), stored as rows indexed [y][x]. It supports pixels, fills, lines, rectangles, copies/crops, blitting, flips, rotations and inversion. A surface can exist without a physical display; it may represent a world, sprite image or off-screen buffer.

A public primitive that writes beyond the target bounds clips its coverage; direct pixel get/set rejects invalid coordinates, including negative indices. An explicitly requested viewport or crop is distinct from automatic resolution adaptation. No implicit scaling to the hardware.

Compositing truth table (source S, destination D):

- REPLACE: S
- OR: S or D
- AND: S and D
- XOR: S xor D

Only the intersecting region is affected. REPLACE copies lowered pixels as well as raised; OR preserves underlying raised dots where a source dot is lowered.

### Sprite and geometry

- Sprite: complete Surface, x/y position, derived width/height/bounds, visibility and compositing mode. Move and draw operations are graphical only; developer-defined objects may hold sprites or use their own representation.
- Rect: reusable rectangular geometry. Recommend half-open bounds [x, x+width) and [y, y+height) to avoid edge-touch false collisions; confirm in the detailed API design.
- Collision: standalone bounding overlap and pixel overlap functions. Intersect bounds first, then compare raised pixels at common world coordinates. A collision query does not change state or apply a response. Visibility behavior in collision queries remains to be decided.

### Display and encoding

A Display has physical dimensions and a presentation surface (or accepts a correctly sized surface). The developer can explicitly blit a world viewport or sprite onto it. Calling present() delivers a frame; no draw operation implicitly presents. Wrong-sized frame handling should be explicit, not silently rescaled. Exact signature and resource lifecycle are to be finalized.

For an eight-dot cell, local (x,y) and dot numbering are:

    y=0: 1 4
    y=1: 2 5
    y=2: 3 6
    y=3: 7 8

A single-line N-cell display has width 2*N, height 4. For cell rows R, the conceptual logical dimensions are 2*N by 4*R, subject to future hardware geometry.

Encode each 2-by-4 region as an 8-bit mask with bit (dot number - 1). For Unicode output, code point = 0x2800 + mask. The inverse is useful for testing and text rasterization. This is not a promise that a screen reader will preserve these characters on a physical display.

## 4. Window, focus and backend strategy

The Window abstraction supplies a focusable Windows application and an explicit poll_events() mechanism. It reports focus/close events and supports the developer's own loop.

Candidate output approaches, in evaluation order:

1. Accessible text control exposing the frame as Unicode braille patterns. No dedicated bridge; may naturally follow application focus.
2. Existing screen reader message APIs (e.g. NVDA Controller Client). No dedicated bridge; message lifetime, competing output and frame rates must be measured.
3. Dedicated bridge / direct braille API as a future or exception path only if necessary. Not the intended V1 dependency.

Known risks: translation may modify patterns, screen reader labels/cursor/selection may consume cells, redraws may be coalesced, alerts may replace frames, and input events may not be exposed. Configuration profiles are a possible NVDA-specific setup fallback, not a mandatory architecture.

Conceptual output backend contract: initialize/close, acquire/release, present cell masks, report capabilities, optionally report dimensions. For the text path, acquire/release might simply reflect window focus; the interface does not imply exclusive hardware access.

On focus gain obtain game output ownership when supported; on loss stop rendering to the physical display and restore ordinary screen reader output; stop/cancel pending writes that could overwrite another application's content. On close/crash recover without leaving system preferences or device ownership altered. Test failure paths. A backend that cannot meet these focus guarantees must be documented and evaluated before release.

User-entered length is the fallback even when detection is not available. Display changes must notify game code. The library must not assume that all displays expose all buttons, simultaneous input or key releases.

## 5. Input

Pipeline: device/window input source -> normalized events -> event queue and state tracker -> optional action mappings -> game polling. Support keys, combinations, braille chords and cursor routing where available. Distinguish real press/release events from discrete gestures. A gesture-only device can trigger an action event, not a fabricated held state.

Event concepts: key down/up/repeat, braille chord, routing, text entry, focus, close, display change. Exact names are provisional.

Routing index c on a single-line display corresponds to rectangle (2*c, 0, 2, 4); bounds are in display coordinates, not world coordinates. Games apply viewport offsets themselves and resolve any ambiguity. A text control's caret change is only a candidate routing signal; prove that it distinguishes actual routing from ordinary caret changes.

Repeat policy: usable defaults and adjustable delay/rate or disable; avoid duplicate OS repeats. Polling must service OS events; implement any underlying callback/queue machinery without forcing a developer loop. On focus loss clear pressed-state tracking and release game input capture. Decide queue overflow, transition ordering and repeat timing during implementation.

## 6. Translation and speech

Translation converts complete ordinary text into braille cells, respecting selected code/table; rasterization converts those cells into a full-size boolean surface; TextRenderer returns a Sprite. Position anywhere, but align to cell boundaries for conventional readability. Menus and instructions may use screen reader native text mechanisms where suitable, without requiring Windows dialogs.

Candidate translator: Liblouis, behind a translator interface. Investigate packaging its native library and tables on Windows, metadata/table selection, unknown characters and language-specific behavior. A missing preferred table should be reported or resolved deliberately, not silently substituted. Game localization is separate from braille code selection.

Speech uses the player's screen reader through an appropriate backend. Avoid speaking every graphical frame. Menu announcements and configurable external speech/alert behavior depend on supported APIs. Default choices should preserve accessibility; do not globally mute the screen reader without a safe restoration path.

## 7. Menus and settings

Optional menu controller uses a tree of items and two explicit interaction modes:

- Browsing: Up/down select, Enter opens a submenu or activates an action/enters editing, Escape returns; left/right pan the selected text.
- Editing: left/right adjust supported values or use appropriate text entry; Enter confirms, Escape cancels. Exact behavior for actions versus settings is to be specified.

One focused item is presented at a time; long content pans manually; optional progress indicator must not crowd the display. Speech and braille are enabled by default, independently configurable. Menu processing consumes input supplied by the application and rendering is explicit (no separate mandatory loop).

Settings registry separates typed definitions/defaults, validation, storage and menu presentation. Resolution order: defaults < shared preferences < per-game overrides. A developer may hide library settings, add their own or implement an alternative interface. Persist validated changes; confirmation/cancellation must not accidentally overwrite a stored value. Storage format, per-game identifiers, file paths, migrations, override reset and error handling are open.

## 8. Audio

Optional basic audio abstraction: sound asset loading, concurrent sound handles, playback, pause/stop, looping, volume and stereo panning. Settings provide master, music and effects levels. No mandatory audio engine selection yet.

## 9. Indicative developer usage (not finalized)

    window = Window()
    display = window.display
    world = Surface(200, 4)
    player = Sprite(Surface(3, 2), x=10, y=1)

    while not window.should_close():
        window.poll_events()
        # Game-owned logic and timing; input event/state queries.
        # Compose viewport and sprites into display's surface.
        display.present()

No automatic game-state transitions, scene graph, entity lifecycle, physics or scheduler.

## 10. Testing and open design decisions

A virtual/recording backend should expose exact frame contents in an accessible format. Test encoding all 256 patterns, boundaries, compositing, viewport copying, sprite movement, collision, translation, menu/editing state, settings precedence and input handling independently of hardware. Real hardware is needed to measure tactile refresh and verify focus handoff, input and exact cell output.

Open decisions include Windows window toolkit, no-bridge backend feasibility, braille input capture and key coverage, exact public signatures, thread/queue mechanics, performance thresholds, packaging and dependencies, license, Python support policy and storage format. Detailed subsystem design follows empirical feasibility testing.

## 11. Technical references

- Unicode Braille Patterns: https://www.unicode.org/charts/PDF/U2800.pdf
- Liblouis Python bindings: https://liblouis.io/documentation/liblouis/Python-bindings.html
- Liblouis Unicode mapping table: https://github.com/liblouis/liblouis/blob/master/tables/unicode-braille.utb
- UEB Grade 1 passthrough example: https://github.com/liblouis/liblouis/blob/master/tables/en-ueb-g1.ctb
- NVDA user guide / application-specific profiles: https://api.nvaccess.org/documentation/userGuide.html
- NVDA Controller Client: https://github.com/nvaccess/nvda/blob/master/extras/controllerClient/readme.md
- NVDA Direct Braille proposal (not a guaranteed released external API): https://github.com/nvaccess/nvda/issues/19843

These are sources for candidate approaches discussed during design, not test results or proof of compatibility.


Note: This document was prepared using ChatGPT
