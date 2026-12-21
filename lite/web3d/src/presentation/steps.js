// โหมดนำเสนอ: ภาพรวม + 6 ขั้นการทำงานของเครื่อง
// ไฟล์นี้มีแค่ "เนื้อหา" (ชื่อขั้น คำอธิบาย ชิ้นที่ต้องเน้น) ส่วนช่วงเวลาหาจาก keyframe ใน animation.json
// ทุกขั้นเล่นบน demo_playlist (ไข่ทุกฟองเดินเหมือนเครื่องจริง) แล้วเน้นไข่ฟองที่กำลังอธิบาย
// ไม่ใช้ DOM หรือ THREE จึงตรวจใน Node ได้

/** เวลาเผื่อก่อน/หลังจังหวะสำคัญ ให้คนดูเห็นว่ามาจากไหนและไปจบที่ไหน (วินาที) */
const LEAD_SECONDS = 0.5;
/** มุมกล้องของสถานีปัด: ด้านขวาหน้า มองสูง เห็นไข่กลิ้งจากสถานีลงถาดตลอดทาง */
const KICK_STATION_VIEW = { elevDeg: 35, azimDeg: -10 };
const TAIL_SECONDS = 0.8;

export const OVERVIEW_STEP_ID = 'overview';
/** ชิ้นของจอแสดงผล (โมดูล display) */
const SCREEN_PART_PATTERN = /^disp\./;

/**
 * ขั้นการทำงาน (ลำดับตามที่ไข่เดินจริง)
 *   focus      : ชิ้นที่ต้องเน้น (โมดูล หรือรูปแบบ id ของชิ้น) ที่เหลือจะจางลง
 *   track      : ไข่ใน demo_playlist ที่ต้องเน้น { seq, nth } = ฟองที่ nth ของ sequence นั้น (นับจาก 0)
 *   range      : (seq) => [เริ่ม, จบ] เป็นเวลาภายใน sequence ; หาจาก keyframe
 *   labels     : ป้ายชื่อที่แสดงในขั้นนี้ (ข้อความขึ้นต้นด้วย) ; [] = ไม่แสดง (สถานีปัด: ป้ายจะบังไข่)
 *   view       : ทิศกล้อง (elev/azim แบบเดียวกับ PREVIEW_ISO_VIEW)
 *   ghost      : เปิดโหมดโปร่งใสอัตโนมัติ (ตู้ทึบบังไข่)
 *   scale      : แสดงหน้าจอตาชั่งสถานี 5 (ขั้นอื่นซ่อน เพราะจะเห็นผลชั่งของไข่ฟองอื่นที่ไม่ได้อธิบาย)
 *   screen     : จอแสดงผลสว่าง (ไม่จาง) แต่ไม่นับเข้ากรอบกล้อง
 *   spin       : ลูกศรหมุนรอบไข่เป็นสีส้ม (ขั้นอื่นเป็นสีเทาจาง ไม่ดึงสายตา)
 *   station    : สถานีปัด { kick: กลุ่มแขนปัด, tray: ถาด, arm / trayText: ข้อความป้าย } → ป้ายที่แขนปัด + ป้ายบนถาด
 *   tags       : ป้ายแคปซูลแบบเดียวกับสถานีปัด { text, parts: [รูปแบบ id], anchor } (แทนป้ายชื่อเดิมที่ลอยทับไข่)
 *                anchor 'front' = หน้าชิ้น ค่อนขึ้นบน ; 'below' = ใต้ชิ้น ด้านหน้า
 */
