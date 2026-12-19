// โหมดนำเสนอ: ตัวช่วยให้กรรมการเข้าใจทันที
//   - ลูกศรวงโค้งรอบไข่ที่กำลังหมุนบนลูกกลิ้ง (หมุนตามไข่ ; แกน / ช่วงหมุนจาก animation.json)
//   - ตัวเลขน้ำหนักเหนือไข่ที่สถานี 5: วิ่งขึ้นตอน load cell อ่านค่า แล้วค้างค่าที่ชั่งได้ (ตัวเลขอย่างเดียว ไม่มีกรอบ ไม่ทับป้ายอื่น)
//     ภาพรวม = ค้างที่ตาชั่ง ; ขั้นที่เน้นไข่ = เฉพาะไข่ฟองนั้น และลอยตามไข่ไปทีละสถานีจนตกถาด
// ขนาดอิงรัศมีไข่จาก parts.json → meta.egg ; ตำแหน่งตัวเลขอิงตำแหน่งไข่ตอนชั่งใน animation.json
import * as THREE from 'three';
import { createLabel } from '../labels.js';

const ARROW_COLOR = 0xff7a00;
const MUTED_ARROW_COLOR = 0x8a94a3;
const MUTED_ARROW_OPACITY = 0.2;
/** วงลูกศร: รัศมีเท่ากับรัศมีสั้นของไข่ × ค่านี้ (ล้อมรอบไข่) ; ความหนาเป็นสัดส่วนของรัศมีสั้น */
const ARROW_RING_SCALE = 1.35;
const ARROW_TUBE_SCALE = 0.07;
const ARROW_ARC_RADIANS = Math.PI * 1.55;
const ARROW_HEAD_SCALE = 0.32;
const Z_AXIS = new THREE.Vector3(0, 0, 1);

/** ลูกศรวงโค้ง 1 ชุด ในระนาบ XY รอบแกน Z (หมุนบวกตามกฎมือขวา = ทิศหัวลูกศร) */
function createArrowRing(ringRadius, material) {
  const tube = ringRadius * (ARROW_TUBE_SCALE / ARROW_RING_SCALE);
  const group = new THREE.Group();
  group.add(new THREE.Mesh(new THREE.TorusGeometry(ringRadius, tube, 8, 48, ARROW_ARC_RADIANS), material));

  const headRadius = ringRadius * (ARROW_HEAD_SCALE / ARROW_RING_SCALE);
  const head = new THREE.Mesh(new THREE.ConeGeometry(headRadius, headRadius * 2.2, 16), material);
  // หัวลูกศรที่ปลายส่วนโค้ง ชี้ไปตามทิศหมุน (กรวยชี้ +Y เดิม → หมุนรอบ Z ไปตามมุมปลายส่วนโค้ง)
  head.position.set(ringRadius * Math.cos(ARROW_ARC_RADIANS), ringRadius * Math.sin(ARROW_ARC_RADIANS), 0);
  head.rotation.z = ARROW_ARC_RADIANS;
  group.add(head);

  // วาดทับทุกอย่าง (ผนังตู้ AI / ลูกกลิ้ง) ให้เห็นชัดเสมอ
  group.traverse((object) => {
    object.renderOrder = 10;
  });
  return group;
}

/**
 * @param {THREE.Object3D} root machine.root (พิกัดสเปก มม.)
 * @param {object} eggSpec parts.json → meta.egg
 */
export function createSpinIndicators(root, eggSpec) {
  const ringRadius = eggSpec.radii_long_axis_y[0] * ARROW_RING_SCALE;
  const material = new THREE.MeshBasicMaterial({ color: ARROW_COLOR, depthTest: false, transparent: true, opacity: 0.95 });
  // ขั้นที่ไม่ได้อธิบายการหมุน: สีเทาจาง ยังเห็นว่าเครื่องทำงานต่อเนื่อง แต่ไม่ดึงสายตา
  const mutedMaterial = new THREE.MeshBasicMaterial({ color: MUTED_ARROW_COLOR, depthTest: false, transparent: true, opacity: MUTED_ARROW_OPACITY });
  let currentMaterial = material;
  const layer = new THREE.Group();
  layer.name = 'spin-indicators';
  root.add(layer);

  const entries = [];
  const alignQuaternion = new THREE.Quaternion();
  const spinQuaternion = new THREE.Quaternion();
  const axis = new THREE.Vector3();
  let enabled = true;

  function arrowAt(index) {
    while (entries.length <= index) {
      const arrow = createArrowRing(ringRadius, currentMaterial);
      layer.add(arrow);
      entries.push(arrow);
    }
    return entries[index];
  }

  return {
    /** true = สีส้มเด่น (ภาพรวม / ขั้นตรวจด้วย AI) ; false = เทาจาง */
    setEmphasized(isEmphasized) {
      currentMaterial = isEmphasized ? material : mutedMaterial;
      for (const arrow of entries) arrow.traverse((object) => {
        if (object.isMesh) object.material = currentMaterial;
      });
    },

    setEnabled(isEnabled) {
      enabled = isEnabled;
      if (!enabled) for (const arrow of entries) arrow.visible = false;
    },

    /** @param {Array<null | object>} samples ผลจาก sampleEgg() ของไข่ทุกฟอง */
    update(samples) {
      if (!enabled) return;
      samples.forEach((sample, index) => {
        const isSpinning = Boolean(sample && sample.spinAxis && sample.spinRpm > 0);
        if (!isSpinning && index >= entries.length) return;
        const arrow = arrowAt(index);
        arrow.visible = isSpinning;
        if (!isSpinning) return;

        axis.set(...sample.spinAxis).normalize();
        alignQuaternion.setFromUnitVectors(Z_AXIS, axis);
        spinQuaternion.setFromAxisAngle(axis, THREE.MathUtils.degToRad(sample.spinDegrees));
        arrow.position.set(...sample.pos);
        arrow.quaternion.copy(spinQuaternion).multiply(alignQuaternion);
      });
    },
  };
}

