// จุดเริ่มของแอป: ตรวจสเปก → สร้างโมเดล → verify → ไข่/ไฟ/ป้าย/ตัวเล่น → UI → วนเรนเดอร์
import { PLAYLIST_ID } from './animation/compile.js';
import { createPlayer } from './animation/player.js';
import { buildMachine } from './buildMachine.js';
import { BUILD_THROUGH_MODULE, MM_TO_M } from './config.js';
import { specBoundsToWorldBox, specPointToWorld } from './coords.js';
import { createDeviceLayer, DEVICE_KINDS } from './devices.js';
import { createDimensionLayer } from './dimensions.js';
import { createEggLayer } from './egg.js';
import { createMaintenanceGuard } from './maintenanceGuard.js';
import { createHandleInteraction } from './handles.js';
import { createPivotGizmos } from './groups.js';
import { createLabelLayer } from './labels.js';
import { createLightController } from './leds.js';
import { createSpinIndicators } from './presentation/indicators.js';
import { createPresenter } from './presentation/presenter.js';
import { resolveSteps } from './presentation/steps.js';
import { createReferenceTable, parseTableOption } from './referenceTable.js';
import { createSceneContext } from './scene.js';
import { attachScreenUi } from './screenUi.js';
import { checkAnimationSpec, checkPartsSpec } from './selfCheck.js';
import { animationSpec, partsSpec } from './spec.js';
import { createSpecIndex, modulesThrough } from './specIndex.js';
import { createFocusToggle } from './ui/focus.js';
import { createHud } from './ui/hud.js';
import { createPanel, focusDevice } from './ui/panel.js';
import { summarizeByModule, verifyMachine } from './verify.js';
import { createVisibilityController } from './visibility.js';

/** ความยาวลูกศรแกน เป็นสัดส่วนของรัศมีทรงกลมที่ครอบเครื่อง */
const GIZMO_LENGTH_FACTOR = 0.09;
const MAX_FRAME_SECONDS = 0.1;

/**
 * ตัวเลือกจาก URL (ใช้ตอนตรวจงาน/จับภาพ)
 *   (ค่าเริ่มต้น)               โหมดนำเสนอ: ภาพรวม + 6 ขั้นการทำงาน แถบปุ่มย่อ ซ่อนผลตรวจ
 *   ?step=0..6 | feed | inspect | transfer | reject | grade-a | grade-b   เปิดที่ขั้นนั้น (โหมดนำเสนอ)
 *   ?step=2&t=9                หยุดภาพของขั้นนั้นที่เวลา t ของ demo_playlist (จับภาพนำเสนอ)
 *   ?dev=1                     โหมดตรวจงาน: แผงตั้งค่าเต็ม + กล่องผลตรวจ + ปุ่มโฟกัส (แบบเดิม)
 *   ?view=front|side|top|iso   มุมกล้องเริ่มต้น
 *   ?ui=0                      ซ่อนแผงควบคุมและ HUD
 *   ?ghost=1  ?gizmos=1  ?labels=0  ?states=1   โหมดโปร่งใส / แกนของกลุ่ม / ป้ายชื่อ / ป้ายสถานะ
 *   ?dims=0  ?dimsDetail=1     ซ่อนเส้นวัดขนาดรวม / แสดงเส้นวัดละเอียด (ช่วงโมดูล + ความกว้างชุดราง)
 *   ?program=L_A&t=19.1        เลือกลำดับและหยุดไว้ที่เวลา t (ไม่เล่นอัตโนมัติ)
 *   ?play=0                    ไม่เล่นอัตโนมัติ
 *   ?state=beam.lift:UP,beam.shift:FWD   ตั้งสถานะกลุ่มตอนเริ่ม (หยุดการเล่น)
 *   ?focus=146,39,120&zoom=3   เล็งกล้องไปที่จุดในพิกัดสเปก (มม.) แล้วซูมเข้า
 *   ?devices=1 | servo | electronics   ป้ายเลขอุปกรณ์ (SV = servo, E = อิเล็กทรอนิกส์) ; ค่าเริ่มต้นปิด
 *   ?device=SV5                ซูมไปที่อุปกรณ์นั้นตอนเริ่ม
 *   ?table=750 | 750,back      โต๊ะอ้างอิงโปร่งใสลึก 750 มม. ขอบหน้าตรงหน้าเครื่อง (,back = ชิดหลังเครื่อง) ไว้ดูส่วนที่ยื่นพ้นโต๊ะ
 */
function parseDeviceKinds(value) {
  if (value === null || value === '0') return [];
  if (value === '1') return [...DEVICE_KINDS];
  return value.split(',').filter((kind) => DEVICE_KINDS.includes(kind));
}

