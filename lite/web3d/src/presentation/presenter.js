// โหมดนำเสนอ: การ์ดคำบรรยายทีละขั้น (ล่างกลาง) + แถบปุ่มย่อ (ขวาบน) + กล้องเลื่อนไปจุดของแต่ละขั้น
// คีย์ลัด: ← → / PageUp PageDown (รีโมตพรีเซนต์) เปลี่ยนขั้น · Home = ภาพรวม · 0–6 = ไปขั้นนั้น · Space = หยุด/เล่น
//         D = ย่อ/ขยายคำอธิบาย
// กล้องเว้นที่ให้การ์ดตามความสูงจริงบนจอ (setViewOffset) จึงใช้ได้ทุกขนาดจอ เช่นโน้ตบุ๊กที่ตั้งสเกล 150%
import * as THREE from 'three';
import { directionFromElevationAzimuth } from '../cameraPresets.js';
import { PREVIEW_ISO_VIEW } from '../config.js';
import { specDirectionToWorld, specPointToWorld } from '../coords.js';
import { createHighlighter } from './highlight.js';
import { createScaleReadout } from './indicators.js';
import { createLabel } from '../labels.js';
import { OVERVIEW_STEP_ID } from './steps.js';

const CAMERA_TWEEN_SECONDS = 1.1;
/** ระยะเผื่อรอบกรอบของขั้น (สัดส่วนของรัศมีทรงกลมที่ครอบ) */
const STEP_FRAMING_MARGIN = 1.15;
const OVERVIEW_FRAMING_MARGIN = 0.85;
/** ที่เผื่อระหว่างโมเดลกับขอบบนของแถบเลือกขั้น (px) */
const OVERLAY_GAP_PX = 12;
/** ความสูงการ์ดเปลี่ยนเกินนี้ (px) จึงจัดกล้องใหม่ */
const REFIT_THRESHOLD_PX = 6;
const COLLAPSE_STORAGE_KEY = 'egg-lite.presenter-collapsed';
const EGG_PATH_SAMPLES = 24;
const SPEED_CHOICES = [0.5, 1];
/** ป้ายบนถาด: ตำแหน่งตามแนวลึกของถาด นับจากหน้าถาด (0 = หน้า, 1 = ปากถาด) */
const TRAY_CALLOUT_DEPTH = 0.35;
/** ระยะเยื้องป้ายแขนปัดไปทางหลังเครื่อง (หน่วย = รัศมีสั้นของไข่) ให้พ้นตัวเลขน้ำหนักที่ลอยเหนือไข่ */
const ARM_CALLOUT_BACK = 3;
/** ป้ายหน้าชิ้น: ความสูงนับจากขอบล่าง (0–1) ; สูงกว่าปุ่มบนแผงหน้า */
const FRONT_CALLOUT_HEIGHT = 0.75;
/** ป้ายใต้ชิ้น: ระยะลงจากขอบล่าง (หน่วย = รัศมีสั้นของไข่) */
const BELOW_CALLOUT_DROP = 1.5;

const smoothstep = (x) => {
  const clamped = Math.min(Math.max(x, 0), 1);
  return clamped * clamped * (3 - 2 * clamped);
};

/** ตัดวงเล็บอ้างอิงข้อกำหนด เช่น "(หลังช่วงอ่าน load cell ; L3)" ออกจากข้อความที่ผู้ชมเห็น */
const cleanNote = (text) => text.replace(/\s*\([^)]*;\s*L\d+\)/g, '');

function readStoredCollapse() {
  try {
    return localStorage.getItem(COLLAPSE_STORAGE_KEY) === '1';
  } catch {
    return false;
  }
}

function storeCollapse(isCollapsed) {
  try {
    localStorage.setItem(COLLAPSE_STORAGE_KEY, isCollapsed ? '1' : '0');
  } catch {
    // ไม่มี localStorage → แค่ไม่จำสถานะ
  }
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function isTypingTarget(target) {
  return target instanceof HTMLElement && (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName));
}

