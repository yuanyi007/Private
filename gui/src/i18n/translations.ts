export type Lang = 'en' | 'zh';

export interface TranslationDict {
  // App header
  appTitle: string;
  // Connection
  backend: string;
  arduino: string;
  connected: string;
  disconnected: string;
  // Toggle
  on: string;
  off: string;
  // Weapon panel
  weaponConfig: string;
  activeWeapon: string;
  slotBindings: string;
  activeScope: string;
  // Sensitivity
  sensitivity: string;
  vertical: string;
  horizontal: string;
  // Scopes
  scopeMultipliers: string;
  // Hotkey
  hotkeySettings: string;
  toggleHotkey: string;
  pressKey: string;
  clickToRecord: string;
  // Footer
  engine: string;
  idle: string;
  firing: string;
  // General
  language: string;
}

export const translations: Record<Lang, TranslationDict> = {
  en: {
    appTitle: 'PUBG Recoil Pro',
    backend: 'Backend',
    arduino: 'Arduino',
    connected: 'Connected',
    disconnected: 'Disconnected',
    on: 'ON',
    off: 'OFF',
    weaponConfig: 'Weapon Configuration',
    activeWeapon: 'Active Weapon',
    slotBindings: 'Slot Bindings',
    activeScope: 'Active Scope',
    sensitivity: 'Sensitivity',
    vertical: 'Vertical',
    horizontal: 'Horizontal',
    scopeMultipliers: 'Scope Multipliers',
    hotkeySettings: 'Hotkey Settings',
    toggleHotkey: 'Toggle Hotkey',
    pressKey: 'Press a key...',
    clickToRecord: 'Click the box above, then press a key to bind it as the enable/disable toggle. Default: F8',
    engine: 'Engine',
    idle: 'Idle',
    firing: 'Firing',
    language: '语言',
  },

  zh: {
    appTitle: 'PUBG 压枪助手',
    backend: '后台',
    arduino: '硬件',
    connected: '已连接',
    disconnected: '未连接',
    on: '开',
    off: '关',
    weaponConfig: '武器配置',
    activeWeapon: '当前武器',
    slotBindings: '快捷键绑定',
    activeScope: '当前倍镜',
    sensitivity: '灵敏度',
    vertical: '垂直',
    horizontal: '水平',
    scopeMultipliers: '倍镜系数',
    hotkeySettings: '快捷键设置',
    toggleHotkey: '开关热键',
    pressKey: '请按键...',
    clickToRecord: '点击上方输入框，然后按下键盘按键绑定开关热键。默认：F8',
    engine: '引擎',
    idle: '待机',
    firing: '射击中',
    language: 'English',
  },
};