const STEP_DEFINITIONS = [
  {
    id: OVERVIEW_STEP_ID,
    short: 'ภาพรวม',
    title: 'ภาพรวมการทำงาน',
    description:
      'ไข่จากถาดป้อน 2 เลน ผ่านตู้ AI ตรวจรอยร้าว แล้วคานส่งไข่พาไปทีละสถานี ชั่งน้ำหนัก และปัดลงถาด เสีย / A / B ครั้งละ 2 ฟองทุก 6 วินาที',
    labels: ['ถาดป้อน', 'ตู้ AI', 'คานส่งไข่', 'ถาด เสีย', 'แผงปุ่ม'],
    scale: true,
    spin: true,
  },
  {
    id: 'feed',
    short: 'ป้อนไข่',
    title: 'ป้อนไข่ 2 เลน',
    description:
      'วางไข่ในถาดป้อนเลนละ 10 ฟอง ประตูปล่อยไข่ (servo) ปล่อยทีละฟองพร้อมกันทั้ง 2 เลน ไข่กลิ้งตามร่อง V เข้าตู้ AI และมีเซนเซอร์นับไข่',
    focus: { modules: ['input'] },
    track: [
      { seq: 'L_B', nth: 0 },
      { seq: 'R_A', nth: 0 },
    ],
    range: (seq) => [-LEAD_SECONDS, timeOf(seq, (kf) => setsTo(kf, 'roller.', 'ON')) + TAIL_SECONDS],
    labels: [],
    tags: [{ text: 'ถาดป้อนไข่ 2 เลน', parts: [/^tray\./], anchor: 'front' }],
    view: { elevDeg: 32, azimDeg: -50 },
  },
  {
    id: 'inspect',
    short: 'ตรวจด้วย AI',
    title: 'ตู้ AI ตรวจไข่ร้าว',
    description:
      'ลูกกลิ้งหมุนไข่ให้กล้องเห็นรอบฟอง ถ่ายด้วยไฟบน แล้วส่องไฟจากด้านล่าง (candling) จากนั้น YOLO ตัดสินว่าไข่ดีหรือเสีย แล้วตัวยกส่งไข่ออกไปที่คาน',
    focus: { modules: ['ai'] },
    screen: true, // AI ตัดสิน → จอโชว์ผล
    track: [
      { seq: 'L_B', nth: 0 },
      { seq: 'R_A', nth: 0 },
    ],
    range: (seq) => [
      timeOf(seq, (kf) => setsTo(kf, 'roller.', 'ON')) - LEAD_SECONDS,
      timeOf(seq, (kf) => setsTo(kf, 'k0.', 'KICK')) + TAIL_SECONDS,
    ],
    labels: [], // กล้องซูมใกล้ ป้ายตู้ AI จะไปชนแถบปุ่มด้านบน ; หัวการ์ดบอกอยู่แล้ว
    view: { elevDeg: 38, azimDeg: -62 },
    ghost: true,
    spin: true,
  },
  {
    id: 'transfer',
    short: 'คานส่งไข่',
    title: 'คานส่งไข่ (walking beam)',
    description:
      'ทุก 3 วินาที คานยกไข่ทุกฟองขึ้นพร้อมกัน เลื่อนไปทางขวา 1 สถานี วางลง แล้วถอยกลับ ไข่จึงเดินเป็นจังหวะโดยไม่ชนกัน',
    focus: { partIds: [/^beam\./, /^st\d\.pad/] },
    track: [{ seq: 'L_B', nth: 0 }],
    range: (seq) => {
      const kick = timeOf(seq, (kf) => setsTo(kf, 'k0.', 'KICK'));
      const lifts = timesOf(seq, (kf) => setsTo(kf, 'beam.lift', 'UP')).filter((t) => t > kick);
      return [kick - 0.2, lifts[1] + 1.2];
    },
    labels: [],
    tags: [{ text: 'คานส่งไข่', parts: [/^beam\.f\.bar$/], anchor: 'below' }],
    view: { elevDeg: 30, azimDeg: -70 },
  },
  {
    id: 'reject',
    short: 'ปัดไข่เสีย',
    title: 'สถานี 3: ปัดไข่เสีย',
    description: 'ไข่ที่ AI ตัดสินว่าร้าว เมื่อถึงสถานี 3 แขนปัดจะดันไข่ลงถาดไข่เสีย ไข่ดีจะเดินต่อไปสถานีถัดไป',
    focus: { partIds: [/^st3\./, /^out\.reject/] },
    track: [{ seq: 'R_reject', nth: 0 }],
    range: (seq) => kickRange(seq, 'f1'),
    station: { kick: 'f1', tray: 'reject', arm: 'แขนปัดไข่เสีย', trayText: 'ถาดไข่เสีย (ร้าว + แตก)' },
    view: KICK_STATION_VIEW,
    labels: [],
  },
  {
    id: 'grade-a',
    short: 'ชั่ง + ไข่ A',
    title: 'สถานี 5: ชั่งน้ำหนัก + ปัดไข่ A',
    description:
      'แท่นพักสถานี 5 อยู่บน load cell ชั่งตอนที่ servo ทุกตัวนิ่ง ถ้าหนัก 65 กรัมขึ้นไปเป็นเกรด A แขนปัดดันลงถาด A ทันที',
    focus: { partIds: [/^st5\./, /^sc\./, /^out\.A/] },
    screen: true, // จอโชว์น้ำหนัก/เกรด
    track: [{ seq: 'L_A', nth: 0 }],
    range: (seq) => kickRange(seq, 'k1'),
    station: { kick: 'k1', tray: 'A', arm: 'แขนปัดไข่ A', trayText: 'ถาด A' },
    view: KICK_STATION_VIEW,
    scale: true,
    labels: [],
  },
  {
    id: 'grade-b',
    short: 'ไข่ B',
    title: 'สถานี 5 → 7: ไข่ B',
    description:
      'ชั่งที่สถานี 5 ได้ไม่ถึง 65 กรัม (เกรด B) แขนปัด A จึงไม่ทำงาน คานพาไข่เดินต่อสถานี 6 → 7 แล้วแขนปัดดันลงถาด B',
    focus: { partIds: [/^st[567]\./, /^sc\./, /^out\.B/] },
    screen: true, // จอโชว์น้ำหนัก/เกรด
    track: [{ seq: 'L_B', nth: 0 }],
    range: (seq) => weighToTrayRange(seq),
    station: { kick: 'kB', tray: 'B', arm: 'แขนปัดไข่ B', trayText: 'ถาด B' },
    view: KICK_STATION_VIEW,
    scale: true,
    labels: [],
  },
];

