# Braille Display Game Library — Development Roadmap

Draft 0.1 | 2026-12-16

Milestones are dependency-ordered, not dated release promises. Requirements are in REQUIREMENTS.md; conceptual architecture is in ARCHITECTURE.md. The roadmap deliberately tests the most uncertain integration before building high-level features.

## Milestone 0 — Braille I/O feasibility

Goal: establish whether a Windows game can deliver exact braille graphics and recover normal screen reader operation without requiring a dedicated bridge.

Experiments:

- Encode all 256 possible eight-dot cell patterns; verify expected masks against Unicode.
- Test real NVDA output with ordinary tables, including contracted/uncontracted preferences; assess Unicode passthrough with full frames, repeated patterns, blanks and trailing blanks.
- Prototype a focused accessible Windows text control: investigate control labels, caret indicators, scrolling, frame updates without focus movement, and changing cell lengths.
- Compare an existing screen reader message API (NVDA Controller Client) against accessible control output. Check message lifetime and interference from alerts.
- Measure refresh rate, update latency, coalescing, CPU usage and input-to-output response on actual hardware. Set practical target metrics from observations.
- Test manual display length, focus switching, shutdown, crashes and display disconnection/reconnection. Do not leave persistent changes to the user's settings.
- Investigate cursor routing via caret-position events and other possibilities; test braille keys and chords with no required bridge. Record which events cannot be distinguished from ordinary keyboard/navigation events.
- Investigate speech announcements and external alert behavior without suppressing essential accessibility.
- Repeat representative output tests with JAWS or another Windows screen reader when available. Record versions, devices, tables and configuration.

Exit gate: an exact, usable frame output path, reliable focus handoff, manual length support and documented performance on NVDA. Prefer a bridge-free path. If it fails, revisit requirements with the project owner before adopting a bridge. If routing and other native braille inputs fail independently, document limitations and consider deferring them rather than sacrificing the no-bridge goal. Do not promise untested screen reader compatibility.

## Milestone 1 — Core graphics and geometry

Can proceed in parallel with feasibility work as an independent subsystem.

- Boolean Surface, dimensions and bounds handling.
- Primitive drawing operations, transformations, crop and blit/viewport operations.
- REPLACE, OR, AND, XOR compositing.
- Eight-dot encoder and decoder; exact Unicode conversion.
- Rect, optional Sprite, bounds and pixel-perfect collision functions.
- Virtual/recording backend or accessible frame dump for tests.

Exit gate: deterministic automated tests for all patterns, clipping, transforms, compositing, collision and multiple surface/display widths, without screen reader or hardware.

## Milestone 2 — Minimal playable application

- Choose Windows toolkit and implement ordinary window lifecycle/polling.
- Implement validated output backend from Milestone 0.
- Display abstraction, configured native size, present(), focus-based ownership.
- Keyboard events and state queries; optional action mappings and key repeat.
- Focus/close events; clear state and stop pending output on focus loss.
- Add braille input support where feasible, with capabilities and routing bounds.
- Build an original Pong-style example with developer-owned game loop and both collision approaches demonstrated where useful.

Exit gate: a playable, keyboard-operable tactile game that uses full native display width, works after Alt+Tab and restores screen reader behavior on exit. Record braille input availability explicitly.

## Milestone 3 — Text, speech and settings

- Define translator abstraction and investigate Liblouis packaging/table discovery.
- Rasterize the complete translated text into a sprite; test alignment, panning and clipping.
- Screen reader speech backend; validate access and noninterference with graphics.
- Settings registry, validation and persistence with defaults/shared/game-specific precedence.
- Common display, braille, audio, input and speech settings; game-defined settings and selection of exposed settings.
- Initial display length setup and later changes.

Exit gate: settings persist across launches and are shared/overridden predictably; text is correct for verified tables and languages, composes with graphics, and remains accessible. Unsupported configurations have clear behavior.

## Milestone 4 — Optional menus and basic audio

- Hierarchical, single-focused-item list menu; configurable navigation.
- Manual panning, separate browsing/editing modes, confirm/cancel.
- Action/submenu/toggle/choice/numeric controls plus read-only/text entry as specified during detailed design.
- Menu braille and speech announcements, independent preferences.
- Basic audio: effects, simultaneous playback, looped music, volume, pause/stop, stereo panning, shared settings.
- Integrate menus/settings/audio into the example game.

Exit gate: a player can configure the example game nonvisually without required native dialog boxes, cancel settings edits without losing prior preferences, browse long labels manually, and use basic audio.

## Milestone 5 — Example-driven API refinement

- Build an original endless runner/platformer example to exercise scrollable worlds and sprites.
- Build an original puzzle or turn-based example exercising discrete input, menus and routing where supported.
- Test multiple display lengths; include a short-display scenario.
- Refine API naming, error handling, lifecycle and docs based on actual developer experience.
- Resist adding scene graphs, physics or genre frameworks unless supported by real use cases; defer genre-specific modules beyond initial release.

Exit gate: examples require no shared game loop or scene model; APIs work across game styles.

## Milestone 6 — V1 release readiness

- Choose open-source license and document contribution guidelines, supported Python/Windows/screen reader versions and dependency licenses.
- Package distribution, test installation on a clean Windows environment, document any screen reader/table setup.
- Automated tests, accessible debugging/testing instructions, basic tutorial and reference docs.
- Document supported and unavailable backend capabilities, especially routing, key-state and alerts.
- Run focus/error recovery and tactile usability tests with real devices; record results and measured performance.
- Verify V1 requirements, explicitly approve any deferred capability, release library and reference examples.

Release criteria: correct raw patterns for supported configurations; native arbitrary lengths; dependable focus switching; usable real-time and turn-based examples; no required dedicated bridge unless project owner explicitly revisits this decision; keyboard input plus native braille input to the extent validated; accessible menu/settings workflow; basic audio; documented APIs, installation and tests.

## Post-V1 candidates

Multiline hardware, additional OS and screen reader backends, optional direct bridge, improved input capability, automated size detection, advanced audio, higher-level genre modules developed alongside games. Consider scene/entity helpers only when recurring needs justify them.

## Decision checkpoints

- D0: Screen reader output and braille input feasibility.
- D1: Window toolkit and backend selection.
- D2: Public API details, buffer semantics and capability model.
- D3: Translator and audio dependencies, shared settings persistence.
- D4: Packaging, license, support matrix and release metrics.

Document each substantial decision and rationale with a short architecture decision record. Keep this roadmap current as experiments change assumptions.


Note: This document was prepared by ChatGPT