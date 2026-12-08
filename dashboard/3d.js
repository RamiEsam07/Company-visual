import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { clone as cloneSkeleton } from 'three/addons/utils/SkeletonUtils.js';
import { buildOffice, OFFICE_SCALE, officePoint } from './office-world.js';

const canvas = document.querySelector('#scene');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false });
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.8));
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;

const scene = new THREE.Scene();
scene.background = new THREE.Color('#11171a');
scene.fog = new THREE.Fog('#11171a', 38, 78);
const camera = new THREE.PerspectiveCamera(46, innerWidth / innerHeight, .1, 130);
camera.position.set(19, 18, 21);
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 1.2, 0);
controls.enableDamping = true;
controls.dampingFactor = .075;
controls.maxPolarAngle = Math.PI * .48;
controls.minDistance = 9;
controls.maxDistance = 38;

scene.add(new THREE.HemisphereLight('#e6eee9', '#354047', 1.45));
const ambient = new THREE.AmbientLight('#d0d5cf', .32);
scene.add(ambient);
const sun = new THREE.DirectionalLight('#ffe1b0', 2.35);
sun.position.set(-15, 24, -8);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.left = -20;
sun.shadow.camera.right = 20;
sun.shadow.camera.top = 20;
sun.shadow.camera.bottom = -20;
sun.shadow.bias = -.0002;
scene.add(sun);
for (const [x, z, color] of [[-12, -8, '#ffdda6'], [2, -8, '#c8e9e8'], [8, 7, '#c8c3f5'], [-9, 7, '#b8e4cf'], [0, 0, '#ffe5bf']]) {
  const light = new THREE.PointLight(color, 1.15, 12, 1.8);
  light.position.set(x * OFFICE_SCALE, 2.65, z * OFFICE_SCALE);
  scene.add(light);
}

const office = buildOffice(scene);
const employees = new Map();
const roleNames = {
  ceo: 'الرئيس التنفيذي', manager: 'مديرة العمليات', developer: 'مهندس البرمجيات',
  designer: 'مصممة التجربة', marketer: 'مسؤول النمو', qa_reviewer: 'محللة الجودة',
};
const roleColors = {
  ceo: '#d7b56d', manager: '#d8b46a', developer: '#76a9d6',
  designer: '#b29ae8', marketer: '#71bd99', qa_reviewer: '#72c6c2',
};
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
let selected = null;
let avatarTemplate = null;
// ارتفاع موحّد لكل الموظفين بالمتر. للتجربة السريعة: /virtual-hq?h=1.5 (يُقبل من 1.3 إلى 1.9).
const requestedHeight = Number(new URLSearchParams(location.search).get('h'));
const avatarHeight = requestedHeight >= 1.3 && requestedHeight <= 1.9 ? requestedHeight : 1.6;
const figureUnit = avatarHeight / 1.78; // تُشتق منه أحجام الوسم والحلقة كي تبقى متناسبة مع الجسم
const taskPlans = new Map();
let taskEvents = [];
let socket = null;
let reconnectTimer = null;
let toastTimer = null;

function vector(point) {
  return Array.isArray(point) ? new THREE.Vector3(point[0], point[1], point[2]) : point.clone();
}

function nameTag(employee) {
  const canvas = document.createElement('canvas');
  canvas.width = 640;
  canvas.height = 144;
  const context = canvas.getContext('2d');
  const accent = roleColors[employee.role] || '#d7b56d';
  context.fillStyle = '#101519e8';
  context.beginPath();
  context.roundRect(5, 5, 630, 134, 24);
  context.fill();
  context.strokeStyle = accent;
  context.lineWidth = 5;
  context.stroke();
  context.direction = 'rtl';
  context.textAlign = 'center';
  context.textBaseline = 'middle';
  context.fillStyle = '#f5f1e7';
  context.font = '600 42px "IBM Plex Sans Arabic", Arial, sans-serif';
  context.fillText(employee.name || roleNames[employee.role] || 'موظف', 320, 58, 590);
  context.fillStyle = accent;
  context.font = '500 25px "IBM Plex Sans Arabic", Arial, sans-serif';
  context.fillText(employee.id === 'ceo' ? 'CEO · المالك' : (roleNames[employee.role] || employee.role), 320, 104, 590);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false }));
  sprite.scale.set(1.75 * figureUnit, .39 * figureUnit, 1);
  sprite.position.set(0, avatarHeight + .36, 0);
  return sprite;
}

function badgeRing(employee) {
  const color = new THREE.Color(roleColors[employee.role] || '#d7b56d');
  const ring = new THREE.Mesh(
    new THREE.TorusGeometry(.34 * figureUnit, .02, 8, 36),
    new THREE.MeshBasicMaterial({ color, transparent: true, opacity: .8 }),
  );
  ring.rotation.x = Math.PI / 2;
  ring.position.y = .025;
  return ring;
}

function makeFallbackCharacter(employee) {
  const group = new THREE.Group();
  const accent = new THREE.Color(roleColors[employee.role] || '#7896ad');
  const cloth = new THREE.MeshStandardMaterial({ color: accent, roughness: .72 });
  const skin = new THREE.MeshStandardMaterial({ color: '#b98a6d', roughness: .82 });
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(.32, .88, 5, 12), cloth);
  body.position.y = 1.12;
  body.castShadow = true;
  group.add(body);
  const head = new THREE.Mesh(new THREE.SphereGeometry(.25, 16, 12), skin);
  head.position.y = 1.88;
  head.castShadow = true;
  group.add(head);
  const bindPoseMinY = .36;
  const bindPoseHeight = 2.13 - bindPoseMinY;
  const scale = avatarHeight / bindPoseHeight;
  group.scale.setScalar(scale);
  group.position.y = -bindPoseMinY * scale;
  group.userData.baseY = group.position.y;
  return group;
}

