"""Default folder for the files saved from 📦 Project outputs.

FeedLab saves them in an ``output`` folder inside its installation folder:

* Windows installer / portable zip: ``<FeedLab>\\output`` (next to ``python\\`` and ``app\\``);
* Linux AppImage: ``output`` next to the ``.AppImage`` file (the image itself is read-only);
* Linux package in /opt, or running from the sources: ``<folder>/output``.

When that folder cannot be written (installed for all users in Program Files, /opt, an AppImage in a
read-only folder…) the files go to ``Documents/FeedLab/output``, like the openEMS simulations.
``FEEDLAB_OUTPUT`` forces a folder (tests).
"""
from __future__ import annotations

import os
import subprocess
import sys
import uuid
from pathlib import Path

PKG = Path(__file__).resolve().parent            # .../feedlab
NAME = "output"


def install_dir() -> Path:
    """Folder where FeedLab is installed (or the AppImage file sits)."""
    appimage = os.environ.get("APPIMAGE")
    if appimage:
        return Path(appimage).resolve().parent
    app = PKG.parent                              # Windows: <inst>\app ; Linux: /opt/feedlab/app ; sources: repo
    if app.name.lower() == "app" and (app.parent / "python").is_dir():
        return app.parent
    return app


def documents_dir() -> Path:
    """Documents/FeedLab (or FEEDLAB_HOME), the same base folder as the openEMS simulations."""
    env = os.environ.get("FEEDLAB_HOME")
    if env:
        return Path(env)
    docs = None
    if os.name == "nt":
        try:                                       # real Documents folder (may be moved, e.g. to OneDrive)
            import ctypes
            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
                docs = Path(buf.value)
        except Exception:
            docs = None
    else:
        try:
            r = subprocess.run(["xdg-user-dir", "DOCUMENTS"], capture_output=True, text=True, timeout=3)
            v = r.stdout.strip()
            if r.returncode == 0 and v and Path(v) != Path.home():
                docs = Path(v)
        except Exception:
            docs = None
    return (docs or Path.home() / "Documents") / "FeedLab"


def writable(p: Path) -> bool:
    """True when the folder exists (or can be created) and a file can be written in it."""
    try:
        p.mkdir(parents=True, exist_ok=True)
        probe = p / f".feedlab_write_test_{uuid.uuid4().hex}"
        probe.write_bytes(b"")
        probe.unlink()
        return True
    except Exception:
        return False


def candidates() -> list[Path]:
    env = os.environ.get("FEEDLAB_OUTPUT")
    if env:
        return [Path(env)]
    return [install_dir() / NAME, documents_dir() / NAME, Path.home() / "FeedLab" / NAME]


def default_dir() -> tuple[Path, bool]:
    """(folder, fallback): the first writable folder; fallback=True when it is not the installation one."""
    cands = candidates()
    for i, c in enumerate(cands):
        if writable(c):
            return c, i > 0 and not os.environ.get("FEEDLAB_OUTPUT")
    raise OSError(f"no writable folder among: {', '.join(map(str, cands))}")


def save(files: dict[str, bytes], name: str) -> Path:
    """Write the files in <output>/<name>/ (files with the same name are replaced). Returns the folder."""
    base, _fb = default_dir()
    d = base / name
    d.mkdir(parents=True, exist_ok=True)
    for fn, data in files.items():
        (d / Path(fn).name).write_bytes(data if isinstance(data, (bytes, bytearray)) else str(data).encode("utf-8"))
    return d


def open_folder(p: Path) -> bool:
    """Open the folder in Explorer / the file manager (FeedLab runs on the user's own computer)."""
    try:
        if os.name == "nt":
            os.startfile(str(p))                    # noqa: S606
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(p)])
        else:
            env = os.environ.copy()
            for k in ("LD_LIBRARY_PATH", "PYTHONHOME", "PYTHONPATH"):   # AppImage: the file manager is the system's
                env.pop(k, None)
            subprocess.Popen(["xdg-open", str(p)], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False
