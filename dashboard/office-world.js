import * as THREE from 'three';

const OFFICE = {
  work: {
    ceo: [-14.1, 0, -9.55],
    manager: [-10.5, 0, -6.35],
    developer: [-2.2, 0, -6.75],
    designer: [4.4, 0, -6.75],
    marketer: [-10.5, 0, 8.55],
    qa_reviewer: [9.2, 0, 8.45],
  },
  rest: {
    ceo: [-14.1, 0, -9.35],
    manager: [-5.8, 0, -1.4],
    developer: [-1.2, 0, -1.6],
    designer: [3.3, 0, -1.3],
    marketer: [-4.4, 0, 4.4],
    qa_reviewer: [4.5, 0, 4.4],
  },
  routes: {
    manager: [[-5.8, 0, -1.4], [-7.2, 0, -1.4], [-7.2, 0, -7.5], [-9, 0, -7.5], [-10, 0, -7.5], [-10.5, 0, -6.35]],
    developer: [[-1.2, 0, -1.6], [-.5, 0, -3.3], [-.5, 0, -5.2], [-2.2, 0, -6.75]],
    designer: [[3.3, 0, -1.3], [.2, 0, -1.3], [.2, 0, -3.25], [3.2, 0, -4.2], [4.4, 0, -6.75]],
    marketer: [[-4.4, 0, 4.4], [-5.2, 0, 5.7], [-7.2, 0, 7], [-10.5, 0, 8.55]],
    qa_reviewer: [[4.5, 0, 4.4], [5.2, 0, 5.7], [7.1, 0, 7], [9.2, 0, 8.45]],
  },
};

// أبعاد التخطيط الأصلية بوحدات المشهد، مع تصغير أفقي موحّد فقط؛ تبقى
// ارتفاعات الإنسان والأثاث ثابتة لتطابق المتر الواقعي.
const HORIZONTAL_SCALE = 0.70;
export const OFFICE_SCALE = HORIZONTAL_SCALE;
const worldPoint = ([x, y, z]) => [x * HORIZONTAL_SCALE, y, z * HORIZONTAL_SCALE];
export const officePoint = (point) => worldPoint(point);

function addBox(scene, name, position, size, material, { cast = true, receive = true, rotationY = 0 } = {}) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(...size), material);
  mesh.name = name;
  mesh.position.set(...position);
  mesh.rotation.y = rotationY;
  mesh.castShadow = cast;
  mesh.receiveShadow = receive;
  scene.add(mesh);
  return mesh;
}

function addCylinder(scene, name, position, radiusTop, radiusBottom, height, material, segments = 16) {
  const mesh = new THREE.Mesh(new THREE.CylinderGeometry(radiusTop, radiusBottom, height, segments), material);
  mesh.name = name;
  mesh.position.set(...position);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  scene.add(mesh);
  return mesh;
}

function addSphere(scene, name, position, radius, material, segments = 12) {
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(radius, segments, Math.max(8, segments - 2)), material);
  mesh.name = name;
  mesh.position.set(...position);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  scene.add(mesh);
  return mesh;
}

function glassPartitionX(scene, materials, x1, x2, z, doorX = null, doorWidth = 1.5, height = 2.8) {
  const half = .055;
  const segment = (left, right) => {
    if (right - left <= .08) return;
    const center = (left + right) / 2;
    addBox(scene, 'glass partition', [center, height / 2, z], [right - left, height, half * 2], materials.glass, { cast: false });
    addBox(scene, 'partition top frame', [center, height + .04, z], [right - left, .08, .12], materials.gold);
  };
  if (doorX === null) segment(x1, x2);
  else { segment(x1, doorX - doorWidth / 2); segment(doorX + doorWidth / 2, x2); }
  addBox(scene, 'partition base rail', [(x1 + x2) / 2, .08, z], [x2 - x1, .16, .13], materials.darkMetal);
}

