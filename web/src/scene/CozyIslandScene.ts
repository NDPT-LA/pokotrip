import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import {
  CATEGORY_META,
  type AgendaSlot,
  type DayPlan,
  type IslandTheme,
  type SlotCategory,
  type TimeOfDay,
} from "../types";

interface StopNode {
  slot: AgendaSlot;
  position: THREE.Vector3;
  group: THREE.Group;
  ring: THREE.Mesh;
  lanterns: THREE.Mesh[];
  pinEl: HTMLButtonElement;
}

interface TimePalette {
  sky: number;
  fog: number;
  sunColor: number;
  sunIntensity: number;
  hemiSky: number;
  hemiGround: number;
  hemiIntensity: number;
  sunPos: [number, number, number];
  lanternGlow: number;
  waterColor: number;
}

const TIME_PALETTES: Record<TimeOfDay, TimePalette> = {
  dawn: {
    sky: 0xdcc7ef,
    fog: 0xe9daf5,
    sunColor: 0xffc6d4,
    sunIntensity: 1.25,
    hemiSky: 0xf0dcff,
    hemiGround: 0x7ca28f,
    hemiIntensity: 0.95,
    sunPos: [16, 7, 12],
    lanternGlow: 1.15,
    waterColor: 0x89a8d0,
  },
  morning: {
    sky: 0xffe9d2,
    fog: 0xffeede,
    sunColor: 0xfff0c8,
    sunIntensity: 1.55,
    hemiSky: 0xfff4e6,
    hemiGround: 0x89b97d,
    hemiIntensity: 1.0,
    sunPos: [14, 16, 10],
    lanternGlow: 0.18,
    waterColor: 0x7fd4dc,
  },
  midday: {
    sky: 0xcbeeff,
    fog: 0xd9f4ff,
    sunColor: 0xfffbe8,
    sunIntensity: 1.75,
    hemiSky: 0xe6f8ff,
    hemiGround: 0x79b574,
    hemiIntensity: 1.15,
    sunPos: [8, 22, 12],
    lanternGlow: 0.1,
    waterColor: 0x67ccd8,
  },
  afternoon: {
    sky: 0xfff0cb,
    fog: 0xfff4d9,
    sunColor: 0xffe0a3,
    sunIntensity: 1.6,
    hemiSky: 0xfff5db,
    hemiGround: 0x90b672,
    hemiIntensity: 1.0,
    sunPos: [-10, 15, 11],
    lanternGlow: 0.25,
    waterColor: 0x6bc7ce,
  },
  sunset: {
    sky: 0xffb794,
    fog: 0xffcab0,
    sunColor: 0xff8f5e,
    sunIntensity: 1.65,
    hemiSky: 0xffc6a8,
    hemiGround: 0x7e6d68,
    hemiIntensity: 0.9,
    sunPos: [-16, 8, 8],
    lanternGlow: 0.95,
    waterColor: 0x6a9eb8,
  },
  night: {
    sky: 0x263259,
    fog: 0x2c3963,
    sunColor: 0xaac4ff,
    sunIntensity: 0.72,
    hemiSky: 0x5669a3,
    hemiGround: 0x293b37,
    hemiIntensity: 0.65,
    sunPos: [-12, 18, -10],
    lanternGlow: 2.2,
    waterColor: 0x284e6e,
  },
};

const THEME_GRASS: Record<IslandTheme, { grass: number; hill: number; tree: number[]; accent: number }> = {
  highland_pine: {
    grass: 0x7bc277,
    hill: 0x62aa63,
    tree: [0x3d8152, 0x4b9661, 0x2f6c44],
    accent: 0xfff0a6,
  },
  sunny_street: {
    grass: 0x8fd175,
    hill: 0x79bd64,
    tree: [0x5cab57, 0x77c261, 0x4b934d],
    accent: 0xffa686,
  },
  sakura_town: {
    grass: 0x96d482,
    hill: 0x81c071,
    tree: [0xffb7cc, 0xffcddc, 0xf79bb8],
    accent: 0xffe4ec,
  },
  coastal_breeze: {
    grass: 0x8ad07e,
    hill: 0x74bc6d,
    tree: [0x4ea35c, 0x62b867, 0x3f8f4f],
    accent: 0x82d8e3,
  },
};

const ISLAND_RADIUS = 10.6;
const ISLAND_SCALE = 7.4;

export class CozyIslandScene {
  private container: HTMLElement;
  private pinLayer: HTMLElement;
  private onSelectSlot: (slotId: string) => void;

  private scene: THREE.Scene;
  private camera: THREE.PerspectiveCamera;
  private renderer: THREE.WebGLRenderer;
  private controls: OrbitControls;

  private sunLight: THREE.DirectionalLight;
  private hemiLight: THREE.HemisphereLight;
  private waterMesh!: THREE.Mesh;
  private foamRing!: THREE.Mesh;
  private clouds: THREE.Group[] = [];
  private dawnMistGroup = new THREE.Group();
  private dawnMistMat!: THREE.MeshStandardMaterial;
  private fireflies!: THREE.Points;

  private envGroup = new THREE.Group();
  private tripGroup = new THREE.Group();
  private stopNodes: StopNode[] = [];
  private routeCurve: THREE.CatmullRomCurve3 | null = null;
  private flowPearls: THREE.Mesh[] = [];

  private buddy!: THREE.Group;
  private buddyPos = new THREE.Vector3(0, 0.9, 0);
  private buddyTargetPos = new THREE.Vector3(0, 0.9, 0);
  private buddyWalkProgress = 1;
  private buddyStartPos = new THREE.Vector3(0, 0.9, 0);
  private buddyCurveSubPoints: THREE.Vector3[] = [];

