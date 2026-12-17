// Sunny Duck and the Little Star — deterministic three.js scene.
// window.renderAt(t) renders the frame at time t (seconds, 0..30) into the output canvas.
import * as THREE from 'three';

const W = 1080, H = 1920, DUR = 30;
const params = new URLSearchParams(location.search);
const SCALE = parseFloat(params.get('scale') || '1');

// ---------- timing (locked to the recorded vocals; see audio/timing.json) ----------
const T = window.TIMING || {
  look: 1.0,
  strokes: [2.0, 2.5, 3.0],
  gently: 4.0,
  merrily: 6.0,
  dream: 9.0,
  bells: [10.2, 10.8, 11.4],
  twinkle: 12.0, how: 16.0, up: 20.0, like: 24.0,
};

// ---------- helpers ----------
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ss = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const sms = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * t * (t * (t * 6 - 15) + 10); };
const lerp = (a, b, t) => a + (b - a) * t;
const v3 = (x, y, z) => new THREE.Vector3(x, y, z);
const lv = (a, b, t) => a.clone().lerp(b, t);
const pulse = (t0, dur, x) => { const u = (x - t0) / dur; return u < 0 || u > 1 ? 0 : Math.sin(Math.PI * u); };
const hex = (h) => new THREE.Color(h);

// ---------- renderer ----------
const glCanvas = document.createElement('canvas');
const renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(Math.round(W * SCALE), Math.round(H * SCALE), false);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 1.0;

const out = document.getElementById('out');
out.width = Math.round(W * SCALE); out.height = Math.round(H * SCALE);
const ctx = out.getContext('2d');

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(38, W / H, 0.05, 400);

// ---------- clay texture (soft noise bump) ----------
function clayBump() {
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const g = c.getContext('2d'); const img = g.createImageData(256, 256);
  let s = 1234567; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const base = new Float32Array(64 * 64).map(() => rnd());
  for (let y = 0; y < 256; y++) for (let x = 0; x < 256; x++) {
    const fx = x / 4, fy = y / 4, x0 = Math.floor(fx) % 64, y0 = Math.floor(fy) % 64;
    const x1 = (x0 + 1) % 64, y1 = (y0 + 1) % 64, tx = fx % 1, ty = fy % 1;
    const a = lerp(base[y0 * 64 + x0], base[y0 * 64 + x1], tx), b = lerp(base[y1 * 64 + x0], base[y1 * 64 + x1], tx);
    const v = lerp(a, b, ty) * 0.7 + rnd() * 0.3;
    const i = (y * 256 + x) * 4; img.data[i] = img.data[i + 1] = img.data[i + 2] = v * 255; img.data[i + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(3, 3);
  return t;
}
const BUMP = clayBump();
const clay = (color, extra = {}) => new THREE.MeshStandardMaterial({
  color, roughness: 0.82, metalness: 0, bumpMap: BUMP, bumpScale: 0.6, ...extra,
});

// ---------- palette ----------
const PAL = {
  peach: { top: hex('#f6a98f'), mid: hex('#ffc9a3'), hor: hex('#ffe4bf'), sun: hex('#ffd2a8'), fill: hex('#c9b6e6'), water: hex('#7fb7de'), waterDeep: hex('#5d97c9'), hill: hex('#e8a7a0') },
  lav: { top: hex('#6f6fbf'), mid: hex('#a596d8'), hor: hex('#e4bfe0'), sun: hex('#d9c6ff'), fill: hex('#8f86c9'), water: hex('#7b86cf'), waterDeep: hex('#4f5aa8'), hill: hex('#9a86c4') },
};

// ---------- sky ----------
const skyU = { uTop: { value: new THREE.Color() }, uMid: { value: new THREE.Color() }, uHor: { value: new THREE.Color() }, uDusk: { value: 0 }, uSunDir: { value: v3(-0.6, 0.12, -0.8).normalize() } };
const sky = new THREE.Mesh(new THREE.SphereGeometry(300, 48, 24), new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, uniforms: skyU,
  vertexShader: `varying vec3 vDir; void main(){ vDir = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform vec3 uTop,uMid,uHor; uniform float uDusk; uniform vec3 uSunDir; varying vec3 vDir;
    void main(){ float y = clamp(vDir.y,0.,1.);
      vec3 c = mix(uHor, uMid, smoothstep(0.0,0.18,y)); c = mix(c, uTop, smoothstep(0.15,0.65,y));
      float sd = max(dot(normalize(vDir), uSunDir),0.); c += vec3(1.,.85,.6)*pow(sd,40.)*0.35*(1.-uDusk);
      gl_FragColor = vec4(c,1.);
      #include <colorspace_fragment>
    }`,
}));
sky.renderOrder = -10;
scene.add(sky);

// tiny twilight stars
const starDots = (() => {
  const g = new THREE.BufferGeometry(); const p = [];
  let s = 99; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < 90; i++) {
    const a = rnd() * Math.PI * 2, e = 0.25 + rnd() * 1.1;
    p.push(Math.cos(a) * Math.cos(e) * 250, Math.sin(e) * 250, Math.sin(a) * Math.cos(e) * 250);
  }
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  const m = new THREE.PointsMaterial({ color: 0xfff3c8, size: 2.2, sizeAttenuation: false, transparent: true, opacity: 0, depthWrite: false, fog: false });
  const pts = new THREE.Points(g, m); scene.add(pts); return pts;
})();