const BONE_KEYS = ['l_thigh', 'r_thigh', 'l_calf', 'r_calf', 'l_upperarm', 'r_upperarm', 'l_forearm', 'r_forearm', 'spine02', 'head', 'pelvis'];

// دوران أب العظمة في وضع الراحة نسبةً لجذر الشخصية (محاور العظام في هذا الملف مقلوبة، فلا نعتمد عليها).
function parentRestQuat(bone, root) {
  const chain = [];
  for (let node = bone.parent; node && node !== root; node = node.parent) chain.push(node);
  const q = new THREE.Quaternion();
  for (let i = chain.length - 1; i >= 0; i--) q.multiply(chain[i].quaternion);
  return q;
}

function findBones(root) {
  const bones = {};
  root.traverse((object) => {
    if (!object.isBone) return;
    const name = object.name.toLowerCase();
    if (BONE_KEYS.includes(name)) bones[name] = object;
  });
  const rest = {};
  for (const [key, bone] of Object.entries(bones)) {
    const parent = parentRestQuat(bone, root);
    rest[key] = { local: bone.quaternion.clone(), parent, parentInv: parent.clone().invert() };
  }
  return { bones, rest };
}

function applyCharacterFinish(character, employee) {
  const tint = new THREE.Color(roleColors[employee.role] || '#d7b56d');
  character.traverse((object) => {
    if (!object.isMesh) return;
    object.castShadow = true;
    object.receiveShadow = true;
    if (!object.material) return;
    const materials = Array.isArray(object.material) ? object.material : [object.material];
    const tinted = materials.map((original) => {
      const material = original.clone();
      if (material.color) material.color.lerp(tint, employee.id === 'ceo' ? .075 : .035);
      if ('roughness' in material) material.roughness = Math.max(.35, material.roughness || .65);
      return material;
    });
    object.material = Array.isArray(object.material) ? tinted : tinted[0];
  });
}

// يقيس الجسم من هندسة وضع الربط الأصلية. Box3.setFromObject على SkinnedMesh قبل تحديث العظام
// يعطي صندوقًا مشوّهًا، فيُضخَّم المجسم بعدة أضعاف عن الارتفاع المطلوب.
function bindPoseBox(root) {
  root.updateMatrixWorld(true);
  const box = new THREE.Box3();
  root.traverse((object) => {
    if (!object.isMesh || !object.geometry) return;
    object.geometry.computeBoundingBox();
    box.union(object.geometry.boundingBox.clone().applyMatrix4(object.matrixWorld));
  });
  return box;
}

function modelFor(employee) {
  if (!avatarTemplate) return makeFallbackCharacter(employee);
  const character = cloneSkeleton(avatarTemplate);
  const box = bindPoseBox(character);
  const height = Math.max(.001, box.max.y - box.min.y);
  const scale = avatarHeight / height; // كل الشخصيات تُطبَّع لنفس الارتفاع تمامًا
  character.scale.setScalar(scale);
  character.rotation.y = -Math.PI / 2; // وجه النموذج نحو +X؛ نديره ليتوافق مع اتجاه المشي (+Z)
  character.position.y = -box.min.y * scale;
  character.userData.baseY = character.position.y;
  applyCharacterFinish(character, employee);
  return character;
}

// طور المشي ثابت لكل موظف (مشتق من معرّفه) بدل قيمة عشوائية، فتتكرر الحركة نفسها في كل جلسة.
function gaitPhase(id) {
  let hash = 0;
  for (const char of String(id)) hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
  return (hash % 628) / 100;
}

function addEmployee(employee) {
  const root = new THREE.Group();
  root.name = `employee-${employee.id}`;
  const character = modelFor(employee);
  character.userData.employee = employee;
  root.add(character);
  root.add(badgeRing(employee));
  const tag = nameTag(employee);
  root.add(tag);
  const home = vector(office.work[employee.role] || office.work[employee.id] || [0, 0, 0]);
  root.position.copy(home);
  root.rotation.y = Math.PI; // يواجه المكتب (-Z)
  const bubble = makeBubble();
  root.add(bubble.sprite);
  scene.add(root);
  const { bones, rest } = findBones(character);
  const item = {
    root, character, tag, data: employee, bones, rest,
    home: home.clone(), work: vector(office.work[employee.role] || office.work[employee.id] || home),
    positionTarget: home.clone(), motionQueue: [], motion: null,
    state: 'idle', activeTaskId: null, homeQueued: false, gaitTime: gaitPhase(employee.id),
    gait: gaitPhase(employee.id), speed: 0, targetSpeed: 0, wWalk: 0, wWork: 0,
    w: { sit: 1 }, activity: 'sit', faceYaw: Math.PI, timers: [], busyUntil: 0, lastSlot: -1, bubble,
  };
  employees.set(employee.id, item);
  if (employee.status === 'working') beginWork(item, employee.task_id || `active-${employee.id}`);
  return item;
}

function replaceCharacterWithRig(item) {
  const old = item.character;
  const character = modelFor(item.data);
  character.userData.employee = item.data;
  item.root.remove(old);
  item.root.add(character);
  item.character = character;
  const { bones, rest } = findBones(character);
  item.bones = bones;
  item.rest = rest;
  item.root.remove(item.tag);
  item.tag = nameTag(item.data);
  item.root.add(item.tag);
  if (item.state === 'working') item.state = 'working';
}

