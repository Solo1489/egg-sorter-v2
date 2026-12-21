// โหมดนำเสนอ: เน้นชิ้นส่วนของขั้นที่กำลังอธิบาย ชิ้นอื่นเปลี่ยนเป็นวัสดุจาง (ไม่แตะวัสดุต้นฉบับ)
import * as THREE from 'three';

/** ชิ้นที่ไม่ได้เน้น: สีกลืนไปทางฉากหลังและโปร่งแสง */
const DIMMED_OPACITY = 0.16;
const DIMMED_TINT = new THREE.Color(0xe9edf1);
const DIMMED_TINT_AMOUNT = 0.55;
const DIMMED_EDGE_OPACITY = 0.07;

/**
 * @param {object} machine ผลจาก buildMachine()
 */
export function createHighlighter(machine) {
  const entries = [...machine.partNodes.values()].map(({ mesh }) => ({
    mesh,
    edges: mesh.children.find((child) => child.userData.isEdgeOutline) ?? null,
    original: mesh.material,
    castShadow: mesh.castShadow,
  }));

  const dimmedByOriginal = new Map();
  function dimmedOf(material) {
    if (!dimmedByOriginal.has(material)) {
      const dimmed = material.clone();
      dimmed.color.lerp(DIMMED_TINT, DIMMED_TINT_AMOUNT);
      dimmed.transparent = true;
      dimmed.opacity = Math.min(material.opacity, DIMMED_OPACITY);
      dimmed.depthWrite = false;
      dimmed.emissiveIntensity *= 0.3;
      dimmedByOriginal.set(material, dimmed);
    }
    return dimmedByOriginal.get(material);
  }

  const originalEdgeMaterial = entries.find((entry) => entry.edges)?.edges.material ?? null;
  const dimmedEdgeMaterial = originalEdgeMaterial?.clone() ?? null;
  if (dimmedEdgeMaterial) dimmedEdgeMaterial.opacity = DIMMED_EDGE_OPACITY;

  /** ภาพ UI บนจอ (ลูกของ disp.face จาก screenUi.js) — หาตอนใช้งาน เพราะอาจถูกแนบหลังสร้าง highlighter */
  const dimmedScreenByOriginal = new Map();
  function dimmedScreenOf(material) {
    if (!dimmedScreenByOriginal.has(material)) {
      const dimmed = material.clone();
      dimmed.color.lerp(DIMMED_TINT, DIMMED_TINT_AMOUNT);
      dimmed.transparent = true;
      dimmed.opacity = DIMMED_OPACITY;
      dimmed.depthWrite = false;
      dimmedScreenByOriginal.set(material, dimmed);
    }
    return dimmedScreenByOriginal.get(material);
  }

  function applyToScreenUi(mesh, isDimmed) {
    for (const child of mesh.children) {
      if (!child.userData.isScreenUi) continue;
      child.userData.originalMaterial ??= child.material;
      const original = child.userData.originalMaterial;
      child.material = isDimmed ? dimmedScreenOf(original) : original;
    }
  }

  return {
    /** @param {Set<string> | null} partIds ชิ้นที่ต้องเน้น ; null = ทุกชิ้นปกติ */
    setFocus(partIds) {
      for (const entry of entries) {
        const isDimmed = partIds !== null && !partIds.has(entry.mesh.userData.partId);
        entry.mesh.material = isDimmed ? dimmedOf(entry.original) : entry.original;
        entry.mesh.castShadow = isDimmed ? false : entry.castShadow;
        if (entry.edges && dimmedEdgeMaterial) entry.edges.material = isDimmed ? dimmedEdgeMaterial : originalEdgeMaterial;
        applyToScreenUi(entry.mesh, isDimmed);
      }
    },

    /** กรอบรวมในพิกัด Three.js ของชิ้นที่ระบุ (ท่าปัจจุบันของกลไก) */
    worldBoxOf(partIds) {
      const box = new THREE.Box3();
      machine.root.updateMatrixWorld(true);
      for (const entry of entries) {
        if (partIds.has(entry.mesh.userData.partId)) box.expandByObject(entry.mesh, true);
      }
      return box;
    },
  };
}