function readUrlOptions() {
  const params = new URLSearchParams(window.location.search);
  const initialStates = (params.get('state') ?? '')
    .split(',')
    .filter(Boolean)
    .map((pair) => pair.split(':'));
  return {
    dev: params.get('dev') === '1',
    stepId: params.get('step') ?? '',
    view: params.get('view') ?? 'iso',
    showUi: params.get('ui') !== '0',
    ghost: params.get('ghost') === '1',
    gizmos: params.get('gizmos') === '1',
    labels: params.get('labels') !== '0',
    stateLabels: params.get('states') === '1',
    dimensions: params.get('dims') !== '0',
    dimensionDetail: params.get('dimsDetail') === '1',
    deviceKinds: parseDeviceKinds(params.get('devices')),
    focusSpecPoint: params.has('focus') ? params.get('focus').split(',').map(Number) : null,
    zoom: Number(params.get('zoom') ?? 1),
    focusDeviceId: params.get('device'),
    programId: params.get('program') ?? PLAYLIST_ID,
    time: params.has('t') ? Number(params.get('t')) : null,
    autoplay: params.get('play') !== '0' && !params.has('t') && !params.has('state'),
    table: parseTableOption(params.get('table')),
    initialStates,
  };
}

function reportChecks(hud, key, label, results) {
  const failed = results.filter((result) => !result.ok);
  console.groupCollapsed(`${failed.length === 0 ? '✅' : '❌'} self-check: ${label}`);
  console.table(results.map(({ check, ok, detail }) => ({ check, ok, detail })));
  console.groupEnd();
  hud.setStatus(key, {
    ok: failed.length === 0,
    text: `self-check ${label}: ${
      failed.length === 0 ? `ผ่าน ${results.length} ข้อ` : `ไม่ผ่าน ${failed.length}/${results.length} ข้อ`
    }`,
    detail: failed.map((result) => result.check).join(' · '),
  });
  return failed.length === 0;
}

function reportVerify(hud, report, moduleOrder) {
  console.groupCollapsed(`${report.ok ? '✅' : '❌'} verify: เทียบ mesh กับสเปก`);
  console.table(summarizeByModule(report, moduleOrder));
  if (!report.ok) console.table(report.failures);
  console.groupEnd();
  hud.setStatus('verify', {
    ok: report.ok,
    text: report.ok
      ? `verify: ผ่าน ${report.rows.length} รายการ (คลาดสูงสุด ${report.maxErrorMm.toFixed(5)} มม.)`
      : `verify: ไม่ผ่าน ${report.failures.length} รายการ`,
    detail: report.failures
      .slice(0, 4)
      .map((row) => `${row.partId} @ ${row.pose}`)
      .join(' · '),
  });
}

/** ก่อนดึงชุดรางออก (กลุ่ม insert.*) F1 ต้องอยู่ที่ STOP ; เครื่อง Lite ไม่มีชุดรางดึงออก ฟังก์ชันนี้จึงไม่เตือนอะไร */
function insertWarning(machine) {
  const stateOf = (groupId) => machine.controller.getStateName(groupId);
  const pulledOut = [...machine.motionGroups.keys()].filter(
    (groupId) => groupId.startsWith('insert.') && stateOf(groupId) !== 'IN',
  );
  if (pulledOut.length === 0) return null;
  const notStopped = [...machine.motionGroups.keys()].filter(
    (groupId) => /^f1(\.|$)/.test(groupId) && stateOf(groupId) !== 'STOP',
  );
  if (notStopped.length === 0) return null;
  return `⚠ ดึง ${pulledOut.join(', ')} ออกอยู่ ขณะที่ ${notStopped.join(', ')} ไม่ได้อยู่ที่ STOP`;
}

