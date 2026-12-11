# r: numpy
# r: scipy
# r: laspy
# r: lazrs
# r: pillow
# r: imageio-ffmpeg
"""
MURMELI 0 Installer - INSTALLER
Rhino 8 Grasshopper Script component (Python 3)

Installs all MURMELI 1.0 components in one step. Drop this user
object on the canvas, set 'install' to True and restart Rhino.
The components are copied into the Grasshopper User Object
folder (subfolder MURMELI). numpy, scipy and laspy are installed
with the first run, so the other components start faster.

Older MURMELI versions (0.8, 0.9) show up as a second tab
'Murmeli'. With 'remove_old' their files are moved into the
folder MURMELI_0.x_backup next to the User Object folder.
Nothing is deleted.

INPUTS
  install     bool   Toggle or Button: True = install
  overwrite   bool   replace files that differ (default True)
  remove_old  bool   move MURMELI 0.x files to a backup folder
                     (default False)
  folder      str    other User Object folder (optional)
  icons       int    0 = automatic (default): black on
                     Windows; on macOS white in dark mode,
                     black in light mode; 1 = black, 2 = white
OUTPUTS
  success, installed, skipped, failed, moved, info
"""

import os
import sys
import base64
import shutil
import struct
import zlib
import traceback

VERSION = "1.0"
BUILD = "dev"          # set by build_installer.py
SUBFOLDER = "MURMELI"
BACKUP = "MURMELI_0.x_backup"

DESCRIPTIONS = {
    "install": "True = install MURMELI 1.0 (Toggle or Button).",
    "overwrite": "Replace existing files that differ. Default "
                 "True.",
    "remove_old": "Move MURMELI 0.x files (user objects and .ghpy "
                  "libraries) into a backup folder. Nothing is "
                  "deleted. Default False.",
    "folder": "Install into this User Object folder instead of "
              "the default one (optional).",
    "icons": "0 = automatic (default): always black on "
             "Windows; on macOS white in dark mode and black in "
             "light mode, like the menu text. 1 = always black, "
             "2 = always white. On macOS, run the installer "
             "again after switching between light and dark.",
    "success": "True when every file was installed.",
    "installed": "Files written.",
    "skipped": "Files already up to date or kept "
               "(overwrite = False).",
    "failed": "Files that could not be written, with the reason.",
    "moved": "Old MURMELI files moved to the backup folder.",
    "info": "What happened and what to do next.",
}

OLD_LIBS = [
    "251010_MURMELI__RefinedContours_"
    "24805b051ffd4a12a7b03b4688d06083.ghpy",
    "251010_MURMELI_SimpleContours_"
    "6bff68c1a6134825839667512d6ed3ac.ghpy",
    "251013_MURMELI_ImportXYZ_"
    "8af99e71119f46a7a60db4cf8b58a847.ghpy",
    "250812_MURMELI_2_CombinePts_"
    "ff8cd17e6ce04cfa98b3babbee20cc61.ghpy",
    "250818_MURMELI_1_ImportDXF_"
    "2cfa4d36bb424fd9a113d056ac97e9f6.ghpy",
    "251021_FaceDown_445161d53fe040ae846318ba050eabf5.ghpy",
    "250812_MURMELI_2_PointThinner_"
    "_85487ce9c82d44f0875bda88a0736393.ghpy",
]


# ------------------------------------------------------------
# inputs and descriptions
# ------------------------------------------------------------

def get_opt(name, default):
    v = globals().get(name, None)
    if isinstance(v, (list, tuple)):
        v = v[0] if v else None
    return default if v is None else v


def set_descriptions():
    try:
        comp = ghenv.Component
        for p in list(comp.Params.Input) + \
                list(comp.Params.Output):
            d = DESCRIPTIONS.get(p.NickName.lower()) or \
                DESCRIPTIONS.get(p.Name.lower())
            if d and p.Description != d:
                p.Description = d
        comp.Message = "MURMELI " + VERSION
    except Exception:
        pass


# ------------------------------------------------------------
# folders
# ------------------------------------------------------------

def gh_folders(custom):
    """User Object and Libraries folder of this Grasshopper."""
    if custom:
        uo = os.path.abspath(custom)
        return uo, None
    try:
        import Grasshopper
        uo = str(Grasshopper.Folders.DefaultUserObjectFolder)
        lib = str(Grasshopper.Folders.DefaultAssemblyFolder)
        if uo:
            return uo.rstrip("\\/"), lib.rstrip("\\/")
    except Exception:
        pass
    if sys.platform.startswith("win"):
        root = os.path.join(os.environ["APPDATA"], "Grasshopper")
    else:
        base = os.path.expanduser(
            "~/Library/Application Support/McNeel/Rhinoceros/"
            "8.0/Plug-ins")
        root = None
        if os.path.isdir(base):
            for n in sorted(os.listdir(base)):
                if n.startswith("Grasshopper"):
                    root = os.path.join(base, n)
                    break
        if root is None:
            raise Exception("Grasshopper folder not found, use "
                            "the 'folder' input.")
    return (os.path.join(root, "UserObjects"),
            os.path.join(root, "Libraries"))