const loader = new GLTFLoader();
loader.load('/dashboard/assets/employee-rigged.glb', (gltf) => {
  avatarTemplate = gltf.scene;
  for (const item of employees.values()) replaceCharacterWithRig(item);
}, undefined, () => {
  // تبقى الشخصيات البديلة الإجرائية ظاهرة إذا تعذر تحميل GLB.
});

function actorForRole(role) {
  for (const item of employees.values()) if (item.data.role === role || item.data.id === role) return item;
  return null;
}

function advanceMotion(item) {
  item.motion = null;
  if (!item.motionQueue.length) {
    item.state = item.activeTaskId ? 'working' : 'idle';
    return;
  }
  const next = item.motionQueue.shift();
  item.motion = { ...next, index: 0 };
  item.state = 'walking';
  item.positionTarget.copy(next.points[0]);
}

function queueMotion(item, points, key, endState, onArrive) {
  const cleaned = points.map(vector).filter((point, index, list) => {
    const previous = index === 0 ? item.root.position : list[index - 1];
    return point.distanceTo(previous) > .09;
  });
  if (!cleaned.length) { item.state = endState; if (onArrive) onArrive(); return; }
  if (item.motion?.key === key || item.motionQueue.some((queued) => queued.key === key)) return;
  item.motionQueue.push({ points: cleaned, key, endState, onArrive });
  if (!item.motion) advanceMotion(item);
}

function beginWork(item, taskId) {
  if (item.data.id === 'ceo') return;
  const id = String(taskId || 'live-task');
  if (item.activeTaskId === id) return;
  item.activeTaskId = id;
  if (!item.motion && !item.motionQueue.length) { item.state = 'working'; if (item.activity !== 'talk') resumeSeat(item); }
}

function returnHome(item) {
  item.activeTaskId = null;
  if (!item.motion && !item.motionQueue.length) item.state = 'idle';
}

// ===== حياة المكتب: الجلوس، الروتين اليومي الثابت، والتواصل بين الموظفين =====
const SEAT = { drop: .2, back: .27 }; // خفض الحوض بالمتر، وإزاحة الجسم نحو المكتب
const angleDiff = (a, b) => Math.atan2(Math.sin(a - b), Math.cos(a - b));

function schedule(item, delay, fn) { item.timers.push({ at: performance.now() + delay, fn }); }
function runTimers(item, now) {
  if (!item.timers.length) return;
  const due = item.timers.filter((timer) => timer.at <= now);
  if (!due.length) return;
  item.timers = item.timers.filter((timer) => timer.at > now);
  due.forEach((timer) => timer.fn());
}

function setActivity(item, name, faceYaw = null) {
  item.activity = name;
  item.faceYaw = name === 'sit' || name === 'sipSit' ? Math.PI : faceYaw;
}
function resumeSeat(item) {
  if (item.motion || item.motionQueue.length) return;
  setActivity(item, 'sit');
}

function makeBubble() {
  const canvas = document.createElement('canvas');
  canvas.width = 640; canvas.height = 190;
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, transparent: true, depthTest: false, depthWrite: false }));
  sprite.scale.set(2.5, .74, 1);
  sprite.position.set(0, avatarHeight + .98, 0);
  sprite.renderOrder = 20;
  sprite.visible = false;
  return { sprite, canvas, texture };
}

function say(item, text, duration = 2600) {
  const { canvas, texture, sprite } = item.bubble;
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = '#f7f3e8f2';
  ctx.beginPath(); ctx.roundRect(6, 6, 628, 140, 30); ctx.fill();
  ctx.beginPath(); ctx.moveTo(300, 146); ctx.lineTo(320, 184); ctx.lineTo(344, 146); ctx.fill();
  ctx.direction = 'rtl'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillStyle = '#171a1c';
  ctx.font = '600 40px "IBM Plex Sans Arabic", Arial, sans-serif';
  ctx.fillText(text, 320, 78, 580);
  texture.needsUpdate = true;
  sprite.visible = true;
  item.bubbleUntil = performance.now() + duration;
}

// رسالة تنتقل بين رأسَي الموظفين لتُظهر تسليم المخرج
const packet = new THREE.Mesh(
  new THREE.BoxGeometry(.34, .22, .05),
  new THREE.MeshStandardMaterial({ color: '#f1d38a', emissive: '#f1d38a', emissiveIntensity: .7 }),
);
packet.visible = false;
scene.add(packet);
let flight = null;

function sendPacket(from, to) {
  const start = from.root.position.clone().add(new THREE.Vector3(0, avatarHeight * .75, 0));
  const end = to.root.position.clone().add(new THREE.Vector3(0, avatarHeight * .75, 0));
  flight = { start, end, t0: performance.now(), duration: 1500 };
  packet.visible = true;
}
function updatePacket(now) {
  if (!flight) return;
  const k = Math.min(1, (now - flight.t0) / flight.duration);
  const ease = k * k * (3 - 2 * k);
  packet.position.lerpVectors(flight.start, flight.end, ease);
  packet.position.y += Math.sin(Math.PI * ease) * 1.2;
  packet.rotation.y += .12;
  if (k >= 1) { packet.visible = false; flight = null; }
}

function communicate(from, to, text, reply = 'استلمت ✓') {
  if (!from || !to || from === to || from.motion || to.motion) return;
  const yaw = Math.atan2(to.root.position.x - from.root.position.x, to.root.position.z - from.root.position.z);
  setActivity(from, 'talk', yaw);
  say(from, text, 2800);
  schedule(from, 1000, () => sendPacket(from, to));
  schedule(to, 2300, () => { if (to.motion) return; setActivity(to, 'talk', yaw + Math.PI); say(to, reply, 1800); });
  schedule(from, 4000, () => resumeSeat(from));
  schedule(to, 4600, () => resumeSeat(to));
}