function setsTo(keyframe, groupPrefix, state) {
  return Object.entries(keyframe.set ?? {}).some(([groupId, value]) => groupId.startsWith(groupPrefix) && value === state);
}

function timesOf(sequence, predicate) {
  return sequence.keyframes.filter(predicate).map((keyframe) => keyframe.t);
}

function timeOf(sequence, predicate) {
  const [t] = timesOf(sequence, predicate);
  if (t === undefined) throw new Error(`โหมดนำเสนอ: ไม่พบจังหวะที่ต้องการใน sequence "${sequence.id}"`);
  return t;
}

/** ช่วงของสถานีปัด: ตั้งแต่คานพาไข่มาถึงสถานี (คานยกครั้งล่าสุดก่อนปัด) จนไข่ถึงถาด */
function kickRange(sequence, kickGroupId) {
  const kick = timeOf(sequence, (kf) => setsTo(kf, kickGroupId, 'KICK'));
  const liftBefore = timesOf(sequence, (kf) => setsTo(kf, 'beam.lift', 'UP')).filter((t) => t < kick).at(-1) ?? kick;
  return [liftBefore - LEAD_SECONDS, sequence.keyframes.at(-1).t + TAIL_SECONDS];
}

/** ตั้งแต่คานพาไข่มาถึงแท่นชั่ง (สถานี 5) จนไข่ถึงถาด: เห็นตัวเลขน้ำหนัก แล้วไข่เดินต่อทีละสถานี */
function weighToTrayRange(sequence) {
  const weigh = timeOf(sequence, (kf) => kf.weigh);
  const liftBefore = timesOf(sequence, (kf) => setsTo(kf, 'beam.lift', 'UP')).filter((t) => t < weigh).at(-1) ?? weigh;
  return [liftBefore - LEAD_SECONDS, sequence.keyframes.at(-1).t + TAIL_SECONDS];
}

/** ลำดับของไข่ใน demo_playlist: ฟองที่ nth ของ sequence นั้น */
function playlistIndexOf(playlist, { seq, nth }) {
  const indices = playlist.map((entry, index) => (entry.seq === seq ? index : -1)).filter((index) => index >= 0);
  if (indices[nth] === undefined) throw new Error(`โหมดนำเสนอ: demo_playlist ไม่มี ${seq} ฟองที่ ${nth + 1}`);
  return indices[nth];
}

/**
 * ป้ายของสถานีปัด: ที่แขนปัด (ชิ้นในกลุ่มแขนปัด) และบนถาด (พื้นถาด) สีตามวัสดุพื้นถาดใน parts.json
 * @returns {Array<{kind: 'arm' | 'tray', text, color, partIds: Set<string>}>}
 */
function stationCallouts(station, partsSpec) {
  const group = partsSpec.groups.find((entry) => entry.id === station.kick);
  const floor = partsSpec.parts.find((part) => part.id === `out.${station.tray}.floor`);
  if (!group || !floor) throw new Error(`โหมดนำเสนอ: ไม่พบแขนปัด "${station.kick}" หรือพื้นถาด "${station.tray}"`);
  const color = partsSpec.materials[floor.material]?.color ?? null;
  const fill = (text) => text.replace('{threshold}', partsSpec.meta.grade.threshold_g);
  return [
    { kind: 'arm', text: fill(station.arm), color, partIds: new Set(group.parts) },
    { kind: 'tray', text: fill(station.trayText), color, partIds: new Set([floor.id]) },
  ];
}

