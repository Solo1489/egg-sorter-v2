// โหมดโฟกัส: ปุ่มเดียว (หรือคีย์ F) ซ่อนกล่องรายละเอียดมุมซ้ายล่าง (#hud) และแผงตั้งค่า (lil-gui) พร้อมกัน
// จำสถานะไว้ใน localStorage · ถ้ามีผลตรวจไม่ผ่าน ปุ่มเป็นสีแดงให้เห็นแม้ซ่อนกล่องอยู่

const STORAGE_KEY = 'egg-lite.focus-mode';
const FOCUS_CLASS = 'focus-mode';
const TOGGLE_KEY = 'f';

function readStoredFocus() {
  try {
    return localStorage.getItem(STORAGE_KEY) === '1';
  } catch {
    return false;
  }
}

function storeFocus(isFocused) {
  try {
    localStorage.setItem(STORAGE_KEY, isFocused ? '1' : '0');
  } catch {
    // ไม่มี localStorage (private mode / ถูกบล็อก) → แค่ไม่จำสถานะ
  }
}

function isTypingTarget(target) {
  return target instanceof HTMLElement && (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName));
}

export function createFocusToggle() {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'focus-toggle';
  document.body.append(button);

  let isFocused = false;

  function applyFocus(nextFocused) {
    isFocused = nextFocused;
    document.body.classList.toggle(FOCUS_CLASS, isFocused);
    button.textContent = isFocused ? '◧ แสดงแผง' : '◻ โฟกัส';
    button.title = isFocused ? 'แสดงรายละเอียดและแผงตั้งค่า (F)' : 'ซ่อนรายละเอียดและแผงตั้งค่า (F)';
    button.setAttribute('aria-pressed', String(isFocused));
    storeFocus(isFocused);
  }

  button.addEventListener('click', () => applyFocus(!isFocused));
  window.addEventListener('keydown', (event) => {
    if (event.key.toLowerCase() !== TOGGLE_KEY || event.ctrlKey || event.metaKey || event.altKey) return;
    if (isTypingTarget(event.target)) return;
    applyFocus(!isFocused);
  });

  applyFocus(readStoredFocus());

  return {
    /** ปุ่มเป็นสีแดงเมื่อมี self-check / verify ไม่ผ่าน */
    setAlert(hasFailure) {
      button.classList.toggle('focus-toggle--alert', hasFailure);
    },
  };
}
