// ที่จับในโมเดล: กลุ่มที่มี motion.handles (เช่น cab.hood) เปิด/ปิดได้ด้วยการคลิกที่ชิ้นที่จับ
// ชี้แล้วเคอร์เซอร์เป็นรูปมือ + ป้ายบอกว่าคลิกแล้วจะเปิดหรือปิด ; การเปิด/ปิดเป็น tween ตาม motion.speed
import * as THREE from 'three';
import { CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';

/** ขยับเมาส์ระหว่างกดกับปล่อยเกินนี้ (px) ถือว่าเป็นการหมุนกล้อง ไม่ใช่คลิก */
const CLICK_MOVE_TOLERANCE_PX = 5;

/** สถานะถัดไปเมื่อสลับ: อยู่ที่ default → สถานะแรกที่ไม่ใช่ default, อยู่ที่อื่น → default */
export function nextHandleState(motion, currentState) {
  if (currentState !== motion.default) return motion.default;
  return Object.keys(motion.states).find((stateName) => stateName !== motion.default);
}

/** คำกริยาบนป้าย: สถานะ REMOVED = ชิ้นที่ถอดออก (ถอด / ใส่กลับ) นอกนั้น เปิด / ปิด ; กลุ่ม handle_steps = เลื่อนออก / เลื่อนเข้า */
function actionVerb(motion, currentState, nextState) {
  const steps = motion.handle_steps;
  if (steps) return steps.indexOf(nextState) > steps.indexOf(currentState) ? 'เลื่อนออก' : 'เลื่อนเข้า';
  if (nextState === motion.default) return currentState === 'REMOVED' ? 'ใส่กลับ' : 'ปิด';
  return nextState === 'REMOVED' ? 'ถอด' : 'เปิด';
}

/** รายการกลุ่มที่มีที่จับ: [{ groupId, name, handlePartIds }] (เฉพาะกลุ่มที่สร้างแล้ว) */
export function listHandleGroups(machine) {
  return [...machine.motionGroups.values()]
    .filter(({ motion }) => Array.isArray(motion.handles) && motion.handles.length > 0)
    .map(({ id, spec, motion }) => ({ groupId: id, name: spec.name ?? id, handlePartIds: motion.handles }));
}

/**
 * @param {object} deps { machine, sceneContext, onToggle(groupId, stateName) }
 *   onToggle เรียกก่อนสั่งกลไก (main.js ใช้หยุดตัวเล่นถ้ากลุ่มนี้ถูก timeline ขับอยู่)
 */
export function createHandleInteraction({ machine, sceneContext, onToggle = () => {} }) {
  const { camera, renderer } = sceneContext;
  const canvas = renderer.domElement;
  const handleGroups = listHandleGroups(machine);

  const groupIdOfHandle = new Map();
  const hintLabels = new Map();
  for (const { groupId, handlePartIds } of handleGroups) {
    for (const partId of handlePartIds) {
      const mesh = machine.partNodes.get(partId)?.mesh;
      if (!mesh) continue;
      groupIdOfHandle.set(mesh, groupId);
      const element = document.createElement('div');
      element.className = 'scene-label scene-label--handle';
      const hint = new CSS2DObject(element);
      hint.center.set(0.5, 1.6); // ลอยเหนือที่จับเล็กน้อย
      hint.visible = false;
      mesh.add(hint);
      hintLabels.set(mesh, hint);
    }
  }

  // motion.handle_steps: คลิกเดินทีละขั้นตามลำดับ ถึงปลายแล้วถอยกลับทีละขั้น (จำทิศของแต่ละกลุ่ม)
  const stepDirection = new Map();
  function nextStateOf(groupId) {
    const { motion } = machine.motionGroups.get(groupId);
    const current = machine.controller.getStateName(groupId);
    const steps = motion.handle_steps;
    if (!steps) return nextHandleState(motion, current);
    const index = steps.indexOf(current);
    if (index < 0) return steps[0];
    let direction = stepDirection.get(groupId) ?? 1;
    if (index + direction < 0 || index + direction >= steps.length) direction = -direction;
    return steps[index + direction];
  }

  /** motion.requires: คลิกได้เมื่อกลุ่มที่ requires ถูกเปิดออกแล้ว (ยังอยู่ default = ต้องเปิดกลุ่มนั้นก่อน) → คืน id กลุ่มนั้น */
  function blockingGroupOf(groupId) {
    const { motion } = machine.motionGroups.get(groupId);
    return Object.keys(motion.requires ?? {}).find((requiredId) => {
      const required = machine.motionGroups.get(requiredId);
      return required && machine.controller.getStateName(requiredId) === required.motion.default;
    });
  }

  function toggle(groupId) {
    if (blockingGroupOf(groupId)) return;
    const { motion } = machine.motionGroups.get(groupId);
    const stateName = nextStateOf(groupId);
    const steps = motion.handle_steps;
    if (steps) {
      const step = steps.indexOf(stateName) - steps.indexOf(machine.controller.getStateName(groupId));
      stepDirection.set(groupId, Math.sign(step) || 1);
    }
    onToggle(groupId, stateName);
    machine.controller.setState(groupId, stateName);
  }

  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2();

  /** ที่จับใต้เมาส์: ข้ามชิ้นโปร่งใส (อะคริลิกใส / โหมดโปร่งใส) แต่หยุดที่ชิ้นทึบชิ้นแรก */
  function handleMeshAt(event) {
    if (groupIdOfHandle.size === 0) return null;
    const bounds = canvas.getBoundingClientRect();
    pointer.set(
      ((event.clientX - bounds.left) / bounds.width) * 2 - 1,
      -((event.clientY - bounds.top) / bounds.height) * 2 + 1,
    );
    raycaster.setFromCamera(pointer, camera);
    for (const { object } of raycaster.intersectObject(machine.root, true)) {
      if (!object.isMesh || !object.visible || !object.userData.partId) continue;
      if (groupIdOfHandle.has(object)) return object;
      if (!object.material.transparent) return null;
    }
    return null;
  }

  let hoveredMesh = null;
  function setHovered(mesh) {
    if (mesh === hoveredMesh) return;
    if (hoveredMesh) hintLabels.get(hoveredMesh).visible = false;
    hoveredMesh = mesh;
    canvas.style.cursor = mesh ? 'pointer' : '';
    if (!mesh) return;
    const groupId = groupIdOfHandle.get(mesh);
    const { motion, spec } = machine.motionGroups.get(groupId);
    const hint = hintLabels.get(mesh);
    const blockingId = blockingGroupOf(groupId);
    if (blockingId) {
      const blocking = machine.motionGroups.get(blockingId);
      hint.element.textContent = `เปิด${blocking.spec.name ?? blockingId} ออกก่อน`;
    } else {
      const current = machine.controller.getStateName(groupId);
      hint.element.textContent = `คลิกเพื่อ${actionVerb(motion, current, nextStateOf(groupId))}${spec.name ?? groupId}`;
    }
    hint.visible = true;
  }

  let downAt = null;
  canvas.addEventListener('pointerdown', (event) => {
    downAt = event.button === 0 ? { x: event.clientX, y: event.clientY } : null;
  });
  canvas.addEventListener('pointerup', (event) => {
    if (!downAt) return;
    const moved = Math.hypot(event.clientX - downAt.x, event.clientY - downAt.y);
    downAt = null;
    if (moved > CLICK_MOVE_TOLERANCE_PX) return;
    const mesh = handleMeshAt(event);
    if (!mesh) return;
    toggle(groupIdOfHandle.get(mesh));
    setHovered(null); // ให้ป้ายคำแนะนำอัปเดตข้อความเมื่อชี้ครั้งถัดไป
  });
  canvas.addEventListener('pointermove', (event) => {
    if (event.buttons !== 0) return; // กำลังลากหมุนกล้อง
    setHovered(handleMeshAt(event));
  });
  canvas.addEventListener('pointerleave', () => setHovered(null));

  return { handleGroups, toggle };
}
