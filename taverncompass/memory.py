"""What Hearthstone shows but does not log, read from its memory (Windows): the lobby's five
tribes. Read-only: the process is opened for PROCESS_VM_READ alone and its modules are listed from
a Toolhelp snapshot; nothing is written, injected or hooked.

Hearthstone runs on Unity's Mono. The walk from Mono's root domain to a class's static fields and
an object's fields follows UnitySpy (MIT: hackf5/unityspy and its Hearthstone fork
Zero-to-Heroes/unity-spy-.net4.5; its notice is at the end of this file), with its Unity 6000.3 x64 offsets
(`OFF`). A Unity upgrade can move them: then `find_offsets` looks for them by what the structures must hold. If
that fails too, `Watcher.latest` stays None and the overlay goes on with the log alone (tribes from the cards seen).

Everything here reads through `read(address, size) -> bytes` (OSError when unreadable), so the
walk runs on Linux against a fake memory in the tests; only `Process` and `attach` are Windows.
"""
from __future__ import annotations

import ctypes
import struct
import sys
import threading
import time
from dataclasses import dataclass

from .events import TRIBES

IS_WIN = sys.platform == "win32"

# Unity 6000.3 x64 (UnitySpy's Unity6000_3_x64_PE_Offsets)
OFF = {
    "domain_assemblies": 160,  # MonoDomain: GSList of MonoAssembly*
    "assembly_name": 16, "assembly_image": 96,  # MonoAssembly: aname.name, image
    "class_cache": 1232, "hash_size": 24, "hash_table": 32,  # MonoImage: class_cache, a MonoInternalHashTable
    "class_kind": 27, "class_name": 72, "class_namespace": 80, "class_vtable_size": 92,
    "class_fields": 152, "class_runtime_info": 208, "class_generic": 240, "class_field_count": 256,
    "class_next": 264,  # MonoClass; next_class_cache: the hash table's chain
    "field_size": 32, "field_name": 8, "field_offset": 24,  # MonoClassField: type, name, parent, offset
    "runtime_vtables": 8, "vtable_methods": 72,  # MonoClassRuntimeInfo.domain_vtables; MonoVTable.vtable
    "array_length": 24, "array_data": 32,  # MonoArray
}
GINST = 3  # MonoClassKind of a generic instance (List<int>): its fields are the definition's


