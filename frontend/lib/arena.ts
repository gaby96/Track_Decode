import * as T from "three";

type Podium = { x: number; height: number; color: string };

export function createArena(canvas: HTMLCanvasElement, backdrop = false) {
  const context = canvas.getContext("webgl2", { alpha: true, antialias: !backdrop });
  if (!context) return;
  const renderer = new T.WebGLRenderer({ canvas, context, alpha: true, antialias: !backdrop });
  const scene = new T.Scene();
  const camera = new T.OrthographicCamera(-8, 8, 4.5, -4.5, 0.1, 80);
  camera.position.set(0, 9, 28);
  camera.lookAt(0, 3, 0);
  const box = new T.BoxGeometry();
  const metal = new T.MeshStandardMaterial({ color: 0x202849, roughness: 0.36, metalness: 0.35 });
  const colors = [0x49efff, 0xc07bff].map(color => new T.MeshBasicMaterial({ color }));
  const blocks = new T.Group();
  scene.add(blocks, new T.HemisphereLight(0xcceeff, 0x523186, 1.5));
  function bar(parent: T.Object3D, material: T.Material, x: number, y: number, z: number,
               width: number, height: number, depth: number) {
    const mesh = new T.Mesh(box, material);
    mesh.scale.set(width, height, depth);
    mesh.position.set(x, y, z);
    parent.add(mesh);
    return mesh;
  }
  bar(scene, metal, 0, -0.3, 0, 24, 0.6, 16);
  for (let i = 0; i < 3; i++) {
    const ring = new T.Mesh(new T.TorusGeometry(7.5 + i * 0.4, 0.032, 6, 96), colors[i % 2]);
    ring.rotation.x = Math.PI / 2;
    ring.scale.y = 0.72;
    ring.position.y = 0.05;
    scene.add(ring);
  }
  const beams = [-1, 1].map((side, i) => {
    const color = colors[i].color;
    const light = new T.PointLight(color, 95, 16);
    scene.add(light);
    const pivot = new T.Group();
    pivot.position.set(side * 7, 7.3, -2);
    scene.add(pivot);
    const shaft = new T.Mesh(new T.CylinderGeometry(0.1, 1.65, 9, 32, 1, true),
      new T.ShaderMaterial({
        transparent: true, depthWrite: false, blending: T.AdditiveBlending,
        uniforms: { tint: { value: color } },
        vertexShader: `varying vec2 v; void main(){v=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
        fragmentShader: `varying vec2 v; uniform vec3 tint;
          void main(){gl_FragColor=vec4(tint, .55*v.y*v.y + .05);}`,
      }));
    shaft.position.y = -4.5;
    pivot.add(shaft);
    bar(pivot, colors[i], 0, 0, 0, 0.65, 0.15, 0.5);
    for (let j = 0; j < 5; j++) {
      bar(scene, colors[i], side * (5.6 + j * 0.49), 2, -4, 0.07, 3 + Math.sin(j * 2), 0.1);
    }
    return { pivot, light, side };
  });
  if (backdrop) {
    const stars = new T.BufferGeometry();
    const points = Array.from({ length: 420 }, () =>
      new T.Vector3(Math.random() * 16 - 8, Math.random() * 8 - 1, -6));
    stars.setFromPoints(points);
    scene.add(new T.Points(stars, new T.PointsMaterial({
      color: 0xbadfff, size: 1.6, transparent: true, opacity: 0.62,
    })));
  }
  const accents = Array.from({ length: 3 }, () => new T.MeshBasicMaterial());
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let visible = false;
  let frame = 0;
  let last = -Infinity;
  function draw(time: number) {
    const t = reduced.matches ? 0 : time / 1000;
    for (const { pivot, light, side } of beams) {
      const sway = Math.sin(t * 0.85 + side);
      pivot.rotation.z = -side * (0.41 + 0.32 * sway);
      light.position.set(side * (4 - 3 * sway), 4, 3);
    }
    renderer.render(scene, camera);
  }
  function tick(time: number) {
    if (time - last >= (backdrop ? 50 : 32)) { draw(time); last = time; }
    frame = requestAnimationFrame(tick);
  }
  function refresh() {
    cancelAnimationFrame(frame);
    if (!visible) return;
    draw(performance.now());
    if (!reduced.matches) frame = requestAnimationFrame(tick);
  }
  const resize = new ResizeObserver(() => {
    renderer.setPixelRatio(backdrop ? Math.min(1, 1500 / Math.max(1, canvas.clientWidth)) : Math.min(devicePixelRatio, 1.75));
    renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
    refresh();
  });
  const observer = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    refresh();
  });
  resize.observe(canvas);
  observer.observe(canvas);
  reduced.addEventListener("change", refresh);
  return {
    update(teams: Podium[]) {
      blocks.clear();
      teams.forEach(({ x, height, color }, i) => {
        accents[i].color.set(color);
        bar(blocks, metal, x, height / 2, 1.5, 4.1, height, 2.4);
        bar(blocks, accents[i], x, height, 1.5, 4.18, 0.14, 2.48);
        bar(blocks, accents[i], x, 0.12, 1.5, 4.18, 0.08, 2.48);
      });
      refresh();
    },
    dispose() {
      cancelAnimationFrame(frame);
      resize.disconnect();
      observer.disconnect();
      reduced.removeEventListener("change", refresh);
      const resources = new Set<T.BufferGeometry | T.Material>(accents);
      scene.traverse(obj => {
        if (obj instanceof T.Mesh || obj instanceof T.Points) { resources.add(obj.geometry); resources.add(obj.material); }
      });
      resources.forEach(resource => resource.dispose());
      renderer.dispose();
    },
  };
}