const ROUTINES = {
  ceo: ['type', 'stretch', 'sip', 'chat', 'type'],
  layla: ['type', 'inspect', 'chat', 'type', 'stretch'],
  omar: ['type', 'chat', 'stretch', 'type', 'sip'],
  sara: ['type', 'stretch', 'chat', 'type', 'sip'],
  yassin: ['type', 'coffee', 'chat', 'type', 'stretch'],
  noor: ['type', 'coffee', 'type', 'chat', 'stretch'],
};
const PARTNER = { ceo: 'layla', layla: 'omar', omar: 'sara', sara: 'omar', yassin: 'noor', noor: 'yassin' };
const LINES = {
  ceo: ['ما آخر تطورات المشاريع؟', 'أريد تقريرًا موجزًا اليوم'],
  layla: ['ما حالة المهام الجارية؟', 'هل نحتاج دعمًا إضافيًا؟'],
  omar: ['هل التصميم جاهز للتنفيذ؟', 'سأراجع الواجهة معك'],
  sara: ['سأرسل لك الملفات الآن', 'عدّلت الألوان كما طلبت'],
  yassin: ['حدّثنا مؤشرات الحملة', 'لدي فكرة لمحتوى جديد'],
  noor: ['لدي ملاحظة على الجودة', 'اكتملت المراجعة بنجاح'],
};
const COFFEE = {
  marketer: { go: [officePoint([-1.8, 0, 4.2]), officePoint([-1, 0, 4.35])], yaw: 0 },
  qa_reviewer: { go: [officePoint([1.8, 0, 4.2]), officePoint([.5, 0, 4.35])], yaw: 0 },
};
const CYCLE = 45; // ثانية لكل خانة روتين
const ORDER = ['ceo', 'layla', 'omar', 'sara', 'yassin', 'noor'];

function walkAndReturn(item, outPoints, key, stay, onThere) {
  const route = office.routes[item.data.role] || [];
  const out = route.slice().reverse().concat(outPoints);
  const back = outPoints.slice().reverse().concat(route);
  setActivity(item, 'stand');
  queueMotion(item, out, `${key}-out`, 'idle', () => {
    onThere();
    schedule(item, stay, () => {
      queueMotion(item, back, `${key}-back`, 'idle', () => { item.state = item.activeTaskId ? 'working' : 'idle'; resumeSeat(item); });
    });
  });
}

function runRoutine(item, action, slot) {
  const id = item.data.id;
  if (action === 'stretch') { setActivity(item, 'stretch'); schedule(item, 4500, () => resumeSeat(item)); }
  else if (action === 'sip') { setActivity(item, 'sipSit'); schedule(item, 4500, () => resumeSeat(item)); }
  else if (action === 'chat') {
    const lines = LINES[id];
    communicate(item, employees.get(PARTNER[id]), lines[slot % lines.length], 'تمام، فهمت');
  } else if (action === 'coffee' && COFFEE[item.data.role]) {
    const spec = COFFEE[item.data.role];
    walkAndReturn(item, spec.go, `coffee-${slot}`, 6000, () => setActivity(item, 'sip', spec.yaw));
  } else if (action === 'inspect') {
    walkAndReturn(item, [], `inspect-${slot}`, 6000, () => { setActivity(item, 'talk', Math.PI / 2); say(item, 'أتابع سير العمل', 2800); });
  }
}

function updateRoutine(item, now) {
  if (now < 9000 || item.activeTaskId || item.motion || item.motionQueue.length || item.activity !== 'sit' || now < item.busyUntil) return;
  if (item.w.sit < .9 || item.timers.length) return;
  const order = Math.max(0, ORDER.indexOf(item.data.id));
  const slot = Math.floor((now / 1000 + order * 7) / CYCLE);
  if (slot === item.lastSlot) return;
  item.lastSlot = slot;
  const plan = ROUTINES[item.data.id] || ['type'];
  runRoutine(item, plan[slot % plan.length], slot);
}

function nextInPlan(taskId, role) {
  const plan = taskPlans.get(taskId);
  if (!plan) return null;
  if (role === 'manager') return plan[0]?.role || null;
  const index = plan.findIndex((step) => step.role === role);
  return index >= 0 && plan[index + 1] ? plan[index + 1].role : null;
}

function syncEmployees(list) {
  for (const employee of list) {
    let item = employees.get(employee.id);
    if (!item) item = addEmployee(employee);
    item.data = employee;
    item.character.userData.employee = employee;
    item.work = vector(office.work[employee.role] || office.work[employee.id] || item.work);
    item.tag.visible = true;
    if (employee.status === 'working' && !item.activeTaskId) beginWork(item, employee.task_id || `active-${employee.id}`);
    if (employee.status !== 'working' && item.activeTaskId) returnHome(item, item.activeTaskId);
    if (item.state === 'walking' && !reduceMotion) continue;
    if (!item.motion && employee.status !== 'working') item.state = 'idle';
    if (item.character && avatarTemplate && item.character === avatarTemplate) replaceCharacterWithRig(item);
  }
}