class Mono:
    """Mono's structures in a process's memory: classes of Assembly-CSharp by name, their static
    fields, and objects' fields by name."""

    def __init__(self, read, root_domain_fn: int, search: bool = False):
        """`root_domain_fn`: the address of mono_get_root_domain (`root_domain_function`). `search`: find the
        offsets instead of taking OFF."""
        self.read, self.off = read, dict(OFF)
        code = read(root_domain_fn, 7)
        if code[:3] != b"\x48\x8b\x05":  # mov rax, [rip + disp32]
            raise OSError("mono_get_root_domain is not the code it was")
        domain = self.ptr(root_domain_fn + 7 + struct.unpack("<i", code[3:7])[0])
        self._classes: dict[str, int] = {}
        self._fields: dict[tuple[int, str], tuple[int, bool]] = {}
        if search:
            self._find_offsets(domain, root_domain_fn)
        asm = self._assembly(domain + self.off["domain_assemblies"])
        self.image = asm and self.ptr(asm + self.off["assembly_image"])
        if not self.image:
            raise OSError("no Assembly-CSharp in the root domain")

    def _assembly(self, head: int) -> int:
        """Assembly-CSharp in the list that starts at `head`; 0 if it is not there."""
        node = self.ptr(head)
        for _ in range(1000):
            if not node:
                break
            asm = self.ptr(node)
            if asm and self.cstr(self.ptr(asm + self.off["assembly_name"])) == "Assembly-CSharp":
                return asm
            node = self.ptr(node + 8)
        return 0

    # --- what a Unity upgrade moved ---
    def _find_offsets(self, domain: int, code: int) -> None:
        """Set the offsets that differ between versions of Mono by what the structures must hold: a list with
        Assembly-CSharp in it, a hash table with as many classes as it says, fields that point back to their
        class, a static field that leads to an object of its own class. What lies next to one of these in every
        version (a class's namespace after its name) is taken from it."""
        off = self.off

        def where(offsets, holds, what: str) -> int:
            for o in offsets:
                try:
                    if holds(o):
                        return o
                except (OSError, struct.error):
                    pass
            raise OSError("no %s found" % what)

        off["domain_assemblies"] = where(range(0, 1024, 8), lambda o: self._assembly(domain + o), "list of assemblies")
        asm = self._assembly(domain + off["domain_assemblies"])
        heads: list[int] = []  # the first class of each bucket

        def class_cache(o: int) -> bool:
            image = self.ptr(asm + o)
            for at in range(0, 4096, 8):
                try:
                    *functions, size, count, table = struct.unpack("<QQQiiQ", self.read(image + at, 40))
                    if not (0 < size < 1_000_000 and 0 < count < 1_000_000 and all(abs(f - code) < 1 << 26 for f in functions)):
                        continue  # its hash functions are Mono's own code
                    heads[:] = [k for k in struct.unpack("<%dQ" % size, self.read(table, 8 * size)) if k]
                except (OSError, struct.error):
                    continue
                if heads:
                    off["class_cache"] = at
                    self._count = count
                    return True
            return False

        off["assembly_image"] = where(range(24, 512, 8), class_cache, "class cache")
        some = heads[:64]

        def names(o: int) -> bool:
            found = [self.cstr(self.ptr(k + o)) for k in some]
            return all(n and n.isprintable() and self.cstr(self.ptr(k + o + 8)).isprintable() for n, k in zip(found, some)) \
                and len(set(found)) > len(some) * 0.8  # a namespace repeats

        moved = where(range(16, 256, 8), names, "class name") - OFF["class_name"]
        for name in ("class_name", "class_namespace", "class_vtable_size"):
            off[name] = OFF[name] + moved

        def count_fields(k: int, first: int) -> int:
            for n in range(10000):
                try:
                    if self.ptr(first + n * off["field_size"] + 16) != k:
                        break
                except OSError:  # they end where readable memory does
                    break
            return n

        numbered: list = []  # classes and how many fields they have, where that can be seen

        def own_fields(o: int) -> bool:
            firsts = [(k, f) for k in heads[:256] if (f := self.ptr(k + o))]
            numbered[:] = [(k, n) for k, f in firsts if (n := count_fields(k, f)) and self.cstr(self.ptr(f + off["field_name"]))]
            return len(numbered) > len(firsts) / 2  # one without fields points anywhere

        off["class_fields"] = where(range(off["class_name"] + 16, 512, 8), own_fields, "fields of a class")

        def chained(o: int) -> bool:
            if sum(self.i32(k + o - 8) == n for k, n in numbered) <= len(numbered) / 2:  # their number is just before it
                return False
            n = 0
            for k in heads:
                while k:
                    n += 1
                    if n > self._count or not self.ptr(k + off["class_name"]):
                        return False
                    k = self.ptr(k + o)
            return n == self._count

        off["class_next"] = where(range(off["class_fields"] + 16, 640, 8), chained, "chain of classes")
        for name in ("class_field_count", "class_generic"):
            off[name] = OFF[name] - OFF["class_next"] + off["class_next"]
        self.image = self.ptr(asm + off["assembly_image"])
        self.find_class("")
        classes = list(self._classes.values())

        def vtables(o: int, among: list) -> list:
            found = []
            for k in among:
                try:
                    info = self.ptr(k + o)
                    if info and info != k and (v := self.ptr(info + off["runtime_vtables"])) and self.ptr(v) == k:  # k starts with itself
                        found.append((k, v))
                except OSError:
                    pass
            return found

        some = classes[::len(classes) // 2000 + 1]
        off["class_runtime_info"] = max(range(off["class_fields"] + 8, off["class_next"], 8), key=lambda o: len(vtables(o, some)))
        in_use = vtables(off["class_runtime_info"], classes)

        def own_instance(o: int) -> bool:
            off["vtable_methods"] = o
            for k, _ in in_use:
                try:
                    statics = [name for name, _, static in self.fields(k) if static]
                except OSError:
                    continue
                for name in statics:
                    try:
                        if (obj := self.static(k, name)) != k and self.class_of(obj) == k:
                            return True
                    except OSError:
                        pass
            return False

        off["vtable_methods"] = where(range(40, 160, 8), own_instance, "object in a static field")

    def ptr(self, a: int) -> int:
        return struct.unpack("<Q", self.read(a, 8))[0]

    def i32(self, a: int) -> int:
        return struct.unpack("<i", self.read(a, 4))[0]

    def cstr(self, a: int, limit: int = 256) -> str:
        if not a:
            return ""
        out = b""
        while len(out) < limit:
            try:
                chunk = self.read(a + len(out), 32)
            except OSError:  # the string ends near the end of readable memory
                chunk = self.read(a + len(out), 1)
            if b"\0" in chunk:
                return (out + chunk[:chunk.index(b"\0")]).decode("utf-8", "replace")
            out += chunk
        return out.decode("utf-8", "replace")

    def find_class(self, full_name: str) -> int:
        """A class of Assembly-CSharp ("GameState", "Hearthstone.HearthstoneJobs"); 0 if none.
        One walk of the image's class cache finds all its classes."""
        if not self._classes:
            base = self.image + self.off["class_cache"]
            size = struct.unpack("<I", self.read(base + self.off["hash_size"], 4))[0]
            if not 0 < size < 1_000_000:
                raise OSError("class cache size %d" % size)
            table = self.ptr(base + self.off["hash_table"])
            buckets = struct.unpack("<%dQ" % size, self.read(table, 8 * size))
            for k in buckets:
                for _ in range(10000):
                    if not k:
                        break
                    name, ns = struct.unpack("<QQ", self.read(k + self.off["class_name"], 16))
                    key = self.cstr(name)
                    if ns and (space := self.cstr(ns)):
                        key = space + "." + key
                    self._classes.setdefault(key, k)
                    k = self.ptr(k + self.off["class_next"])
        return self._classes.get(full_name, 0)

    def fields(self, klass: int) -> list[tuple[str, int, bool]]:
        """(name, offset, static) of the fields a class itself declares."""
        if self.read(klass + self.off["class_kind"], 1)[0] & 7 == GINST:
            klass = self.ptr(self.ptr(klass + self.off["class_generic"]))  # generic_class->container_class
        first, n = self.ptr(klass + self.off["class_fields"]), self.i32(klass + self.off["class_field_count"])
        out = []
        if first and 0 < n < 10000:
            raw = self.read(first, n * self.off["field_size"])
            for i in range(n):
                typ, name = struct.unpack_from("<QQ", raw, i * self.off["field_size"])
                if not typ:
                    break
                attrs = struct.unpack("<I", self.read(typ + 8, 4))[0]  # MonoType.attrs
                offset = struct.unpack_from("<i", raw, i * self.off["field_size"] + self.off["field_offset"])[0]
                out.append((self.cstr(name), offset, bool(attrs & 0x10)))
        return out

    def _field(self, klass: int, name: str) -> tuple[int, bool]:
        key = (klass, name)
        if key not in self._fields:
            found = next(((o, s) for n, o, s in self.fields(klass) if n == name), None)
            if found is None:
                raise OSError("no field %s" % name)
            self._fields[key] = found
        return self._fields[key]

    def static(self, klass: int, name: str) -> int:
        """The 8 bytes of a static field (a reference: the object's address); 0 while the class
        has no statics yet."""
        offset, static = self._field(klass, name)
        if not static:
            raise OSError("%s is not static" % name)
        info = self.ptr(klass + self.off["class_runtime_info"])
        if not info:
            return 0
        vtable = self.ptr(info + self.off["runtime_vtables"])
        if not vtable:
            return 0
        size = self.i32(klass + self.off["class_vtable_size"])
        data = self.ptr(vtable + self.off["vtable_methods"] + 8 * size)
        return self.ptr(data + offset) if data else 0

    def class_of(self, obj: int) -> int:
        return self.ptr(self.ptr(obj))  # object -> MonoVTable -> MonoClass

    def at(self, obj: int, name: str) -> int:
        """The address of an object's field."""
        return obj + self._field(self.class_of(obj), name)[0]

    def int_list(self, lst: int) -> list[int]:
        """The items of a List<int> (or of an int enum)."""
        if not lst:
            return []
        items, n = self.ptr(self.at(lst, "_items")), self.i32(self.at(lst, "_size"))
        if not items or not 0 <= n <= 1000:
            return []
        return list(struct.unpack("<%di" % n, self.read(items + self.off["array_data"], 4 * n)))


def root_domain_function(read, module: int) -> int:
    """The address of mono_get_root_domain, from the export table of the Mono module at `module`."""
    def u32(a):
        return struct.unpack("<I", read(a, 4))[0]
    pe = module + u32(module + 0x3C)
    if read(pe, 4) != b"PE\0\0" or read(pe + 24, 2) != b"\x0b\x02":  # PE32+
        raise OSError("not a 64-bit PE module")
    exports = module + u32(pe + 24 + 112)
    count, functions, names, ordinals = struct.unpack("<IIII", read(exports + 24, 16))
    for i in range(count):
        if read(module + u32(module + names + 4 * i), 21) == b"mono_get_root_domain\0":
            ordinal = struct.unpack("<H", read(module + ordinals + 2 * i, 2))[0]
            return module + u32(module + functions + 4 * ordinal)
    raise OSError("mono_get_root_domain is not exported")


@dataclass(frozen=True)
class Reading:
    game: int  # the address of this game's GameState: a new one each game (and reconnect)
    tribes: tuple = ()  # the lobby's tribes (CARDRACE names), all five or none


class Hearthstone:
    """What we read from one Hearthstone process."""

    def __init__(self, mono: Mono):
        self.mono = mono
        self.game_state = mono.find_class("GameState")
        if not self.game_state:
            raise OSError("no GameState class")
        self.instance()

    def instance(self) -> int:
        """The GameState of the game under way; 0 outside one."""
        gs = self.mono.static(self.game_state, "s_instance")
        if gs and self.mono.class_of(gs) != self.game_state:
            raise OSError("GameState.s_instance is no GameState")
        return gs

    def reading(self) -> Reading | None:
        m, gs = self.mono, self.instance()
        if not gs:
            return None
        ids = m.int_list(m.ptr(m.at(gs, "m_availableRacesInBattlegroundsExcludingAmalgam")))
        tribes = tuple(sorted(TRIBES[i] for i in ids if i in TRIBES)) if len(ids) == 5 else ()
        return Reading(gs, tribes if len(tribes) == 5 else ())


def hearthstone(read, root_domain_fn: int) -> Hearthstone:
    """A Hearthstone process, with the offsets we know or, when they do not fit, those found in it."""
    try:
        return Hearthstone(Mono(read, root_domain_fn))
    except OSError:
        return Hearthstone(Mono(read, root_domain_fn, search=True))


# --- Windows ---

PROCESS_VM_READ = 0x10
TH32CS_SNAPMODULE = 0x8
INVALID_HANDLE = ctypes.c_void_p(-1).value

if IS_WIN:
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                           ctypes.POINTER(ctypes.c_size_t)]
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

    user32 = ctypes.WinDLL("user32")
    user32.FindWindowExW.restype = wintypes.HWND
    user32.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]

    class MODULEENTRY32W(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("th32ModuleID", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("GlblcntUsage", wintypes.DWORD), ("ProccntUsage", wintypes.DWORD),
                    ("modBaseAddr", ctypes.c_void_p), ("modBaseSize", wintypes.DWORD),
                    ("hModule", wintypes.HMODULE), ("szModule", ctypes.c_wchar * 256),
                    ("szExePath", ctypes.c_wchar * 260)]
    kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                    ctypes.POINTER(wintypes.DWORD)]
    kernel32.Module32FirstW.argtypes = kernel32.Module32NextW.argtypes = [
        wintypes.HANDLE, ctypes.POINTER(MODULEENTRY32W)]


