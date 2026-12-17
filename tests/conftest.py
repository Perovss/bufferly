"""Shared test setup.

Environment variables are set before the app is imported: the configuration
directory is computed at module level, so tests must not touch the real
~/.config/bufferly.
"""

import os
import sys
import tempfile
from pathlib import Path

# bufferly.py and i18n.py live in the project root.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

_TEST_CONFIG = Path(tempfile.mkdtemp(prefix="bufferly-tests-"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["XDG_CONFIG_HOME"] = str(_TEST_CONFIG)
os.environ["APPDATA"] = str(_TEST_CONFIG)
os.environ["HOME"] = str(_TEST_CONFIG)
# Tests check the default English interface.
os.environ["LANG"] = "en_US.UTF-8"
os.environ["LANGUAGE"] = "en"
