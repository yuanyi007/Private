/**
 * PUBG Recoil Pro — Full Build Pipeline
 * ======================================
 * Orchestrates the complete build:
 *   1. Build Python backend (PyInstaller)
 *   2. Build React frontend (Vite)
 *   3. Package everything with electron-builder
 *
 * Usage: node build/build_installer.js
 *
 * Prerequisites:
 *   - Python 3.11 with pyinstaller installed
 *   - Node.js 18+
 *   - All npm dependencies installed in gui/
 */

const { execSync, spawnSync } = require('child_process');
const path = require('path');
const fs = require('fs');

const ROOT = path.resolve(__dirname, '..');
const GUI_DIR = path.join(ROOT, 'gui');
const BACKEND_EXE = path.join(ROOT, 'backend', 'dist', 'pubg_backend.exe');

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function run(cmd, args, opts = {}) {
  console.log(`\n> ${cmd} ${args.join(' ')}`);
  const result = spawnSync(cmd, args, {
    stdio: 'inherit',
    cwd: ROOT,
    shell: true,
    ...opts,
  });
  if (result.status !== 0) {
    console.error(`ERROR: ${cmd} failed with code ${result.status}`);
    process.exit(1);
  }
}

function step(title) {
  console.log(`\n${'='.repeat(60)}`);
  console.log(`  ${title}`);
  console.log('='.repeat(60));
}

// ---------------------------------------------------------------------------
// Steps
// ---------------------------------------------------------------------------

async function main() {
  // ---- Step 1: Build Python backend ----
  step('Step 1/3: Building Python backend (PyInstaller)');
  run('python', ['build/build_python.py']);

  // Verify backend exe exists
  if (!fs.existsSync(BACKEND_EXE)) {
    console.error(`ERROR: Backend exe not found at ${BACKEND_EXE}`);
    console.error('The Python build may have failed. Check the output above.');
    process.exit(1);
  }

  // ---- Step 2: Build React + Electron ----
  step('Step 2/3: Building Electron app');

  // Install npm dependencies
  console.log('Installing npm dependencies...');
  run('npm', ['install'], { cwd: GUI_DIR });

  // Build React (Vite)
  console.log('Building React frontend...');
  run('npx', ['vite', 'build'], { cwd: GUI_DIR });

  // ---- Step 3: Package with electron-builder ----
  step('Step 3/3: Packaging with electron-builder');
  run('npx', ['electron-builder', '--win', '--x64'], { cwd: GUI_DIR });

  // ---- Done ----
  console.log('\n' + '='.repeat(60));
  console.log('  BUILD COMPLETE');
  console.log('='.repeat(60));
  console.log(`\nOutput: ${path.join(GUI_DIR, 'dist-electron')}\n`);
}

main().catch((err) => {
  console.error('Build failed:', err);
  process.exit(1);
});
