// ถ่ายภาพหน้าจอ UI จาก ../ui/mockup.html (800×480 ธีมสว่าง โหมดเต็มจอ) → src/assets/ui-screen-light.png
// ใช้เป็นภาพบนจอ disp.face ในโมเดล 3D · รันใหม่ทุกครั้งที่แก้ mockup.html: npm run ui-shot
// ใช้ Edge หรือ Chrome แบบไม่เปิดหน้าต่าง (ระบุเองได้ด้วยตัวแปร BROWSER=<path>)
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';

const SCREEN_W = 800;
const SCREEN_H = 480;
const PIXEL_RATIO = 2; // ภาพ 1600×960 ให้ตัวหนังสือคมเมื่อซูมดูจอในโมเดล

const mockup = fileURLToPath(new URL('../../ui/mockup.html', import.meta.url));
const outDir = fileURLToPath(new URL('../src/assets/', import.meta.url));
const outFile = `${outDir}ui-screen-light.png`;

const candidates = [
  process.env.BROWSER,
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
].filter(Boolean);
const browser = candidates.find((path) => existsSync(path));
if (!browser) {
  console.error('ไม่พบ Edge/Chrome — ระบุ path ด้วย BROWSER=<path> npm run ui-shot');
  process.exit(1);
}

mkdirSync(outDir, { recursive: true });
const url = `${pathToFileURL(mockup).href}?kiosk=1&theme=light`;
const result = spawnSync(browser, [
  '--headless=new',
  '--disable-gpu',
  '--hide-scrollbars',
  '--no-first-run',
  `--force-device-scale-factor=${PIXEL_RATIO}`,
  `--window-size=${SCREEN_W},${SCREEN_H}`,
  '--virtual-time-budget=6000', // รอฟอนต์ IBM Plex Sans Thai โหลด
  `--screenshot=${outFile}`,
  url,
], { stdio: 'inherit', timeout: 60_000 });

if (result.status !== 0 || !existsSync(outFile)) {
  console.error('ถ่ายภาพไม่สำเร็จ', result.error ?? `exit ${result.status}`);
  process.exit(1);
}
console.log(`บันทึก ${outFile}`);