  private activeSlotId: string | null = null;
  private targetTime: TimeOfDay = "morning";
  private targetSkyColor = new THREE.Color(TIME_PALETTES.morning.sky);
  private targetFogColor = new THREE.Color(TIME_PALETTES.morning.fog);
  private targetWaterColor = new THREE.Color(TIME_PALETTES.morning.waterColor);
  private targetLanternGlow = TIME_PALETTES.morning.lanternGlow;

  private desiredCamTarget = new THREE.Vector3(0, 0.8, 0);
  private isCameraGliding = false;
  private clock = new THREE.Clock();
  private rafId = 0;

  private raycaster = new THREE.Raycaster();
  private pointer = new THREE.Vector2();
  private pointerDownPos = { x: 0, y: 0 };

  constructor(
    container: HTMLElement,
    pinLayer: HTMLElement,
    onSelectSlot: (slotId: string) => void
  ) {
    this.container = container;
    this.pinLayer = pinLayer;
    this.onSelectSlot = onSelectSlot;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(TIME_PALETTES.morning.sky);
    this.scene.fog = new THREE.FogExp2(TIME_PALETTES.morning.fog, 0.014);

    const w = Math.max(container.clientWidth, 320);
    const h = Math.max(container.clientHeight, 320);
    this.camera = new THREE.PerspectiveCamera(36, w / h, 0.5, 160);
    this.camera.position.set(16.5, 15.5, 18.5);

    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
    this.renderer.setSize(w, h);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.06;
    container.appendChild(this.renderer.domElement);

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.07;
    this.controls.minDistance = 9;
    this.controls.maxDistance = 36;
    this.controls.maxPolarAngle = Math.PI * 0.44;
    this.controls.minPolarAngle = 0.28;
    this.controls.target.set(0, 0.8, 0);
    this.controls.addEventListener("start", () => {
      this.isCameraGliding = false;
    });

    // Lights
    this.hemiLight = new THREE.HemisphereLight(0xfff4e6, 0x89b97d, 1.05);
    this.scene.add(this.hemiLight);

    this.sunLight = new THREE.DirectionalLight(0xfff0c8, 1.6);
    this.sunLight.position.set(14, 16, 10);
    this.sunLight.castShadow = true;
    this.sunLight.shadow.mapSize.set(1024, 1024);
    this.sunLight.shadow.camera.near = 2;
    this.sunLight.shadow.camera.far = 50;
    const d = 15;
    this.sunLight.shadow.camera.left = -d;
    this.sunLight.shadow.camera.right = d;
    this.sunLight.shadow.camera.top = d;
    this.sunLight.shadow.camera.bottom = -d;
    this.sunLight.shadow.bias = -0.0005;
    this.scene.add(this.sunLight);

    this.buildBaseOceanAndClouds();
    this.buildDawnMistSea();
    this.buildFireflies();
    this.scene.add(this.envGroup);
    this.scene.add(this.tripGroup);
    this.buildBuddy();

    this.bindEvents();
    this.animate();
  }

  private buildBaseOceanAndClouds(): void {
    // Cozy stylized sea
    const waterGeo = new THREE.CylinderGeometry(58, 58, 0.6, 48);
    const waterMat = new THREE.MeshStandardMaterial({
      color: TIME_PALETTES.morning.waterColor,
      roughness: 0.32,
      metalness: 0.05,
    });
    this.waterMesh = new THREE.Mesh(waterGeo, waterMat);
    this.waterMesh.position.y = -0.75;
    this.waterMesh.receiveShadow = true;
    this.scene.add(this.waterMesh);

    // Foam ring around the island
    const foamGeo = new THREE.RingGeometry(ISLAND_RADIUS + 0.15, ISLAND_RADIUS + 0.85, 56);
    const foamMat = new THREE.MeshBasicMaterial({
      color: 0xffffff,
      transparent: true,
      opacity: 0.65,
      side: THREE.DoubleSide,
    });
    this.foamRing = new THREE.Mesh(foamGeo, foamMat);
    this.foamRing.rotation.x = -Math.PI / 2;
    this.foamRing.position.y = -0.4;
    this.scene.add(this.foamRing);

    // Puffy Pokopia clouds drifting gently in the sky
    const cloudMat = new THREE.MeshStandardMaterial({
      color: 0xffffff,
      roughness: 0.9,
      flatShading: false,
    });
    const cloudSpecs: [number, number, number, number][] = [
      [-15, 9.5, -13, 1.15],
      [14, 10.2, -15, 0.95],
      [17, 8.8, 7, 0.85],
      [-17, 9.0, 9, 1.0],
      [0, 11.2, -19, 1.25],
    ];
    for (const [cx, cy, cz, scale] of cloudSpecs) {
      const g = new THREE.Group();
      const puffs: [number, number, number, number][] = [
        [0, 0, 0, 1.4],
        [-1.15, -0.15, 0.2, 1.0],
        [1.2, -0.1, -0.15, 1.05],
        [0.3, 0.55, 0.1, 0.9],
      ];
      for (const [px, py, pz, r] of puffs) {
        const m = new THREE.Mesh(new THREE.SphereGeometry(r, 14, 12), cloudMat);
        m.position.set(px, py, pz);
        g.add(m);
      }
      g.position.set(cx, cy, cz);
      g.scale.setScalar(scale);
      this.scene.add(g);
      this.clouds.push(g);
    }
  }

