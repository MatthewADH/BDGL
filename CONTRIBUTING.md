# Contributing to BDGL

You can contribute without a braille display. Reproduce a bug, write a test, improve an example, or explain where a game mechanic would be difficult to implement. If you use a braille display, reports about what you actually felt are especially useful.

## Report a bug or propose a feature

[Search existing issues](https://github.com/MatthewADH/BDGL/issues) first. If you find a match, add any new information there. Otherwise, [open an issue](https://github.com/MatthewADH/BDGL/issues/new).

For a bug, include the smallest steps that reproduce it, what you expected, what happened, and the BDGL revision you tested. Include the Python and operating system versions. For display or screen reader behavior, use the hardware reporting guide below. Remove personal information from logs before posting them.

For a feature, describe a game you want to build and what the player needs to feel or do. Open a discussion in an issue before changing the public API, adding a dependency, or introducing a new backend. Small fixes and documentation corrections can go straight to a pull request.

## Set up a development environment

Use Python 3.14 or later. The Windows backend requires wxPython. The automated Windows tests use real controls but do not require a screen reader or physical braille display. You can develop and test platform-independent code without wxPython.

If you plan to submit changes and do not have write access, fork the repository and clone your fork instead of the URL below. These examples use Windows Command Prompt.

```cmd
git clone https://github.com/MatthewADH/BDGL.git
cd BDGL
py -3.14 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -e ".[dev]"
python -m pip check
```

The editable installation uses the Python files in `src/bdgl/` directly. Reinstall after changing package metadata or dependencies. In a new Command Prompt, return to the repository root and run `.venv\Scripts\activate.bat` again. Run `deactivate` to leave the environment.

For a comparison with the initial Windows test run, replace the installation command above with:

```cmd
python -m pip install -e ".[dev]" "wxPython==4.3.2"
```

The initial Windows run used 64-bit Python 3.14.0, wxPython 4.3.2, pytest 9.2.0, Ruff 0.17.8, and mypy 2.5.0. It passed 159 tests and 75 subtests. The command pins only wxPython. These counts describe one run, not a limit on the test suite.

## Make a change

Work on a branch based on `main`. Keep each pull request focused on one change. For example:

```cmd
git switch -c fix/cursor-routing
```

- Keep drawing and geometry independent of wxPython, Windows APIs, and physical hardware. Put platform-specific imports in the appropriate backend.
- Leave game timing, state, and collision responses to the game developer.
- Annotate parameters and return types for public and private functions and methods under `src/`. Use `-> None` for methods that return nothing, including `__init__`.
- Add a regression test for a bug fix or an example of the expected behavior for a new feature. Update the relevant documentation when behavior changes.
- Make examples and diagnostics usable without sight. For example, describe a frame by cell index and raised dot numbers rather than relying on a screenshot or a string of braille characters alone.

## Run the checks

Run commands from the repository root with the virtual environment active. During development, run the tests related to your change. For example, to check mouse routing:

```cmd
python -m pytest -q tests/test_mouse_routing.py
```

Use these five checks to verify a code or configuration change:

```cmd
python -m compileall -q src
python -m ruff format --check src tests
python -m ruff check src tests
python -m mypy
python -m pytest -q -rs
```

These check compilation, formatting, lint rules, type annotations, and behavior, respectively. To apply formatting, run `python -m ruff format src tests` and review the diff. Do not apply unsafe lint fixes just to get a clean report.

Pytest runs both standalone tests and `unittest.TestCase` methods. Keep automated tests in `tests/`. Keep manual experiments in `experiments/` and out of default test discovery.

Tests that use real Windows controls should skip on other platforms. Guard Windows-only imports as well as the test classes so collection succeeds. Mock operating system calls when the behavior under test is independent of Windows. On Windows, a missing wxPython installation is a setup problem, not a reason to skip backend tests.

## Report hardware results

Run a manual hardware check when a change could affect what a player feels, hears, or controls. Automated tests can confirm which frame BDGL submitted, but not which dots reached the player's fingers.

Include the following in the issue or pull request:

- BDGL commit, Windows version, Python version, and wxPython version.
- Screen reader and version, braille table, cursor and context settings, display model, cell count, and connection type.
- Exact actions, expected result, observed result, and how often the issue occurred.

For routing tests, write down the intended sequence before pressing the buttons. Compare it with the recorded events in order, including repeated presses. State whether you used physical cell numbers or zero-based BDGL indices. For refresh tests, distinguish the requested frame interval from the updates you could feel.

For focus changes, switch to another application, read it with braille and speech, then return to the game. Report any stolen focus, stale frames, or settings you had to restore. Stop the test if it interferes with normal desktop access.

## Submit a pull request

Explain what changed, why it matters, and how someone else can verify it. Link any related issue. Include test results and clearly identify checks you could not run. Provide a text description of any relevant screenshots, video, or tactile output.

**The five checks must pass on Windows before a code or configuration change is merged into `main`.** They do not have to pass on every intermediate commit. Draft pull requests are welcome. If you do not have Windows or the relevant hardware, request help with verification in the pull request. A maintainer or another contributor can supply the missing results. For documentation-only changes, check the links and any instructions you changed.

## Project references

- [Requirements](REQUIREMENTS.md): what V1 is intended to support.
- [Architecture](ARCHITECTURE.md): how the library components fit together.
- [Roadmap](ROADMAP.md): milestone order and completion criteria.
- [Experiment results](experiments/Results.md): observations from earlier hardware and screen reader tests.
- [License](LICENSE): GNU General Public License v3.0.
