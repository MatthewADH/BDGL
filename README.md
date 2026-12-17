# Braille Display Game Library

The Braille Display Game Library is a planned open-source Python library for developing graphics-based games for refreshable braille displays. Rather than using the display solely to present text, the library treats individual braille dots as pixels that can be raised or lowered to render interactive tactile graphics.

The goal is to give developers the tools to create games such as Pong, side-scrolling platformers, endless runners, and puzzles without having to implement braille display communication, rendering, or input handling themselves.

## Project status

The project is currently in the design and technical feasibility stage. The initial development target is Windows, using single-line, eight-dot braille displays. NVDA will be the primary screen reader used for initial development and testing, with the goal of supporting other screen readers through interchangeable backends.

The library is not yet available for installation. The features described below are development goals, not implemented functionality.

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

## Development

The first development milestone is to determine whether existing screen reader infrastructure can reliably render arbitrary braille dot patterns, update graphical frames in real time, and restore normal screen reader behavior when the game loses focus. Braille display input and cursor routing will also be investigated.

Once the appropriate input and output mechanisms are established, the core graphics library and example games will be developed and tested.

## Contributing

Feedback on the proposed architecture, braille display interoperability, tactile game design, and accessibility is welcome. The project's design documents provide a starting point for discussion and development.

## License

The Braille Display Game Library is licensed under the GNU General Public License v3.0 (GPL-3.0).

See the [LICENSE](LICENSE) file for the full license terms.



Note: This document was prepared by ChatGPT