  private buildDawnMistSea(): void {
    // Dreamy low-lying sea of morning clouds around the island for 04:30 Săn Mây!
    this.dawnMistMat = new THREE.MeshStandardMaterial({
      color: 0xffffff,
      roughness: 0.95,
      transparent: true,
      opacity: 0.0,
    });
    for (let i = 0; i < 18; i++) {
      const angle = (i / 18) * Math.PI * 2;
      const rad = ISLAND_RADIUS - 1.2 + (i % 3) * 1.15;
      const puff = new THREE.Mesh(
        new THREE.SphereGeometry(1.45 + (i % 3) * 0.4, 12, 10),
        this.dawnMistMat
      );
      puff.scale.set(1.5, 0.55, 1.2);
      puff.position.set(Math.cos(angle) * rad, 0.65 + (i % 2) * 0.35, Math.sin(angle) * rad);
      this.dawnMistGroup.add(puff);
    }
    this.scene.add(this.dawnMistGroup);
  }

  private buildFireflies(): void {
    const count = 42;
    const positions = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const angle = Math.random() * Math.PI * 2;
      const rad = 1.5 + Math.random() * (ISLAND_RADIUS - 2.0);
      positions[i * 3] = Math.cos(angle) * rad;
      positions[i * 3 + 1] = 1.0 + Math.random() * 2.8;
      positions[i * 3 + 2] = Math.sin(angle) * rad;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    const mat = new THREE.PointsMaterial({
      color: 0xfff2a6,
      size: 0.22,
      transparent: true,
      opacity: 0,
    });
    this.fireflies = new THREE.Points(geo, mat);
    this.scene.add(this.fireflies);
  }

  private buildIslandBase(theme: IslandTheme, occupiedPositions: THREE.Vector3[]): void {
    this.clearGroup(this.envGroup);
    const palette = THEME_GRASS[theme];

    // Warm sandy beach apron
    const sandGeo = new THREE.CylinderGeometry(ISLAND_RADIUS, ISLAND_RADIUS + 0.45, 0.7, 48);
    const sandMat = new THREE.MeshStandardMaterial({ color: 0xf7e1b5, roughness: 0.88 });
    const sand = new THREE.Mesh(sandGeo, sandMat);
    sand.position.y = -0.22;
    sand.receiveShadow = true;
    this.envGroup.add(sand);

    // Clay earth cliff rim (Animal Crossing layered cliff!)
    const cliffGeo = new THREE.CylinderGeometry(ISLAND_RADIUS - 0.65, ISLAND_RADIUS - 0.3, 0.75, 42);
    const cliffMat = new THREE.MeshStandardMaterial({ color: 0xc99c72, roughness: 0.9 });
    const cliff = new THREE.Mesh(cliffGeo, cliffMat);
    cliff.position.y = 0.2;
    cliff.receiveShadow = true;
    cliff.castShadow = true;
    this.envGroup.add(cliff);

    // Main soft lush grass cap
    const grassGeo = new THREE.CylinderGeometry(ISLAND_RADIUS - 0.52, ISLAND_RADIUS - 0.62, 0.32, 42);
    const grassMat = new THREE.MeshStandardMaterial({ color: palette.grass, roughness: 0.84 });
    const grass = new THREE.Mesh(grassGeo, grassMat);
    grass.position.y = 0.66;
    grass.receiveShadow = true;
    this.envGroup.add(grass);

    // Subtle decorative moss mounds near outer perimeter
    const hillMat = new THREE.MeshStandardMaterial({ color: palette.hill, roughness: 0.88 });
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2 + 0.4;
      const pos = new THREE.Vector3(Math.cos(a) * 8.1, 0.62, Math.sin(a) * 8.1);
      if (this.isTooClose(pos, occupiedPositions, 2.5)) continue;
      const mound = new THREE.Mesh(new THREE.SphereGeometry(1.45, 16, 12), hillMat);
      mound.scale.set(1.2, 0.36, 1.0);
      mound.position.copy(pos);
      mound.receiveShadow = true;
      this.envGroup.add(mound);
    }

    // Scatter adorable trees & wildflower patches around empty spots
    let seed = 42;
    const rand = () => {
      seed = (seed * 1664525 + 1013904223) % 4294967296;
      return seed / 4294967296;
    };

    for (let i = 0; i < 36; i++) {
      const angle = rand() * Math.PI * 2;
      const rad = 2.2 + rand() * (ISLAND_RADIUS - 3.2);
      const pos = new THREE.Vector3(Math.cos(angle) * rad, 0.82, Math.sin(angle) * rad);
      if (this.isTooClose(pos, occupiedPositions, 2.05)) continue;
      const treeColor = palette.tree[i % palette.tree.length];
      const tree = this.createCozyTree(theme, treeColor, 0.78 + rand() * 0.42);
      tree.position.copy(pos);
      this.envGroup.add(tree);
      occupiedPositions.push(pos);
    }