/** ป้ายแคปซูลของชิ้นทั่วไป (สีเริ่มต้นของโหมดนำเสนอ) */
function tagCallouts(tags, partsSpec) {
  return tags.map(({ text, parts, anchor }) => {
    const partIds = new Set(partsSpec.parts.filter((part) => parts.some((pattern) => pattern.test(part.id))).map((part) => part.id));
    if (partIds.size === 0) throw new Error(`โหมดนำเสนอ: ป้าย "${text}" ไม่มีชิ้นส่วนให้ชี้`);
    return { kind: anchor, text, color: null, partIds };
  });
}

function matchesFocus(part, focus) {
  if (focus.modules?.includes(part.module)) return true;
  return (focus.partIds ?? []).some((pattern) => pattern.test(part.id));
}

/**
 * ข้อความ note/event ของไข่ฟองที่เน้น (เวลาใน playlist) ไว้แสดงว่าตอนนี้เครื่องกำลังทำอะไร
 * จังหวะชั่งแสดงน้ำหนักของไข่ฟองนั้น (demo_playlist[].weight_g ; ไม่มีใช้ keyframe weight_g)
 */
function notesOf(sequence, start, weightG, thresholdG) {
  return sequence.keyframes.flatMap((keyframe) => {
    if (keyframe.weigh) {
      const weight = weightG ?? keyframe.weight_g;
      if (weight !== undefined) {
        const isGradeA = weight >= thresholdG;
        return [{ t: start + keyframe.t, text: `ชั่งได้ ${weight.toFixed(1)} g (${isGradeA ? '≥' : '<'} ${thresholdG} g) → เกรด ${isGradeA ? 'A' : 'B'}` }];
      }
    }
    return ['note', 'event'].filter((kind) => keyframe[kind]).map((kind) => ({ t: start + keyframe.t, text: keyframe[kind] }));
  });
}

/**
 * แปลงนิยามขั้นเป็นข้อมูลที่ใช้เล่นได้
 * @returns {Array<{id, short, title, description, labels, view, ghost, range: [number, number] | null,
 *                  eggIndices: number[], focusPartIds: Set<string> | null, notes: Array<{t, text}>}>}
 *   range / eggIndices / focusPartIds เป็นเวลาและลำดับไข่ใน demo_playlist ; null = ทั้งเครื่อง
 */
export function resolveSteps(animationSpec, partsSpec) {
  const sequencesById = new Map(animationSpec.sequences.map((sequence) => [sequence.id, sequence]));
  const playlist = animationSpec.demo_playlist;

  return STEP_DEFINITIONS.map((definition) => {
    const base = {
      id: definition.id,
      short: definition.short,
      title: definition.title,
      description: definition.description,
      labels: definition.labels,
      view: definition.view ?? null,
      ghost: definition.ghost ?? false,
      scale: definition.scale ?? false,
      spin: definition.spin ?? false,
      callouts: [
        ...(definition.station ? stationCallouts(definition.station, partsSpec) : []),
        ...tagCallouts(definition.tags ?? [], partsSpec),
      ],
    };
    if (!definition.track) return { ...base, range: null, eggIndices: [], focusPartIds: null, highlightPartIds: null, notes: [] };

    const eggIndices = definition.track.map((track) => playlistIndexOf(playlist, track));
    // ช่วงเวลาอิงไข่ฟองแรกของขั้น: เวลาใน sequence + เวลาเริ่มของไข่ฟองนั้นใน playlist
    const lead = playlist[eggIndices[0]];
    const leadSequence = sequencesById.get(lead.seq);
    const [start, end] = definition.range(leadSequence);
    const focusPartIds = new Set(
      partsSpec.parts.filter((part) => matchesFocus(part, definition.focus)).map((part) => part.id),
    );
    if (focusPartIds.size === 0) throw new Error(`โหมดนำเสนอ: ขั้น "${definition.id}" ไม่มีชิ้นส่วนให้เน้น`);
    // จอสว่างด้วยแต่ไม่นับเข้ากรอบกล้อง (กล้องจัดตาม focusPartIds เท่านั้น)
    const highlightPartIds = definition.screen
      ? new Set([...focusPartIds, ...partsSpec.parts.filter((part) => SCREEN_PART_PATTERN.test(part.id)).map((part) => part.id)])
      : focusPartIds;
    return {
      ...base,
      range: [Math.max(0, lead.start + start), lead.start + end],
      eggIndices,
      focusPartIds,
      highlightPartIds,
      notes: notesOf(leadSequence, lead.start, lead.weight_g, partsSpec.meta.grade.threshold_g),
    };
  });
}
