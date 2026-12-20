"""Unit tests for NativeMessageHook using mocked Win32 functions.

Assumes NativeMessageHook loads comctl32.dll during construction with
ctypes.WinDLL and uses the public interface defined in Step 3. No native
window or wxPython application is required.
"""

import ctypes
import importlib
import logging
from unittest.mock import Mock

import pytest


HWND = 0x1234
WM_KEYDOWN = 0x0100
WM_NCDESTROY = 0x0082


@pytest.fixture
def setup_hook(monkeypatch):
    """Provide an uninstalled hook, an observer, and mocked Win32 functions."""
    dll = Mock()
    dll.SetWindowSubclass.return_value = 1
    dll.RemoveWindowSubclass.return_value = 1
    dll.DefSubclassProc.return_value = 123

    loader = Mock(return_value=dll)

    # Substitute the DLL loader so no real Win32 function is called.
    monkeypatch.setattr(ctypes, "WinDLL", loader, raising=False)

    # On non-Windows systems, emulate the native callback factory.
    # This tests Python behavior, not the Windows calling convention.
    if not hasattr(ctypes, "WINFUNCTYPE"):
        monkeypatch.setattr(
            ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE, raising=False
        )

    native = importlib.import_module("bdgl.backends.windows.native")

    # Also support modules using "from ctypes import WinDLL".
    if hasattr(native, "WinDLL"):
        monkeypatch.setattr(native, "WinDLL", loader)

    observer = Mock()
    hook = native.NativeMessageHook(HWND, observer)

    yield hook, observer, dll


def installed_callback(hook, dll):
    """Retrieve the registered native callback and its subclass data."""
    hook.install()
    hwnd, proc, subclass_id, ref_data = (
        dll.SetWindowSubclass.call_args.args
    )
    assert hwnd == HWND

    return proc, subclass_id, ref_data


def dispatch(hook, dll, msg=WM_KEYDOWN, wparam=0x41, lparam=1):
    """Simulate Windows invoking the installed subclass procedure."""
    proc, subclass_id, ref_data = installed_callback(hook, dll)
    return proc(HWND, msg, wparam, lparam, subclass_id, ref_data)


def test_initial_state(setup_hook):
    hook, observer, dll = setup_hook

    assert hook.is_installed is False
    dll.SetWindowSubclass.assert_not_called()
    observer.assert_not_called()


def test_successful_install(setup_hook):
    hook, _, dll = setup_hook

    hook.install()

    dll.SetWindowSubclass.assert_called_once()
    assert hook.is_installed is True

    hwnd, proc, subclass_id, ref_data = (
        dll.SetWindowSubclass.call_args.args
    )
    assert hwnd == HWND
    assert callable(proc)


def test_repeated_install_is_harmless(setup_hook):
    hook, _, dll = setup_hook

    hook.install()
    hook.install()

    dll.SetWindowSubclass.assert_called_once()
    assert hook.is_installed is True


def test_failed_install(setup_hook):
    hook, _, dll = setup_hook
    dll.SetWindowSubclass.return_value = 0

    with pytest.raises(OSError):
        hook.install()

    assert hook.is_installed is False

    # A failed installation should not prevent a later retry.
    dll.SetWindowSubclass.return_value = 1
    hook.install()
    assert hook.is_installed is True


def test_successful_uninstall(setup_hook):
    hook, _, dll = setup_hook
    proc, subclass_id, _ = installed_callback(hook, dll)

    hook.uninstall()

    dll.RemoveWindowSubclass.assert_called_once_with(
        HWND, proc, subclass_id
    )
    assert hook.is_installed is False


def test_uninstall_before_install_is_harmless(setup_hook):
    hook, _, dll = setup_hook

    hook.uninstall()

    dll.RemoveWindowSubclass.assert_not_called()
    assert hook.is_installed is False


def test_repeated_uninstall_is_harmless(setup_hook):
    hook, _, dll = setup_hook
    hook.install()

    hook.uninstall()
    hook.uninstall()

    dll.RemoveWindowSubclass.assert_called_once()
    assert hook.is_installed is False


def test_failed_uninstall_preserves_installed_state(setup_hook):
    hook, _, dll = setup_hook
    hook.install()
    dll.RemoveWindowSubclass.return_value = 0

    with pytest.raises(OSError):
        hook.uninstall()

    assert hook.is_installed is True

    # Retain the registration until removal actually succeeds.
    dll.RemoveWindowSubclass.return_value = 1
    hook.uninstall()
    assert hook.is_installed is False


def test_reinstall_after_uninstall(setup_hook):
    hook, _, dll = setup_hook

    hook.install()
    hook.uninstall()
    hook.install()

    assert hook.is_installed is True
    assert dll.SetWindowSubclass.call_count == 2
    assert dll.RemoveWindowSubclass.call_count == 1