    // Little flower tufts
    const flowerColors = [palette.accent, 0xffffff, 0xffb3c6, 0xffe082];
    for (let i = 0; i < 28; i++) {
      const angle = rand() * Math.PI * 2;
      const rad = 1.4 + rand() * (ISLAND_RADIUS - 2.4);
      const pos = new THREE.Vector3(Math.cos(angle) * rad, 0.84, Math.sin(angle) * rad);
      if (this.isTooClose(pos, occupiedPositions, 1.15)) continue;
      const tuft = new THREE.Group();
      for (let f = 0; f < 3; f++) {
        const petal = new THREE.Mesh(
          new THREE.SphereGeometry(0.11, 8, 8),
          new THREE.MeshStandardMaterial({ color: flowerColors[(i + f) % flowerColors.length], roughness: 0.7 })
        );
        petal.position.set((f - 1) * 0.16, 0.08, (f % 2) * 0.14);
        tuft.add(petal);
      }
      tuft.position.copy(pos);
      this.envGroup.add(tuft);
    }
  }

  private createCozyTree(theme: IslandTheme, foliageHex: number, scale: number): THREE.Group {
    const g = new THREE.Group();
    const trunk = new THREE.Mesh(
      new THREE.CylinderGeometry(0.12, 0.18, 0.75, 8),
      new THREE.MeshStandardMaterial({ color: 0x8d6245, roughness: 0.9 })
    );
    trunk.position.y = 0.36;
    trunk.castShadow = true;
    g.add(trunk);

    const leafMat = new THREE.MeshStandardMaterial({ color: foliageHex, roughness: 0.78 });
    if (theme === "highland_pine") {
      // Cute stacked Dalat pine cones
      const c1 = new THREE.Mesh(new THREE.ConeGeometry(0.68, 1.0, 9), leafMat);
      c1.position.y = 0.95;
      c1.castShadow = true;
      const c2 = new THREE.Mesh(new THREE.ConeGeometry(0.5, 0.85, 9), leafMat);
      c2.position.y = 1.45;
      c2.castShadow = true;
      g.add(c1, c2);
    } else {
      // Soft Animal Crossing round-blossom canopy (3 overlapping spheres!)
      const blobs: [number, number, number, number][] = [
        [0, 1.05, 0, 0.56],
        [-0.3, 0.9, 0.18, 0.4],
        [0.3, 0.92, -0.15, 0.42],
      ];
      for (const [bx, by, bz, r] of blobs) {
        const b = new THREE.Mesh(new THREE.SphereGeometry(r, 12, 10), leafMat);
        b.position.set(bx, by, bz);
        b.castShadow = true;
        g.add(b);
      }
    }
    g.scale.setScalar(scale);
    return g;
  }

  private buildBuddy(): void {
    // Adorable Ditto / Pokopia squishy explorer mascot!
    const g = new THREE.Group();
    const bodyMat = new THREE.MeshStandardMaterial({
      color: 0xc9a7ff, // Cute Ditto lavender-lilac!
      roughness: 0.45,
    });
    const body = new THREE.Mesh(new THREE.SphereGeometry(0.42, 18, 16), bodyMat);
    body.scale.set(1.12, 0.88, 1.05);
    body.position.y = 0.38;
    body.castShadow = true;
    g.add(body);

    // Little nub arms
    const armL = new THREE.Mesh(new THREE.SphereGeometry(0.14, 10, 10), bodyMat);
    armL.position.set(-0.42, 0.36, 0.06);
    const armR = armL.clone();
    armR.position.x = 0.42;
    g.add(armL, armR);

    // Classic cute Ditto face (two tiny bead eyes + gentle smile + rosy cheeks)
    const eyeMat = new THREE.MeshBasicMaterial({ color: 0x2c2438 });
    const eyeL = new THREE.Mesh(new THREE.SphereGeometry(0.045, 8, 8), eyeMat);
    eyeL.position.set(-0.14, 0.44, 0.39);
    const eyeR = eyeL.clone();
    eyeR.position.x = 0.14;
    g.add(eyeL, eyeR);

    const cheekMat = new THREE.MeshBasicMaterial({ color: 0xff9db5 });
    const cheekL = new THREE.Mesh(new THREE.SphereGeometry(0.055, 8, 8), cheekMat);
    cheekL.scale.set(1.2, 0.7, 0.5);
    cheekL.position.set(-0.24, 0.37, 0.37);
    const cheekR = cheekL.clone();
    cheekR.position.x = 0.24;
    g.add(cheekL, cheekR);

    // Yellow Pokopia explorer sunhat
    const hatMat = new THREE.MeshStandardMaterial({ color: 0xffd166, roughness: 0.65 });
    const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.44, 0.48, 0.07, 16), hatMat);
    brim.position.y = 0.72;
    brim.castShadow = true;
    const crown = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.3, 0.22, 14), hatMat);
    crown.position.y = 0.84;
    crown.castShadow = true;
    const ribbon = new THREE.Mesh(
      new THREE.CylinderGeometry(0.31, 0.31, 0.06, 14),
      new THREE.MeshStandardMaterial({ color: 0x5fb374, roughness: 0.7 })
    );
    ribbon.position.y = 0.78;
    g.add(brim, crown, ribbon);

    // Little cozy travel backpack
    const pack = new THREE.Mesh(
      new THREE.BoxGeometry(0.38, 0.38, 0.22),
      new THREE.MeshStandardMaterial({ color: 0xe38b5d, roughness: 0.75 })
    );
    pack.position.set(0, 0.4, -0.38);
    pack.castShadow = true;
    g.add(pack);

    this.buddy = g;
    this.buddy.position.copy(this.buddyPos);
    this.scene.add(this.buddy);
  }

  private createVenueBuilding(category: SlotCategory): { group: THREE.Group; lanterns: THREE.Mesh[] } {
    const group = new THREE.Group();
    const lanterns: THREE.Mesh[] = [];

    // Cute stone/wood plinth under every stop
    const pad = new THREE.Mesh(
      new THREE.CylinderGeometry(1.02, 1.12, 0.14, 18),
      new THREE.MeshStandardMaterial({ color: 0xf4ebd9, roughness: 0.85 })
    );
    pad.position.y = 0.07;
    pad.receiveShadow = true;
    group.add(pad);

    const makeGlowMat = (hex = 0xffe494) =>
      new THREE.MeshStandardMaterial({
        color: hex,
        emissive: new THREE.Color(hex),
        emissiveIntensity: this.targetLanternGlow,
        roughness: 0.3,
      });

    if (category === "coffee" || category === "afternoon_cafe") {
      // Cozy pastel cafe + striped awning + giant cup on roof!
      const wallHex = category === "coffee" ? 0xfff5e4 : 0xeaf7e4;
      const roofHex = category === "coffee" ? 0xd9896c : 0x70b278;
      const body = new THREE.Mesh(
        new THREE.BoxGeometry(1.25, 0.95, 1.05),
        new THREE.MeshStandardMaterial({ color: wallHex, roughness: 0.8 })
      );
      body.position.y = 0.6;
      body.castShadow = true;
      body.receiveShadow = true;
      group.add(body);

      const roof = new THREE.Mesh(
        new THREE.BoxGeometry(1.42, 0.18, 1.22),
        new THREE.MeshStandardMaterial({ color: roofHex, roughness: 0.72 })
      );
      roof.position.y = 1.15;
      roof.castShadow = true;
      group.add(roof);

      // Cute awning
      const awning = new THREE.Mesh(
        new THREE.BoxGeometry(1.05, 0.12, 0.42),
        new THREE.MeshStandardMaterial({ color: 0xffa082, roughness: 0.7 })
      );
      awning.position.set(0, 0.86, 0.64);
      awning.rotation.x = 0.3;
      group.add(awning);

      // Glowing cafe window
      const win = new THREE.Mesh(new THREE.BoxGeometry(0.66, 0.42, 0.06), makeGlowMat(0xffe9a8));
      win.position.set(0, 0.56, 0.53);
      lanterns.push(win);
      group.add(win);

      // Giant adorable coffee cup on the roof!
      const cup = new THREE.Mesh(
        new THREE.CylinderGeometry(0.26, 0.2, 0.38, 14),
        new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.4 })
      );
      cup.position.set(0, 1.43, 0);
      cup.castShadow = true;
      const coffeeTop = new THREE.Mesh(
        new THREE.CylinderGeometry(0.22, 0.22, 0.04, 12),
        new THREE.MeshStandardMaterial({ color: category === "coffee" ? 0x6f4228 : 0x7cb861, roughness: 0.5 })
      );
      coffeeTop.position.set(0, 1.62, 0);
      group.add(cup, coffeeTop);
    } else if (category === "breakfast" || category === "lunch" || category === "dinner") {
      // Warm cozy wooden restaurant / noodle bistro with glowing lanterns
      const roofColor =
        category === "breakfast" ? 0xf2b35e : category === "lunch" ? 0xe5765c : 0xc65664;
      const body = new THREE.Mesh(
        new THREE.BoxGeometry(1.3, 0.92, 1.08),
        new THREE.MeshStandardMaterial({ color: 0xf7e3c6, roughness: 0.82 })
      );
      body.position.y = 0.58;
      body.castShadow = true;
      group.add(body);

      const roof = new THREE.Mesh(
        new THREE.ConeGeometry(1.06, 0.65, 4),
        new THREE.MeshStandardMaterial({ color: roofColor, roughness: 0.72 })
      );
      roof.position.y = 1.36;
      roof.rotation.y = Math.PI / 4;
      roof.castShadow = true;
      group.add(roof);

      const win = new THREE.Mesh(new THREE.BoxGeometry(0.72, 0.42, 0.06), makeGlowMat(0xffdf8e));
      win.position.set(0, 0.52, 0.55);
      lanterns.push(win);
      group.add(win);

      // Two glowing side lanterns
      for (const sx of [-0.52, 0.52]) {
        const lan = new THREE.Mesh(new THREE.SphereGeometry(0.11, 10, 10), makeGlowMat(0xffae6b));
        lan.position.set(sx, 0.88, 0.58);
        lanterns.push(lan);
        group.add(lan);
      }
    } else if (category === "cloud_hunting") {
      // Wooden cloud-hunting bridge + lone Dalat pine + floating mini cloud puff!
      const deck = new THREE.Mesh(
        new THREE.BoxGeometry(1.38, 0.16, 0.72),
        new THREE.MeshStandardMaterial({ color: 0xb98052, roughness: 0.85 })
      );
      deck.position.y = 0.42;
      deck.castShadow = true;
      group.add(deck);

      // Little wooden stilts
      const postMat = new THREE.MeshStandardMaterial({ color: 0x8b5a36, roughness: 0.9 });
      for (const [px, pz] of [
        [-0.56, -0.26],
        [0.56, -0.26],
        [-0.56, 0.26],
        [0.56, 0.26],
      ]) {
        const post = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.68, 8), postMat);
        post.position.set(px, 0.36, pz);
        group.add(post);
      }

      // Iconic lone pine beside the viewing bridge
      const pine = this.createCozyTree("highland_pine", 0x3b7d4e, 0.72);
      pine.position.set(-0.48, 0.14, -0.35);
      group.add(pine);

      // Cute floating sunrise cloud puff + warm beacon
      const cloudMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9 });
      const c1 = new THREE.Mesh(new THREE.SphereGeometry(0.28, 12, 10), cloudMat);
      c1.position.set(0.32, 1.05, 0.15);
      const c2 = new THREE.Mesh(new THREE.SphereGeometry(0.2, 10, 10), cloudMat);
      c2.position.set(0.55, 0.98, 0.18);
      const sunOrb = new THREE.Mesh(new THREE.SphereGeometry(0.16, 12, 12), makeGlowMat(0xffc99e));
      sunOrb.position.set(0.35, 1.48, -0.05);
      lanterns.push(sunOrb);
      group.add(c1, c2, sunOrb);
    } else if (category === "sunset") {
      // Scenic wooden lookout deck + sunset beacon
      const deck = new THREE.Mesh(
        new THREE.CylinderGeometry(0.72, 0.78, 0.42, 8),
        new THREE.MeshStandardMaterial({ color: 0xc98d59, roughness: 0.85 })
      );
      deck.position.y = 0.34;
      deck.castShadow = true;
      group.add(deck);

      const pillarMat = new THREE.MeshStandardMaterial({ color: 0x9c6644, roughness: 0.85 });
      for (const [px, pz] of [
        [-0.4, -0.4],
        [0.4, -0.4],
        [-0.4, 0.4],
        [0.4, 0.4],
      ]) {
        const p = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.9, 8), pillarMat);
        p.position.set(px, 0.95, pz);
        group.add(p);
      }
      const cap = new THREE.Mesh(
        new THREE.ConeGeometry(0.86, 0.5, 8),
        new THREE.MeshStandardMaterial({ color: 0xff9466, roughness: 0.7 })
      );
      cap.position.y = 1.62;
      cap.castShadow = true;
      group.add(cap);

      const beacon = new THREE.Mesh(new THREE.SphereGeometry(0.16, 12, 12), makeGlowMat(0xffd073));
      beacon.position.y = 1.2;
      lanterns.push(beacon);
      group.add(beacon);
    } else if (category === "nightlife") {
      // Cute twilight market stall / izakaya with warm hanging lantern row
      const stall = new THREE.Mesh(
        new THREE.BoxGeometry(1.32, 0.82, 0.92),
        new THREE.MeshStandardMaterial({ color: 0x5c4f82, roughness: 0.75 })
      );
      stall.position.y = 0.54;
      stall.castShadow = true;
      group.add(stall);

      const canopy = new THREE.Mesh(
        new THREE.BoxGeometry(1.5, 0.16, 1.15),
        new THREE.MeshStandardMaterial({ color: 0xf4a261, roughness: 0.65 })
      );
      canopy.position.y = 1.05;
      canopy.castShadow = true;
      group.add(canopy);

      for (const lx of [-0.46, 0, 0.46]) {
        const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.12, 10, 10), makeGlowMat(0xffcc70));
        bulb.position.set(lx, 0.9, 0.56);
        lanterns.push(bulb);
        group.add(bulb);
      }
    } else {
      // Activity / park landmark gazebo
      const base = new THREE.Mesh(
        new THREE.CylinderGeometry(0.75, 0.82, 0.25, 12),
        new THREE.MeshStandardMaterial({ color: 0xe6e0d4, roughness: 0.85 })
      );
      base.position.y = 0.26;
      group.add(base);

      const arch = new THREE.Mesh(
        new THREE.TorusGeometry(0.55, 0.11, 10, 20, Math.PI),
        new THREE.MeshStandardMaterial({ color: 0x58a36c, roughness: 0.7 })
      );
      arch.position.y = 0.58;
      arch.castShadow = true;
      group.add(arch);

      const star = new THREE.Mesh(new THREE.OctahedronGeometry(0.2, 0), makeGlowMat(0xffe066));
      star.position.y = 1.38;
      lanterns.push(star);
      group.add(star);
    }

    return { group, lanterns };
  }

  public loadDay(day: DayPlan, theme: IslandTheme, selectedSlotId?: string): void {
    this.clearGroup(this.tripGroup);
    this.stopNodes = [];
    this.flowPearls = [];
    this.pinLayer.innerHTML = "";

    const slots = day.slots;
    const occupied: THREE.Vector3[] = [];
    const pathPoints: THREE.Vector3[] = [];

    for (const slot of slots) {
      const wx = slot.island_x * ISLAND_SCALE;
      const wz = slot.island_z * ISLAND_SCALE;
      const pos = new THREE.Vector3(wx, 0.82, wz);
      occupied.push(pos.clone());
      pathPoints.push(new THREE.Vector3(wx, 0.88, wz));

      const { group, lanterns } = this.createVenueBuilding(slot.category);
      group.position.copy(pos);
      // Gently face toward center/camera for cuteness
      group.rotation.y = Math.atan2(-wx, -wz) * 0.35;
      group.userData.slotId = slot.slot_id;
      this.tripGroup.add(group);

      // Selection highlight ring
      const ring = new THREE.Mesh(
        new THREE.RingGeometry(1.08, 1.32, 28),
        new THREE.MeshBasicMaterial({
          color: 0xffd166,
          transparent: true,
          opacity: 0.0,
          side: THREE.DoubleSide,
        })
      );
      ring.rotation.x = -Math.PI / 2;
      ring.position.set(wx, 0.86, wz);
      this.tripGroup.add(ring);

      // Cute floating HTML pin badge
      const meta = CATEGORY_META[slot.category];
      const pinEl = document.createElement("button");
      pinEl.type = "button";
      pinEl.className = "island-pin";
      pinEl.innerHTML = `<span class="pin-num">${slot.order}</span><span class="pin-emoji">${meta.emoji}</span><span class="pin-name">${escapeHtml(slot.primary.name)}</span>`;
      pinEl.addEventListener("click", (e) => {
        e.stopPropagation();
        this.onSelectSlot(slot.slot_id);
      });
      this.pinLayer.appendChild(pinEl);

      this.stopNodes.push({
        slot,
        position: pos,
        group,
        ring,
        lanterns,
        pinEl,
      });
    }

    // Build island base & trees respecting occupied building spots
    this.buildIslandBase(theme, occupied);

    // Build smooth linear footpath + animated directional flow pearls!
    if (pathPoints.length >= 2) {
      this.routeCurve = new THREE.CatmullRomCurve3(pathPoints, false, "catmullrom", 0.35);
      const tubeGeo = new THREE.TubeGeometry(this.routeCurve, 72, 0.24, 8, false);
      tubeGeo.scale(1, 0.16, 1);
      const pathMat = new THREE.MeshStandardMaterial({
        color: 0xfff3d4,
        roughness: 0.85,
      });
      const pathMesh = new THREE.Mesh(tubeGeo, pathMat);
      pathMesh.position.y = 0.72;
      pathMesh.receiveShadow = true;
      this.tripGroup.add(pathMesh);

      // Glowing animated directional pearls moving along the linear route
      const pearlCount = Math.min(20, Math.max(8, pathPoints.length * 2));
      const pearlMat = new THREE.MeshBasicMaterial({ color: 0xff9f6e });
      for (let i = 0; i < pearlCount; i++) {
        const pearl = new THREE.Mesh(new THREE.SphereGeometry(0.11, 10, 10), pearlMat);
        pearl.userData.offset = i / pearlCount;
        this.tripGroup.add(pearl);
        this.flowPearls.push(pearl);
      }
    } else {
      this.routeCurve = null;
    }

    const firstId = selectedSlotId ?? slots[0]?.slot_id ?? null;
    if (firstId) {
      this.focusSlot(firstId, true);
    }
  }

  public focusSlot(slotId: string, instantBuddy = false): void {
    const node = this.stopNodes.find((n) => n.slot.slot_id === slotId);
    if (!node) return;

    this.activeSlotId = slotId;
    this.setTimeOfDay(node.slot.time_of_day);

    // Update rings & pins
    for (const n of this.stopNodes) {
      const isSelected = n.slot.slot_id === slotId;
      (n.ring.material as THREE.MeshBasicMaterial).opacity = isSelected ? 0.92 : 0.0;
      n.pinEl.classList.toggle("active", isSelected);
    }

    // Move buddy to a cozy spot right in front of the selected stop
    const dest = node.position.clone().add(new THREE.Vector3(0.75, 0.05, 0.85));
    if (instantBuddy) {
      this.buddyPos.copy(dest);
      this.buddyTargetPos.copy(dest);
      this.buddyWalkProgress = 1;
      this.buddy.position.copy(dest);
    } else {
      this.buddyStartPos.copy(this.buddyPos);
      this.buddyTargetPos.copy(dest);
      this.buddyWalkProgress = 0;
      this.buddyCurveSubPoints = [this.buddyStartPos.clone(), dest.clone()];
    }

    this.desiredCamTarget.set(node.position.x * 0.55, 0.9, node.position.z * 0.55);
    this.isCameraGliding = true;
  }

  public setTimeOfDay(tod: TimeOfDay): void {
    this.targetTime = tod;
    const p = TIME_PALETTES[tod];
    this.targetSkyColor.setHex(p.sky);
    this.targetFogColor.setHex(p.fog);
    this.targetWaterColor.setHex(p.waterColor);
    this.targetLanternGlow = p.lanternGlow;

    this.sunLight.color.setHex(p.sunColor);
    this.sunLight.intensity = p.sunIntensity;
    this.sunLight.position.set(...p.sunPos);
    this.hemiLight.color.setHex(p.hemiSky);
    this.hemiLight.groundColor.setHex(p.hemiGround);
    this.hemiLight.intensity = p.hemiIntensity;
  }

  public resetCamera(): void {
    this.desiredCamTarget.set(0, 0.8, 0);
    this.camera.position.set(16.5, 15.5, 18.5);
    this.isCameraGliding = true;
  }

  private isTooClose(pos: THREE.Vector3, list: THREE.Vector3[], minDist: number): boolean {
    const minSq = minDist * minDist;
    for (const p of list) {
      if (pos.distanceToSquared(p) < minSq) return true;
    }
    return false;
  }

  private clearGroup(group: THREE.Group): void {
    while (group.children.length > 0) {
      const child = group.children[0];
      group.remove(child);
    }
  }

  private bindEvents(): void {
    window.addEventListener("resize", this.handleResize);
    this.renderer.domElement.addEventListener("pointerdown", (e) => {
      this.pointerDownPos = { x: e.clientX, y: e.clientY };
    });
    this.renderer.domElement.addEventListener("pointerup", (e) => {
      const dx = e.clientX - this.pointerDownPos.x;
      const dy = e.clientY - this.pointerDownPos.y;
      if (Math.hypot(dx, dy) > 6) return; // Dragged camera, not a click
      const rect = this.renderer.domElement.getBoundingClientRect();
      this.pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      this.pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      this.raycaster.setFromCamera(this.pointer, this.camera);
      const hits = this.raycaster.intersectObjects(this.tripGroup.children, true);
      for (const hit of hits) {
        let obj: THREE.Object3D | null = hit.object;
        while (obj) {
          if (obj.userData?.slotId) {
            this.onSelectSlot(String(obj.userData.slotId));
            return;
          }
          obj = obj.parent;
        }
      }
    });
  }

  private handleResize = (): void => {
    const w = Math.max(this.container.clientWidth, 320);
    const h = Math.max(this.container.clientHeight, 320);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h);
  };

  private animate = (): void => {
    this.rafId = requestAnimationFrame(this.animate);
    const dt = Math.min(this.clock.getDelta(), 0.05);
    const elapsed = this.clock.getElapsedTime();

    // Smooth time-of-day sky & water color transitions
    (this.scene.background as THREE.Color).lerp(this.targetSkyColor, dt * 3.0);
    (this.scene.fog as THREE.FogExp2).color.lerp(this.targetFogColor, dt * 3.0);
    (this.waterMesh.material as THREE.MeshStandardMaterial).color.lerp(this.targetWaterColor, dt * 3.0);

    // Gentle foam ring breathing
    const foamScale = 1 + Math.sin(elapsed * 1.6) * 0.015;
    this.foamRing.scale.set(foamScale, foamScale, 1);

    // Drift fluffy clouds
    this.clouds.forEach((c, idx) => {
      c.position.x += Math.sin(elapsed * 0.2 + idx) * dt * 0.12;
      c.position.y += Math.cos(elapsed * 0.5 + idx) * dt * 0.05;
    });

    // Dawn sea-of-clouds fades in smoothly when viewing 04:30 Săn mây!
    const targetMist = this.targetTime === "dawn" ? 0.78 : 0.0;
    this.dawnMistMat.opacity += (targetMist - this.dawnMistMat.opacity) * dt * 2.4;
    this.dawnMistGroup.rotation.y = elapsed * 0.035;
    this.dawnMistGroup.position.y = Math.sin(elapsed * 0.8) * 0.12;

    // Night fireflies fade in/out
    const ffMat = this.fireflies.material as THREE.PointsMaterial;
    const targetFF = this.targetTime === "night" ? 0.92 : this.targetTime === "sunset" ? 0.35 : 0;
    ffMat.opacity += (targetFF - ffMat.opacity) * dt * 2.5;
    this.fireflies.rotation.y = elapsed * 0.06;

    // Lantern glow & gentle selected building bounce
    for (const node of this.stopNodes) {
      const isSelected = node.slot.slot_id === this.activeSlotId;
      const targetScale = isSelected ? 1.12 + Math.sin(elapsed * 4.0) * 0.03 : 1.0;
      node.group.scale.lerp(new THREE.Vector3(targetScale, targetScale, targetScale), dt * 6);
      if (isSelected) {
        node.ring.rotation.z = elapsed * 0.8;
      }
      for (const lan of node.lanterns) {
        const mat = lan.material as THREE.MeshStandardMaterial;
        mat.emissiveIntensity += (this.targetLanternGlow - mat.emissiveIntensity) * dt * 3.2;
      }
    }

    // Flow directional pearls smoothly forward along the linear route!
    if (this.routeCurve && this.flowPearls.length > 0) {
      for (const pearl of this.flowPearls) {
        const t = ((pearl.userData.offset as number) + elapsed * 0.085) % 1;
        const pt = this.routeCurve.getPointAt(t);
        pearl.position.set(pt.x, 0.92 + Math.sin(elapsed * 5 + t * 14) * 0.04, pt.z);
      }
    }

    // Hop buddy along to the target stop!
    if (this.buddyWalkProgress < 1) {
      this.buddyWalkProgress = Math.min(1, this.buddyWalkProgress + dt * 1.45);
      const t = easeInOutCubic(this.buddyWalkProgress);
      this.buddyPos.lerpVectors(this.buddyStartPos, this.buddyTargetPos, t);
      const hopArc = Math.abs(Math.sin(t * Math.PI * 3)) * 0.65;
      this.buddy.position.set(this.buddyPos.x, this.buddyPos.y + hopArc, this.buddyPos.z);

      const dir = this.buddyTargetPos.clone().sub(this.buddyStartPos);
      if (dir.lengthSq() > 0.001) {
        this.buddy.rotation.y = Math.atan2(dir.x, dir.z);
      }
    } else {
      // Cute idle squish bounce
      const idleBounce = Math.abs(Math.sin(elapsed * 3.2)) * 0.14;
      this.buddy.position.set(this.buddyPos.x, this.buddyPos.y + idleBounce, this.buddyPos.z);
      this.buddy.scale.set(
        1 + Math.sin(elapsed * 6.4) * 0.03,
        1 - Math.sin(elapsed * 6.4) * 0.03,
        1 + Math.sin(elapsed * 6.4) * 0.03
      );
    }

    if (this.isCameraGliding) {
      this.controls.target.lerp(this.desiredCamTarget, dt * 3.8);
      if (this.controls.target.distanceTo(this.desiredCamTarget) < 0.04) {
        this.isCameraGliding = false;
      }
    }

    this.controls.update();
    this.renderer.render(this.scene, this.camera);
    this.updateProjectedPins();
  };

  private updateProjectedPins(): void {
    const w = this.container.clientWidth;
    const h = this.container.clientHeight;
    const vec = new THREE.Vector3();

    for (const node of this.stopNodes) {
      vec.copy(node.position);
      vec.y += 2.15;
      vec.project(this.camera);

      if (vec.z > 1) {
        node.pinEl.style.opacity = "0";
        continue;
      }
      const x = (vec.x * 0.5 + 0.5) * w;
      const y = (-vec.y * 0.5 + 0.5) * h;
      node.pinEl.style.opacity = "1";
      node.pinEl.style.transform = `translate(-50%, -100%) translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, 0)`;
    }
  }

  public dispose(): void {
    cancelAnimationFrame(this.rafId);
    window.removeEventListener("resize", this.handleResize);
    this.controls.dispose();
    this.renderer.dispose();
  }
}

function easeInOutCubic(x: number): number {
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
}

function escapeHtml(s: string): string {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c] ?? c));
}
