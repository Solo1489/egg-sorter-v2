// ภาพหน้าจอ UI (จาก ../ui/mockup.html ธีมสว่าง ; สร้างใหม่ด้วย npm run ui-shot) บนพื้นที่แสดงผลของจอ disp.face
// ขนาดและตำแหน่งได้จาก geometry ของ disp.face (parts.json) ไม่มีตัวเลขขนาดในโค้ด
import * as THREE from 'three';
import screenUrl from './assets/ui-screen-light.png';

const FACE_PART_ID = 'disp.face';
/** ยกภาพจากผิวหน้าจอเล็กน้อย (มม.) กัน z-fighting */
const SURFACE_OFFSET_MM = 0.05;
/** ลดความสว่างขาวล้วนลงนิด ให้ดูเป็นจอ IPS ไม่ใช่แผ่นเรืองแสง */
const SCREEN_BRIGHTNESS = 0.94;

/**
 * disp.face เป็นกล่องในพิกัดสเปก: ความกว้างจอตามแกน x (ซ้าย→ขวาของคนหน้าเครื่อง) ความสูงจอตามแกน y (ล่าง→บน หลังหมุนเอียง)
 * ผิวจอคือหน้า +z ของกล่อง (หันหาคนหน้าเครื่อง) → ใช้ UV ของ PlaneGeometry ได้ตรงๆ ไม่ต้องหมุน
 * @param {object} machine ผลจาก buildMachine()
 * @returns {THREE.Mesh|null}
 */
export function attachScreenUi(machine) {
  const face = machine.partNodes.get(FACE_PART_ID)?.mesh;
  if (!face) return null;

  face.geometry.computeBoundingBox();
  const size = face.geometry.boundingBox.getSize(new THREE.Vector3());
  const top = face.geometry.boundingBox.max.z;

  const texture = new THREE.TextureLoader().load(screenUrl);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;

  const geometry = new THREE.PlaneGeometry(size.x, size.y);
  geometry.translate(0, 0, top + SURFACE_OFFSET_MM);

  const material = new THREE.MeshBasicMaterial({
    map: texture,
    color: new THREE.Color(SCREEN_BRIGHTNESS, SCREEN_BRIGHTNESS, SCREEN_BRIGHTNESS),
    toneMapped: false,
  });
  const screen = new THREE.Mesh(geometry, material);
  screen.name = `${FACE_PART_ID}:ui`;
  screen.userData = { partId: FACE_PART_ID, module: face.userData.module, isScreenUi: true };
  face.add(screen);
  return screen;
}
