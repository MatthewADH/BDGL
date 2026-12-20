"""Windows native message interception utilities."""

import ctypes
import logging
from collections.abc import Callable
from ctypes import wintypes


# Windows window destruction message.
WM_NCDESTROY = 0x0082

# Pointer-sized integer types for 32-bit and 64-bit compatibility.
UINT_PTR = ctypes.c_size_t
INT_PTR = ctypes.c_ssize_t


class NativeMessageHook:
    """Observe native Windows messages for an existing window.

    Installs a subclass procedure on a Windows window or control,
    allowing a Python callback to observe incoming messages before
    normal Windows message processing occurs.

    The registered callback cannot consume or modify messages.
    Window destruction is handled internally by the hook.

    Installation and removal must occur on the thread that owns
    the native window.

    The owning component must retain the hook instance while it
    is installed to prevent garbage collection of the native
    callback.
    """

    def __init__(
        self,
        hwnd: int,
        callback: Callable[[int, int, int], None],
    ) -> None:
        """Initialize an uninstalled native message hook.

        Args:
            hwnd: Native Windows handle of the window to monitor.
            callback: Function accepting a message identifier,
                wParam, and lParam.
        """
        self._hwnd = hwnd
        self._callback = callback
        self._is_installed = False
        self._subclass_id = 1
        self._window_destroyed = False

        # Define the native subclass procedure signature.
        callback_type = ctypes.WINFUNCTYPE(
            INT_PTR,        # Return type (LRESULT)
            wintypes.HWND,  # Window handle
            wintypes.UINT,  # Message identifier
            UINT_PTR,       # wParam
            INT_PTR,        # lParam
            UINT_PTR,       # Subclass ID
            UINT_PTR,       # Reference data
        )

        # Load the Windows Common Controls library.
        self._comctl32 = ctypes.WinDLL("comctl32")

        # Configure SetWindowSubclass.
        self._set_window_subclass = self._comctl32.SetWindowSubclass
        self._set_window_subclass.argtypes = [
            wintypes.HWND,
            callback_type,
            UINT_PTR,
            UINT_PTR,
        ]
        self._set_window_subclass.restype = wintypes.BOOL

        # Configure RemoveWindowSubclass.
        self._remove_window_subclass = self._comctl32.RemoveWindowSubclass
        self._remove_window_subclass.argtypes = [
            wintypes.HWND,
            callback_type,
            UINT_PTR,
        ]
        self._remove_window_subclass.restype = wintypes.BOOL

        # Configure DefSubclassProc.
        self._def_subclass_proc = self._comctl32.DefSubclassProc
        self._def_subclass_proc.argtypes = [
            wintypes.HWND,
            wintypes.UINT,
            UINT_PTR,
            INT_PTR,
        ]
        self._def_subclass_proc.restype = INT_PTR

        # Retain the native callback to prevent garbage collection
        # while Windows holds a reference to its function pointer.
        self._native_callback = callback_type(self._subclass_proc)

    def _subclass_proc(
        self,
        hwnd: int,
        message: int,
        wparam: int,
        lparam: int,
        subclass_id: int,
        ref_data: int,
    ) -> int:
        """Process an incoming native Windows message.

        Notify the registered observer before forwarding the
        message for normal processing. Handle window destruction
        internally by uninstalling the hook.

        Exceptions raised during observation or cleanup are logged.

        Args:
            hwnd: Handle of the window receiving the message.
            message: Windows message identifier.
            wparam: Message-specific unsigned parameter.
            lparam: Message-specific signed parameter.
            subclass_id: Identifier of the subclass registration.
            ref_data: Application-defined subclass reference data.

        Returns:
            The result of normal Windows message processing.
        """
        try:
            if message == WM_NCDESTROY:
                self._window_destroyed = True
                try:
                    self.uninstall()
                finally:
                    # Retire the hook regardless of whether native
                    # removal succeeded. The window is being destroyed.
                    self._is_installed = False
            else:
                self._callback(message, wparam, lparam)
        except Exception:
            logging.exception("Native message processing failed")

        return self._def_subclass_proc(
            hwnd,
            message,
            wparam,
            lparam,
        )

    def install(self) -> None:
        """Install the native message hook.

        Does nothing if the hook is already installed.

        Raises:
            RuntimeError: If window destruction has been detected.
            OSError: If Windows fails to install the subclass.
        """
        if self._window_destroyed:
            raise RuntimeError(
                "Cannot install a hook on a destroyed window"
            )

        if self._is_installed:
            return

        if not self._set_window_subclass(
            self._hwnd,
            self._native_callback,
            self._subclass_id,
            0,
        ):
            raise OSError("SetWindowSubclass failed")

        self._is_installed = True

    def uninstall(self) -> None:
        """Remove the native message hook.

        Does nothing if the hook is not installed. If removal
        fails, the installation state remains unchanged.

        Raises:
            OSError: If Windows fails to remove the subclass.
        """
        if not self._is_installed:
            return

        if not self._remove_window_subclass(
            self._hwnd,
            self._native_callback,
            self._subclass_id,
        ):
            raise OSError("RemoveWindowSubclass failed")

        self._is_installed = False

    @property
    def is_installed(self) -> bool:
        """Return the tracked installation state of the hook."""
        return self._is_installed