function glassPartitionZ(scene, materials, x, z1, z2, doorZ = null, doorWidth = 1.5, height = 2.8) {
  const segment = (near, far) => {
    if (far - near <= .08) return;
    const center = (near + far) / 2;
    addBox(scene, 'glass partition', [x, height / 2, center], [.11, height, far - near], materials.glass, { cast: false });
    addBox(scene, 'partition top frame', [x, height + .04, center], [.14, .08, far - near], materials.gold);
  };
  if (doorZ === null) segment(z1, z2);
  else { segment(z1, doorZ - doorWidth / 2); segment(doorZ + doorWidth / 2, z2); }
  addBox(scene, 'partition base rail', [x, .08, (z1 + z2) / 2], [.13, .16, z2 - z1], materials.darkMetal);
}

function chair(scene, materials, x, z, scale = 1) {
  addCylinder(scene, 'chair pedestal', [x, .26 * scale, z], .06 * scale, .09 * scale, .4 * scale, materials.chrome, 12);
  addBox(scene, 'office chair seat', [x, .48 * scale, z], [.76 * scale, .15 * scale, .72 * scale], materials.seat, { rotationY: Math.PI });
  addBox(scene, 'office chair back', [x, .92 * scale, z + .28 * scale], [.72 * scale, .82 * scale, .14 * scale], materials.seat, { rotationY: Math.PI });
  for (let i = 0; i < 5; i += 1) {
    const angle = i * Math.PI * 2 / 5;
    const leg = new THREE.Mesh(new THREE.BoxGeometry(.38 * scale, .055 * scale, .07 * scale), materials.chrome);
    leg.position.set(x + Math.cos(angle) * .2 * scale, .08 * scale, z + Math.sin(angle) * .2 * scale);
    leg.rotation.y = angle;
    scene.add(leg);
    addSphere(scene, 'chair caster', [x + Math.cos(angle) * .39 * scale, .045 * scale, z + Math.sin(angle) * .39 * scale], .075 * scale, materials.darkMetal, 8);
  }
}

function desk(scene, materials, x, z, { width = 2.2, wood = false, doubleMonitor = false } = {}) {
  const top = wood ? materials.walnut : materials.desk;
  addBox(scene, 'work desk top', [x, .70, z], [width, .16, 1.05], top);
  for (const dx of [-width * .42, width * .42]) {
    addBox(scene, 'desk leg', [x + dx, .34, z], [.09, .66, .9], materials.darkMetal);
  }
  addBox(scene, 'monitor base', [x, .82, z - .32], [.62, .045, .3], materials.darkMetal);
  addBox(scene, 'monitor stand', [x, 1.02, z - .42], [.09, .38, .08], materials.chrome);
  const screenMat = doubleMonitor ? materials.screenViolet : materials.screen;
  addBox(scene, 'monitor', [x, 1.4, z - .48], [.98, .64, .09], materials.darkMetal);
  addBox(scene, 'active display', [x, 1.41, z - .425], [.84, .49, .015], screenMat, { cast: false });
  if (doubleMonitor) {
    addBox(scene, 'second monitor stand', [x + .62, 1.01, z - .39], [.07, .34, .08], materials.chrome);
    addBox(scene, 'second monitor', [x + .62, 1.35, z - .45], [.72, .5, .085], materials.darkMetal);
    addBox(scene, 'second display', [x + .62, 1.36, z - .402], [.6, .36, .014], materials.screen, { cast: false });
  }
  addBox(scene, 'keyboard', [x, .8, z + .16], [.74, .045, .24], materials.keyboard);
  addBox(scene, 'mouse', [x + .55, .82, z + .18], [.12, .06, .17], materials.chrome);
  chair(scene, materials, x, z + .85, .88);
}

