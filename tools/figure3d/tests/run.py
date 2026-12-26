"""Run the figure3d tests inside Blender: blender -b --python tools/figure3d/tests/run.py [-- pattern]."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
suite = unittest.defaultTestLoader.discover(str(HERE), pattern=argv[0] if argv else "test_*.py")
result = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