def game_path(pid: int) -> str | None:
    """The program's file, if this process is Hearthstone."""
    h = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION: only its path
    if not h:
        return None
    try:
        path = ctypes.create_unicode_buffer(1024)
        ok = kernel32.QueryFullProcessImageNameW(h, 0, path, ctypes.byref(wintypes.DWORD(1024)))
        return path.value if ok and path.value.lower().endswith("\\hearthstone.exe") else None
    finally:
        kernel32.CloseHandle(h)


def find_pid() -> int | None:
    """The Hearthstone on this desktop, by its window: a list of all processes takes 15 ms, this a few microseconds."""
    hwnd, pid = None, wintypes.DWORD()
    while hwnd := user32.FindWindowExW(None, hwnd, "UnityWndClass", None):
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if game_path(pid.value):
            return pid.value
    return None


def find_module(pid: int, name: str = "mono-2.0-bdwgc.dll") -> int | None:
    h = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, pid)
    if not h or h == INVALID_HANDLE:
        return None
    try:
        e = MODULEENTRY32W(dwSize=ctypes.sizeof(MODULEENTRY32W))
        ok = kernel32.Module32FirstW(h, ctypes.byref(e))
        while ok:
            if e.szModule.lower() == name.lower():
                return e.modBaseAddr
            ok = kernel32.Module32NextW(h, ctypes.byref(e))
        return None
    finally:
        kernel32.CloseHandle(h)