scene.fog = new THREE.Fog(0xffe4bf, 30, 140);

// ---------- lights ----------
const hemi = new THREE.HemisphereLight(0xffe8d6, 0x8fb0d8, 1.4); scene.add(hemi);
const key = new THREE.DirectionalLight(0xffd2a8, 2.2); key.position.set(-4, 5, 6); scene.add(key);
const rim = new THREE.DirectionalLight(0xffb98a, 1.2); rim.position.set(-6, 3, -8); scene.add(rim);
const starLight = new THREE.PointLight(0xffd36b, 0, 14, 1.6); scene.add(starLight);

// ---------- water ----------
const SCROLL_L = 24; // scenery tile length; total travel is an exact multiple so the loop is seamless
const waterU = { uTravel: { value: 0 }, uTime: { value: 0 }, uA: { value: new THREE.Color() }, uB: { value: new THREE.Color() }, uHor: { value: new THREE.Color() }, uFogNear: { value: 30 }, uFogFar: { value: 140 } };
const water = new THREE.Mesh(new THREE.PlaneGeometry(400, 400, 1, 1), new THREE.ShaderMaterial({
  uniforms: waterU,
  vertexShader: `varying vec3 vW; varying float vD; void main(){ vec4 w = modelMatrix*vec4(position,1.); vW=w.xyz; vec4 mv = viewMatrix*w; vD=-mv.z; gl_Position=projectionMatrix*mv; }`,
  fragmentShader: `uniform float uTravel,uTime,uFogNear,uFogFar; uniform vec3 uA,uB,uHor; varying vec3 vW; varying float vD;
    const float TAU=6.2831853; const float L=${SCROLL_L.toFixed(1)};
    void main(){
      float x = vW.x + uTravel; float z = vW.z;
      float band = sin(TAU*(x*4./L) + z*1.7 + sin(z*0.9+TAU*x*2./L)*1.4)*0.5+0.5;
      float band2 = sin(TAU*(x*10./L) - z*3.1 + sin(TAU*x*6./L + z)*1.2)*0.5+0.5;
      float streak = smoothstep(0.82,0.97,band)*0.55 + smoothstep(0.88,0.99,band2)*0.35;
      float far = smoothstep(4.,40.,length(vW.xz - cameraPosition.xz));
      vec3 c = mix(uB, uA, 0.35 + 0.65*far);
      c = mix(c, vec3(1.), streak*0.22*(1.-far*0.7));
      c = mix(c, uHor, smoothstep(uFogNear,uFogFar,vD));
      gl_FragColor=vec4(c,1.);
      #include <colorspace_fragment>
    }`,
}));
water.rotation.x = -Math.PI / 2; scene.add(water);

// ---------- scenery (scrolling, tiled with period SCROLL_L) ----------
const scenery = new THREE.Group(); scene.add(scenery);
const tiles = [];
function makeTile() {
  const g = new THREE.Group();
  let s = 4242; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const grassA = clay(0xa9d99b), grassB = clay(0x93cf8f), reedM = clay(0x7fbf7a), reedTop = clay(0xc49a6c), rock = clay(0xd9cfc4), flower = clay(0xffb7c9), flowerY = clay(0xfff0a0);
  for (const side of [-1, 1]) {
    const zb = side > 0 ? 11.5 : -6.5;
    for (let i = 0; i < 6; i++) {
      const m = new THREE.Mesh(new THREE.SphereGeometry(1, 28, 16), i % 2 ? grassA : grassB);
      const r = 2.4 + rnd() * 1.4; m.scale.set(r * 1.4, r * 0.4, r);
      m.position.set(i * 4 + rnd(), -r * 0.15, zb + side * (r * 0.6 + rnd()));
      g.add(m);
    }
    for (let i = 0; i < 14; i++) {
      const x = rnd() * SCROLL_L, z = zb - side * (0.6 + rnd() * 0.8);
      const h = 0.7 + rnd() * 0.8;
      const stem = new THREE.Mesh(new THREE.CapsuleGeometry(0.035, h, 4, 8), reedM);
      stem.position.set(x, h / 2, z); stem.rotation.z = (rnd() - 0.5) * 0.2; g.add(stem);
      if (rnd() > 0.45) { const top = new THREE.Mesh(new THREE.CapsuleGeometry(0.06, 0.18, 4, 8), reedTop); top.position.set(x + stem.rotation.z * -h * 0.5, h + 0.05, z); g.add(top); }
    }
    for (let i = 0; i < 4; i++) {
      const rk = new THREE.Mesh(new THREE.SphereGeometry(0.4 + rnd() * 0.3, 20, 12), rock);
      rk.scale.y = 0.6; rk.position.set(rnd() * SCROLL_L, 0.05, zb - side * (1.1 + rnd() * 0.6)); g.add(rk);
    }
    for (let i = 0; i < 10; i++) {
      const f = new THREE.Mesh(new THREE.SphereGeometry(0.09, 12, 8), rnd() > 0.5 ? flower : flowerY);
      f.position.set(rnd() * SCROLL_L, 0.9 + rnd() * 0.5, zb + side * (0.6 + rnd() * 1.5)); g.add(f);
    }
    // round pastel trees on the far bank
    if (side < 0) for (let i = 0; i < 4; i++) {
      const tx = i * 6 + rnd() * 3, tz = zb - 2.6 - rnd() * 1.5;
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.22, 2.2, 12), clay(0xc7a07e)); trunk.position.set(tx, 1.1, tz); g.add(trunk);
      const crown = new THREE.Mesh(new THREE.SphereGeometry(1.3 + rnd() * 0.5, 24, 16), clay(rnd() > 0.5 ? 0xb5dfa5 : 0xf4c0c9)); crown.position.set(tx, 2.9, tz); g.add(crown);
    }
  }
  // lily pads
  for (let i = 0; i < 5; i++) {
    const p = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 0.03, 20, 1, false, 0.3, Math.PI * 2 - 0.6), clay(0x9fd39a));
    p.position.set(rnd() * SCROLL_L, 0.02, (rnd() > 0.5 ? 1 : -1) * (3.2 + rnd() * 1.8)); g.add(p);
  }
  return g;
}
for (let k = -2; k <= 2; k++) { const t = makeTile(); scenery.add(t); tiles.push([t, k]); }

