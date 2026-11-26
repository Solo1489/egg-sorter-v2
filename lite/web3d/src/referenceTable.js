// โต๊ะอ้างอิงแบบโปร่งใสใต้เครื่อง (?table=<ความลึก มม.>[,back]) — ไม่ใช่ชิ้นส่วนของเครื่อง ไม่นับใน verify
// ผิวโต๊ะอยู่ที่ผิวล่างสุดของเครื่อง (Z ต่ำสุดของ bounding_box = ใต้โครง 2020) ; ค่าเริ่มต้นขอบหน้าโต๊ะตรงกับหน้าเครื่อง (Y ต่ำสุด) ส่วน ",back" ชิดหลังเครื่อง
import * as THREE from 'three';
import { REFERENCE_TABLE } from './config.js';
import { createSpecRoot } from './coords.js';

/**
 * @param {string | null} value ค่า ?table= เช่น "750" หรือ "750,back"
 * @returns {{ depthMm: number, alignBack: boolean } | null}
 */
export function parseTableOption(value) {
  if (value === null) return null;
  const [depthText, align] = value.split(',');
  const depthMm = Number(depthText);
  if (!Number.isFinite(depthMm) || depthMm <= 0) {
    console.warn(`?table=${value}: ต้องเป็นความลึกโต๊ะ (มม.) เช่น ?table=750 หรือ ?table=750,back`);
    return null;
  }
  return { depthMm, alignBack: align === 'back' };
}

function boxMesh(material, [x0, y0, z0], [x1, y1, z1]) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0), material);
  mesh.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
  return mesh;
}

/**
 * @param {{ min: number[], max: number[] }} machineBounds meta.bounding_box ของเครื่อง (พิกัดสเปก)
 * @param {{ depthMm: number, alignBack: boolean }} option
 * @returns {{ root: THREE.Group, overhangMm: number, floorZ: number }} floorZ = พื้นห้องใต้ขาโต๊ะ (พิกัดสเปก มม.)
 */
export function createReferenceTable(machineBounds, { depthMm, alignBack }) {
  const { heightMm, topThicknessMm, legSizeMm, sideMarginMm, color, opacity } = REFERENCE_TABLE;
  const [minX, minY, topZ] = machineBounds.min;
  const [maxX, maxY] = machineBounds.max;
  const y0 = alignBack ? maxY - depthMm : minY;
  const y1 = y0 + depthMm;
  const x0 = minX - sideMarginMm;
  const x1 = maxX + sideMarginMm;

  const material = new THREE.MeshStandardMaterial({ color, transparent: true, opacity, depthWrite: false });
  const root = createSpecRoot();
  root.name = 'reference-table';
  root.add(boxMesh(material, [x0, y0, topZ - topThicknessMm], [x1, y1, topZ]));
  for (const legX of [x0, x1 - legSizeMm]) {
    for (const legY of [y0, y1 - legSizeMm]) {
      root.add(boxMesh(material, [legX, legY, topZ - heightMm], [legX + legSizeMm, legY + legSizeMm, topZ - topThicknessMm]));
    }
  }
  // ระยะที่เครื่องยื่นพ้นขอบโต๊ะ (รวมทั้งหน้าและหลัง)
  const overhangMm = Math.max(0, y0 - minY) + Math.max(0, maxY - y1);
  return { root, overhangMm, floorZ: topZ - heightMm };
}