# ------------------------------------------------------------
# old versions: read the category of a .ghuser
# ------------------------------------------------------------

def _s7(b, p):
    n, shift = 0, 0
    while True:
        c = b[p]
        p += 1
        n |= (c & 0x7F) << shift
        shift += 7
        if c < 0x80:
            break
    return b[p:p + n].decode("utf-8", "replace"), p + n


def ghuser_category(path):
    """Category of a user object, None if unreadable."""
    try:
        raw = open(path, "rb").read()
        b = zlib.decompress(raw, -15)
        _, p = _s7(b, 0)
        n_items = struct.unpack_from("<i", b, p + 4)[0]
        p += 12
        for _ in range(n_items):
            name, p = _s7(b, p)
            t = struct.unpack_from("<i", b, p + 4)[0]
            p += 8
            if t == 10:
                v, p = _s7(b, p)
                if name == "Category":
                    return v
            elif t in (20, 37):
                n = struct.unpack_from("<i", b, p)[0]
                p += 4 + n
            elif t == 9:
                p += 16
            elif t in (3, 5, 36):
                p += 4
            elif t in (1, 2):
                p += 1
            elif t == 6:
                p += 8
            else:
                return None
    except Exception:
        return None
    return None


def find_old(uo, lib):
    """MURMELI 0.x files: category 'Murmeli' and old .ghpy."""
    old = []
    if os.path.isdir(uo):
        for dp, dns, fns in os.walk(uo):
            dns[:] = [d for d in dns if d != SUBFOLDER]
            for fn in fns:
                if not fn.lower().endswith(".ghuser"):
                    continue
                p = os.path.join(dp, fn)
                if ghuser_category(p) == "Murmeli":
                    old.append(p)
    if lib and os.path.isdir(lib):
        for fn in os.listdir(lib):
            low = fn.lower()
            if low.endswith(".ghpy") and (
                    fn in OLD_LIBS or "murmeli" in low):
                old.append(os.path.join(lib, fn))
    return old


def move_old(files, uo, lib):
    root = os.path.join(os.path.dirname(uo), BACKUP)
    moved, failed = [], []
    for p in files:
        part = "Libraries" if lib and p.startswith(lib) \
            else "UserObjects"
        base = lib if part == "Libraries" else uo
        rel = os.path.relpath(p, base)
        dst = os.path.join(root, part, rel)
        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.exists(dst):
                os.remove(dst)
            shutil.move(p, dst)
            moved.append(dst)
        except Exception as e:
            failed.append("{}: {}".format(p, e))
    return moved, failed, root


# ------------------------------------------------------------
# install
# ------------------------------------------------------------

def comp_number(fn):
    """'MURMELI 67 Astra 2 Rig.ghuser' -> 67 (else 0)."""
    try:
        return int(fn.split()[1])
    except Exception:
        return 0


def installed_version(target):
    p = os.path.join(target, "MURMELI_version.txt")
    try:
        return open(p).read().strip()
    except Exception:
        return None


def save_self(target, overwrite):
    """Put this installer into the tab MURMELI > 0 Installer."""
    p = os.path.join(target, "MURMELI 00 Installer.ghuser")
    if os.path.exists(p) and not overwrite:
        return "Installer already in the tab 0 Installer."
    try:
        import Grasshopper as gh
        comp = ghenv.Component
        uo = gh.Kernel.GH_UserObject()
        d = uo.Description
        d.Name = "MURMELI Installer"
        d.NickName = "Install"
        d.Description = comp.Description
        d.Category = "MURMELI"
        d.SubCategory = "0 Installer"
        uo.Exposure = gh.Kernel.GH_Exposure.primary
        uo.Icon = comp.Icon_24x24
        uo.SetDocumentObject(comp)
        uo.Path = p
        uo.SaveToFile()
        return "Installer added to the tab 0 Installer."
    except Exception as e:
        return "Installer not added to the tab ({}).".format(e)


