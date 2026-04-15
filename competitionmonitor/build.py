import shutil
import subprocess
import sys
from pathlib import Path


def run() -> int:
    root = Path(__file__).resolve().parent
    app_file = root / "desktop_client.py"
    dist_dir = root / "dist"
    build_dir = root / "build"
    spec_file = root / "competitionmonitor.spec"

    for path in (dist_dir, build_dir):
        if path.exists():
            shutil.rmtree(path)
    if spec_file.exists():
        spec_file.unlink()

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--onefile",
        "--paths",
        str(root.parent),
        "--name",
        "competitionmonitor",
        str(app_file),
    ]
    print("Running:", " ".join(cmd))
    result = subprocess.run(cmd, cwd=root)
    if result.returncode != 0:
        return result.returncode

    exe_path = dist_dir / "competitionmonitor.exe"
    if exe_path.exists():
        print(f"Build success: {exe_path}")
        return 0

    print("Build failed: EXE not found in dist/")
    return 1


if __name__ == "__main__":
    raise SystemExit(run())
