// เปิดซ่อมตู้ AI = เครื่องหยุด: ระหว่างลิ้นชัก AI (หรือกลุ่มที่ requires ลิ้นชัก เช่น ชุดบน) ไม่อยู่ท่า default
// หยุดเล่นแอนิเมชัน + ซ่อนไข่ที่อยู่ในเขตลิ้นชัก + ซ่อนลูกศรหมุน (ลูกกลิ้งออกไปกับลิ้นชักแล้ว ไข่จะลอยค้างในตู้เปล่า)
// ปิดครบทุกกลุ่ม → แสดงกลับ และเล่นต่อถ้าก่อนเปิดเล่นอยู่
// กลุ่มลิ้นชักอ่านจาก parts.json → meta.layout_build.ai_drawer.group ; เขตลิ้นชัก = กรอบของชิ้นในกลุ่มตอนปิด (ไม่ฮาร์ดโค้ดตำแหน่ง)
import * as THREE from 'three';

/**
 * @param {object} deps { machine, partsSpec, player, eggLayer, spinIndicators }
 *   เรียกตอนกลุ่มทุกกลุ่มยังอยู่ท่า default (ก่อน ?state=) เพื่อวัดเขตลิ้นชักตอนปิด
 * @returns {{ update(): void }} เรียกทุกเฟรมหลัง player.tick
 */
export function createMaintenanceGuard({ machine, partsSpec, player, eggLayer, spinIndicators }) {
  const drawerId = partsSpec.meta?.layout_build?.ai_drawer?.group;
  if (!player || !eggLayer || !drawerId || !machine.motionGroups.has(drawerId)) return { update() {} };

  const guardedIds = [drawerId];
  for (const [groupId, { motion }] of machine.motionGroups) {
    if (motion.requires && drawerId in motion.requires) guardedIds.push(groupId);
  }

  machine.root.updateMatrixWorld(true);
  const drawerZone = new THREE.Box3();
  for (const partId of machine.motionGroups.get(drawerId).spec.parts) {
    const mesh = machine.partNodes.get(partId)?.mesh;
    if (mesh) drawerZone.expandByObject(mesh);
  }

  const isOpen = () =>
    guardedIds.some((groupId) => {
      const motionGroup = machine.motionGroups.get(groupId);
      const { motion } = motionGroup;
      const closedValue = motion.states[motion.default];
      return machine.controller.getStateName(groupId) !== motion.default || Math.abs(motionGroup.value - closedValue) > 1e-6;
    });

  const eggPosition = new THREE.Vector3();
  let opened = false;
  let resumeOnClose = false;

  function hideEggsInDrawer() {
    for (const mesh of eggLayer.object.children) {
      if (mesh.visible && drawerZone.containsPoint(mesh.getWorldPosition(eggPosition))) mesh.visible = false;
    }
  }

  return {
    update() {
      const nowOpen = isOpen();
      if (nowOpen && !opened) {
        resumeOnClose = player.state.playing;
        player.pause();
        spinIndicators?.setEnabled(false);
      } else if (!nowOpen && opened) {
        spinIndicators?.setEnabled(true);
        player.seek(player.state.time); // วาดไข่ + ลูกศรของเวลานี้กลับมา
        if (resumeOnClose && !player.state.playing) player.play();
      }
      opened = nowOpen;
      if (opened) hideEggsInDrawer(); // ทุกเฟรม: ถ้ากดเล่นระหว่างเปิด ไข่ในเขตลิ้นชักก็ยังไม่โผล่
    },
  };
}
