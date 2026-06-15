/**
 * PUBG Recoil Pro — Preload Script
 * ==================================
 * Exposes a safe API to the renderer process via contextBridge.
 */

const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronAPI', {
  /** Minimize the window to system tray. */
  minimizeToTray: () => ipcRenderer.send('minimize-to-tray'),

  /** Fully quit the application. */
  quitApp: () => ipcRenderer.send('quit-app'),

  /** Return the app version string. */
  getAppVersion: () => '1.0.0',
});