const COUNT_UP_EASE = (x) => 1 - (1 - x) ** 3;
/** หลังชั่งฟองสุดท้าย ค้างค่าไว้กี่วินาทีก่อนซ่อน */
const LAST_RESULT_HOLD_SECONDS = 3;
/** ตัวเลขลอยเหนือจุดศูนย์กลางไข่ตอนชั่ง = รัศมีสั้นของไข่ × ค่านี้ */
const READOUT_LIFT_SCALE = 2.1;

/**
 * ตัวเลขน้ำหนักที่สถานี 5 (ป้าย CSS2D ตัวเลขอย่างเดียว)
 * @param {object} deps { machine, partsSpec, player }
 */
export function createScaleReadout({ machine, partsSpec, player }) {
  const label = createLabel('', 'scene-label--weight');
  machine.root.add(label);
  const lift = partsSpec.meta.egg.radii_long_axis_y[0] * READOUT_LIFT_SCALE;
  const weighings = () => player.weighings().filter((weighing) => weighing.weightG !== null);

  // ภาพรวม: วางเหนือตำแหน่งไข่ตอนชั่ง (ไข่ทุกฟองชั่งที่แท่นเดียวกัน ; ใช้ฟองแรกที่มีน้ำหนัก)
  const stationPosition = (() => {
    const [first] = weighings();
    const index = first ? player.eggIndexOfWeighing(first) : -1;
    const pos = index >= 0 ? player.eggPositionAt(index, first.t0) : null;
    return pos ? [pos[0], pos[1], pos[2] + lift] : null;
  })();
  if (stationPosition) label.position.set(...stationPosition);

  let rendered = null;
  function show(text) {
    if (text === rendered) return;
    rendered = text;
    label.element.textContent = text ?? '';
    label.element.hidden = text === null;
  }
  let isVisible = true;
  /** ขั้นที่เน้นไข่: แสดงเฉพาะผลชั่งของไข่เหล่านี้ และตัวเลขลอยตามไข่ไปจนตกถาด ; null = ทุกฟอง ที่ตาชั่ง */
  let followed = null;

  const countUp = (weighing, t) =>
    `${(weighing.weightG * (t < weighing.t1 ? COUNT_UP_EASE((t - weighing.t0) / (weighing.t1 - weighing.t0)) : 1)).toFixed(1)} g`;

  function updateAtStation(t) {
    const list = weighings();
    const index = list.findLastIndex((weighing) => weighing.t0 <= t);
    const current = list[index];
    const next = list[index + 1];
    if (!current || (!next && t > current.t1 + LAST_RESULT_HOLD_SECONDS)) return show(null);
    label.position.set(...stationPosition);
    show(countUp(current, t));
  }

  function updateFollowing(t) {
    const current = weighings()
      .filter((weighing) => followed.has(weighing.eggIndex) && weighing.t0 <= t)
      .at(-1);
    const pos = current ? player.eggPositionAt(current.eggIndex, t) : null;
    if (!pos) return show(null);
    label.position.set(pos[0], pos[1], pos[2] + lift);
    show(countUp(current, t));
  }

  return {
    /** @param {boolean} nextVisible @param {number[] | null} eggIndices ไข่ที่ให้ตัวเลขลอยตาม ; null = ที่ตาชั่ง */
    setVisible(nextVisible, eggIndices = null) {
      followed = eggIndices?.length ? new Set(eggIndices) : null;
      isVisible = nextVisible && (followed !== null || stationPosition !== null);
      label.visible = isVisible;
      rendered = undefined;
    },

    update() {
      if (!isVisible) return;
      const t = player.state.time;
      if (followed) updateFollowing(t);
      else updateAtStation(t);
    },
  };
}
