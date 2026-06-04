import shutil
from pathlib import Path
import sys

if Path(__file__).parent == Path.cwd():
    shutil.rmtree(Path(__file__).parent)
    print("Jarvis uninstalled successfully")
