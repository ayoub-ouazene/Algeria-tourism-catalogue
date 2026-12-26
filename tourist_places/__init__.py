"""Build and package the Algeria tourism catalogue."""
import sys

from .paths import ROOT

# Support local installs made with pip --target .deps after the active environment.
_deps = ROOT.parent / ".deps"
if _deps.is_dir() and str(_deps) not in sys.path:
    sys.path.append(str(_deps))