function setConnection(connected) {
  const node = document.querySelector('#connection');
  node.classList.toggle('connected', connected);
  node.classList.toggle('disconnected', !connected);
  node.lastElementChild.textContent = connected ? 'متصل — تحديث حي' : 'غير متصل — البيانات لا تتحدث';
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function field(container, title, value) {
  const wrapper = element('div', 'fact');
  wrapper.append(element('label', '', title), element('strong', '', value || 'غير متاح'));
  container.appendChild(wrapper);
}

function evidenceFor(event) {
  if (!event || typeof event !== 'object') return { kind: 'unknown', label: 'لا تتوفر إشارة من الخادم' };
  const payload = event.payload && typeof event.payload === 'object' ? event.payload : {};
  const thinking = typeof payload.real_thinking === 'boolean' ? payload.real_thinking : event.real_thinking;
  const review = typeof payload.real_review === 'boolean' ? payload.real_review : event.real_review;
  if (thinking === true) return { kind: 'actual', label: 'تفكير فعلي — وفق وسم الخادم' };
  if (review === true) return { kind: 'actual', label: 'مراجعة فعلية — وفق وسم الخادم' };
  if (thinking === false) return { kind: 'fallback', label: 'تفكير احتياطي — وفق وسم الخادم' };
  if (review === false) return { kind: 'fallback', label: 'مراجعة احتياطية — وفق وسم الخادم' };
  return { kind: 'unknown', label: 'لا تتوفر إشارة من الخادم' };
}

function latestEventFor(employee) {
  const matching = taskEvents.filter((event) => event.actor === employee.role || event.actor === employee.id);
  return matching.length ? matching[matching.length - 1] : null;
}

function showInspector(employee) {
  selected = employee;
  const panel = document.querySelector('#inspector');
  panel.replaceChildren();
  const close = element('button', 'close', '×');
  close.type = 'button';
  close.setAttribute('aria-label', 'إغلاق الملف');
  close.addEventListener('click', () => { selected = null; panel.classList.add('hidden'); });
  panel.appendChild(close);
  const profile = element('div', 'profile');
  const avatar = element('div', 'avatar');
  if (employee.id === 'ceo') {
    const portrait = element('img');
    portrait.src = '/dashboard/assets/ceo-profile.png';
    portrait.alt = 'صورة تعريفية للرئيس التنفيذي';
    avatar.appendChild(portrait);
  } else {
    const initials = String(employee.name || '?').trim().split(/\s+/).slice(0, 2).map((part) => part[0] || '').join('');
    avatar.textContent = initials;
  }
  profile.appendChild(avatar);
  const identity = element('div');
  identity.append(element('h2', '', employee.name || 'موظف'), element('p', '', employee.title || roleNames[employee.role] || ''));
  profile.appendChild(identity);
  panel.appendChild(profile);

  const statusField = element('div', 'fact');
  statusField.appendChild(element('label', '', 'الحالة التشغيلية'));
  statusField.appendChild(element('span', `pill ${employee.status === 'working' ? 'busy' : ''}`, employee.status === 'working' ? 'ينفذ مهمة' : 'حاضر في المقر'));
  panel.appendChild(statusField);
  field(panel, 'القسم', employee.department);
  field(panel, 'النشاط', employee.activity);
  field(panel, 'المهمة', employee.current_task);
  const assignment = employee.assignment;
  if (assignment) {
    field(panel, 'التكليف المحدد', assignment.objective);
    field(panel, 'المخرج المطلوب', assignment.deliverable);
    field(panel, 'سبب إسناده لهذا الموظف', assignment.reason);
  }
  if (employee.queued_tasks > 0) field(panel, 'بانتظاره', `${employee.queued_tasks} مهمة في الطابور`);
  const recent = latestEventFor(employee);
  const recentField = element('div', 'fact');
  recentField.appendChild(element('label', '', 'آخر حدث مسجل'));
  recentField.appendChild(element('strong', '', recent ? (recent.message || recent.kind || 'حدث مسجل') : 'لا توجد أحداث لهذا الدور'));
  const evidence = evidenceFor(recent);
  recentField.appendChild(element('span', `evidence ${evidence.kind}`, evidence.label));
  panel.appendChild(recentField);
  if (employee.id === 'ceo') field(panel, 'طريقة العرض', 'مجسم الموظف المجاني المعاد استخدامه؛ الصورة تعريفية وليست خامة على المجسم.');
  else field(panel, 'المجسم', 'Rig مشترك من ملفات المشروع، مع شارة لونية وحركة مشي برمجية.');
  panel.classList.remove('hidden');
  focusEmployee(employee.id);
}

function focusEmployee(id) {
  const item = employees.get(id);
  if (!item) return;
  controls.target.copy(item.root.position).add(new THREE.Vector3(0, 1.1, 0));
  camera.position.copy(item.root.position).add(new THREE.Vector3(5.4, 4.4, 6.2));
}

function latestHistory(data) {
  taskEvents = (data.tasks || []).flatMap((task) => (task.history || []).map((event) => ({
    ...event, task_id: task.id, task_title: task.title,
  })));
  taskEvents.sort((a, b) => String(a.at || '').localeCompare(String(b.at || '')));
}

async function loadState() {
  const response = await fetch('/company/state');
  if (!response.ok) throw new Error('تعذر قراءة حالة الشركة');
  const data = await response.json();
  latestHistory(data);
  syncEmployees(data.employees || []);
  if (selected) {
    const fresh = data.employees.find((employee) => employee.id === selected.id);
    if (fresh) showInspector(fresh);
  }
}

function toast(message) {
  const node = document.querySelector('#toast');
  node.textContent = String(message ?? '');
  node.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => node.classList.remove('show'), 3200);
}

