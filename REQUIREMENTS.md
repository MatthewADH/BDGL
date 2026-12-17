# Braille Display Game Library — Requirements

Draft 0.1 | 2026-12-16

## 1. Purpose

Create an open-source Python library for building graphics-based games on refreshable braille displays. Each braille dot is a binary graphical pixel. The library is a low-level development toolkit, closer in philosophy to LWJGL than to a full game engine.

Target developers should be able to create arcade games, endless runners, platformers, puzzle games, and turn-based games without implementing braille output or Windows input themselves. The modules may also be useful for non-game tactile graphics applications, without special architecture for that use case.

## 2. Scope and priorities

- **Required:** Windows-first, standalone focusable applications; single-line eight-dot braille displays with user-configurable cell length; hardware-independent pixel rendering; keyboard input; developer-owned game loop; optional reusable sprites, collision utilities, text, menus, settings, speech and basic audio.
- **High-priority feasibility goals:** No required screen reader add-on or dedicated bridge; native braille input, especially cursor routing; support for more than one screen reader. NVDA is the initial development and test target. Braille input can be deferred if it cannot reasonably be implemented without a bridge.
- **Optional:** Automatic display length detection. Its absence must not drive architectural decisions.
- **Deferred:** Multiline display implementation, other operating systems, game-specific frameworks, scene/entity management, full physics, an editor, networking, advanced audio, native hardware drivers.

The preferred V1 does not require a dedicated bridge. If exact, usable graphics cannot be delivered without one, revisit the design with the project owner rather than silently relaxing requirements.

## 3. Functional requirements

### Application and display

- APP-01: Games run as ordinary Windows windows, with normal focus switching.
- APP-02: While focused, the game controls braille graphics. On losing focus, closing, or crashing, normal screen reader interaction must resume without persistent changes to user settings.
- APP-03: Developers own the game loop, timing, scene/state logic, and pause behavior. Both event-driven and real-time games must be possible.
- DISP-01: Use the player's screen reader for physical display connectivity and drivers; hide screen reader specifics behind backend interfaces.
- DISP-02: Support arbitrary single-line display lengths, not just common 20-, 40-, or 80-cell devices. Let users enter the length on first run and change it in settings.
- DISP-03: Make automatic dimension detection optional.
- DISP-04: Provide explicit frame presentation. Drawing to a surface must not itself cause physical display updates.
- DISP-05: Preserve all eight-dot patterns exactly. Do not automatically scale or adapt a game's resolution. Developers choose how to lay out content for the configured display length.
- DISP-06: Expose current pixel dimensions and supported backend capabilities.

### Graphics

- GFX-01: Store pixels as a two-dimensional boolean matrix (raised=true; lowered=false).
- GFX-02: Zero-indexed coordinates, origin top-left, x increases right, y increases down.
- GFX-03: Arbitrary-sized off-screen surfaces, independent of physical display dimensions. Viewports are implemented by copying selected source regions.
- GFX-04: Provide get/set pixel, clear/fill, arbitrary lines, filled/outlined rectangles, copying, cropping, horizontal/vertical flips, 90-degree rotation, and inversion. A single public line primitive suffices.
- GFX-05: Support replace, OR, AND, XOR compositing.
- GFX-06: Individual drawing/compositing operations clip at target boundaries. Direct out-of-bounds pixel access raises an exception. This is not automatic resolution adaptation.
- GFX-07: An optional sprite associates a complete surface with position and graphical properties. Game-specific entities, motion behavior, state, and render order remain developer-owned.
- GFX-08: Provide bounding rectangle overlap and pixel-perfect raised-pixel overlap. Collision response remains developer-owned.

### Text and speech

- TXT-01: Translate a whole string to braille and rasterize it into a surface large enough to hold the complete result; return a positioned sprite. Clipping happens only during composition.
- TXT-02: Graphics text supports arbitrary pixel placement, including movement partially outside the display. Cell-aligned text is normally needed for conventional reading.
- TXT-03: Abstract braille translation. Support contracted/uncontracted preferences where available, language/table selection, and explicit table overrides. Game localization and braille translation are distinct concerns.
- TXT-04: Use the existing screen reader for speech in V1. Allow developers/users to configure speech and external alerts where the backend supports this; preserve system accessibility and restore normal behavior on focus loss.

### Input

- IN-01: Support event queues and state-based input queries, with an explicit polling interface.
- IN-02: Provide optional action mapping with multiple bindings per action, including individual keys, key combinations and braille chords where supported.
- IN-03: Support configurable key repetition with sensible defaults; do not double-repeat native events.
- IN-04: Provide cursor routing as a discrete event with cell index and pixel rectangle when technically feasible. Developers resolve overlap and ambiguity.
- IN-05: Expose backend capabilities; do not fabricate persistent key states from gesture-only inputs.
- IN-06: On focus loss stop receiving gameplay input, clear pressed states, release display control, and publish focus-lost events. The developer decides whether the game pauses.

### Menus and settings

- UI-01: Supply an optional hierarchical list menu modeled on braille display navigation, not a required native dialog-box interface.
- UI-02: Show one focused item at a time, with manual panning for long text; no automatic scrolling by default.
- UI-03: Up/down navigate, Enter opens/activates, Escape/back returns. Left/right pan in browsing mode and adjust values in explicitly entered editing mode. Confirm/cancel edits. Bindings are configurable.
- UI-04: Support actions, submenus, toggles, choices, numeric values, read-only items, and text entry where needed. Exact control set and text entry details remain to be designed.
- UI-05: Announce focused items by both braille and screen reader speech by default, with independent user preferences.
- SET-01: Provide persistent settings separate from menu presentation with precedence: library defaults, shared user preferences, game-specific overrides.
- SET-02: Developers choose which common settings are exposed, may add game-specific settings and may supply an alternative menu.
- SET-03: Common settings cover display length/backend; braille language/table/contractions; speech and alert preferences; audio levels; input bindings/repeat parameters.

### Audio

- AUD-01: Provide basic sound loading and playback, concurrent sounds, looping music, pause/stop, volume and stereo panning.
- AUD-02: Support master, music and effects levels. Advanced spatial audio and effects are deferred.

## 4. Nonfunctional requirements

- Modular, documented public APIs; rendering and geometry testable without hardware or screen reader.
- No imposed game loop, mandatory scene model, or game-specific framework.
- Prefer no additional player-side screen reader installation or configuration; document any required setup and limitations transparently.
- Accessible development/testing workflows, including nonvisual inspection and a virtual/recording output backend.
- Focus restoration, clean shutdown and fail-safe behavior must be tested with real hardware.
- Prioritize exact tactile output, responsiveness and predictable rendering. Numeric latency/update-rate criteria must be established by prototype measurements rather than assumed.
- Open-source distribution; license, Python versions, packaging, dependencies and compatibility matrix remain open.

## 5. V1 validation scenarios

- Pong: real-time graphics, input, collisions and sound.
- Endless runner: scrolling viewport, moving sprites and timing.
- Puzzle game: discrete events, turn-based rendering, selection and cursor routing if supported.
- Menu/settings demonstration: navigation, manual panning, edit confirmation/cancellation, persistence and speech.
- Hardware-independent tests across several lengths and arbitrary dimensions.
- Alt+Tab, closing/crashing the app and changing display lengths; ordinary screen reader use resumes correctly.

These are original test implementations, not reproductions of existing commercial game assets.



Note: This document was prepared using ChatGPT
