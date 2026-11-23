// เวลา tween ของกลุ่มที่ขยับ (README §4): 0.2 s หรือ |Δ| / motion.speed ถ้ากลุ่มกำหนด speed
// (Lite: ตัวดันข้างเลื่อนไกลถึง ~600 มม. ด้วยความเร็วเฉลี่ยคงที่) ไฟล์นี้ไม่ใช้ DOM หรือ THREE
import { ACTUATOR_TWEEN_SECONDS } from '../config.js';

/** เวลาที่ใช้เปลี่ยนค่าจาก fromValue ไป toValue (วินาที) */
export function tweenSeconds(motion, fromValue, toValue) {
  const { speed } = motion;
  if (!(speed > 0)) return ACTUATOR_TWEEN_SECONDS;
  return Math.max(ACTUATOR_TWEEN_SECONDS, Math.abs(toValue - fromValue) / speed);
}

/** เวลา tween ที่นานที่สุดของกลุ่ม (เปลี่ยนระหว่างสถานะที่ห่างกันที่สุด) */
export function maxTweenSeconds(motion) {
  const values = Object.values(motion.states);
  return tweenSeconds(motion, Math.min(...values), Math.max(...values));
}