function start() {
  const options = readUrlOptions();
  // ตัวเลือกตรวจงาน (?program= ?t= ?state=) ใช้กับแผงเดิม → ไม่เปิดโหมดนำเสนอ
  // ยกเว้น ?step=…&t=… : เปิดขั้นนั้นแล้วหยุดภาพที่เวลา t (ใช้จับภาพนำเสนอ)
  const isPresentation =
    options.showUi &&
    !options.dev &&
    options.programId === PLAYLIST_ID &&
    (options.time === null || options.stepId !== '') &&
    options.initialStates.length === 0;
  document.body.classList.toggle('ui-hidden', !options.showUi);
  document.body.classList.toggle('presentation', isPresentation);

  const hud = createHud(document.getElementById('hud'));
  const isPartsSpecOk = reportChecks(hud, 'parts', 'parts.json', checkPartsSpec(partsSpec));
  const isAnimationSpecOk = reportChecks(
    hud,
    'animation',
    'animation.json',
    checkAnimationSpec(partsSpec, animationSpec),
  );
  if (!isPartsSpecOk) {
    hud.setTitle('parts.json ไม่ผ่าน self-check จึงไม่สร้างโมเดล');
    return;
  }

  const { moduleOrder } = createSpecIndex(partsSpec);
  const modules = modulesThrough(moduleOrder, BUILD_THROUGH_MODULE);
  hud.setTitle(`โมดูลที่สร้างแล้ว: ${modules.join(' → ')}`);

  const machine = buildMachine(partsSpec, { modules });
  reportVerify(hud, verifyMachine(machine), moduleOrder);
  // ภาพ UI บนจอ ใส่หลัง verify (ไม่ใช่ชิ้นส่วนในสเปก)
  attachScreenUi(machine);

  const viewport = document.getElementById('viewport');
  const sceneContext = createSceneContext(viewport, specBoundsToWorldBox(partsSpec.meta.bounding_box));
  sceneContext.scene.add(machine.root);
  sceneContext.enableDoubleClickFocus(machine.root);

  // โต๊ะอ้างอิงอยู่นอก machine.root: ไม่นับใน verify และไม่รับดับเบิลคลิกโฟกัส
  if (options.table) {
    const table = createReferenceTable(partsSpec.meta.bounding_box, options.table);
    sceneContext.scene.add(table.root);
    // พื้นของฉากเดิมอยู่ที่ผิวล่างของเครื่อง จะบังโต๊ะ → เลื่อนลงเป็นพื้นห้องใต้ขาโต๊ะ
    const sceneFloor = sceneContext.scene.getObjectByName('table');
    if (sceneFloor) sceneFloor.position.y = table.floorZ * MM_TO_M;
    hud.setStatus('table', {
      ok: table.overhangMm === 0,
      text: `โต๊ะอ้างอิงลึก ${options.table.depthMm} มม. (${options.table.alignBack ? 'ชิดหลังเครื่อง' : 'ขอบหน้าตรงหน้าเครื่อง'}): ${
        table.overhangMm === 0 ? 'เครื่องอยู่บนโต๊ะทั้งหมด' : `เครื่องยื่นพ้นโต๊ะ ${Math.round(table.overhangMm)} มม.`
      }`,
    });
  }

  // ลูกศรอยู่ใต้ root (หน่วย มม.) จึงแปลงความยาวจากเมตรกลับด้วยสเกลของ root
  const gizmoLengthMm = (sceneContext.machineSphere.radius * GIZMO_LENGTH_FACTOR) / machine.root.scale.x;
  const pivotGizmos = createPivotGizmos(machine.motionGroups, machine.partNodes, gizmoLengthMm);
  pivotGizmos.visible = options.gizmos;
  machine.root.add(pivotGizmos);

  // วัดจากท่า default ของทุกกลุ่ม ก่อนตัวเล่นหรือ ?state= จะขยับกลไก
  const dimensions = createDimensionLayer(machine, partsSpec);
  dimensions.setOverallVisible(options.dimensions);
  dimensions.setDetailVisible(options.dimensionDetail);

  // ป้ายเลขอุปกรณ์ สร้างตอนกลไกยังอยู่ท่า default (ป้ายผูกกับ mesh จึงขยับตามกลไกหลังจากนี้)
  const devices = createDeviceLayer(machine, partsSpec.devices, (device) =>
    focusDevice({ sceneContext, devices }, device.id),
  );
  for (const kind of options.deviceKinds) devices.setKindVisible(kind, true);

  const lights = createLightController(machine, animationSpec.lights);
  const labels = createLabelLayer(viewport, machine, partsSpec.labels);
  labels.setNamesVisible(options.labels);
  labels.setStatesVisible(options.stateLabels);
  machine.materials.setGhostMode(options.ghost);

  // ตัวเล่นแอนิเมชัน ใช้ได้เมื่อ animation.json ผ่าน self-check เท่านั้น
  let player = null;
  let eggLayer = null;
  let presenter = null;
  // ลูกศรหมุนรอบไข่บนลูกกลิ้ง (โหมดนำเสนอเท่านั้น ; โหมดตรวจงานคงภาพเดิม)
  const spinIndicators = isPresentation ? createSpinIndicators(machine.root, partsSpec.meta.egg) : null;
  if (isAnimationSpecOk) {
    eggLayer = createEggLayer(machine.root, machine.materials, partsSpec.meta.egg);
    player = createPlayer({
      machine,
      eggLayer,
      lights,
      animationSpec,
      partsSpec,
      onEggSamples: (samples) => spinIndicators?.update(samples),
      onFrame: (messages) => {
        hud.setMessages(messages);
        presenter?.setMessages(messages);
      },
    });
    if (options.programId !== PLAYLIST_ID) player.load(options.programId);
    if (options.time !== null) player.seek(options.time);
    if (options.autoplay) player.play();
  } else {
    hud.setPlayback('ปิดการเล่นแอนิเมชัน เพราะ animation.json ไม่ผ่าน self-check');
  }
  // เปิดลิ้นชัก AI = เครื่องหยุด: หยุดเล่น + ซ่อนไข่ในลิ้นชัก / ลูกศรหมุน (วัดเขตลิ้นชักก่อน ?state= จะขยับ)
  const maintenanceGuard = createMaintenanceGuard({ machine, partsSpec, player, eggLayer, spinIndicators });

  for (const [groupId, stateName] of options.initialStates) {
    machine.controller.setState(groupId, stateName, { immediate: true });
  }

  // ชื่อสถานะของทุกกลุ่ม (ไม่รวมกลุ่มที่ follows) สำหรับแผงควบคุม
  const stateModel = {};
  const refreshStateModel = () => {
    for (const groupId of machine.motionGroups.keys()) {
      if (!machine.controller.isFollower(groupId)) stateModel[groupId] = machine.controller.getStateName(groupId);
    }
  };
  refreshStateModel();

  // คลิกที่จับ (motion.handles) เพื่อเปิด/ปิด ; ถ้า timeline ขับกลุ่มนั้นอยู่ให้หยุดเล่นก่อน ไม่ให้ทับกัน
  const handles = createHandleInteraction({
    machine,
    sceneContext,
    onToggle: (groupId) => {
      if (player?.drivesGroup(groupId)) player.pause();
    },
  });

  const visibility = createVisibilityController(machine);
  sceneContext.setView(options.view);
  if (isPresentation && player) {
    presenter = createPresenter({
      steps: resolveSteps(animationSpec, partsSpec),
      player,
      eggLayer,
      machine,
      partsSpec,
      spinIndicators,
      labels,
      dimensions,
      sceneContext,
      initial: { stepId: options.stepId, labels: options.labels, dimensions: options.dimensions, ghost: options.ghost },
    });
    hud.onStatusChange((hasFailure) => presenter.setAlert(hasFailure));
    if (options.time !== null) {
      player.seek(options.time);
      player.pause();
    }
  } else if (options.showUi) {
    createPanel({
      machine,
      sceneContext,
      visibility,
      pivotGizmos,
      labels,
      devices,
      handles,
      dimensions,
      lights,
      player,
      animationSpec,
      stateModel,
      initial: {
        ghost: options.ghost,
        gizmos: options.gizmos,
        labels: options.labels,
        stateLabels: options.stateLabels,
        dimensions: options.dimensions,
        dimensionDetail: options.dimensionDetail,
        deviceKinds: options.deviceKinds,
      },
    });
    const focusToggle = createFocusToggle();
    hud.onStatusChange((hasFailure) => focusToggle.setAlert(hasFailure));
  }
  if (options.focusSpecPoint || options.zoom !== 1) {
    const focusPoint = options.focusSpecPoint
      ? specPointToWorld(options.focusSpecPoint)
      : sceneContext.controls.target.clone();
    sceneContext.focusOn(focusPoint, options.zoom);
  }
  if (options.focusDeviceId) {
    machine.root.updateMatrixWorld(true);
    focusDevice({ sceneContext, devices }, options.focusDeviceId);
  }

  let previousTime = performance.now();
  sceneContext.renderer.setAnimationLoop((time) => {
    const deltaSeconds = Math.min((time - previousTime) / 1000, MAX_FRAME_SECONDS);
    previousTime = time;

    // ขณะเล่น ตัวเล่นตั้งท่าของกลไกเอง ขณะหยุด ตัวควบคุมเดิน tween ของการสั่งด้วยมือ
    // กลุ่มที่ timeline ไม่ได้ขับ (ฝาครอบ ลิ้นชัก ฯลฯ) ยังเดิน tween ต่อได้ระหว่างเล่น
    const isPlaying = player?.tick(deltaSeconds) ?? false;
    machine.controller.update(deltaSeconds, isPlaying ? (groupId) => !player.drivesGroup(groupId) : undefined);
    maintenanceGuard.update();

    refreshStateModel();
    if (player) {
      const { programId, time: t, duration, playing, speed } = player.state;
      hud.setPlayback(`${playing ? '▶' : '⏸'} ${programId}  ${t.toFixed(2)} / ${duration.toFixed(2)} s  ×${speed}`);
    }
    hud.setWarning(insertWarning(machine));
    presenter?.update(deltaSeconds);
    labels.updateStates(machine.controller.getStateName);

    sceneContext.render();
    labels.render(sceneContext.scene, sceneContext.camera);
  });

  // ให้ตรวจจาก console ได้ เช่น __egg.player.seek(6.3) หรือ __egg.machine.controller.setState('esc.F', 'RELEASE')
  window.__egg = { machine, sceneContext, player, lights, devices, partsSpec, animationSpec };
}

start();