/**
 * @param {object} deps { steps, player, eggLayer, machine, partsSpec, labels, dimensions, sceneContext, spinIndicators, initial }
 *   initial = { stepId, labels, dimensions, ghost }
 */
export function createPresenter({
  steps,
  player,
  eggLayer,
  machine,
  partsSpec,
  labels,
  dimensions,
  sceneContext,
  spinIndicators,
  initial,
}) {
  const highlighter = createHighlighter(machine);
  const scaleReadout = createScaleReadout({ machine, partsSpec, player });
  const calloutsByStep = steps.map((step) => step.callouts.map((callout) => createCallout(callout)));
  const allPartIds = new Set(machine.partNodes.keys());
  const { camera, controls } = sceneContext;
  const settings = { labels: initial.labels, dimensions: initial.dimensions, ghost: initial.ghost };
  let currentIndex = 0;
  let cameraTween = null;
  let liveText = '';
  let isCollapsed = readStoredCollapse();
  /** ผู้ใช้หมุน/ซูมกล้องเองหลังเข้าขั้นนี้ → ไม่จัดกล้องใหม่ทับตอนการ์ดเปลี่ยนขนาด */
  let hasUserMovedCamera = false;
  /** พื้นที่ที่การ์ดบังด้านล่างของจอ (px) ตอนจัดกล้องครั้งล่าสุด */
  let reservedForPose = 0;

  /**
   * ป้ายของสถานีปัด (พิกัดสเปก ใต้ machine.root) วางจากกรอบของชิ้นตอนท่า default
   *   แขนปัด: ระดับกลางชิ้น เยื้องไปทางหลังเครื่อง (+Y) ไม่บังไข่และตัวเลขน้ำหนักเหนือไข่
   *   ถาด: กลางถาดตามแนวกว้าง ค่อนไปทางหน้า ห่างจากปากถาดที่ไข่เริ่มกลิ้ง
   *   front: หน้าชิ้น (ด้านผู้ชม −Y) ค่อนขึ้นบน ; below: ใต้ชิ้น ด้านหน้า (ไข่อยู่ด้านบน ป้ายจึงไม่ทับ)
   */
  function createCallout({ kind, text, color, partIds }) {
    const toSpec = machine.root.matrixWorld.clone().invert();
    const box = highlighter.worldBoxOf(partIds).applyMatrix4(toSpec);
    const unit = partsSpec.meta.egg.radii_long_axis_y[0];
    const label = createLabel(text, `scene-label--callout scene-label--callout-${kind}`);
    if (color) label.element.style.setProperty('--callout-color', color);
    const centerX = (box.min.x + box.max.x) / 2;
    const positions = {
      arm: [centerX, box.max.y + unit * ARM_CALLOUT_BACK, (box.min.z + box.max.z) / 2],
      tray: [centerX, box.min.y + (box.max.y - box.min.y) * TRAY_CALLOUT_DEPTH, box.max.z + unit * 0.5],
      front: [centerX, box.min.y, box.min.z + (box.max.z - box.min.z) * FRONT_CALLOUT_HEIGHT],
      below: [centerX, box.min.y, box.min.z - unit * BELOW_CALLOUT_DROP],
    };
    label.position.set(...positions[kind]);
    label.visible = false;
    machine.root.add(label);
    return label;
  }

  // ---------- DOM ----------
  const root = element('section', 'presenter');
  root.setAttribute('aria-label', 'ขั้นการทำงานของเครื่อง');
  const stepNav = element('nav', 'presenter-steps');
  const stepButtons = steps.map((step, index) => {
    const button = element('button', 'presenter-step');
    button.type = 'button';
    button.append(
      element('span', 'presenter-step-number', step.id === OVERVIEW_STEP_ID ? '◎' : String(index)),
      element('span', 'presenter-step-name', step.short),
    );
    button.addEventListener('click', () => goTo(index));
    stepNav.append(button);
    return button;
  });

  const card = element('div', 'presenter-card');
  const previousButton = element('button', 'presenter-arrow', '‹');
  previousButton.type = 'button';
  previousButton.title = 'ขั้นก่อนหน้า (←)';
  previousButton.addEventListener('click', () => goTo(currentIndex - 1));
  const nextButton = element('button', 'presenter-arrow', '›');
  nextButton.type = 'button';
  nextButton.title = 'ขั้นถัดไป (→)';
  nextButton.addEventListener('click', () => goTo(currentIndex + 1));

  const body = element('div', 'presenter-body');
  const kicker = element('p', 'presenter-kicker');
  const title = element('h2', 'presenter-title');
  const description = element('p', 'presenter-description');
  const live = element('p', 'presenter-live');
  const progressTrack = element('div', 'presenter-progress');
  const progressBar = element('div', 'presenter-progress-bar');
  progressTrack.append(progressBar);
  body.append(kicker, title, description, live, progressTrack);
  card.append(previousButton, body, nextButton);
  root.append(stepNav, card);

  const toolbar = element('div', 'presenter-toolbar');
  const alert = element('span', 'presenter-alert', '⚠ ตรวจสเปกไม่ผ่าน (เปิด ?dev=1 ดูรายละเอียด)');
  alert.hidden = true;
  const playButton = chip('', () => togglePlay());
  const speedButton = chip('', () => {
    const next = SPEED_CHOICES[(SPEED_CHOICES.indexOf(player.state.speed) + 1) % SPEED_CHOICES.length] ?? 1;
    player.state.speed = next;
    refreshToolbar();
  });
  speedButton.title = 'ความเร็วการเล่น';
  const labelButton = toggleChip('ป้ายชื่อ', 'labels');
  const dimensionButton = toggleChip('เส้นวัดระยะ', 'dimensions');
  const ghostButton = toggleChip('โปร่งใส', 'ghost');
  const collapseButton = chip('', () => setCollapsed(!isCollapsed));
  collapseButton.title = 'ย่อ/ขยายคำอธิบาย (D)';
  const hint = element('span', 'presenter-hint', '← → เปลี่ยนขั้น · Space หยุด/เล่น · D ย่อคำอธิบาย');
  toolbar.append(alert, playButton, speedButton, labelButton, dimensionButton, ghostButton, collapseButton, hint);
  document.body.append(root, toolbar);

  function chip(text, onClick) {
    const button = element('button', 'presenter-chip', text);
    button.type = 'button';
    button.addEventListener('click', onClick);
    return button;
  }

  function toggleChip(text, key) {
    const button = chip(text, () => {
      settings[key] = !settings[key];
      applyDisplay();
    });
    button.dataset.key = key;
    return button;
  }

  function refreshToolbar() {
    collapseButton.textContent = isCollapsed ? '▴ ขยายคำอธิบาย' : '▾ ย่อคำอธิบาย';
    collapseButton.setAttribute('aria-pressed', String(isCollapsed));
    playButton.textContent = player.state.playing ? '⏸ หยุด' : '▶ เล่น';
    speedButton.textContent = `${player.state.speed}×`;
    for (const button of [labelButton, dimensionButton, ghostButton]) {
      button.setAttribute('aria-pressed', String(settings[button.dataset.key]));
    }
  }

  // ---------- การแสดงผลของขั้น ----------
  const currentStep = () => steps[currentIndex];

  /** ค่าจากแถบปุ่มรวมกับค่าของขั้น (เส้นวัดระยะแสดงเฉพาะภาพรวม, บางขั้นเปิดโปร่งใสเอง) */
  function applyDisplay() {
    const step = currentStep();
    labels.setNamesVisible(settings.labels);
    labels.setNameFilter(step.labels ?? null);
    dimensions.setOverallVisible(settings.dimensions && step.range === null);
    machine.materials.setGhostMode(settings.ghost || step.ghost);
    scaleReadout.setVisible(step.scale, step.eggIndices);
    spinIndicators?.setEmphasized(step.spin);
    calloutsByStep.forEach((callouts, stepIndex) => {
      for (const callout of callouts) callout.visible = settings.labels && stepIndex === currentIndex;
    });
    refreshToolbar();
  }

  function togglePlay() {
    if (player.state.playing) player.pause();
    else player.play();
    refreshToolbar();
  }

  /** กล้องของขั้น: ครอบชิ้นที่เน้น + เส้นทางของไข่ที่เน้นในช่วงนั้น แล้วมองจากทิศของขั้น */
  function cameraPoseOf(step) {
    const isOverview = step.range === null;
    const box = highlighter.worldBoxOf(step.focusPartIds ?? allPartIds);
    const [start, end] = step.range ?? [0, 0];
    for (const eggIndex of step.eggIndices) {
      for (let i = 0; i <= EGG_PATH_SAMPLES; i += 1) {
        const pos = player.eggPositionAt(eggIndex, start + ((end - start) * i) / EGG_PATH_SAMPLES);
        if (pos) box.expandByPoint(specPointToWorld(pos));
      }
    }
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    const direction = specDirectionToWorld(directionFromElevationAzimuth(step.view ?? PREVIEW_ISO_VIEW));
    // ให้พอดีกับพื้นที่ว่างเหนือการ์ด (ความสูงที่เหลือ / ความสูงจอ) ไม่ใช่ทั้งจอ
    const halfTan = Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2);
    const freeFraction = Math.max(1 - reservedHeight() / window.innerHeight, 0.3);
    const verticalFov = 2 * Math.atan(halfTan * freeFraction);
    const horizontalFov = 2 * Math.atan(halfTan * camera.aspect);
    const margin = isOverview ? OVERVIEW_FRAMING_MARGIN : STEP_FRAMING_MARGIN;
    const distance = (sphere.radius * margin) / Math.sin(Math.min(verticalFov, horizontalFov) / 2);
    reservedForPose = reservedHeight();
    return { target: sphere.center, position: sphere.center.clone().addScaledVector(direction, distance) };
  }

  /** ความสูงด้านล่างของจอที่แถบเลือกขั้น + การ์ดบังอยู่ (px) */
  function reservedHeight() {
    return Math.max(window.innerHeight - root.getBoundingClientRect().top + OVERLAY_GAP_PX, 0);
  }

  /** เลื่อนกึ่งกลางภาพขึ้นครึ่งหนึ่งของส่วนที่การ์ดบัง → จุดมองอยู่กลางพื้นที่ว่างเหนือการ์ด */
  function applyViewOffset() {
    const width = window.innerWidth;
    const height = window.innerHeight;
    camera.setViewOffset(width, height, 0, reservedHeight() / 2, width, height);
    camera.updateProjectionMatrix();
  }

  /** การ์ด/จอเปลี่ยนขนาด: เลื่อนภาพใหม่ และจัดกล้องใหม่ถ้าผู้ใช้ยังไม่ได้หมุนกล้องเอง */
  function handleLayoutChange() {
    applyViewOffset();
    if (hasUserMovedCamera || Math.abs(reservedHeight() - reservedForPose) < REFIT_THRESHOLD_PX) return;
    moveCamera(cameraPoseOf(currentStep()), false);
  }

  function setCollapsed(nextCollapsed) {
    isCollapsed = nextCollapsed;
    root.classList.toggle('is-collapsed', isCollapsed);
    storeCollapse(isCollapsed);
    refreshToolbar();
    handleLayoutChange();
  }

  function moveCamera(pose, immediate) {
    if (immediate) {
      camera.position.copy(pose.position);
      controls.target.copy(pose.target);
      controls.update();
      cameraTween = null;
      return;
    }
    cameraTween = {
      elapsed: 0,
      fromPosition: camera.position.clone(),
      fromTarget: controls.target.clone(),
      toPosition: pose.position,
      toTarget: pose.target,
    };
  }
  // ผู้ใช้หมุน/ซูมเองระหว่างกล้องเลื่อน → หยุดเลื่อน ไม่แย่งกัน
  controls.addEventListener('start', () => {
    cameraTween = null;
    hasUserMovedCamera = true;
  });
  window.addEventListener('resize', handleLayoutChange);
  new ResizeObserver(handleLayoutChange).observe(root);

  function showLive(rawText) {
    const text = cleanNote(rawText);
    if (text === liveText) return;
    liveText = text;
    live.textContent = text ? `▸ ${text}` : '';
  }

  /** ข้อความล่าสุดของไข่ที่เน้น ณ เวลาที่เล่นอยู่ (เฉพาะในช่วงของขั้น) */
  function latestStepNote(step, time) {
    const [start] = step.range;
    return step.notes.filter((note) => note.t >= start && note.t <= time).at(-1)?.text ?? '';
  }

  function goTo(index, { immediate = false } = {}) {
    if (index < 0 || index >= steps.length) return;
    currentIndex = index;
    const step = currentStep();

    player.setRange(step.range);
    eggLayer.setEmphasis(step.eggIndices.length ? step.eggIndices : null);
    player.seek(player.state.time); // วาดไข่ใหม่ด้วยวัสดุที่เน้น
    player.play();
    highlighter.setFocus(step.highlightPartIds);
    applyDisplay();

    const isOverview = step.range === null;
    kicker.textContent = isOverview ? 'ภาพรวม' : `ขั้นที่ ${index} / ${steps.length - 1}`;
    title.textContent = step.title;
    description.textContent = step.description;
    showLive('');
    stepButtons.forEach((button, buttonIndex) => button.setAttribute('aria-current', String(buttonIndex === index)));
    previousButton.disabled = index === 0;
    nextButton.disabled = index === steps.length - 1;

    // จัดกล้องหลังใส่ข้อความแล้ว เพราะความสูงการ์ดขึ้นกับความยาวคำอธิบาย
    hasUserMovedCamera = false;
    applyViewOffset();
    moveCamera(cameraPoseOf(step), immediate);
  }

  window.addEventListener('keydown', (event) => {
    if (event.ctrlKey || event.metaKey || event.altKey || isTypingTarget(event.target)) return;
    const handlers = {
      ArrowRight: () => goTo(currentIndex + 1),
      PageDown: () => goTo(currentIndex + 1),
      ArrowLeft: () => goTo(currentIndex - 1),
      PageUp: () => goTo(currentIndex - 1),
      Home: () => goTo(0),
      ' ': togglePlay,
      d: () => setCollapsed(!isCollapsed),
      D: () => setCollapsed(!isCollapsed),
    };
    const handler = handlers[event.key] ?? (/^\d$/.test(event.key) ? () => goTo(Number(event.key)) : null);
    if (!handler) return;
    event.preventDefault();
    handler();
  });

  const initialIndex = Math.max(
    0,
    steps.findIndex((step, index) => step.id === initial.stepId || String(index) === initial.stepId),
  );
  root.classList.toggle('is-collapsed', isCollapsed);
  goTo(initialIndex, { immediate: true });

  return {
    goTo,

    /** ภาพรวม: ข้อความล่าสุดของทั้งเครื่อง (ขั้นอื่นใช้ข้อความของไข่ที่เน้น ดู update) */
    setMessages(messages) {
      if (currentStep().range === null) showLive(messages[0]?.text ?? '');
    },

    setAlert(hasFailure) {
      alert.hidden = !hasFailure;
    },

    update(deltaSeconds) {
      const step = currentStep();
      if (step.range !== null) showLive(latestStepNote(step, player.state.time));
      scaleReadout.update();
      progressBar.style.transform = `scaleX(${Math.min(Math.max(player.progress(), 0), 1)})`;
      if (playButton.textContent !== (player.state.playing ? '⏸ หยุด' : '▶ เล่น')) refreshToolbar();
      if (!cameraTween) return;
      cameraTween.elapsed += deltaSeconds;
      const fraction = smoothstep(cameraTween.elapsed / CAMERA_TWEEN_SECONDS);
      camera.position.lerpVectors(cameraTween.fromPosition, cameraTween.toPosition, fraction);
      controls.target.lerpVectors(cameraTween.fromTarget, cameraTween.toTarget, fraction);
      if (fraction >= 1) cameraTween = null;
    },
  };
}
