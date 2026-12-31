"""Build dist/RigScope-Companion.exe on Windows: uv run agent/build.py"""

import subprocess
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
# PyInstaller 6.16 cannot bundle the Tcl 9 that ships with newer Pythons.
tool = ["uv", "run", "--no-project", "--python", "3.12"]
tool += ["--with", "pyinstaller==6.16.0", "pyinstaller", "--log-level", "WARN"]
with tempfile.TemporaryDirectory() as work:
    subprocess.run(
        tool
        + ["--onefile", "--windowed", "--noconfirm", "--name", "RigScope-Companion"]
        + ["--add-data", f"{here / 'detect.ps1'};.", "--distpath", "dist"]
        + ["--workpath", work, "--specpath", work, str(here / "rigscope_agent.py")],
        check=True,
    )
# A build can succeed and still not start, so run the real file.
made = Path("dist/RigScope-Companion.exe").resolve()
subprocess.run([made, "--self-test"], check=True, timeout=50)
print("Built and started dist/RigScope-Companion.exe")
