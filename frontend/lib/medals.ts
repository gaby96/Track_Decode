import {
  CylinderGeometry, DirectionalLight, Group, HemisphereLight, Mesh,
  MeshStandardMaterial, OrthographicCamera, Scene, TorusGeometry, WebGLRenderer,
} from "three";

export const metals = ["#ffc34a", "#c5d5e8", "#ec9864", "#9aaec6"];

// Share one short-lived WebGL context across all cards, including tied teams.
export function renderMedals() {
  const canvas = document.createElement("canvas");
  const context = canvas.getContext("webgl2", { alpha: true, antialias: true });
  if (!context) return [];

  const renderer = new WebGLRenderer({ canvas, context, alpha: true, antialias: true });
  renderer.setSize(224, 224);
  const scene = new Scene();
  const camera = new OrthographicCamera(-1.12, 1.12, 1.12, -1.12, 0.1, 10);
  camera.position.z = 4;
  const medal = new Group();
  medal.rotation.set(-0.15, -0.22, 0.08);
  const key = new DirectionalLight(0xfff6df, 4);
  key.position.set(-3, 5, 6);
  const edge = new DirectionalLight(0xe4f6ff, 3);
  edge.position.set(4, -2, 2);
  scene.add(medal, key, edge, new HemisphereLight(0xffffff, 0x85829e, 1.7));

  const metal = new MeshStandardMaterial({ metalness: 0.45, roughness: 0.32 });
  const enamel = new MeshStandardMaterial({ color: 0x182338, roughness: 0.48 });
  const disc = new CylinderGeometry(1, 1, 0.23, 96).rotateX(Math.PI / 2);
  const face = new CylinderGeometry(0.73, 0.73, 0.03, 96).rotateX(Math.PI / 2);
  const rim = new TorusGeometry(0.94, 0.06, 16, 96);
  const bezel = new TorusGeometry(0.74, 0.027, 12, 96);
  const tick = new CylinderGeometry(0.023, 0.023, 0.04, 8).rotateX(Math.PI / 2);
  medal.add(new Mesh(disc, metal));
  for (const mesh of [new Mesh(face, enamel), new Mesh(rim, metal), new Mesh(bezel, metal)]) {
    mesh.position.z = 0.12;
    medal.add(mesh);
  }
  for (let i = 0; i < 32; i++) {
    const angle = i * Math.PI / 16;
    const stud = new Mesh(tick, metal);
    stud.position.set(0.82 * Math.cos(angle), 0.82 * Math.sin(angle), 0.13);
    medal.add(stud);
  }

  try {
    return metals.map(color => {
      metal.color.set(color);
      renderer.render(scene, camera);
      return canvas.toDataURL();
    });
  } finally {
    for (const resource of [disc, face, rim, bezel, tick, metal, enamel, renderer]) {
      resource.dispose();
    }
    renderer.forceContextLoss();
  }
}