function conferenceChair(scene, materials, x, z, angle) {
  const group = new THREE.Group();
  group.position.set(x, 0, z);
  group.rotation.y = angle;
  scene.add(group);
  const seat = new THREE.Mesh(new THREE.BoxGeometry(.88, .16, .84), materials.seat);
  seat.position.set(0, .64, .62);
  seat.castShadow = true;
  group.add(seat);
  const back = new THREE.Mesh(new THREE.BoxGeometry(.82, .78, .13), materials.seat);
  back.position.set(0, 1.06, 1.0);
  back.castShadow = true;
  group.add(back);
  for (const sx of [-.3, .3]) for (const sz of [.35, .92]) {
    addBox(group, 'meeting chair leg', [sx, .31, sz], [.065, .62, .065], materials.chrome);
  }
}

function planter(scene, materials, x, z, size = 1) {
  addCylinder(scene, 'planter', [x, .27 * size, z], .38 * size, .3 * size, .52 * size, materials.planter, 16);
  addCylinder(scene, 'planter soil', [x, .535 * size, z], .32 * size, .32 * size, .035 * size, materials.soil, 16);
  const stem = addCylinder(scene, 'plant stem', [x, .95 * size, z], .035 * size, .06 * size, .85 * size, materials.leafStem, 8);
  stem.rotation.z = .08;
  for (let i = 0; i < 7; i += 1) {
    const a = i * Math.PI * 2 / 7;
    const leaf = addSphere(scene, 'plant leaf', [x + Math.cos(a) * .31 * size, (.83 + (i % 3) * .18) * size, z + Math.sin(a) * .31 * size], .23 * size, materials.leaf, 10);
    leaf.scale.set(.7, .4, 1.4);
    leaf.rotation.y = a;
    leaf.rotation.z = Math.cos(a) * .4;
  }
}

function label(scene, text, position, color = '#e8d5a7', width = 4.4) {
  const canvas = document.createElement('canvas');
  canvas.width = 768;
  canvas.height = 160;
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = '#0a0f13d9';
  ctx.beginPath();
  ctx.roundRect(6, 12, 756, 136, 20);
  ctx.fill();
  ctx.strokeStyle = color;
  ctx.lineWidth = 4;
  ctx.stroke();
  ctx.fillStyle = color;
  ctx.direction = 'rtl';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.font = '600 45px "IBM Plex Sans Arabic", Arial, sans-serif';
  ctx.fillText(text, 384, 82, 690);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false }));
  sprite.position.set(...position);
  sprite.scale.set(width, width * .21, 1);
  scene.add(sprite);
  return sprite;
}

function sign(scene, materials, text, x, y, z, width = 4) {
  addBox(scene, 'office sign backplate', [x, y, z], [width, .64, .1], materials.darkMetal);
  addBox(scene, 'office sign gold edge', [x, y - .32, z - .06], [width, .035, .045], materials.gold, { cast: false });
  label(scene, text, [x, y, z - .075], '#e5c477', width * .92);
}