def test_observer_receives_message_parameters(setup_hook):
    hook, observer, dll = setup_hook

    dispatch(hook, dll, WM_KEYDOWN, 0x41, 1)

    observer.assert_called_once_with(WM_KEYDOWN, 0x41, 1)


def test_message_is_forwarded_exactly_once(setup_hook):
    hook, _, dll = setup_hook

    dispatch(hook, dll, WM_KEYDOWN, 0x41, 1)

    dll.DefSubclassProc.assert_called_once_with(
        HWND, WM_KEYDOWN, 0x41, 1
    )


def test_observer_runs_before_normal_processing(setup_hook):
    hook, observer, dll = setup_hook
    order = []

    def observe(*args):
        order.append("observer")

    def forward(*args):
        order.append("forward")
        return 123

    observer.side_effect = observe
    dll.DefSubclassProc.side_effect = forward

    dispatch(hook, dll)

    assert order == ["observer", "forward"]


@pytest.mark.parametrize("result", [0, 123, -123])
def test_native_result_is_preserved(setup_hook, result):
    hook, _, dll = setup_hook
    dll.DefSubclassProc.return_value = result

    assert dispatch(hook, dll) == result


def test_pointer_sized_parameters_are_preserved(setup_hook):
    hook, observer, dll = setup_hook
    bits = ctypes.sizeof(ctypes.c_void_p) * 8
    wparam = (1 << bits) - 1
    lparam = -(1 << (bits - 1))

    dispatch(hook, dll, WM_KEYDOWN, wparam, lparam)

    observer.assert_called_once_with(WM_KEYDOWN, wparam, lparam)
    dll.DefSubclassProc.assert_called_once_with(
        HWND, WM_KEYDOWN, wparam, lparam
    )


def test_observer_failure_does_not_interrupt_processing(
    setup_hook, caplog
):
    hook, observer, dll = setup_hook
    observer.side_effect = RuntimeError("Test observer failure")
    dll.DefSubclassProc.return_value = -42

    with caplog.at_level(logging.ERROR):
        result = dispatch(hook, dll)

    assert result == -42
    observer.assert_called_once()
    dll.DefSubclassProc.assert_called_once_with(
        HWND, WM_KEYDOWN, 0x41, 1
    )
    assert any(
        record.levelno >= logging.ERROR for record in caplog.records
    )


def test_destroy_message_removes_hook_and_is_forwarded(setup_hook):
    hook, _, dll = setup_hook
    proc, subclass_id, ref_data = installed_callback(hook, dll)

    result = proc(HWND, WM_NCDESTROY, 0, 0, subclass_id, ref_data)

    dll.RemoveWindowSubclass.assert_called_once_with(
        HWND, proc, subclass_id
    )
    dll.DefSubclassProc.assert_called_once_with(
        HWND, WM_NCDESTROY, 0, 0
    )
    assert result == 123
    assert hook.is_installed is False

    # Explicit cleanup after window destruction must not remove it twice.
    hook.uninstall()
    dll.RemoveWindowSubclass.assert_called_once()


def test_destroy_cleanup_precedes_forwarding(setup_hook):
    hook, _, dll = setup_hook
    order = []

    def remove(*args):
        order.append("remove")
        return 1

    def forward(*args):
        order.append("forward")
        return 123

    dll.RemoveWindowSubclass.side_effect = remove
    dll.DefSubclassProc.side_effect = forward

    dispatch(hook, dll, WM_NCDESTROY, 0, 0)

    assert order == ["remove", "forward"]

def test_failed_removal_during_destruction(setup_hook):
    hook, _, dll = setup_hook
    dll.RemoveWindowSubclass.return_value = 0

    result = dispatch(hook, dll, WM_NCDESTROY, 0, 0)

    assert hook.is_installed is False
    assert result == 123

    dll.RemoveWindowSubclass.assert_called_once()
    dll.DefSubclassProc.assert_called_once_with(
        HWND, WM_NCDESTROY, 0, 0
    )

    # No additional native removal attempt should occur.
    hook.uninstall()
    dll.RemoveWindowSubclass.assert_called_once()

@pytest.mark.parametrize("removal_result", [0, 1])
def test_cannot_reinstall_after_destruction(
    setup_hook, removal_result
):
    hook, _, dll = setup_hook
    dll.RemoveWindowSubclass.return_value = removal_result

    dispatch(hook, dll, WM_NCDESTROY, 0, 0)

    with pytest.raises(RuntimeError):
        hook.install()

    dll.SetWindowSubclass.assert_called_once()
    assert hook.is_installed is False