function handleLiveEvent(event) {
  taskEvents.push(event);
  taskEvents.sort((a, b) => String(a.at || '').localeCompare(String(b.at || '')));
  const actor = actorForRole(event.actor);
  const payload = event.payload && typeof event.payload === 'object' ? event.payload : event;
  if (event.kind === 'plan_created' && Array.isArray(event.plan)) taskPlans.set(event.task_id, event.plan);
  if (actor && event.kind === 'started') beginWork(actor, event.task_id);
  if (actor && event.kind === 'handoff') {
    const nextRole = payload.to || nextInPlan(event.task_id, event.actor);
    if (nextRole) communicate(actor, actorForRole(nextRole), event.actor === 'manager' ? 'كلّفتك بمهمة جديدة، ابدأ' : 'سلّمت لك مخرجي، تفضّل بالمتابعة', event.actor === 'manager' ? 'تمام، بدأت' : 'استلمت ✓');
  }
  if (actor && event.kind === 'approved') communicate(actor, employees.get('ceo'), 'المهمة جاهزة، اكتملت المراجعة', 'ممتاز، شكرًا');
  if (actor && (event.kind === 'handoff' || event.kind === 'approved' || event.kind === 'rejected_final' || event.kind === 'completed')) {
    returnHome(actor, event.task_id);
  }
  const evidence = evidenceFor(event);
  const signal = evidence.kind === 'unknown' ? '' : ` — ${evidence.label}`;
  toast(`${event.actor_name || roleNames[event.actor] || event.actor || 'النظام'}: ${event.message || event.kind || 'حدث جديد'}${signal}`);
  if (selected) showInspector(selected);
  loadState().catch(() => {});
}

document.querySelector('#taskForm').addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = document.querySelector('#taskSubmit');
  const title = document.querySelector('#taskTitle');
  const brief = document.querySelector('#taskBrief');
  button.disabled = true;
  toast('أُرسلت المهمة — سيتحرك الموظفون عند استلام تكليفاتهم');
  try {
    const send = () => fetch('/tasks', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-API-Key': localStorage.getItem('zeroone_key') || '' },
      body: JSON.stringify({ title: title.value, brief: brief.value }),
    });
    let response = await send();
    if (response.status === 401) {
      const key = prompt('مفتاح الدخول لإرسال المهام');
      if (key) { localStorage.setItem('zeroone_key', key); response = await send(); }
    }
    if (!response.ok) throw new Error(String(response.status));
    title.value = '';
    brief.value = '';
  } catch (error) {
    toast(`تعذر إرسال المهمة (${error.message})`);
  } finally {
    button.disabled = false;
  }
});

function connect() {
  if (socket && (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING)) return;
  const protocol = location.protocol === 'https:' ? 'wss' : 'ws';
  try { socket = new WebSocket(`${protocol}://${location.host}/ws/live`); }
  catch { setConnection(false); scheduleReconnect(); return; }
  socket.onopen = () => setConnection(true);
  socket.onclose = () => { setConnection(false); scheduleReconnect(); };
  socket.onerror = () => setConnection(false);
  socket.onmessage = (message) => {
    try { handleLiveEvent(JSON.parse(message.data)); }
    catch { /* تجاهل الرسائل غير الصالحة. */ }
  };
}

function scheduleReconnect() {
  if (reconnectTimer) return;
  reconnectTimer = setTimeout(() => { reconnectTimer = null; connect(); }, 2500);
}

// ===== الحركة: كل الدورانات تُعرَّف في فضاء الشخصية (س=أمام، ص=أعلى، ع=الجانب) ثم تُحوَّل لمحور كل عظمة =====
const _q = { a: new THREE.Quaternion(), b: new THREE.Quaternion(), r: new THREE.Quaternion() };
// النموذج ينظر نحو +X: التأرجح الأمامي/الخلفي حول Z، واللف حول Y، وخفض الذراعين حول X.
const AX = { swing: new THREE.Vector3(0, 0, 1), twist: new THREE.Vector3(0, 1, 0), drop: new THREE.Vector3(1, 0, 0) };
const damp = (rate, dt) => 1 - Math.exp(-rate * dt);
const mix = (a, b, w) => a + (b - a) * w;

function applyBone(item, key, swing, twist, drop) {
  const bone = item.bones[key];
  const rest = item.rest[key];
  if (!bone || !rest) return;
  // R = Rswing(Z) · Rtwist(Y) · Rdrop(X)  — يُطبَّق الخفض أولًا ثم اللف ثم التأرجح
  _q.r.setFromAxisAngle(AX.swing, swing);
  _q.a.setFromAxisAngle(AX.twist, twist);
  _q.r.multiply(_q.a);
  _q.a.setFromAxisAngle(AX.drop, drop);
  _q.r.multiply(_q.a);
  // local = parent⁻¹ · R · parent · restLocal
  bone.quaternion.copy(rest.parentInv).multiply(_q.r).multiply(rest.parent).multiply(rest.local);
}

// مجموعات الأوضاع: كل مفتاح = [تأرجح أمامي/خلفي، لف، خفض]
function idlePose(t) {
  const breath = Math.sin(t * 1.6) * .012;
  return {
    l_thigh: [0, 0, 0], r_thigh: [0, 0, 0], l_calf: [0, 0, 0], r_calf: [0, 0, 0],
    l_upperarm: [.04 + breath, 0, -1.38], r_upperarm: [.04 + breath, 0, 1.38],
    l_forearm: [.12, 0, 0], r_forearm: [.12, 0, 0],
    spine02: [-breath * 1.5, Math.sin(t * .5) * .02, 0], head: [Math.sin(t * .7) * .02, Math.sin(t * .35) * .07, 0], pelvis: [0, 0, 0],
  };
}

