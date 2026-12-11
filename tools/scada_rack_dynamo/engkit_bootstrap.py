# Lets the scripts in this folder import engkit when it is not installed (migration period):
# falls back to <engkit repo>/src, two levels up. Revit/Dynamo scripts (scada_racks.py) do not use engkit.
import os
import sys

try:
    import engkit  # noqa: F401
except ImportError:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src"))
