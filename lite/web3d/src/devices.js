// ป้ายเลขอุปกรณ์จาก parts.json → devices: SV1–SV9 = servo, E1–E17 = อุปกรณ์ไฟฟ้า/อิเล็กทรอนิกส์
// ป้ายผูกไว้กับ mesh ของชิ้นแรกในรายการ จึงขยับตามกลไก (เช่น SV6 ขึ้นลงไปกับแท่นยก)
// และหายไปเองเมื่อซ่อนโมดูลของชิ้นนั้น (CSS2DRenderer ไม่วาดลูกของ object ที่ซ่อนอยู่)
import * as THREE from 'three';
import { CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';

export const DEVICE_KINDS = ['servo', 'electronics'];
const HIGHLIGHT_MS = 2500;

function createDeviceElement(device) {
  const element = document.createElement('div');
  element.className = `scene-label scene-label--device scene-label--${device.kind}`;
  element.title = `${device.id} · ${device.name} (${device.model})`;
  const number = document.createElement('b');
  number.textContent = device.id;
  const model = document.createElement('span');
  model.className = 'device-model';
  model.textContent = ` ${device.model}`;
  element.append(number, model);
  return element;
}

/**
 * @param {object} machine ผลจาก buildMachine() (ต้องอยู่ในท่า default ก่อนเรียก)
 * @param {Array<{id, kind, name, model, parts: string[]}>} deviceSpecs parts.json → devices
 * @param {(device: object) => void} [onSelect] เรียกเมื่อคลิกป้าย
 */
export function createDeviceLayer(machine, deviceSpecs = [], onSelect = () => {}) {
  machine.root.updateMatrixWorld(true);
  const entries = [];

  for (const device of deviceSpecs) {
    const meshes = device.parts.map((partId) => machine.partNodes.get(partId)?.mesh).filter(Boolean);
    if (meshes.length === 0) continue; // โมดูลของอุปกรณ์นี้ยังไม่ได้สร้าง

    // geometry ของทุกชิ้นถูกย้ายให้กึ่งกลางอยู่ที่ origin ของ mesh → ตำแหน่ง mesh = กึ่งกลางชิ้น
    const centroid = new THREE.Vector3();
    for (const mesh of meshes) centroid.add(mesh.getWorldPosition(new THREE.Vector3()));
    centroid.divideScalar(meshes.length);

    const anchor = meshes[0];
    const label = new CSS2DObject(createDeviceElement(device));
    label.position.copy(anchor.worldToLocal(centroid.clone()));
    label.visible = false;
    label.element.addEventListener('click', () => onSelect(device));
    anchor.add(label);
    entries.push({ device, label });
  }

  const entryById = new Map(entries.map((entry) => [entry.device.id, entry]));
  const highlightTimers = new Map();

  return {
    devices: entries.map(({ device }) => device),
    /** @param {'servo'|'electronics'} kind */
    setKindVisible(kind, isVisible) {
      for (const { device, label } of entries) {
        if (device.kind !== kind) continue;
        const pending = highlightTimers.get(device.id);
        if (pending) pending.wasVisible = isVisible; // กำลังเน้นอยู่: ให้คงสถานะใหม่หลังหมดเวลาเน้น
        else label.visible = isVisible;
      }
    },
    /** จุดกึ่งกลางของอุปกรณ์ในพิกัดโลก ณ ท่าปัจจุบัน */
    worldPositionOf(deviceId) {
      return entryById.get(deviceId)?.label.getWorldPosition(new THREE.Vector3()) ?? null;
    },
    /** แสดงป้ายของอุปกรณ์นี้ (แม้ปิดป้ายชนิดนั้นอยู่) และเน้นสีชั่วคราว */
    highlight(deviceId) {
      const entry = entryById.get(deviceId);
      if (!entry) return;
      const { label } = entry;
      const wasVisible = label.visible;
      label.visible = true;
      label.element.classList.add('is-highlighted');
      clearTimeout(highlightTimers.get(deviceId)?.timer);
      const restoreVisible = highlightTimers.get(deviceId)?.wasVisible ?? wasVisible;
      const timer = setTimeout(() => {
        label.element.classList.remove('is-highlighted');
        label.visible = highlightTimers.get(deviceId)?.wasVisible ?? restoreVisible;
        highlightTimers.delete(deviceId);
      }, HIGHLIGHT_MS);
      highlightTimers.set(deviceId, { timer, wasVisible: restoreVisible });
    },
  };
}
