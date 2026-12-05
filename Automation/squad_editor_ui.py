"""Windows input for Squad Editor, guarded by foreground and screenshot checks."""
import argparse
import ctypes
from ctypes import wintypes
import time
from pathlib import Path

import pyautogui
import pyperclip
import win32gui
import win32ui
from PIL import Image
from pywinauto import Desktop


def capture_hwnd(handle):
    """Capture an editor window when the desktop composition bitmap is blank."""
    x, y, right, bottom = win32gui.GetWindowRect(handle)
    width, height = right-x, bottom-y
    handle_dc = win32gui.GetWindowDC(handle)
    source = win32ui.CreateDCFromHandle(handle_dc)
    target = source.CreateCompatibleDC()
    bitmap = win32ui.CreateBitmap()
    bitmap.CreateCompatibleBitmap(source, width, height)
    target.SelectObject(bitmap)
    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
        user32.PrintWindow.restype = wintypes.BOOL
        if not user32.PrintWindow(handle, target.GetSafeHdc(), 3):
            raise RuntimeError("Windows could not render the editor window screenshot")
        pixels = bitmap.GetBitmapBits(True)
        return Image.frombytes("RGB", (width, height), pixels, "raw", "BGRX"), x, y
    finally:
        target.DeleteDC()
        win32gui.DeleteObject(bitmap.GetHandle())
        source.DeleteDC()
        win32gui.ReleaseDC(handle, handle_dc)