// far hills (static, far away)
const hills = new THREE.Group(); scene.add(hills);
const hillMats = [];
for (let i = 0; i < 9; i++) {
  const m = new THREE.MeshBasicMaterial({ color: 0xe8a7a0, fog: true }); hillMats.push(m);
  const h = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), m);
  const r = 14 + (i * 37 % 11); h.scale.set(r * 1.6, r * 0.45, r);
  h.position.set(-70 + i * 18, -1, -60 - (i % 3) * 10); hills.add(h);
}

// ---------- boat ----------
const boat = new THREE.Group(); scene.add(boat);
const red = clay(0xe8574f), cream = clay(0xfff1d6), wood = clay(0xe6cfa6), woodDark = clay(0xc9a77a);
{
  const hullGeo = new THREE.SphereGeometry(1, 40, 20, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2);
  const hull = new THREE.Mesh(hullGeo, red); hull.scale.set(1.05, 0.42, 0.55); hull.position.y = 0.2; boat.add(hull);
  const rimG = new THREE.TorusGeometry(1, 0.06, 12, 48); rimG.rotateX(Math.PI / 2);
  const rim1 = new THREE.Mesh(rimG, red); rim1.scale.set(1.05, 1, 0.55); rim1.position.y = 0.2; boat.add(rim1);
  const stripe = new THREE.Mesh(rimG, cream); stripe.scale.set(1.01, 1.3, 0.53); stripe.position.y = 0.09; boat.add(stripe);
  const inner = new THREE.Mesh(new THREE.CircleGeometry(1, 40), woodDark); inner.rotation.x = -Math.PI / 2; inner.scale.set(0.98, 0.5, 1); inner.position.y = 0.14; boat.add(inner);
  const seat = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.05, 0.98), wood); seat.position.set(-0.08, 0.22, 0); boat.add(seat);
}
// oars: pivot at the oarlocks, z = ±0.55
const oars = [];
for (const side of [1, -1]) {
  const pivot = new THREE.Group(); pivot.position.set(0.12, 0.27, side * 0.56); boat.add(pivot);
  const arm = new THREE.Group(); pivot.add(arm);
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 1.5, 10), wood); shaft.rotation.x = Math.PI / 2; shaft.position.z = side * 0.45; arm.add(shaft);
  const blade = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 10), wood); blade.scale.set(0.05, 0.11, 0.24); blade.position.z = side * 1.12; arm.add(blade);
  const grip = new THREE.Mesh(new THREE.CapsuleGeometry(0.035, 0.1, 4, 8), woodDark); grip.rotation.x = Math.PI / 2; grip.position.z = side * -0.33; arm.add(grip);
  const lock = new THREE.Mesh(new THREE.TorusGeometry(0.04, 0.015, 6, 12), woodDark); pivot.add(lock);
  oars.push({ pivot, arm, side });
}
// contact shadow under the boat
const blobTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(30,40,90,0.55)'); gr.addColorStop(1, 'rgba(30,40,90,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
const blob = new THREE.Mesh(new THREE.PlaneGeometry(2.8, 1.6), new THREE.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false }));
blob.rotation.x = -Math.PI / 2; blob.position.y = 0.012; scene.add(blob);

