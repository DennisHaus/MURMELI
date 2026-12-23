"""Build the documentation PDF.

python make_docs.py <package> <output.pdf>

<package> is the folder that holds source/, scripts/ (written by
source/assemble.py), installer/ and icons/png_48/. Needs reportlab,
Pillow and the Liberation Sans fonts."""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    pkg, pdf = [os.path.abspath(p) for p in sys.argv[1:]]
    with tempfile.TemporaryDirectory() as tmp:
        for name, more in (("gen_comps.py", []), ("strips.py", []),
                           ("build_doc.py", [pdf])):
            subprocess.check_call([sys.executable, os.path.join(
                HERE, name), pkg, tmp] + more)


main()
