"""The double-click start of TavernCompass.app, installed as sitecustomize in its Python (tools/macapp.py).

The app's executable is that Python, so opened it has no script to run: this puts the program in its place
(~/Library/Application Support/TavernCompass/program, where updates can change it and leave the signed app whole),
starts the launcher there, TavernCompass.pyw, and exits, so that opening the app again starts it again. An app newer
than the program in place is staged as an update is (taverncompass/update.py): the launcher puts it in use, on trial.
Any other start (a script, -c, -m) is left alone.
"""
import os
import sys

MOVE = ("酒馆罗盘 TavernCompass", "先把它拖进“应用程序”文件夹，再从那里打开。\n\nMove it to the Applications folder, then open it from there.")


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def _key(version):
    try:
        return tuple(int(p) for p in version.split("."))
    except ValueError:
        return (0,)


def _copy(src, dest):
    import shutil
    shutil.rmtree(dest + ".tmp", ignore_errors=True)
    shutil.copytree(src, dest + ".tmp")
    shutil.rmtree(dest, ignore_errors=True)
    os.rename(dest + ".tmp", dest)


def install(seed, root):
    """Put the app's program in place: all of it when there is none, else as an update when it is newer."""
    new, upd = _read(os.path.join(seed, "BUILD")), os.path.join(root, ".update")
    if not os.path.isfile(os.path.join(root, "TavernCompass.pyw")):
        os.makedirs(os.path.dirname(root), exist_ok=True)
        _copy(seed, root)
    elif _key(new) > max(_key(_read(os.path.join(root, "BUILD"))), _key(_read(os.path.join(upd, "ready")))) \
            and new not in _read(os.path.join(upd, "bad")).split():
        os.makedirs(upd, exist_ok=True)
        _copy(seed, os.path.join(upd, new))
        with open(os.path.join(upd, "ready"), "w", encoding="utf-8") as f:
            f.write(new)


def alert(title, text):
    import ctypes
    cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    cf.CFStringCreateWithCString.restype = ctypes.c_void_p
    cf.CFStringCreateWithCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32]
    cf.CFUserNotificationDisplayAlert.argtypes = [ctypes.c_double, ctypes.c_ulong] + [ctypes.c_void_p] * 9
    strings = [cf.CFStringCreateWithCString(None, s.encode(), 0x08000100) for s in (title, text)]  # UTF-8
    cf.CFUserNotificationDisplayAlert(0, 1, None, None, None, *strings, None, None, None, ctypes.byref(ctypes.c_ulong()))


def start(app, data):
    if "/AppTranslocation/" in app:  # opened where it was downloaded: macOS runs a copy that is gone afterwards
        alert(*MOVE)
        return
    import subprocess
    root = os.path.join(data, "program")
    install(os.path.join(app, "Contents/Resources/program"), root)
    subprocess.Popen([sys.executable, os.path.join(root, "TavernCompass.pyw"), "--after", str(os.getpid())], cwd=root,
                     start_new_session=True, close_fds=True)


if sys.argv == [""] and os.path.basename(os.path.dirname(sys.executable)) == "MacOS":
    _data = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~/Library/Application Support"), "TavernCompass")
    try:
        start(os.path.dirname(os.path.dirname(os.path.dirname(sys.executable))), _data)
    except Exception as e:  # nowhere else to say it
        try:
            os.makedirs(_data, exist_ok=True)
            with open(os.path.join(_data, "error.log"), "a", encoding="utf-8") as _f:
                _f.write(f"could not start: {e!r}\n")
        except OSError:
            pass
    os._exit(0)
