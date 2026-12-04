"""The configurator's own fonts, from python/fonts, for this process only.

IBM Plex Sans for the window, Plex Mono for values, Archivo and Archivo Narrow
for the Virtual Pedal's stage look; the same as the web configurator's, as the
TTF files their makers publish, under the SIL Open Font License (the OFL-*.txt
beside them). Nothing is installed: on macOS CoreText registers them for this
process, on Windows and Linux customtkinter's FontManager loads them.

    load()            # once, before the first window; True if they loaded
    family("sans")    # "IBM Plex Sans", or "" for the system's font

A font that does not load leaves its family "", which Tk reads as the
system's own, so the window looks as it always did rather than failing.
"""

import ctypes
import ctypes.util
import os
import sys

FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")
FILES = ("IBMPlexSans-Regular.ttf", "IBMPlexSans-Bold.ttf",
         "IBMPlexMono-Medium.ttf", "Archivo-Regular.ttf", "ArchivoNarrow-Bold.ttf")
# role -> (family as Tk names it, the file that holds it). macOS groups a
# family's weights under one name; Windows gives a weight other than regular
# and bold a family of its own.
FAMILIES = {
    "sans": ("IBM Plex Sans", "IBMPlexSans-Regular.ttf"),
    "mono": ("IBM Plex Mono" if sys.platform == "darwin" else "IBM Plex Mono Medium", "IBMPlexMono-Medium.ttf"),
    "stage": ("Archivo", "Archivo-Regular.ttf"),
    "stage-display": ("Archivo Narrow", "ArchivoNarrow-Bold.ttf"),
}
_loaded = set()


def _mac_register(path: str) -> bool:
    try:
        ct = ctypes.cdll.LoadLibrary(ctypes.util.find_library("CoreText"))
        cf = ctypes.cdll.LoadLibrary(ctypes.util.find_library("CoreFoundation"))
        cf.CFURLCreateFromFileSystemRepresentation.restype = ctypes.c_void_p
        cf.CFURLCreateFromFileSystemRepresentation.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_bool]
        cf.CFRelease.argtypes = [ctypes.c_void_p]
        ct.CTFontManagerRegisterFontsForURL.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p]
        ct.CTFontManagerRegisterFontsForURL.restype = ctypes.c_bool
        raw = path.encode()
        url = cf.CFURLCreateFromFileSystemRepresentation(None, raw, len(raw), False)
        if not url:
            return False
        try:
            return bool(ct.CTFontManagerRegisterFontsForURL(url, 1, None))   # 1: this process
        finally:
            cf.CFRelease(url)
    except (OSError, AttributeError, TypeError):
        return False


def load() -> bool:
    """Register the fonts; True when every one of them loaded."""
    ok = True
    for name in FILES:
        path = os.path.join(FONT_DIR, name)
        if name in _loaded:
            continue
        if not os.path.exists(path):
            ok = False
            continue
        if sys.platform == "darwin":
            done = _mac_register(path)
        else:
            try:
                import customtkinter as ctk
                done = ctk.FontManager.load_font(path)
            except Exception:  # noqa: BLE001 - a font is never worth failing for
                done = False
        if done:
            _loaded.add(name)
        ok = ok and done
    return ok


def family(role: str) -> str:
    """The family for a role, or "" (the system's font) if its file did not load."""
    name, file = FAMILIES[role]
    return name if file in _loaded else ""