function workPose(t) {
  const type = Math.sin(t * 5.2), type2 = Math.sin(t * 4.1 + 1.2);
  return {
    l_thigh: [0, 0, 0], r_thigh: [0, 0, 0], l_calf: [0, 0, 0], r_calf: [0, 0, 0],
    l_upperarm: [.7, 0, -1.02], r_upperarm: [.7, 0, 1.02],
    l_forearm: [1.35 + Math.max(0, type) * .07, 0, 0], r_forearm: [1.35 + Math.max(0, type2) * .07, 0, 0],
    spine02: [-.09 + Math.sin(t * 1.4) * .015, 0, 0], head: [-.13 + Math.sin(t * .9) * .03, Math.sin(t * .6) * .05, 0], pelvis: [0, 0, 0],
  };
}

function walkPose(p, amount) {
  const s = Math.sin(p), c = Math.cos(p);
  const leg = .5 * amount, arm = .34 * amount;
  const knee = (phase) => -(.07 + .62 * Math.max(0, Math.cos(phase))) * amount;
  return {
    l_thigh: [s * leg, 0, 0], r_thigh: [-s * leg, 0, 0],
    l_calf: [knee(p), 0, 0], r_calf: [knee(p + Math.PI), 0, 0],
    l_upperarm: [-s * arm, 0, -1.34], r_upperarm: [s * arm, 0, 1.34],
    l_forearm: [.16 + Math.max(0, -s) * .2 * amount, 0, 0], r_forearm: [.16 + Math.max(0, s) * .2 * amount, 0, 0],
    spine02: [-.05 * amount, -s * .08 * amount, 0], head: [.02, s * .05 * amount, 0], pelvis: [0, s * .1 * amount, 0],
  };
}

function sitPose(t, k, sip = false) {
  const type = Math.sin(t * 5.4) * .05 * k, type2 = Math.sin(t * 4.3 + 1) * .05 * k;
  const base = {
    l_thigh: [1.45, 0, 0], r_thigh: [1.45, 0, 0], l_calf: [-1.45, 0, 0], r_calf: [-1.45, 0, 0],
    l_upperarm: [1.15, 0, -1.35], r_upperarm: [1.15, 0, 1.35],
    l_forearm: [1.65 + type, 0, 0], r_forearm: [1.65 + type2, 0, 0],
    spine02: [-.15 - Math.sin(t * 1.1) * .01, 0, 0], head: [.1 + Math.sin(t * .8) * .03 * (1.2 - k), Math.sin(t * .4) * .08 * (1.2 - k), 0], pelvis: [0, 0, 0],
  };
  if (sip) Object.assign(base, { r_upperarm: [.95, 0, 1.2], r_forearm: [2.05 - Math.max(0, Math.sin(t * 1.3)) * .25, 0, 0], head: [-.05, 0, 0] });
  return base;
}
const talkPose = (t) => ({ ...idlePose(t),
  r_upperarm: [.55 + Math.sin(t * 3) * .12, 0, 1.15], r_forearm: [1.2 + Math.sin(t * 3.3) * .25, 0, 0], l_forearm: [.5, 0, 0],
  head: [Math.sin(t * 2.2) * .04, 0, 0] });
const sipPose = (t) => ({ ...idlePose(t),
  r_upperarm: [.95, 0, 1.2], r_forearm: [2.05 - Math.max(0, Math.sin(t * 1.3)) * .25, 0, 0], head: [-.05, 0, 0] });
const stretchPose = (t) => ({ ...idlePose(t),
  l_upperarm: [.05, 0, 1.5], r_upperarm: [.05, 0, -1.5], l_forearm: [.1, 0, 0], r_forearm: [.1, 0, 0],
  spine02: [.12 + Math.sin(t * 2) * .02, 0, 0], head: [.1, 0, 0] });

const SEATED = ['sit', 'sipSit'];

function animatePose(item, now, dt) {
  if (!item.bones || !Object.keys(item.bones).length) return;
  const t = now * .001 + item.gaitTime;
  item.speed += (item.targetSpeed - item.speed) * damp(7, dt);
  if (item.speed < .01 && item.targetSpeed === 0) item.speed = 0;
  item.gait += dt * item.speed * 3.2; // الطور يتقدم بالمسافة فلا ينزلق القدم
  const walkAmount = Math.min(1, item.speed / 1.1);

  // الوضع المستهدف: واحد فقط، والباقي يتلاشى بسلاسة
  let target = 'idle';
  if (item.speed > .05) target = 'walk';
  else if (item.activity === 'sit') target = angleDiff(item.root.rotation.y, Math.PI) < .3 && angleDiff(item.root.rotation.y, Math.PI) > -.3 ? 'sit' : 'idle';
  else if (item.activity === 'sipSit') target = 'sipSit';
  else if (['talk', 'sip', 'stretch'].includes(item.activity)) target = item.activity;
  const names = ['idle', 'walk', 'sit', 'sipSit', 'talk', 'sip', 'stretch'];
  let total = 0;
  for (const name of names) {
    const current = item.w[name] || 0;
    item.w[name] = current + ((name === target ? 1 : 0) - current) * damp(name === 'walk' ? 9 : 5.5, dt);
    total += item.w[name];
  }
  const k = item.activeTaskId ? 1 : .35;
  const sets = {
    idle: idlePose(t), walk: walkPose(item.gait, Math.max(walkAmount, .001)), sit: sitPose(t, k), sipSit: sitPose(t, .3, true),
    talk: talkPose(t), sip: sipPose(t), stretch: stretchPose(t),
  };
  for (const key of BONE_KEYS) {
    const out = [0, 0, 0];
    for (const name of names) {
      const weight = (item.w[name] || 0) / (total || 1);
      if (weight < .001) continue;
      const v = sets[name][key];
      out[0] += v[0] * weight; out[1] += v[1] * weight; out[2] += v[2] * weight;
    }
    applyBone(item, key, out[0], out[1], out[2]);
  }
  // الجلوس: ينخفض الحوض ويتقدّم الجسم نحو المكتب
  const seated = SEATED.reduce((sum, name) => sum + (item.w[name] || 0), 0) / (total || 1);
  const base = item.character.userData.baseY ?? 0;
  item.character.position.set(0, base - SEAT.drop * seated, SEAT.back * seated);
  item.root.position.y = Math.abs(Math.sin(item.gait)) * .035 * (item.w.walk || 0);
}