function materials() {
  return {
    floor: new THREE.MeshStandardMaterial({ color: '#31383a', roughness: .78, metalness: .05 }),
    tileA: new THREE.MeshStandardMaterial({ color: '#333a3c', roughness: .78 }),
    tileB: new THREE.MeshStandardMaterial({ color: '#2d3437', roughness: .8 }),
    wall: new THREE.MeshStandardMaterial({ color: '#d4d0c6', roughness: .88 }),
    darkWall: new THREE.MeshStandardMaterial({ color: '#22292d', roughness: .72 }),
    glass: new THREE.MeshPhysicalMaterial({ color: '#8da7a7', transparent: true, opacity: .22, roughness: .12, metalness: .15, depthWrite: false }),
    gold: new THREE.MeshStandardMaterial({ color: '#d7b56d', metalness: .72, roughness: .28 }),
    darkMetal: new THREE.MeshStandardMaterial({ color: '#20272b', metalness: .72, roughness: .34 }),
    chrome: new THREE.MeshStandardMaterial({ color: '#9da5a6', metalness: .82, roughness: .22 }),
    desk: new THREE.MeshStandardMaterial({ color: '#433a31', roughness: .48, metalness: .12 }),
    walnut: new THREE.MeshStandardMaterial({ color: '#614733', roughness: .55, metalness: .08 }),
    seat: new THREE.MeshStandardMaterial({ color: '#272f33', roughness: .58, metalness: .12 }),
    keyboard: new THREE.MeshStandardMaterial({ color: '#181e22', roughness: .55 }),
    screen: new THREE.MeshStandardMaterial({ color: '#8fc9cc', emissive: '#15535b', emissiveIntensity: 1.05, roughness: .3 }),
    screenViolet: new THREE.MeshStandardMaterial({ color: '#b39cf3', emissive: '#453076', emissiveIntensity: .8, roughness: .3 }),
    planter: new THREE.MeshStandardMaterial({ color: '#4c4a41', roughness: .83 }),
    soil: new THREE.MeshStandardMaterial({ color: '#1d1a15', roughness: 1 }),
    leaf: new THREE.MeshStandardMaterial({ color: '#466e59', roughness: .86 }),
    leafStem: new THREE.MeshStandardMaterial({ color: '#536b4b', roughness: .82 }),
    carpet: new THREE.MeshStandardMaterial({ color: '#253039', roughness: .94 }),
    rug: new THREE.MeshStandardMaterial({ color: '#343026', roughness: .95 }),
  };
}