def dark_mode():
    """True when Rhino draws light text on a dark background.
    Only on macOS: on Windows the ribbon icons stay black."""
    if not sys.platform.startswith("darwin"):
        return False
    try:
        import Rhino
        return bool(Rhino.Runtime.HostUtils.RunningInDarkMode)
    except Exception:
        pass
    try:
        import Eto.Drawing as ed
        c = ed.SystemColors.ControlText
        return (c.R + c.G + c.B) / 3.0 > 0.5
    except Exception:
        return False


def do_install(overwrite, remove_old, custom, icons=0):
    uo, lib = gh_folders(custom)
    target = os.path.join(uo, SUBFOLDER)
    os.makedirs(target, exist_ok=True)
    msg = ["User Object folder: " + uo]
    before = installed_version(target)
    if before:
        msg.append("Installed before: MURMELI " + before)
    b_old = before.split()[-1] if before and " " in before else ""
    if b_old and BUILD != "dev" and b_old > BUILD:
        # an older installer (e.g. the copy in the tab) must not
        # replace or retire a newer installation
        msg.append("This installer (build {}) is older than the "
                   "installed MURMELI (build {}). Nothing changed. "
                   "Use the newest installer.".format(BUILD, b_old))
        return False, [], [], [], [], msg
    done, kept, failed = [], [], []
    white = icons == 2 or (icons == 0 and dark_mode())
    msg.append("Icons: {} ({})".format(
        "white" if white else "black",
        "chosen" if icons in (1, 2) else
        "follows macOS" if sys.platform.startswith("darwin")
        else "Windows: black"))
    for fn, chunks in (PAYLOAD_W if white else PAYLOAD):
        p = os.path.join(target, fn)
        try:
            data = base64.b64decode("".join(chunks))
            if os.path.exists(p):
                same = open(p, "rb").read() == data
                if same or not overwrite:
                    kept.append(p)
                    continue
            with open(p, "wb") as f:
                f.write(data)
            done.append(p)
        except Exception as e:
            failed.append("{}: {}".format(fn, e))
    if not failed:
        with open(os.path.join(target, "MURMELI_version.txt"),
                  "w") as f:
            f.write("{} {}\n".format(VERSION, BUILD))
    msg.append("{} written, {} up to date or kept, {} failed"
               .format(len(done), len(kept), len(failed)))
    # components of an earlier 1.x that no longer exist
    names = {fn for fn, _ in PAYLOAD}
    names.add("MURMELI 00 Installer.ghuser")
    top = max(comp_number(fn) for fn in names)
    # never retire a component this installer does not know of
    # yet (a higher number): it comes from a newer installer
    stale = [os.path.join(target, fn) for fn in os.listdir(target)
             if fn.lower().endswith(".ghuser") and fn not in names
             and comp_number(fn) <= top]
    if stale:
        bk = os.path.join(os.path.dirname(uo), BACKUP,
                          "MURMELI_previous")
        os.makedirs(bk, exist_ok=True)
        n_st = 0
        for p in stale:
            try:
                dst = os.path.join(bk, os.path.basename(p))
                if os.path.exists(dst):
                    os.remove(dst)
                shutil.move(p, dst)
                n_st += 1
            except Exception as e:
                failed.append("{}: {}".format(p, e))
        msg.append("{} renamed or retired component(s) of an "
                   "earlier version moved to {}".format(n_st, bk))
        done = done + stale[:n_st]
    msg.append(save_self(target, overwrite))
    moved = []
    old = find_old(uo, lib)
    if remove_old and old:
        moved, bad, root = move_old(old, uo, lib)
        failed += bad
        msg.append("{} old MURMELI files moved to {}"
                   .format(len(moved), root))
        if bad:
            msg.append("Some old files are in use. Close Rhino, "
                       "then move them by hand.")
    elif old:
        msg.append("{} files of MURMELI 0.x found (tab "
                   "'Murmeli'). Set remove_old to True to move "
                   "them to a backup folder.".format(len(old)))
    if done or moved:
        msg.append("Restart Rhino to load the components "
                   "(tab MURMELI).")
    elif not failed:
        msg.append("MURMELI {} is up to date.".format(VERSION))
    return not failed, done, kept, failed, moved, msg


set_descriptions()
success, installed, skipped, failed, moved = False, [], [], [], []
try:
    if bool(get_opt("install", False)):
        success, installed, skipped, failed, moved, info = \
            do_install(bool(get_opt("overwrite", True)),
                       bool(get_opt("remove_old", False)),
                       get_opt("folder", None),
                       int(get_opt("icons", 0) or 0))
        info = "\n".join(info)
    else:
        info = ("Set 'install' to True to install MURMELI {} "
                "(build {}, {} components).".format(
                    VERSION, BUILD, len(PAYLOAD)))
except Exception:
    info = "Error:\n" + traceback.format_exc()