def editor_windows():
    """Enumerate every visible top-level window owned by an UnrealEditor process."""
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [EnumWindowsProc, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.IsWindowVisible.argtypes = [ctypes.c_void_p]
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
    user32.GetWindowThreadProcessId.restype = ctypes.c_ulong
    user32.GetWindowTextLengthW.argtypes = [ctypes.c_void_p]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    user32.GetClassNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    user32.GetClassNameW.restype = ctypes.c_int
    user32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_long * 4)]
    kernel.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_bool, ctypes.c_ulong]
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.QueryFullProcessImageNameW.argtypes = [ctypes.c_void_p, ctypes.c_ulong,
                                                   ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_ulong)]
    kernel.QueryFullProcessImageNameW.restype = ctypes.c_bool
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    found = []

    def visit(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return True
        process = kernel.OpenProcess(0x1000, False, pid.value)  # QUERY_LIMITED_INFORMATION
        if not process:
            return True
        try:
            path_buf = ctypes.create_unicode_buffer(32768)
            path_len = ctypes.c_ulong(len(path_buf))
            if not kernel.QueryFullProcessImageNameW(process, 0, path_buf,
                                                      ctypes.byref(path_len)):
                return True
            if Path(path_buf.value).name.casefold() != "unrealeditor.exe":
                return True
            title_len = user32.GetWindowTextLengthW(hwnd)
            title_buf = ctypes.create_unicode_buffer(max(title_len + 1, 2))
            user32.GetWindowTextW(hwnd, title_buf, len(title_buf))
            class_buf = ctypes.create_unicode_buffer(512)
            user32.GetClassNameW(hwnd, class_buf, len(class_buf))
            rect = (ctypes.c_long * 4)()
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            found.append({"handle": int(hwnd), "pid": pid.value,
                          "path": path_buf.value, "title": title_buf.value,
                          "class_name": class_buf.value,
                          "rect": tuple(rect), "visible": True})
        finally:
            kernel.CloseHandle(process)
        return True

    if not user32.EnumWindows(EnumWindowsProc(visit), 0):
        raise ctypes.WinError(ctypes.get_last_error())
    desktop = Desktop(backend="win32")
    for meta in found:
        try:
            meta["window"] = desktop.window(handle=meta["handle"]).wrapper_object()
        except Exception:
            meta["window"] = None
    return found


class Editor:
    def __init__(self, handle, title=None, activate=False):
        matches = [m for m in editor_windows() if m["handle"] == handle
                   and (title is None or m["title"] == title)]
        if len(matches) != 1 or matches[0]["window"] is None:
            raise RuntimeError("Expected one visible UnrealEditor top-level window for the supplied handle/title")
        self.meta = matches[0]
        self.window = matches[0]["window"]
        self.title = matches[0]["title"]
        if activate:
            self.activate()
        else:
            self.foreground()

    def activate(self):
        # Only activate a window that was just re-identified as a visible UnrealEditor HWND.
        current = {m["handle"]: m for m in editor_windows()}.get(self.meta["handle"])
        if current is None or current["pid"] != self.meta["pid"] or current["title"] != self.title:
            raise RuntimeError("Target window changed before activation")
        if active_handle() == self.meta["handle"]:
            self.foreground()
            return
        try:
            self.window.set_focus()
        except RuntimeError:
            # set_focus may activate the HWND before its GUI idle wait times out.
            if active_handle() != self.meta["handle"]:
                raise
        end = time.monotonic() + 4
        while time.monotonic() < end:
            if active_handle() == self.meta["handle"]:
                self.foreground()
                return
            time.sleep(.1)
        raise RuntimeError("Windows did not confirm the target as foreground")

    def foreground(self, allow_owned_popup=False):
        current = {m["handle"]: m for m in editor_windows()}.get(self.meta["handle"])
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        active = active_handle()
        active_window = next((m for m in editor_windows() if m["handle"] == active), None) if allow_owned_popup else None
        target_ok = active == self.meta["handle"]
        popup_ok = (
            active_window is not None
            and active_window["pid"] == self.meta["pid"]
            and active_window["class_name"] == self.meta["class_name"] == "UnrealWindow"
            and not active_window["title"]
            and self.owns_window(active, user32)
        )
        if (current is None or current["pid"] != self.meta["pid"]
                or current["title"] != self.title or current["class_name"] != self.meta["class_name"]
                or not (target_ok or popup_ok)):
            raise RuntimeError("Squad Editor target is not foreground (or active Slate popup is not owned by it)")

    def owns_window(self, handle, user32):
        user32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
        user32.GetWindow.restype = wintypes.HWND
        while handle:
            handle = user32.GetWindow(handle, 4)  # GW_OWNER
            if handle == self.meta["handle"]:
                return True
        return False

    def capture(self, allow_owned_popup=False):
        self.foreground(allow_owned_popup=allow_owned_popup)
        rect = self.window.rectangle()
        x, y = max(0, rect.left), max(0, rect.top)
        desktop_width, desktop_height = pyautogui.size()
        width = min(rect.right, desktop_width) - x
        height = min(rect.bottom, desktop_height) - y
        if width <= 0 or height <= 0:
            raise RuntimeError("Window is outside the primary display")
        image = pyautogui.screenshot(region=(x, y, width, height))
        center = image.crop((width//8, height//8, width*7//8, height*7//8)).convert("L")
        low, high = center.getextrema()
        if high-low < 5:
            window, origin_x, origin_y = capture_hwnd(self.meta["handle"])
            left, top = x-origin_x, y-origin_y
            image = window.crop((left, top, left+width, top+height))
        self.foreground(allow_owned_popup=allow_owned_popup)
        return image, x, y

    def locate(self, template):
        screenshot, x, y = self.capture()
        with Image.open(template) as image:
            matches = list(pyautogui.locateAll(image.convert("RGB"), screenshot.convert("RGB")))
        if len(matches) != 1:
            raise RuntimeError(f"Expected one visible match for {template}, found {len(matches)}")
        center = pyautogui.center(matches[0])
        return x + center.x, y + center.y

    def wait_for(self, template):
        end = time.monotonic() + 6
        while True:
            self.foreground()
            try:
                return self.locate(template)
            except pyautogui.ImageNotFoundException:
                if time.monotonic() >= end:
                    raise RuntimeError(f"Result not visible: {template}") from None
                time.sleep(.2)


def active_handle():
    user32 = ctypes.WinDLL("user32")
    user32.GetForegroundWindow.restype = wintypes.HWND
    return user32.GetForegroundWindow()


def physical_ctrl(key):
    user32 = ctypes.WinDLL("user32")
    user32.keybd_event(0x11, 0, 0, 0)
    try:
        user32.keybd_event(ord(key), 0, 0, 0)
        user32.keybd_event(ord(key), 0, 2, 0)
    finally:
        user32.keybd_event(0x11, 0, 2, 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("list", "focus", "screenshot", "point", "click", "drag", "value", "paste", "copy"))
    parser.add_argument("--handle", type=int)
    parser.add_argument("--title")
    parser.add_argument("--x", type=int)
    parser.add_argument("--y", type=int)
    parser.add_argument("--button", choices=("left", "right", "double"), default="left")
    parser.add_argument("--target", type=Path)
    parser.add_argument("--destination", type=Path)
    parser.add_argument("--after", type=Path)
    parser.add_argument("--file", type=Path)
    args = parser.parse_args()
    if args.action == "list":
        for meta in editor_windows():
            print({k: v for k, v in meta.items() if k != "window"})
        return
    if args.handle is None:
        parser.error("--handle is required")
    editor = Editor(args.handle, args.title, activate=args.action != "list")
    if args.action == "focus":
        print("FOREGROUND_CONFIRMED", editor.meta)
        return
    if args.action in ("screenshot", "point"):
        if not args.file:
            parser.error("--file is required (screenshot path)")
        before, left, top = editor.capture()
        if args.action == "screenshot":
            before.save(args.file)
            return
        if args.x is None or args.y is None:
            parser.error("--x and --y are required for point")
        if not (left <= args.x < left + before.width and top <= args.y < top + before.height):
            raise RuntimeError("Coordinate is outside the verified Editor screenshot")
        if args.target and editor.locate(args.target) != (args.x, args.y):
            raise RuntimeError("Screenshot template did not confirm the input coordinate")
        before.save(args.file.with_stem(args.file.stem + "_before"))
        editor.foreground()
        user32 = ctypes.WinDLL("user32")
        user32.WindowFromPoint.argtypes = [wintypes.POINT]
        user32.WindowFromPoint.restype = wintypes.HWND
        hit = user32.WindowFromPoint(wintypes.POINT(args.x, args.y))
        if hit != editor.meta["handle"] and not editor.owns_window(hit, user32):
            raise RuntimeError("Another window covers the target point")
        if args.button == "double":
            pyautogui.doubleClick(args.x, args.y, interval=.10)
        else:
            pyautogui.moveTo(args.x, args.y)
            editor.foreground()
            pyautogui.mouseDown(button=args.button)
            try:
                time.sleep(.15)
            finally:
                pyautogui.mouseUp(button=args.button)
        time.sleep(.5)
        editor.capture(allow_owned_popup=True)[0].save(args.file)
        return
    if not args.target or not args.after:
        parser.error("--target and --after screenshots are required for input")
    if args.action in ("value", "paste", "copy") and not args.file:
        parser.error("--file is required")
    if args.action == "drag" and not args.destination:
        parser.error("--destination is required")
    content = args.file.read_text(encoding="utf-8-sig") if args.action in ("value", "paste") else None
    target = editor.locate(args.target)
    destination = editor.locate(args.destination) if args.action == "drag" else None
    old_clipboard = pyperclip.paste() if args.action in ("value", "paste", "copy") else None
    try:
        editor.foreground()
        if args.action == "drag":
            pyautogui.moveTo(*target)
            editor.foreground()
            pyautogui.dragTo(*destination, duration=.7)
        else:
            pyautogui.click(*target)
            editor.foreground()
            if args.action in ("value", "paste"):
                pyperclip.copy(content)
                editor.foreground()
                if args.action == "value":
                    physical_ctrl("A")
                    editor.foreground()
                physical_ctrl("V")
                if args.action == "value":
                    editor.foreground()
                    pyautogui.press("enter")
            elif args.action == "copy":
                sentinel = "SwagaCup clipboard copy pending"
                pyperclip.copy(sentinel)
                editor.foreground()
                physical_ctrl("C")
        editor.wait_for(args.after)
        if args.action == "copy":
            copied = pyperclip.paste()
            if not copied.strip() or copied == sentinel:
                raise RuntimeError("Copy produced no clipboard text")
            args.file.write_text(copied, encoding="utf-8")
    finally:
        if old_clipboard is not None:
            pyperclip.copy(old_clipboard)


if __name__ == "__main__":
    main()


