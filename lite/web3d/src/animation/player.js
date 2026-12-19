// ตัวเล่นแอนิเมชัน: เวลา → ท่าของกลไก ไข่ ไฟ และข้อความ (ค่าทั้งหมดมาจาก compileProgram)
import { compileProgram, PLAYLIST_ID, sampleEgg } from './compile.js';

/** แสดง event/note ย้อนหลังกี่วินาที และไม่เกินกี่บรรทัด (ใหม่สุดก่อน) */
const MESSAGE_WINDOW_SECONDS = 2.5;
const MAX_MESSAGES = 4;
export const SPEED_RANGE = { min: 0.25, max: 2, step: 0.25 };

/**
 * @param {object} deps { machine, eggLayer, lights, animationSpec, partsSpec, onFrame, onEggSamples }
 *   onFrame(messages, playerState) เรียกทุกครั้งที่ประเมินเวลาใหม่
 *   onEggSamples(samples) ท่าของไข่ทุกฟองในเฟรมนี้ (ใช้วาดลูกศรหมุนของโหมดนำเสนอ)
 */
export function createPlayer({ machine, eggLayer, lights, animationSpec, partsSpec, onFrame, onEggSamples }) {
  /** แผงควบคุมผูกกับ object นี้โดยตรง */
  const state = { programId: PLAYLIST_ID, time: 0, duration: 0, playing: false, speed: 1, loop: true };
  let program = null;
  /** ช่วงที่เล่นวน [เริ่ม, จบ] (โหมดนำเสนอทีละขั้น) ; null = ทั้งลำดับ */
  let range = null;
  const rangeStart = () => range?.[0] ?? 0;
  const rangeEnd = () => Math.min(range?.[1] ?? Infinity, state.duration);

  function evaluate() {
    const t = state.time;
    for (const groupId of program.drivenGroupIds) {
      if (!machine.motionGroups.has(groupId)) continue;
      machine.controller.setValue(groupId, program.groupValue(groupId, t));
      machine.controller.noteState(groupId, program.groupState(groupId, t));
    }
    const samples = program.eggTracks.map((track) => sampleEgg(track, t));
    eggLayer.update(samples);
    onEggSamples?.(samples);
    for (const lightId of program.lightIds) lights.setState(lightId, program.lightState(lightId, t));
    onFrame?.(program.recentMessages(t, MESSAGE_WINDOW_SECONDS).slice(0, MAX_MESSAGES), state);
  }

  function seek(time) {
    state.time = Math.min(Math.max(time, 0), state.duration);
    evaluate();
  }

  function load(programId) {
    program = compileProgram(animationSpec, partsSpec, programId);
    state.programId = programId;
    state.duration = program.duration;
    eggLayer.setCount(program.eggTracks.length);
    range = null;
    seek(0);
  }

  /** เล่นวนเฉพาะช่วง [start, end] ของลำดับที่โหลดอยู่ (null = ทั้งลำดับ) แล้วไปที่ต้นช่วง */
  function setRange(nextRange) {
    range = nextRange ? [...nextRange] : null;
    seek(rangeStart());
  }

  /** เดินเวลาเมื่อกำลังเล่น คืน true ถ้าได้ประเมินเฟรมนี้ */
  function tick(deltaSeconds) {
    if (!state.playing) return false;
    let time = state.time + deltaSeconds * state.speed;
    if (time > rangeEnd()) {
      if (state.loop) {
        time = rangeStart(); // วนรอบใหม่: ไข่ทุกฟองกลับไปซ่อนจนถึงเวลาเริ่มของตัวเอง
      } else {
        time = rangeEnd();
        state.playing = false;
      }
    }
    seek(time);
    return true;
  }

  load(PLAYLIST_ID);

  return {
    state,
    load,
    seek,
    tick,
    setRange,
    /** ช่วงชั่งน้ำหนักของลำดับที่โหลดอยู่ [{t0, t1, weightG, grade, seqId}] */
    weighings: () => program.weighings,
    /** ลำดับไข่ (ตาม eggTracks) ของช่วงชั่งนั้น */
    eggIndexOfWeighing: (weighing) => program.weighings.indexOf(weighing) >= 0 ? weighing.eggIndex : -1,
    /** ตำแหน่งไข่ลำดับ index ณ เวลา t ในพิกัดสเปก (มม.) ; null = ยังไม่ปรากฏ */
    eggPositionAt: (index, t) => sampleEgg(program.eggTracks[index], t)?.pos ?? null,
    /** ความคืบหน้าในช่วงที่เล่น 0–1 */
    progress: () => (state.time - rangeStart()) / Math.max(rangeEnd() - rangeStart(), 1e-6),
    /** timeline ของลำดับที่โหลดอยู่ตั้งท่ากลุ่มนี้เองหรือไม่ (กลุ่มอื่น เช่น ฝาครอบ ยังสั่งด้วยมือได้ระหว่างเล่น) */
    drivesGroup: (groupId) => program.drivenGroupIds.includes(groupId),
    play() {
      if (state.time >= rangeEnd() || state.time < rangeStart()) seek(rangeStart());
      state.playing = true;
    },
    pause() {
      state.playing = false;
    },
  };
}
