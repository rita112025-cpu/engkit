"""Lets these scripts import engkit when it is not installed (migration period).

Falls back to <engkit repo>/src, three levels up from this folder.
"""
import os
import sys

try:
    import engkit  # noqa: F401
except ImportError:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "src"))