export function buildOffice(scene) {
  const world = new THREE.Group();
  world.name = 'zeroone-office-world';
  world.scale.set(HORIZONTAL_SCALE, 1, HORIZONTAL_SCALE);
  scene.add(world);
  scene = world;
  const m = materials();
  const ground = new THREE.Mesh(new THREE.BoxGeometry(38, .55, 30), m.floor);
  ground.position.set(0, -.3, 0);
  ground.receiveShadow = true;
  scene.add(ground);

  // مقاطع أرضية واسعة تجعل المسارات ومناطق العمل مقروءة من زاوية الكاميرا.
  for (let x = -17; x < 17; x += 4) {
    for (let z = -13; z < 13; z += 4) {
      const tile = new THREE.Mesh(new THREE.BoxGeometry(3.96, .018, 3.96), ((x + z) / 4) % 2 ? m.tileA : m.tileB);
      tile.position.set(x + 2, -.018, z + 2);
      tile.receiveShadow = true;
      scene.add(tile);
    }
  }
  addBox(scene, 'executive office carpet', [-13, .005, -8], [8.4, .03, 8.2], m.rug, { cast: false });
  addBox(scene, 'engineering carpet', [2.7, .006, -8], [19, .03, 8.5], m.carpet, { cast: false });
  addBox(scene, 'growth carpet', [-9.2, .006, 8], [13, .03, 10], m.carpet, { cast: false });
  addBox(scene, 'ai carpet', [8.8, .006, 8], [12, .03, 10], m.carpet, { cast: false });
  addBox(scene, 'meeting rug', [0, .01, 0], [10, .04, 7.6], m.rug, { cast: false });

  // محيط المبنى بإطارات وألواح زجاجية عالية، مع فتح الواجهة الأمامية لعرض المشهد.
  addBox(scene, 'rear wall', [0, 1.8, 14.6], [38, 3.6, .45], m.darkWall);
  addBox(scene, 'left wall', [-19, 1.8, 0], [.45, 3.6, 30], m.darkWall);
  addBox(scene, 'right wall', [19, 1.8, 0], [.45, 3.6, 30], m.darkWall);
  for (let x = -16; x <= 16; x += 5.3) {
    addBox(scene, 'rear window', [x, 2, 14.33], [4.35, 2.25, .04], m.glass, { cast: false });
    addBox(scene, 'rear window mullion', [x - 2.24, 2, 14.25], [.08, 2.55, .12], m.chrome);
  }
  for (let z = -11; z <= 11; z += 5.5) {
    addBox(scene, 'side window left', [-18.72, 2, z], [.04, 2.25, 4.6], m.glass, { cast: false });
    addBox(scene, 'side window right', [18.72, 2, z], [.04, 2.25, 4.6], m.glass, { cast: false });
  }
  addBox(scene, 'front low wall left', [-14, .65, -14.65], [10, 1.3, .4], m.darkWall);
  addBox(scene, 'front low wall right', [14, .65, -14.65], [10, 1.3, .4], m.darkWall);
  addBox(scene, 'front glass entry left', [-4.7, 1.55, -14.65], [8.4, 3.1, .12], m.glass, { cast: false });
  addBox(scene, 'front glass entry right', [4.7, 1.55, -14.65], [8.4, 3.1, .12], m.glass, { cast: false });
  addBox(scene, 'front door', [0, 1.55, -14.65], [.13, 3.1, .2], m.chrome);
  addBox(scene, 'front lintel', [0, 3.25, -14.65], [1.5, .18, .18], m.gold);
  addBox(scene, 'back baseboard', [0, .18, 14.31], [37.5, .26, .18], m.gold);

  // فواصل زجاجية منخفضة مع فتحات واضحة للأبواب وممرات الحركة.
  glassPartitionX(scene, m, -17, -9, -4, -10, 1.65, 2.65);
  glassPartitionZ(scene, m, -9, -12, -4, -7.5, 1.65, 2.65);
  glassPartitionX(scene, m, -5.5, 12, -3.25, .2, 2.2, 2.6);
  glassPartitionX(scene, m, -16, -3, 3.25, -4.1, 1.8, 2.55);
  glassPartitionZ(scene, m, -3.15, 3.25, 13, 6.7, 1.9, 2.55);
  glassPartitionZ(scene, m, 3.1, 3.25, 13, 6.7, 1.9, 2.55);
  sign(scene, m, 'الإدارة التنفيذية', -13, 2.7, -4.08, 5.6);
  sign(scene, m, 'هندسة البرمجيات', 2.5, 2.7, -3.32, 6.4);
  sign(scene, m, 'النمو والتسويق', -9.1, 2.7, 3.31, 5.2);
  sign(scene, m, 'مختبر الذكاء والجودة', 9, 2.7, 3.31, 6.2);
  sign(scene, m, 'غرفة الاجتماعات', 0, 2.7, 3.85, 5.1);

  // مكاتب عمل مجهزة بشاشات ولوحات مفاتيح وكراسٍ؛ يواجه الموظف شاشة مكتبه.
  desk(scene, m, -14.1, -10.4, { width: 3.2, wood: true, doubleMonitor: true });
  desk(scene, m, -10.5, -7.2, { width: 2.3, wood: true });
  desk(scene, m, -2.2, -7.6, { width: 2.6, doubleMonitor: true });
  desk(scene, m, 4.4, -7.6, { width: 2.4 });
  desk(scene, m, -10.5, 7.7, { width: 2.7 });
  desk(scene, m, 9.2, 7.6, { width: 2.6, doubleMonitor: true });
  desk(scene, m, -7, -9.7, { width: 1.8 });

  // طاولة اجتماع، ستة مقاعد، شاشة عرض، ولوح كتابة.
  addBox(scene, 'conference table top', [0, .76, .15], [7.5, .12, 3.5], m.walnut);
  for (const x of [-3.2, -1.1, 1.1, 3.2]) addBox(scene, 'conference table pedestal', [x, .38, .15], [.15, .72, .15], m.darkMetal);
  for (const [x, z, a] of [[-2.7, -2.4, 0], [0, -2.5, 0], [2.7, -2.4, 0], [-2.7, 2.65, Math.PI], [0, 2.7, Math.PI], [2.7, 2.65, Math.PI]]) conferenceChair(scene, m, x, z, a);
  addBox(scene, 'meeting screen frame', [0, 2.15, 4.7], [4.5, 1.55, .2], m.darkMetal);
  addBox(scene, 'meeting screen', [0, 2.15, 4.57], [4.15, 1.3, .03], m.screen, { cast: false });
  addBox(scene, 'whiteboard', [9.5, 1.9, 13.6], [5.2, 1.8, .12], m.wall);
  addBox(scene, 'whiteboard marker tray', [9.5, .98, 13.49], [5.1, .1, .16], m.chrome);

  // استقبال بواجهة خشبية، ركن قهوة، وخزائن ملفات.
  addBox(scene, 'reception desk base', [0, .62, -12.2], [5.8, 1.2, 1.2], m.darkMetal);
  addBox(scene, 'reception desk counter', [0, 1.28, -12.2], [6.1, .16, 1.45], m.walnut);
  addBox(scene, 'reception front accent', [0, .65, -11.58], [4.8, .62, .035], m.gold, { cast: false });
  label(scene, 'ZEROONE', [0, 1.65, -12.12], '#f1d38a', 3.6);
  addBox(scene, 'coffee counter', [0, .82, 5.1], [3.5, 1.6, .75], m.walnut);
  addBox(scene, 'coffee machine', [-.8, 1.8, 5.05], [.56, .75, .5], m.darkMetal);
  addCylinder(scene, 'coffee machine cup', [-.8, 1.35, 5.0], .16, .14, .24, m.chrome, 12);
  for (let i = 0; i < 4; i += 1) {
    addBox(scene, 'file cabinet', [-16.1 + i * .72, 1, 11], [.64, 1.9, .85], m.darkMetal);
    addBox(scene, 'cabinet drawer', [-16.1 + i * .72, 1.18, 10.55], [.54, .06, .025], m.chrome);
  }

  // أرفف، مزروعات، إضاءة سقفية معلقة، ونقاط ضوء دافئة.
  for (const [x, z] of [[-17, -12], [16, -11], [-16, 2], [16, 2], [-15, 12], [15, 12], [-3.3, 11.5], [3.5, 11.5]]) planter(scene, m, x, z, 1.1);
  for (let i = 0; i < 3; i += 1) {
    addBox(scene, 'bookshelf frame', [15.8, 1.5, 6 + i * 2], [.55, 3, 1.7], m.walnut);
    for (let shelf = 0; shelf < 3; shelf += 1) addBox(scene, 'bookshelf shelf', [15.48, .65 + shelf * .8, 6 + i * 2], [.18, .08, 1.52], m.darkMetal);
  }
  for (const [x, z] of [[-13, -2], [-4, -8], [4, -8], [-10, 6], [9, 6], [0, 10]]) {
    addCylinder(scene, 'pendant cable', [x, 2.72, z], .018, .018, 1.16, m.darkMetal, 6);
    addCylinder(scene, 'pendant lamp shade', [x, 2.03, z], .34, .12, .42, m.gold, 16);
    addSphere(scene, 'pendant diffuser', [x, 1.82, z], .17, m.screen, 12);
  }

  // حافة خارجية ومؤشرات بصرية للممر.
  addBox(scene, 'entry mat', [0, .03, -16.2], [8.2, .05, 2], m.carpet, { cast: false });
  for (let i = 0; i < 7; i += 1) addBox(scene, 'entry mat stripe', [-3 + i, .061, -16.2], [.035, .012, 1.6], m.gold, { cast: false });
  label(scene, 'المقر الرئيسي', [0, 3.35, -14.25], '#e4c578', 4.2);

  const scaledMap = (map) => Object.fromEntries(Object.entries(map).map(([key, point]) => [key, worldPoint(point)]));
  const scaledRoutes = Object.fromEntries(Object.entries(OFFICE.routes).map(([key, points]) => [key, points.map(worldPoint)]));
  return {
    floors: 1,
    unit: 'm',
    width: 38 * HORIZONTAL_SCALE,
    depth: 30 * HORIZONTAL_SCALE,
    ceilingHeight: 3.6,
    work: scaledMap(OFFICE.work),
    rest: scaledMap(OFFICE.rest),
    routes: scaledRoutes,
  };
}

export { OFFICE };
