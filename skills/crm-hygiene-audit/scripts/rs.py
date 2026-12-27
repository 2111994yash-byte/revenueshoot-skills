"""Run the kit's tools from inside an installed skill folder.

Looks for the rstools package next to this file (installed with install.py),
then in the repo this file came from, then in the Python environment.
"""
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
for base in (here, os.path.join(here, "..", "..", "..")):
    if os.path.isdir(os.path.join(base, "rstools")):
        sys.path.insert(0, os.path.abspath(base))
        break
try:
    from rstools.cli import main
except ImportError:
    sys.stderr.write(
        "The rstools package is missing. Install it with:\n"
        "  pip install git+https://github.com/2111994yash-byte/revenueshoot-skills\n"
        "or install the skills with install.py from the repo, which bundles it.\n")
    sys.exit(1)
sys.exit(main())
