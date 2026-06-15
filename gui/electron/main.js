/**
 * PUBG Recoil Pro — Electron Main Process
 * ========================================
 * Creates the desktop window, system tray, and manages the
 * Python backend child process lifecycle.
 */

const { app, BrowserWindow, Tray, Menu, nativeImage, globalShortcut } = require('electron');
const path = require('path');
const { spawn } = require('child_process');

// ---------------------------------------------------------------------------
// State
// ---------------------------------------------------------------------------
let mainWindow = null;
let tray = null;
let pythonProcess = null;
let isQuitting = false;

const isDev = process.env.NODE_ENV === 'development' || !app.isPackaged;

// ---------------------------------------------------------------------------
// Window creation
// ---------------------------------------------------------------------------

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 800,
    height: 620,
    minWidth: 720,
    minHeight: 560,
    resizable: true,
    autoHideMenuBar: true,
    title: 'PUBG Recoil Pro',
    backgroundColor: '#1a1a2e',
    icon: path.join(__dirname, '..', 'public', 'icon.png'),
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  // Load the Vite dev server or the built index.html
  if (isDev) {
    mainWindow.loadURL('http://localhost:5173');
    mainWindow.webContents.openDevTools({ mode: 'detach' });
  } else {
    mainWindow.loadFile(path.join(__dirname, '..', 'dist', 'index.html'));
  }

  // Minimize to tray instead of closing
  mainWindow.on('close', (event) => {
    if (!isQuitting) {
      event.preventDefault();
      mainWindow.hide();
    }
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

// ---------------------------------------------------------------------------
// System Tray
// ---------------------------------------------------------------------------

function createTray() {
  // Create a simple 16x16 tray icon programmatically
  const icon = nativeImage.createEmpty();
  // Use a tiny PNG if available, otherwise a blank icon is fine
  const iconPath = path.join(__dirname, '..', 'public', 'tray-icon.png');
  let trayIcon;
  try {
    trayIcon = nativeImage.createFromPath(iconPath);
    if (trayIcon.isEmpty()) {
      trayIcon = icon;
    }
  } catch {
    trayIcon = icon;
  }

  tray = new Tray(trayIcon);
  tray.setToolTip('PUBG Recoil Pro');

  const contextMenu = Menu.buildFromTemplate([
    {
      label: 'Show / Hide',
      click: () => {
        if (mainWindow) {
          if (mainWindow.isVisible()) {
            mainWindow.hide();
          } else {
            mainWindow.show();
            mainWindow.focus();
          }
        }
      },
    },
    { type: 'separator' },
    {
      label: 'Exit',
      click: () => {
        isQuitting = true;
        app.quit();
      },
    },
  ]);

  tray.setContextMenu(contextMenu);

  // Double-click tray icon to show window
  tray.on('double-click', () => {
    if (mainWindow) {
      mainWindow.show();
      mainWindow.focus();
    }
  });
}

// ---------------------------------------------------------------------------
// Python Backend Process
// ---------------------------------------------------------------------------

function startPythonBackend() {
  const backendExePath = isDev
    ? null // In dev, user runs Python manually
    : path.join(process.resourcesPath, 'backend', 'pubg_backend.exe');

  if (isDev) {
    console.log('[DEV MODE] Start Python backend manually: cd backend && python main.py');
    return;
  }

  try {
    pythonProcess = spawn(backendExePath, [], {
      stdio: 'pipe',
      windowsHide: true, // No console window
    });

    pythonProcess.stdout.on('data', (data) => {
      console.log(`[Python] ${data}`);
    });

    pythonProcess.stderr.on('data', (data) => {
      console.error(`[Python ERR] ${data}`);
    });

    pythonProcess.on('error', (err) => {
      console.error('Failed to start Python backend:', err.message);
    });

    pythonProcess.on('close', (code) => {
      console.log(`Python backend exited with code ${code}`);
      pythonProcess = null;
    });
  } catch (err) {
    console.error('Error spawning Python backend:', err);
  }
}

function stopPythonBackend() {
  if (pythonProcess) {
    pythonProcess.kill('SIGTERM');
    setTimeout(() => {
      if (pythonProcess) {
        pythonProcess.kill('SIGKILL');
      }
    }, 3000);
    pythonProcess = null;
  }
}

// ---------------------------------------------------------------------------
// App lifecycle
// ---------------------------------------------------------------------------

app.whenReady().then(() => {
  createWindow();
  createTray();
  startPythonBackend();

  // Global shortcut: Ctrl+Shift+H to show/hide
  globalShortcut.register('CommandOrControl+Shift+H', () => {
    if (mainWindow) {
      if (mainWindow.isVisible()) {
        mainWindow.hide();
      } else {
        mainWindow.show();
        mainWindow.focus();
      }
    }
  });
});

app.on('window-all-closed', () => {
  // Don't quit — keep running in tray
});

app.on('before-quit', () => {
  isQuitting = true;
  globalShortcut.unregisterAll();
  stopPythonBackend();
});

app.on('activate', () => {
  // macOS: re-create window when dock icon clicked
  if (mainWindow === null) {
    createWindow();
  } else {
    mainWindow.show();
  }
});
