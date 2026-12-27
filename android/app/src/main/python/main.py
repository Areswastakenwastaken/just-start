"""Starts the local server inside the phone app. MainActivity.kt calls this."""
import sys
from pathlib import Path


def begin(folder):
    import unstuck
    sys.path.insert(0, str(Path(unstuck.__file__).parent))
    import server
    return server.start(folder)[1]