// ---------- Sunny ----------
const yellow = clay(0xffd84d), orange = clay(0xff9a3c), mint = clay(0x9fe3c4), black = new THREE.MeshStandardMaterial({ color: 0x2a1f2b, roughness: 0.35 }), white = new THREE.MeshBasicMaterial({ color: 0xffffff });
const sunny = new THREE.Group(); boat.add(sunny); sunny.position.set(-0.08, 0.24, 0);
const torso = new THREE.Group(); sunny.add(torso);
const body = new THREE.Mesh(new THREE.SphereGeometry(0.34, 36, 24), yellow); body.scale.set(1.05, 0.95, 0.95); body.position.y = 0.26; torso.add(body);
const tail = new THREE.Mesh(new THREE.ConeGeometry(0.1, 0.2, 16), yellow); tail.position.set(-0.36, 0.36, 0); tail.rotation.z = Math.PI / 2 + 0.6; torso.add(tail);
const neck = new THREE.Group(); neck.position.y = 0.52; torso.add(neck);
// scarf
const scarf = new THREE.Mesh(new THREE.TorusGeometry(0.2, 0.065, 14, 32), mint); scarf.rotation.x = Math.PI / 2; scarf.position.y = 0.04; neck.add(scarf);
const scarfTail = new THREE.Mesh(new THREE.CapsuleGeometry(0.055, 0.2, 6, 12), mint); scarfTail.position.set(-0.16, -0.06, 0.12); scarfTail.rotation.set(0.3, 0, 0.5); neck.add(scarfTail);
const head = new THREE.Group(); head.position.y = 0.28; neck.add(head);
const skull = new THREE.Mesh(new THREE.SphereGeometry(0.29, 36, 24), yellow); head.add(skull);
const tuft = new THREE.Mesh(new THREE.ConeGeometry(0.05, 0.14, 12), yellow); tuft.position.set(-0.02, 0.3, 0); tuft.rotation.z = 0.35; head.add(tuft);
const billTop = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 14), orange); billTop.scale.set(0.17, 0.055, 0.14); billTop.position.set(0.27, -0.03, 0); head.add(billTop);
const billJaw = new THREE.Group(); billJaw.position.set(0.2, -0.06, 0); head.add(billJaw);
const billBot = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 14), orange); billBot.scale.set(0.13, 0.04, 0.115); billBot.position.set(0.05, -0.015, 0); billJaw.add(billBot);
const eyes = [];
for (const s of [1, -1]) {
  const eg = new THREE.Group(); eg.position.set(0.19, 0.075, s * 0.165); head.add(eg);
  const e = new THREE.Mesh(new THREE.SphereGeometry(0.068, 20, 14), black); e.scale.set(0.75, 1.15, 1); eg.add(e);
  const hl = new THREE.Mesh(new THREE.SphereGeometry(0.014, 10, 8), white); hl.position.set(0.05, 0.035, s * 0.02); eg.add(hl);
  eyes.push(eg);
}
const cheekMat = new THREE.MeshBasicMaterial({ color: 0xff9fae, transparent: true, opacity: 0.55 });
for (const s of [1, -1]) { const c = new THREE.Mesh(new THREE.SphereGeometry(0.045, 14, 10), cheekMat); c.scale.set(0.4, 0.6, 1); c.position.set(0.215, -0.05, s * 0.19); head.add(c); }
const wings = [];
for (const s of [1, -1]) {
  const sh = new THREE.Group(); sh.position.set(0.02, 0.38, s * 0.3); torso.add(sh);
  const w = new THREE.Mesh(new THREE.SphereGeometry(1, 20, 14), yellow); w.scale.set(0.11, 0.26, 0.075); w.position.y = -0.17; sh.add(w);
  wings.push(sh);
}

// ---------- fireflies ----------
function glowTex(inner, outer) { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, inner); gr.addColorStop(0.25, outer); gr.addColorStop(1, 'rgba(255,200,80,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); }
const ffTex = glowTex('rgba(255,250,210,1)', 'rgba(255,214,90,0.45)');
const flies = [0, 1, 2].map(() => {
  const g = new THREE.Group();
  const core = new THREE.Mesh(new THREE.SphereGeometry(0.035, 12, 8), new THREE.MeshBasicMaterial({ color: 0xfff2a8 }));
  const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: ffTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
  glow.scale.setScalar(0.45); g.add(core, glow); scene.add(g); return { g, glow, core };
});

// ---------- the little star ----------
function starShape(R, r) { const s = new THREE.Shape(); for (let i = 0; i < 10; i++) { const a = Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r : R; const x = Math.cos(a) * rr, y = Math.sin(a) * rr; i ? s.lineTo(x, y) : s.moveTo(x, y); } s.closePath(); return s; }
const starGrp = new THREE.Group(); scene.add(starGrp);
const starFace = new THREE.Group(); starGrp.add(starFace);
const starGeo = new THREE.ExtrudeGeometry(starShape(0.62, 0.3), { depth: 0.14, bevelEnabled: true, bevelThickness: 0.12, bevelSize: 0.1, bevelSegments: 6, curveSegments: 4 });
starGeo.translate(0, 0, -0.07);
const starMat = clay(0xffc93d, { emissive: 0xffb320, emissiveIntensity: 0.6, bumpScale: 0.3 });
const starMesh = new THREE.Mesh(starGeo, starMat); starFace.add(starMesh);
const starEyes = [];
for (const s of [1, -1]) { const e = new THREE.Mesh(new THREE.SphereGeometry(0.05, 16, 10), black); e.scale.set(0.85, 1.2, 0.5); e.position.set(s * 0.13, 0.06, 0.2); starFace.add(e); starEyes.push(e); }
const smile = new THREE.Mesh(new THREE.TorusGeometry(0.09, 0.018, 8, 20, Math.PI), black); smile.rotation.z = Math.PI; smile.position.set(0, -0.06, 0.2); starFace.add(smile);
for (const s of [1, -1]) { const c = new THREE.Mesh(new THREE.SphereGeometry(0.05, 12, 8), new THREE.MeshBasicMaterial({ color: 0xff9f7a, transparent: true, opacity: 0.6 })); c.scale.set(1, 0.6, 0.3); c.position.set(s * 0.25, -0.05, 0.19); starFace.add(c); }
const starGlowTex = glowTex('rgba(255,240,180,0.9)', 'rgba(255,200,90,0.35)');
const starGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: starGlowTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
starGlow.scale.setScalar(3.4); starGrp.add(starGlow);
const STAR_POS = v3(1.05, 5.4, -3.2);
starGrp.position.copy(STAR_POS);

// cloud in front of the star
const cloud = new THREE.Group(); scene.add(cloud);
{
  const cm = clay(0xfff1f4, { bumpScale: 0.25, emissive: 0xf3d6ea, emissiveIntensity: 0.55 });
  for (const [x, y, r] of [[0, 0, 0.75], [-0.75, -0.15, 0.55], [0.75, -0.12, 0.6], [-0.35, 0.3, 0.5], [0.35, 0.32, 0.55], [1.3, -0.25, 0.4], [-1.25, -0.28, 0.38]]) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(r, 24, 16), cm); m.position.set(x, y, 0); m.scale.z = 0.7; cloud.add(m);
  }
}
const cloudMats = [];
cloud.traverse((o) => { if (o.isMesh) cloudMats.push(o.material); });

