"""Build the extension zip: dist/macro_tab-<version>.zip

    python tools/build.py                       # plain zip (what CI uses)
    python tools/build.py --blender PATH\\blender.exe   # Blender's own builder (also validates the manifest)

The zip has blender_manifest.toml at its root, as Blender Extensions require. Install it with
Preferences > Get Extensions > (v) > Install from Disk, or `blender --command extension install-file`.
"""
import argparse
import os
import re
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "macro_tab")
DIST = os.path.join(ROOT, "dist")


def manifest_version():
    with open(os.path.join(SOURCE, "blender_manifest.toml"), encoding="utf-8") as handle:
        match = re.search(r'^version\s*=\s*"([^"]+)"', handle.read(), re.M)
    if not match:
        sys.exit("version not found in blender_manifest.toml")
    return match.group(1)


def init_version():
    with open(os.path.join(SOURCE, "__init__.py"), encoding="utf-8") as handle:
        match = re.search(r'"version":\s*\((\d+),\s*(\d+),\s*(\d+)\)', handle.read())
    return ".".join(match.groups()) if match else None


def plain_zip(version):
    os.makedirs(DIST, exist_ok=True)
    target = os.path.join(DIST, f"macro_tab-{version}.zip")
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for folder, dirs, files in os.walk(SOURCE):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for name in sorted(files):
                if name.endswith((".pyc", ".tmp")):
                    continue
                full = os.path.join(folder, name)
                archive.write(full, os.path.relpath(full, SOURCE).replace(os.sep, "/"))
    return target


def blender_zip(blender, version):
    os.makedirs(DIST, exist_ok=True)
    command = [blender, "--command", "extension", "build", "--source-dir", SOURCE, "--output-dir", DIST]
    result = subprocess.run(command, capture_output=True, text=True)
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    if result.returncode != 0:
        sys.exit(f"Blender's extension builder failed (exit {result.returncode})")
    target = os.path.join(DIST, f"macro_tab-{version}.zip")
    if not os.path.exists(target):
        sys.exit(f"expected {target} after the build")
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--blender", help="path of blender.exe: use Blender's official builder (validates the manifest)")
    args = parser.parse_args()
    version = manifest_version()
    if init_version() and init_version() != version:
        sys.exit(f"version mismatch: blender_manifest.toml {version} vs bl_info {init_version()}")
    target = blender_zip(args.blender, version) if args.blender else plain_zip(version)
    print(f"built {target} ({os.path.getsize(target)} bytes)")


if __name__ == "__main__":
    main()
