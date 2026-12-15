"""Compile MURMELIPanel.rhp (the C# part of the MURMELI panel).

    python3 build_plugin.py

Needs the .NET SDK (8 or later), nothing else: no Rhino, no
RhinoCommon NuGet package. The few RhinoCommon types the plug-in
derives from come from stub/RhinoCommon.cs; the reference to it
gets the public key token of the real RhinoCommon. The result,
bin/MURMELIPanel.rhp, is committed: a MURMELI release only has to
run build_panel.py --package, which copies it.

Rebuild only when MurmeliPanel.cs changes.
"""

import glob
import os
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "bin", "MURMELIPanel.rhp")
ICON = os.path.join(HERE, "..", "icons", "murmeli_panel.ico")
# RhinoCommon, Culture=neutral, PublicKeyToken=552281e97c755870
RHINO_TOKEN = bytes.fromhex("552281e97c755870")


def dotnet_root():
    out = subprocess.run(["dotnet", "--list-sdks"],
                         capture_output=True, text=True).stdout
    line = [x for x in out.split("\n") if x.strip()][-1]
    ver, path = line.split(" ", 1)
    return path.strip("[]"), ver


def snk(path):
    """Strong-name key (CAPI PRIVATEKEYBLOB) for the stub."""
    from cryptography.hazmat.primitives.asymmetric import rsa
    k = rsa.generate_private_key(public_exponent=65537,
                                 key_size=1024)
    n = k.private_numbers()
    pub = n.public_numbers

    def le(v, size):
        return v.to_bytes(size, "little")
    blob = struct.pack("<BBHI", 7, 2, 0, 0x2400)
    blob += b"RSA2" + struct.pack("<II", 1024, pub.e)
    blob += le(pub.n, 128) + le(n.p, 64) + le(n.q, 64)
    blob += le(n.dmp1, 64) + le(n.dmq1, 64) + le(n.iqmp, 64)
    blob += le(n.d, 128)
    with open(path, "wb") as fh:
        fh.write(blob)


def csc(sdk, args):
    cmd = ["dotnet", os.path.join(sdk, "Roslyn", "bincore",
                                  "csc.dll"), "-nologo",
           "-noconfig", "-nostdlib", "-optimize+",
           "-deterministic"] + args
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(r.stdout + r.stderr)


def patch_token(path):
    """Set the RhinoCommon reference to the real key token."""
    import dnfile
    pe = dnfile.dnPE(path)
    old = None
    for r in pe.net.mdtables.AssemblyRef:
        if str(r.Name) == "RhinoCommon":
            old = r.PublicKey.value
    pe.close()
    if not old or len(old) != 8:
        sys.exit("no RhinoCommon reference with a token")
    data = bytearray(open(path, "rb").read())
    if data.count(old) != 1:
        sys.exit("token found {} times".format(data.count(old)))
    i = data.index(old)
    data[i:i + 8] = RHINO_TOKEN
    with open(path, "wb") as fh:
        fh.write(data)


def main():
    root, ver = dotnet_root()
    sdk = os.path.join(root, ver)
    ns = glob.glob(os.path.join(
        root, "..", "packs", "NETStandard.Library.Ref", "*",
        "ref", "netstandard2.1", "netstandard.dll"))
    if not ns:
        sys.exit("netstandard 2.1 reference not found")
    tmp = tempfile.mkdtemp()
    key = os.path.join(tmp, "stub.snk")
    snk(key)
    stub = os.path.join(tmp, "RhinoCommon.dll")
    csc(sdk, ["-target:library", "-out:" + stub,
              "-keyfile:" + key, "-reference:" + ns[0],
              os.path.join(HERE, "stub", "RhinoCommon.cs")])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    csc(sdk, ["-target:library", "-out:" + OUT,
              "-reference:" + ns[0], "-reference:" + stub,
              "-resource:" + ICON + ",Murmeli.murmeli_panel.ico",
              os.path.join(HERE, "MurmeliPanel.cs")])
    patch_token(OUT)
    shutil.rmtree(tmp, ignore_errors=True)
    print("built", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