// ---------- star reflection + ripple rings on the water (boat space) ----------
const REFL_POS = v3(0.75, 0.015, 1.05);
const reflTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); g.translate(128, 128); g.shadowColor = 'rgba(255,210,90,0.9)'; g.shadowBlur = 28; g.fillStyle = 'rgba(255,214,95,0.95)'; g.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? 40 : 86; g.lineTo(Math.cos(a) * rr, Math.sin(a) * rr); } g.closePath(); g.fill(); return new THREE.CanvasTexture(c); })();
const reflU = { map: { value: reflTex }, uT: { value: 0 }, uA: { value: 1 } };
const refl = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 1.1), new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, uniforms: reflU,
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform sampler2D map; uniform float uT,uA; varying vec2 vUv;
    void main(){ vec2 uv=vUv; float w = sin(uv.y*28. + uT*6.2831853*0.5)*0.018 + sin(uv.y*13. - uT*6.2831853*0.4)*0.012;
      uv.x += w; vec4 c = texture2D(map, uv); float band = 0.93+0.07*sin(uv.y*40.+uT*6.2831853*0.6);
      gl_FragColor = vec4(vec3(1.0,0.82,0.36)*band*1.08, c.a*uA); }`,
}));
refl.rotation.x = -Math.PI / 2; scene.add(refl);
const ringMat = () => new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthWrite: false });
const rings = [0, 1, 2, 3].map(() => { const g = new THREE.RingGeometry(0.93, 1, 64); const m = new THREE.Mesh(g, ringMat()); m.rotation.x = -Math.PI / 2; scene.add(m); return m; });
const RING_SPAWNS = [0, 0.35, 28.85, 29.2]; // mod 30 — keeps the loop seamless
// drop that makes the plip at 0:00 (falls from above, lands at t=0 ≡ 30)
const drop = new THREE.Mesh(new THREE.SphereGeometry(0.035, 12, 8), new THREE.MeshBasicMaterial({ color: 0xfff6d0 }));
drop.scale.y = 1.4; scene.add(drop);

// splashes for the strokes
const splashMat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.8, depthWrite: false });
const splashes = [];
for (let i = 0; i < 18; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(0.03, 8, 6), splashMat.clone()); scene.add(m); splashes.push(m); }

// ---------- travel (exact multiple of the tile length over the loop) ----------
function rawSpeed(t) {
  let v = 0.35; // drift
  for (const s of T.strokes) v += 1.3 * Math.exp(-Math.max(0, t - s - 0.25) * 1.6) * ss(s, s + 0.25, t);
  v += 0.4 * ss(T.gently, T.gently + 1, t) * (1 - ss(10, 12, t));
  return v;
}
const travelTable = (() => { const n = 3000, arr = new Float32Array(n + 1); let acc = 0; for (let i = 0; i <= n; i++) { arr[i] = acc; acc += rawSpeed(i * DUR / n) * DUR / n; } const total = arr[n]; const target = Math.max(1, Math.round(total / SCROLL_L)) * SCROLL_L; for (let i = 0; i <= n; i++) arr[i] *= target / total; return { arr, n }; })();
function travel(t) { const f = clamp(t / DUR) * travelTable.n, i = Math.floor(f); return lerp(travelTable.arr[i], travelTable.arr[Math.min(i + 1, travelTable.n)], f - i); }

// ---------- camera keys ----------
// Each shot: [start, end, fn(t) -> {pos, look, fov}]
const S1 = { pos: v3(1.05, 1.15, 2.75), look: v3(0.78, 0.0, 1.15), fov: 36 };
const shot = (a, b, u) => ({ pos: lv(a.pos, b.pos, u), look: lv(a.look, b.look, u), fov: lerp(a.fov, b.fov, u) });
const CAMS = [
  // 01 hook: water close-up, tilt up to Sunny's face (3/4 front)
  [0, 2, (t) => shot(S1, { pos: v3(1.75, 1.2, 2.45), look: v3(0.15, 0.95, 0.15), fov: 38 }, sms(0.4, 1.3, t))],
  // 02 side view tracking
  [2, 6, (t) => { const u = (t - 2) / 4; return { pos: v3(0.35 - u * 0.2, 1.1, 5.4 - u * 0.3), look: v3(0.15, 0.7, 0), fov: 40 }; }],
  // 03 front three-quarter, boat drifting toward camera
  [6, 10, (t) => { const u = (t - 6) / 4; return { pos: v3(3.7 - u * 0.45, 1.3, 2.4 - u * 0.2), look: v3(0.3, 1.05 + u * 0.12, 0.3), fov: 42 }; }],
  // 04 over the shoulder, tilt up to the sky
  [10, 12, (t) => { const u = sms(10.05, 11.95, t); return { pos: v3(-1.7, 1.6 - u * 0.15, 1.15), look: lv(v3(1.1, 0.75, -0.2), v3(1.5, 4.3, -2.5), u), fov: 50 }; }],
  // 05 star reveal: star top, Sunny bottom
  [12, 16, (t) => { const u = (t - 12) / 4; return { pos: v3(0.6, 0.75, 5.3 - u * 0.3), look: v3(0.75, 2.3, -1.1), fov: 52 }; }],
  // 06 medium close-up of Sunny, star visible above
  [16, 20, (t) => { const u = (t - 16) / 4; return { pos: v3(1.05, 0.85, 3.25 - u * 0.15), look: v3(0.3, 1.95, -0.8), fov: 56 }; }],
  // 07 low angle from the water, slow push toward the star
  [20, 24, (t) => { const u = (t - 20) / 4; return { pos: v3(1.5, 0.28, 3.1 - u * 0.4), look: lv(v3(1.0, 2.6, -1.4), v3(1.45, 4.5, -2.7), sms(0, 1, u)), fov: 52 - u * 5 }; }],
  // 08 wide: star at the top, boat at the bottom
  [24, 28, (t) => { const u = (t - 24) / 4; return { pos: v3(1.2, 1.9, 9.3 - u * 0.4), look: v3(0.9, 2.85, -0.8), fov: 48 }; }],
  // 09 tilt down to the reflection, ending on the exact opening frame
  [28, 30.001, (t) => { const u = sms(28.15, 29.75, t); return shot({ pos: v3(1.2, 1.9, 8.9), look: v3(0.9, 2.85, -0.8), fov: 48 }, S1, u); }],
];
function camAt(t) { for (const [a, b, f] of CAMS) if (t >= a && t < b) return f(t); return CAMS[CAMS.length - 1][2](30); }

// ---------- dusk curve (peach -> lavender, back to peach only while the camera looks at the water) ----------
function duskAt(t) { return ss(9.6, 12.4, t) * (1 - ss(29.05, 30, t)); }

// ---------- Sunny posing ----------
function stroke(t) { // 0..1 oar phase contribution for each stroke; returns {sweep, dip}
  let sweep = 0, dip = 0;
  for (const s of T.strokes) { const a = s - 0.12, u = (t - a) / 0.5; if (u >= 0 && u <= 1) { sweep += Math.sin(Math.PI * u); dip += u < 0.7 ? 1 : 0; } }
  return { sweep: clamp(sweep), dip: clamp(dip) };
}
function poseSunny(t) {
  const lean = pulse(0.5, 1.7, t) * 0.32; // lean toward the reflection
  const st = stroke(t);
  const rowing = t >= 1.8 && t < T.gently + 0.4;
  // oars
  const lift = ss(T.gently - 0.1, T.gently + 0.35, t) * (1 - ss(9.5, 10.3, t));
  for (const o of oars) {
    const yaw = st.sweep * 0.75 - 0.15; // sweep back and forth
    const pitch = 0.22 + (st.dip ? -0.0 : 0.12) * (rowing ? 1 : 0) - lift * 0.42 + (t > 10.3 ? -0.05 : 0);
    o.arm.rotation.set(o.side * -pitch, o.side * -yaw * 0.0 + yaw * 1.0, 0);
    o.pivot.rotation.x = 0;
  }
  // body
  const sway = Math.sin(t * 2 * Math.PI * 11 / 30) * 0.03 + ss(24, 24.6, t) * (1 - ss(27.6, 28.4, t)) * Math.sin((t - 24) * Math.PI * 1.0) * 0.12;
  torso.rotation.set(lean * 0.9 + sway, 0, -st.sweep * 0.16);
  torso.position.y = Math.sin(t * 2 * Math.PI * 15 / 30) * 0.008;
  // head: look targets
  let yaw = 0, pitch = 0; // pitch>0 = look up
  pitch -= pulse(0.4, 1.9, t) * 0.35; // look down at reflection
  yaw += pulse(0.4, 1.9, t) * 0.6;
  // follow fireflies (shot 3), tip back on "dream"
  yaw += ss(6.1, 6.6, t) * (1 - ss(9.6, 10.2, t)) * (0.3 + Math.sin((t - 6) * 1.6) * 0.25);
  pitch += ss(6.1, 6.6, t) * 0.18 + ss(T.dream - 0.1, T.dream + 0.4, t) * 0.42;
  // looking up at the sky / star from shot 4 to the end of shot 8
  const up = ss(10.0, 10.8, t) * (1 - ss(28.1, 29.4, t));
  pitch = lerp(pitch, 0.75, up * (1 - ss(T.dream - 0.1, T.dream + 0.4, t) * 0)) ;
  yaw = lerp(yaw, -0.3, up);
  head.rotation.set(yaw * 0.0, 0, 0);
  neck.rotation.set(0, -yaw * 0.6, pitch * 0.55);
  head.rotation.set(0, -yaw * 0.4, pitch * 0.45);
  // beak: "Look!" and a happy open-beak smile near the star
  billJaw.rotation.z = -(pulse(T.look - 0.05, 0.45, t) * 0.4 + ss(12.6, 13.4, t) * (1 - ss(27.5, 28.5, t)) * 0.12);
  // eyes: blinks (surprise blink at 0.9, star-blink reply at 18.2) + periodic
  const blinks = [0.85, 3.6, 7.1, 13.2, 21.5, 25.8];
  let b = 0; for (const bt of blinks) b = Math.max(b, pulse(bt, 0.16, t));
  const happy = ss(12.8, 13.6, t) * (1 - ss(27.5, 28.4, t)) * 0.25;
  for (const e of eyes) e.scale.set(1, Math.max(0.08, 1 - b * 0.95 - happy) * (1 + pulse(0.6, 0.9, t) * 0.25), 1);
  // wings: row, then point and wave
  const rowA = rowing || lift > 0 || t < 1.8 || t > 28;
  for (let i = 0; i < 2; i++) {
    const w = wings[i], s = i === 0 ? 1 : -1;
    // holding oar grips: forward and slightly out
    let rz = 0.9 + st.sweep * 0.5 - lift * 0.3, rx = s * -0.35;
    if (!rowA) { rz = 0.25; rx = s * -0.25; }
    w.rotation.set(rx, 0, rz);
  }
  // pointing with the near wing (index 0 is +z side, nearer to camera)
  const point = ss(16.1, 16.6, t) * (1 - ss(17.5, 17.9, t));
  const wave = ss(17.6, 18.0, t) * (1 - ss(19.4, 19.9, t));
  const pw = wings[0];
  const pr = Math.max(point, wave);
  pw.rotation.z = lerp(pw.rotation.z, 2.45, pr);
  pw.rotation.x = lerp(pw.rotation.x, -0.5 + (wave ? Math.sin((t - 17.6) * Math.PI * 3) * 0.35 * wave : 0), pr);
}

// ---------- star animation ----------
function poseStar(t, cam) {
  const visible = ss(12.0, 12.8, t);
  const glow = ss(12.6, 15.6, t) * (1 - ss(28.6, 29.6, t));
  starGrp.position.copy(STAR_POS);
  starGrp.position.y += Math.sin(t * 1.3) * 0.06 + ss(20, 23.5, t) * 0.5 * (1 - ss(28.6, 29.8, t));
  starFace.rotation.z = Math.sin(t * 0.9) * 0.08;
  starGrp.lookAt(cam.pos);
  const sc = (0.85 + glow * 0.15) * (1 + Math.sin(t * 2.2) * 0.015);
  starFace.scale.setScalar(sc);
  starMat.emissiveIntensity = 0.35 + glow * 0.55;
  starGlow.material.opacity = 0.25 + glow * 0.75;
  starGlow.scale.setScalar(2.4 + glow * 1.6 + pulse(24.2, 3.6, t) * 0.6);
  // slow blink reply at ~18.4
  const bl = pulse(18.3, 0.7, t);
  for (const e of starEyes) e.scale.y = 1.2 * Math.max(0.1, 1 - bl);
  starLight.position.copy(starGrp.position);
  starLight.intensity = glow * 6;
  // cloud: covers the star until it drifts aside at 12–14
  const c = sms(12.0, 14.0, t);
  cloud.position.set(STAR_POS.x - 0.1 + c * -3.2, STAR_POS.y - 0.1 - c * 0.3, STAR_POS.z + 0.6); cloud.scale.setScalar(1.45);
  cloud.lookAt(cam.pos);
  return visible;
}

// ---------- fireflies ----------
function poseFlies(t) {
  const starP = starGrp.position;
  const appear = [6.25, 7.0, 7.45];
  const rise = T.bells;
  flies.forEach((f, i) => {
    const a = appear[i];
    // home hover spot in shot 3 (in front of Sunny)
    const home = v3(1.0 + i * 0.35, 1.35 + i * 0.18 + Math.sin(t * 2 + i) * 0.08, 0.9 - i * 0.35 + Math.cos(t * 1.7 + i) * 0.08);
    const reed = v3(1.9 + i * 0.3, 0.35, 1.6 - i * 0.6);
    let p = lv(reed, home, sms(a, a + 0.9, t));
    // rise toward the sky on the bell notes, then circle the star
    const r = sms(rise[i], rise[i] + 1.6, t);
    const ang = t * 1.1 + i * (Math.PI * 2 / 3);
    const orbit = v3(starP.x + Math.cos(ang) * 1.05, starP.y + Math.sin(ang * 0.7) * 0.25 - 0.1, starP.z + Math.sin(ang) * 1.05);
    const skyHold = v3(1.0 + i * 0.5, 3.4 + i * 0.35, -1.4 - i * 0.3);
    p = lv(p, lv(skyHold, orbit, sms(12.2, 14.5, t)), r);
    // drift away out of frame before the loop point
    p.y += ss(28.0, 29.4, t) * 3.5;
    f.g.position.copy(p);
    const on = ss(a, a + 0.4, t) * (1 - ss(28.6, 29.4, t));
    f.g.visible = on > 0.001;
    f.glow.material.opacity = on * (0.85 + Math.sin(t * 3 + i * 2) * 0.1);
    f.core.scale.setScalar(Math.max(0.001, on));
  });
}

// ---------- caption ----------
function drawCaption(t) {
  // "Look!" during shot 1
  const a = ss(0.95, 1.1, t) * (1 - ss(1.85, 1.99, t));
  if (a <= 0) return;
  const s = out.width / W;
  const pop = 1 + 0.18 * pulse(0.95, 0.3, t);
  ctx.save();
  ctx.globalAlpha = a;
  ctx.translate(out.width / 2, out.height * 0.8);
  ctx.scale(s * pop, s * pop);
  ctx.font = '900 150px Inter, "DejaVu Sans", sans-serif';
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  ctx.lineWidth = 22; ctx.strokeStyle = 'rgba(90,60,120,0.9)'; ctx.strokeText('Look!', 0, 0);
  ctx.fillStyle = '#fff6d6'; ctx.fillText('Look!', 0, 0);
  ctx.restore();
}

// ---------- frame ----------
function renderAt(t) {
  t = ((t % DUR) + DUR) % DUR;
  const cam = camAt(t);
  camera.position.copy(cam.pos); camera.fov = cam.fov; camera.updateProjectionMatrix(); camera.lookAt(cam.look);

  const d = duskAt(t);
  const P = PAL.peach, L = PAL.lav;
  const mix = (k) => P[k].clone().lerp(L[k], d);
  skyU.uTop.value.copy(mix('top')); skyU.uMid.value.copy(mix('mid')); skyU.uHor.value.copy(mix('hor')); skyU.uDusk.value = d;
  scene.fog.color.copy(mix('hor'));
  starDots.material.opacity = ss(0.5, 1, d) * 0.9;
  hillMats.forEach((m) => m.color.copy(mix('hill')));
  hemi.color.copy(hex('#fff0e0').lerp(hex('#d8cff5'), d)); hemi.groundColor.copy(mix('water'));
  hemi.intensity = lerp(1.5, 1.25, d);
  key.color.copy(mix('sun')); key.intensity = lerp(2.0, 1.0, d);
  key.position.set(lerp(-4, 3, d), lerp(5, 6, d), lerp(6, 4, d));
  rim.color.copy(hex('#ffb98a').lerp(hex('#b9a6ff'), d)); rim.intensity = lerp(1.3, 0.9, d);
  waterU.uA.value.copy(mix('water')); waterU.uB.value.copy(mix('waterDeep').lerp(mix('water'), 0.35)); waterU.uHor.value.copy(mix('hor'));
  renderer.toneMappingExposure = lerp(1.0, 1.05, d);

  // scenery scroll
  const tr = travel(t);
  waterU.uTravel.value = tr; waterU.uTime.value = t;
  const off = -(tr % SCROLL_L);
  for (const [tile, k] of tiles) tile.position.x = off + k * SCROLL_L;

  // boat bob
  boat.position.set(0, Math.sin(t * 2 * Math.PI / 3) * 0.02, 0);
  boat.rotation.set(Math.sin(t * 2 * Math.PI / 5) * 0.025, 0, Math.sin(t * 2 * Math.PI / 3 + 1) * 0.018);
  blob.position.x = 0;

  poseSunny(t);
  poseStar(t, cam);
  poseFlies(t);

  // reflection + rings (periodic over the 30 s loop)
  refl.position.copy(REFL_POS);
  reflU.uT.value = t; // whole cycles per 30 s loop
  reflU.uA.value = 0.55 + 0.45 * (1 - ss(2.0, 3.0, t) * (1 - ss(27.6, 28.6, t))) ;
  const sp = 1 + 0.08 * Math.sin(t * Math.PI);
  refl.scale.set(sp, 1 / sp, 1);
  rings.forEach((m, i) => {
    let age = ((t - RING_SPAWNS[i]) % DUR + DUR) % DUR;
    const vis = age < 2.4;
    m.visible = vis;
    if (vis) { const r = 0.12 + age * 0.55; m.scale.set(r, r, r); m.position.set(REFL_POS.x, 0.02, REFL_POS.z); m.material.opacity = 0.4 * (1 - age / 2.4); }
  });
  // drop falling to land at t=0 (≡30)
  const dt = ((30 - t) % DUR); // time until landing
  const dropT = t > 29.4 ? 30 - t : -1;
  drop.visible = dropT >= 0;
  if (drop.visible) drop.position.set(REFL_POS.x, 0.02 + 4.9 * dropT * dropT + 0.0, REFL_POS.z);

  // splashes at each oar stroke
  let si = 0;
  for (const s of T.strokes) for (const side of [1, -1]) for (let k = 0; k < 3; k++) {
    const m = splashes[si++]; const age = t - (s + 0.08);
    if (age < 0 || age > 0.6) { m.visible = false; continue; }
    m.visible = true;
    const vx = -0.4 - k * 0.3, vy = 1.4 + k * 0.4, vz = side * (0.35 + k * 0.15);
    m.position.set(0.12 + vx * age - 0.25, 0.05 + vy * age - 4.9 * age * age, side * 1.6 + vz * age);
    m.material.opacity = 0.85 * (1 - age / 0.6);
  }

  renderer.render(scene, camera);
  ctx.drawImage(glCanvas, 0, 0);
  drawCaption(t);
}
window.renderAt = renderAt;
window.ready = true;
