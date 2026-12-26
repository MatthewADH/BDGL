# Braille Display Game Library

The Braille Display Game Library is a open-source Python library for developing graphics-based games for refreshable braille displays. Rather than using the display solely to present text, the library treats individual braille dots as pixels that can be raised or lowered to render interactive tactile graphics.

The goal is to give developers the tools to create games such as Pong, side-scrolling platformers, endless runners, and puzzles without having to implement braille display communication, rendering, or input handling themselves.

## Project status

BDGL is in early development. The initial target is Windows with
single-line, eight-dot braille displays. NVDA is the primary screen
reader for development and testing.

The Windows backend can present Unicode braille frames and receive
cursor routing input. Testing with physical displays and screen readers
is ongoing. The graphics API is not yet ready for game development.

BDGL can be installed from source using Python 3.14 or later.
There is no public V1 release yet.

## Design philosophy

- **Graphics first:** Treat the braille display as a two-dimensional matrix of binary pixels.
- **Low-level first:** Provide essential graphics, input, and output tools rather than a full game engine.
- **Developer control:** Leave the game loop, game mechanics, object management, and application state to the developer.
- **Modularity:** Allow developers to use individual components independently.
- **Hardware abstraction:** Use the player's existing screen reader to handle braille display communication, with the goal of requiring no dedicated screen reader add-on.
- **Flexibility:** Support different display lengths, input devices, and game styles without imposing a fixed resolution or architecture.
- **Accessibility:** Provide accessible tools for both players and developers.

## Planned V1 features

- Pixel-level drawing on arbitrary-sized surfaces, with explicit frame presentation.
- Drawing primitives, sprites, compositing, scrolling viewports, and graphical transformations.
- Bounding-box and pixel-perfect collision detection.
- Support for single-line braille displays of different lengths.
- Unified event-based and state-based input, configurable action mappings, and keyboard shortcuts.
- Braille display input, particularly cursor routing buttons, where technically feasible without a dedicated bridge.
- Braille text rendering into sprites, with configurable translation preferences.
- Optional hierarchical menus and persistent user and game settings.
- Screen reader speech and basic audio playback.
- Seamless switching between the game and other Windows applications.

Future versions may introduce multiline braille display support, additional operating systems, and higher-level tools based on the needs of games developed with the library.

## Documentation

- [Requirements](REQUIREMENTS.md) — Project scope, functional and nonfunctional requirements, and V1 validation scenarios.
- [Architecture](ARCHITECTURE.md) — Proposed system design, modules, and technical decisions.
- [Development roadmap](ROADMAP.md) — Implementation milestones, feasibility experiments, and release criteria.

## Contributing

To set up a development environment, run the tests, or contribute
to BDGL itself, see the [contributor guide](CONTRIBUTING.md).

## License

The Braille Display Game Library is licensed under the GNU General Public License v3.0 (GPL-3.0).

See the [LICENSE](LICENSE) file for the full license terms.



Note: This document was prepared by ChatGPT