class Process:
    """A process opened for reading its memory, nothing else."""

    def __init__(self, pid: int):
        self.pid = pid
        self.handle = kernel32.OpenProcess(PROCESS_VM_READ, False, pid)
        if not self.handle:
            raise OSError("cannot open process %d: error %d" % (pid, ctypes.get_last_error()))

    def read(self, address: int, size: int) -> bytes:
        buf = ctypes.create_string_buffer(size)
        got = ctypes.c_size_t()
        if not kernel32.ReadProcessMemory(self.handle, address, buf, size, ctypes.byref(got)) or got.value != size:
            raise OSError("cannot read %d bytes at %#x" % (size, address))
        return buf.raw

    def close(self) -> None:
        if self.handle:
            kernel32.CloseHandle(self.handle)
            self.handle = None


def attach() -> tuple[Process, Hearthstone] | None:
    """The running Hearthstone, ready to read; None if it is not running (or Mono not loaded yet)."""
    pid = find_pid()
    module = find_module(pid) if pid else None
    if not module:
        return None
    p = Process(pid)
    try:
        return p, hearthstone(p.read, root_domain_function(p.read, module))
    except Exception:
        p.close()
        raise


class Watcher:
    """Reads Hearthstone's memory every `period` seconds on a background thread while it runs;
    `latest()` is the last reading (None outside a game or when reading fails)."""

    def __init__(self, period: float = 2.0, attach=attach, running=None):
        self.period, self._attach = period, attach
        self._running = running or (lambda pid: find_pid() == pid)  # is this Hearthstone process still there
        self._latest: Reading | None = None
        self.problem: str | None = None  # why reading failed, once: the app logs it
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="memory", daemon=True)

    def start(self) -> Watcher:
        self._thread.start()
        return self

    def latest(self) -> Reading | None:
        return self._latest

    def close(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        proc = hs = None
        failures, retry_at = 0, 0.0
        while not self._stop.wait(self.period):
            if hs is None and time.monotonic() < retry_at:
                continue
            try:
                if hs is None:
                    found = self._attach()
                    if found is None:  # not running
                        self._latest, failures = None, 0
                        continue
                    proc, hs = found
                self._latest = hs.reading()
                failures = 0
            except Exception as e:
                self._latest = None
                if proc is not None and not self._running(proc.pid):  # it quit: nothing wrong with the reader
                    proc.close()
                    proc = hs = None
                    failures = 0
                    continue
                failures += 1  # once: Hearthstone starting; three in a row: the offsets no longer fit
                if failures >= 3 and self.problem is None:
                    self.problem = "%s: %s" % (type(e).__name__, e)
                if hs is None or failures >= 3:
                    if proc is not None:
                        proc.close()
                    proc = hs = None
                    retry_at = time.monotonic() + min(300, 10 * failures)
        if proc is not None:
            proc.close()


# UnitySpy (https://github.com/hackf5/unityspy) and its Hearthstone fork
# (https://github.com/Zero-to-Heroes/unity-spy-.net4.5), from which the Mono walk and offsets above are taken:
#
# The MIT License (MIT)
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