function updateHeading(item, dt) {
  if (item.motion || item.faceYaw === null) return;
  const diff = angleDiff(item.faceYaw, item.root.rotation.y);
  item.root.rotation.y += diff * damp(7, dt);
}

function updateMotion(item, deltaTime) {
  if (!item.motion) { item.targetSpeed = 0; return; }
  if ((item.w.sit || 0) + (item.w.sipSit || 0) > .12) { item.targetSpeed = 0; return; } // ينهض أولًا ثم يمشي
  const target = item.positionTarget;
  const direction = target.clone().sub(item.root.position);
  const distance = direction.length();
  const maxSpeed = item.data.id === 'ceo' ? 1.25 : 1.6;
  const last = item.motion.index >= item.motion.points.length - 1;
  if (distance < .12) {
    item.root.position.copy(target);
    item.motion.index += 1;
    if (item.motion.index >= item.motion.points.length) {
      const { endState, onArrive } = item.motion;
      item.motion = null;
      item.state = endState;
      item.targetSpeed = 0;
      if (onArrive) onArrive();
      if (!item.motionQueue.length) return;
      advanceMotion(item);
      return;
    }
    item.positionTarget.copy(item.motion.points[item.motion.index]);
    return;
  }
  direction.normalize();
  // يتباطأ عند الوصول للمحطة الأخيرة، ويبطّئ عند المنعطفات الحادة
  item.targetSpeed = last ? Math.max(.4, Math.min(maxSpeed, distance * 1.5)) : maxSpeed;
  const desired = Math.atan2(direction.x, direction.z);
  let diff = desired - item.root.rotation.y;
  diff = Math.atan2(Math.sin(diff), Math.cos(diff));
  item.root.rotation.y += diff * damp(10, deltaTime);
  if (Math.abs(diff) > 1.0) item.targetSpeed *= .35;
  const step = Math.min(distance, Math.max(item.speed, .3) * deltaTime);
  item.root.position.addScaledVector(direction, step);
}

function fitOverview() {
  controls.target.set(0, 1.2, 0);
  camera.position.set(19, 18, 21);
}

document.querySelector('#overview').addEventListener('click', () => {
  selected = null;
  document.querySelector('#inspector').classList.add('hidden');
  fitOverview();
});
document.querySelector('#focusActive').addEventListener('click', () => {
  const working = [...employees.values()].find((item) => item.data.status === 'working' || item.state === 'working' || item.state === 'walking');
  if (working) focusEmployee(working.data.id);
  else toast('لا توجد مهمة نشطة وفق بيانات الخادم');
});
renderer.domElement.addEventListener('click', (event) => {
  const mouse = new THREE.Vector2(event.clientX / innerWidth * 2 - 1, -(event.clientY / innerHeight) * 2 + 1);
  const raycaster = new THREE.Raycaster();
  raycaster.setFromCamera(mouse, camera);
  const targets = [...employees.values()].map((item) => item.character);
  const hits = raycaster.intersectObjects(targets, true);
  if (!hits.length) return;
  let object = hits[0].object;
  while (object.parent && !object.userData.employee) object = object.parent;
  if (object.userData.employee) showInspector(object.userData.employee);
});

addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});
const keys = Object.create(null);
addEventListener('keydown', (event) => {
  if (event.target instanceof HTMLElement && /^(INPUT|TEXTAREA|BUTTON|A)$/.test(event.target.tagName)) return;
  keys[event.key.toLowerCase()] = true;
});
addEventListener('keyup', (event) => { keys[event.key.toLowerCase()] = false; });
addEventListener('blur', () => { for (const key of Object.keys(keys)) keys[key] = false; });
let lastFrame = performance.now();
function render(now) {
  const deltaTime = Math.min((now - lastFrame) / 1000, .05);
  lastFrame = now;
  for (const item of employees.values()) {
    runTimers(item, now);
    if (item.bubble.sprite.visible && now > (item.bubbleUntil || 0)) item.bubble.sprite.visible = false;
    updateRoutine(item, now);
    updateMotion(item, deltaTime);
    updateHeading(item, deltaTime);
    animatePose(item, now, deltaTime);
    if (item.tag) item.tag.position.y = avatarHeight + .36 + (item.state === 'working' ? .03 : 0);
  }
  const move = new THREE.Vector3((keys.d ? 1 : 0) - (keys.a ? 1 : 0), 0, (keys.s ? 1 : 0) - (keys.w ? 1 : 0));
  if (move.length()) {
    move.normalize().multiplyScalar(deltaTime * 7);
    camera.position.add(move);
    controls.target.add(move);
  }
  updatePacket(now);
  controls.update();
  renderer.render(scene, camera);
  requestAnimationFrame(render);
}

loadState().then(() => {
  document.querySelector('#loading').style.display = 'none';
}).catch(() => {
  const loading = document.querySelector('#loading');
  loading.replaceChildren(document.createTextNode('تعذر تحميل بيانات الشركة — تحقق من اتصال الخادم'));
  loading.classList.add('error');
}).finally(() => {
  connect();
  requestAnimationFrame(render);
});
