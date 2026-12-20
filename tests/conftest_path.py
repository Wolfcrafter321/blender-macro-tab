"""Put the repository root on sys.path so tests can `import macro_tab` with a normal Python (no bpy)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
