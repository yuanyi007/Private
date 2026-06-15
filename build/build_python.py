"""
PUBG Recoil Pro — Python Backend Build Script
==============================================
Builds the Python backend into a standalone Windows executable
using PyInstaller. Run this from the project root:

    python build/build_python.py

Requires: pip install pyinstaller
"""

import subprocess
import sys
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, 'backend')
DIST = os.path.join(BACKEND, 'dist')
BUILD = os.path.join(BACKEND, 'build')

EXE_NAME = 'pubg_backend'


def main():
    # Ensure we're in the right directory
    os.chdir(ROOT)

    # Clean previous builds
    print('[1/4] Cleaning previous builds...')
    for d in [DIST, BUILD]:
        if os.path.exists(d):
            shutil.rmtree(d)
    spec_file = os.path.join(ROOT, f'{EXE_NAME}.spec')
    if os.path.exists(spec_file):
        os.remove(spec_file)

    # Verify dependencies
    print('[2/4] Checking dependencies...')
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print('ERROR: PyInstaller not installed. Run: pip install pyinstaller')
        sys.exit(1)

    # Build
    print('[3/4] Building with PyInstaller...')
    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--onefile',
        '--noconsole',
        '--name', EXE_NAME,
        '--add-data', f'{os.path.join(BACKEND, "weapons.json")};.',
        '--distpath', DIST,
        '--workpath', BUILD,
        '--specpath', ROOT,
        '--clean',
        os.path.join(BACKEND, 'main.py'),
    ]

    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        print('ERROR: PyInstaller build failed')
        sys.exit(1)

    # Verify output
    exe_path = os.path.join(DIST, f'{EXE_NAME}.exe')
    if os.path.exists(exe_path):
        size_mb = os.path.getsize(exe_path) / (1024 * 1024)
        print(f'[4/4] Build SUCCESS: {exe_path} ({size_mb:.1f} MB)')
    else:
        print('ERROR: Output exe not found!')
        sys.exit(1)


if __name__ == '__main__':
    main()
