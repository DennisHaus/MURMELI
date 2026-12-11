
# ===================================================== packages
# MURMELI installs its Python packages itself, once, with one pip
# call into its own folder (~/.rhinocode/murmeli-site), and puts
# that folder first on the path. Rhino's '# r:' mechanism is not
# used: it installs per script, each package with its
# dependencies and --upgrade into Rhino's shared environment, so a
# later install replaces numpy while numpy is loaded. On Windows
# that fails ("already loaded", "Starting a new context is not
# allowed") and Rhino marks the environment as corrupted.

# exact versions with ready-made wheels for Rhino's Python 3.9 on
# Windows, macOS (Apple silicon and Intel) and Linux; pip may only
# use wheels (newer lazrs has none for 3.9 and would be compiled
# from Rust source, which fails)
MURMELI_PACKAGES = [
    "numpy==2.0.2", "scipy==1.13.1", "laspy==2.6.1",
    "lazrs==0.8.1", "pillow==11.3.0", "imageio-ffmpeg==0.6.0",
]
MURMELI_PKG_TAG = "murmeli-packages-1"


def _murmeli_site():
    import os as _os
    import sys as _sys
    d = _os.path.join(_os.path.expanduser("~"), ".rhinocode",
                      "murmeli-site")
    if d in _sys.path:
        _sys.path.remove(d)
    _sys.path.insert(0, d)
    return d


def _rhino_python():
    """Python of Rhino 8's runtime (it has pip)."""
    import os as _os
    import glob as _glob
    base = _os.path.join(_os.path.expanduser("~"), ".rhinocode")
    for pat in ("py*-rh8/python.exe", "py*-rh8/python3.*",
                "py*-rh8/bin/python3*", "py*-rh8/python3"):
        for f in sorted(_glob.glob(_os.path.join(base, pat)),
                        reverse=True):
            if _os.path.isfile(f) and not f.endswith(".py"):
                return f
    return None


def _murmeli_pip(args, timeout=1800):
    """pip in Rhino's Python, in a separate process (files loaded
    in Rhino are never touched). -> (ok, log)."""
    import os as _os
    import subprocess as _sp
    py = _rhino_python()
    if py is None:
        try:
            from pip._internal.cli.main import main as _pm
            return _pm(args) == 0, ""
        except Exception as e:
            return False, str(e)
    flags = 0x08000000 if _os.name == "nt" else 0   # no window
    try:
        r = _sp.run([py, "-m", "pip"] + args, capture_output=True,
                    text=True, timeout=timeout, creationflags=flags)
    except Exception as e:
        return False, str(e)
    return r.returncode == 0, (r.stdout or "") + (r.stderr or "")


def _murmeli_say(msg):
    try:
        import Rhino as _R
        _R.RhinoApp.WriteLine(msg)
        _R.RhinoApp.Wait()
    except Exception:
        pass


def murmeli_packages():
    """Make sure the packages are there; install them once."""
    import os as _os
    import time as _time
    if _os.environ.get("MURMELI_SKIP_BOOT"):
        return
    d = _murmeli_site()
    tag = _os.path.join(d, MURMELI_PKG_TAG)
    if _os.path.isfile(tag):
        return
    _os.makedirs(d, exist_ok=True)
    lock = _os.path.join(d, "installing.lock")
    # another Rhino (or a crashed run) may be installing
    if _os.path.isfile(lock) and \
            _time.time() - _os.path.getmtime(lock) < 300:
        t_end = _time.time() + 300
        while _os.path.isfile(lock) and _time.time() < t_end:
            _time.sleep(1.0)
        if _os.path.isfile(tag):
            return
    with open(lock, "w") as f:
        f.write(str(_os.getpid()))
    try:
        _murmeli_say("MURMELI: installing its Python packages into "
                     + d + " (once, one or two minutes) ...")
        ok, log = _murmeli_pip(
            ["install", "--no-deps", "--upgrade",
             "--only-binary=:all:", "--disable-pip-version-check",
             "--no-warn-script-location", "--target", d]
            + MURMELI_PACKAGES)
        if not ok:
            raise ImportError(
                "MURMELI could not install its Python packages. "
                "pip said: " + log[-600:])
        with open(tag, "w") as f:
            f.write("\n".join(MURMELI_PACKAGES) + "\n")
        _murmeli_say("MURMELI: packages ready.")
    finally:
        try:
            _os.remove(lock)
        except Exception:
            pass


murmeli_packages()
