import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { patternNormalMap } from './jewel-patterns.js';

// Shared look for every jewellery model: one studio, one gold, one diamond.
// Models come from Blender (3d/models/*.py) with materials named "Gold" and "Diamond".

const GOLD_21K = new THREE.Color().setRGB(1.0, 0.72, 0.32); // linear base colour (metal F0), warm 21k yellow

/** Jewellery studio: near-black room with broad soft boxes and a few strips.
 *  Broad sources give gold body colour; the dark gaps between them give it shape. */
function studioScene({ bright = false } = {}) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color().setRGB(...(bright ? [0.13, 0.125, 0.12] : [0.04, 0.035, 0.03]));
  const k = bright ? 0.6 : 1;          // the stone's world is dimmer overall but has more, smaller cards
  const plane = new THREE.PlaneGeometry(1, 1);
  const add = ([x, y, z], [w, h], radiance, tint = 0xffffff) => {
    const mat = new THREE.MeshBasicMaterial({ color: new THREE.Color(tint).multiplyScalar(radiance * k), side: THREE.DoubleSide });
    const m = new THREE.Mesh(plane, mat);
    m.position.set(x, y, z);
    m.scale.set(w, h, 1);
    m.lookAt(0, 0, 0);               // face the jewel
    scene.add(m);
  };
  add([-4, 4, 5], [6, 6], 6);          // key softbox, high left front
  add([4.5, 1, 4], [4, 6], 2.6);       // fill, right
  add([0, 6, 0], [7, 4], 4.5);         // overhead
  add([0, 1, 6], [6, 1.2], 3);         // low front card: lifts the band faces
  add([0, 2, -5], [0.5, 4], 8);        // rear strip: rim light on the far edge
  add([-6, 0.5, -1], [0.55, 5], 7);    // side strips: long highlights along the band
  add([6, 0.5, -1], [0.55, 5], 7);
  add([0, -5, 2], [6, 2], 0.6, 0xffe6c4); // warm floor bounce so undersides are not dead
  if (bright) {                        // white light tent for the stone: brilliance comes from what it reflects
    // a ring of separate cards with dark gaps between them: bright/dark facet groups, not a white-out
    // grey-to-white steps (not black/white) so neighbouring facets read as a coherent pattern
    for (let i = 0; i < 16; i++) {
      const a = (i / 16) * Math.PI * 2;
      add([Math.cos(a) * 6, -2.5 + (i % 3) * 2.2, Math.sin(a) * 6], [1.6, 2.4], [5, 2.2, 3.4, 1.4][i % 4]);
    }
  }
  return scene;
}

export function createStudio(renderer) {
  const scene = studioScene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  const env = pmrem.fromScene(scene, 0.015).texture;   // blurred mips: for gold
  pmrem.dispose();
  const cubeRT = new THREE.WebGLCubeRenderTarget(512, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  new THREE.CubeCamera(0.1, 50, cubeRT).update(renderer, studioScene({ bright: true })); // sharp cube: for the diamond
  return { env, cube: cubeRT.texture };
}

export function goldMaterial(env) {
  return new THREE.MeshPhysicalMaterial({ color: GOLD_21K, metalness: 1, roughness: 0.21, envMap: env, envMapIntensity: 1 });
}

/** Facet planes (local space) of a flat-shaded convex stone: unique (normal, distance) pairs. */
function facetPlanes(geometry) {
  const pos = geometry.attributes.position;
  const idx = geometry.index;
  const planes = [];
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  const tri = idx ? idx.count / 3 : pos.count / 3;
  for (let i = 0; i < tri; i++) {
    const [i0, i1, i2] = idx ? [idx.getX(3 * i), idx.getX(3 * i + 1), idx.getX(3 * i + 2)] : [3 * i, 3 * i + 1, 3 * i + 2];
    a.fromBufferAttribute(pos, i0); b.fromBufferAttribute(pos, i1); c.fromBufferAttribute(pos, i2);
    const n = new THREE.Vector3().subVectors(b, a).cross(new THREE.Vector3().subVectors(c, a));
    if (n.lengthSq() < 1e-12) continue;
    n.normalize();
    const d = n.dot(a);
    if (!planes.some((p) => p.n.dot(n) > 0.9995 && Math.abs(p.d - d) < 1e-3)) planes.push({ n, d });
  }
  return planes.map(({ n, d }) => new THREE.Vector4(n.x, n.y, n.z, d));
}

const MAX_PLANES = 128;

/** Ray-traced diamond for a convex cut: refraction in, up to 6 internal bounces against the real
 *  facet planes (with total internal reflection), Fresnel at every exit, per-channel IOR for fire. */
export function diamondMaterial(cube, geometry) {
  const planes = facetPlanes(geometry);
  while (planes.length < MAX_PLANES) planes.push(new THREE.Vector4(0, 0, 0, 1e6));
  return new THREE.ShaderMaterial({
    uniforms: {
      envCube: { value: cube },
      planes: { value: planes.slice(0, MAX_PLANES) },
      ior: { value: new THREE.Vector3(2.411, 2.417, 2.428) },
      boost: { value: 1.0 },
      localToWorld: { value: new THREE.Matrix3() },
    },
    vertexShader: /* glsl */`
      varying vec3 vPos;
      varying vec3 vCam;
      void main() {
        vPos = position;
        vCam = (inverse(modelMatrix) * vec4(cameraPosition, 1.0)).xyz;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }`,
    fragmentShader: /* glsl */`
      #define MAX_PLANES ${MAX_PLANES}
      uniform samplerCube envCube;
      uniform vec4 planes[MAX_PLANES];
      uniform vec3 ior;
      uniform float boost;
      uniform mat3 localToWorld;
      varying vec3 vPos;
      varying vec3 vCam;

      vec3 toWorld(vec3 d) { return normalize(localToWorld * d); }
      vec3 env(vec3 dLocal) { return textureLod(envCube, toWorld(dLocal), 0.0).rgb; }
      float fresnel(float cosI, float eta) {
        float f0 = (eta - 1.0) / (eta + 1.0); f0 *= f0;
        return f0 + (1.0 - f0) * pow(1.0 - clamp(cosI, 0.0, 1.0), 5.0);
      }

      float trace(vec3 p, vec3 d, vec3 n, float eta, int ch) {
        vec3 dir = refract(d, n, 1.0 / eta);
        float through = 1.0 - fresnel(dot(-d, n), eta);
        float col = 0.0;
        for (int bounce = 0; bounce < 6; bounce++) {
          float tMin = 1e9; vec3 nh = vec3(0.0);
          for (int j = 0; j < MAX_PLANES; j++) {
            vec4 pl = planes[j];
            float nd = dot(pl.xyz, dir);
            if (nd > 1e-4) {
              float t = (pl.w - dot(pl.xyz, p)) / nd;
              if (t > 1e-4 && t < tMin) { tMin = t; nh = pl.xyz; }
            }
          }
          p += dir * tMin;
          vec3 outDir = refract(dir, -nh, eta);
          if (dot(outDir, outDir) < 1e-6) { dir = reflect(dir, -nh); continue; }  // total internal reflection
          float f = fresnel(dot(dir, nh), eta);
          col += through * (1.0 - f) * env(outDir)[ch];
          through *= f;
          dir = reflect(dir, -nh);
        }
        return col + through * env(dir)[ch];
      }

      void main() {
        vec3 n = normalize(cross(dFdx(vPos), dFdy(vPos)));
        vec3 d = normalize(vPos - vCam);
        if (dot(n, d) > 0.0) n = -n;
        float fr = fresnel(dot(-d, n), ior.g);
        vec3 refl = env(reflect(d, n));
        vec3 inside = vec3(trace(vPos, d, n, ior.r, 0), trace(vPos, d, n, ior.g, 1), trace(vPos, d, n, ior.b, 2));
        gl_FragColor = vec4((refl * fr + inside) * boost, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
}

/** Small accent stones (pavé, channel): no inner trace, just a facet-sharp reflection plus a
 *  refracted bounce off an approximate pavilion. Cheap enough for dozens of stones. */
export function meleeMaterial(cube, isPave = false) {
  return new THREE.ShaderMaterial({
    uniforms: { envCube: { value: cube }, leaf: { value: isPave } },
    vertexShader: /* glsl */`
      varying vec3 vWorld;
      void main() {
        vec4 w = modelMatrix * vec4(position, 1.0);
        vWorld = w.xyz;
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: /* glsl */`
      uniform samplerCube envCube;
      uniform bool leaf;
      varying vec3 vWorld;
      void main() {
        vec3 n = normalize(cross(dFdx(vWorld), dFdy(vWorld)));
        vec3 d = normalize(vWorld - cameraPosition);
        if (dot(n, d) > 0.0) n = -n;
        float f0 = 0.172;
        float fr = f0 + (1.0 - f0) * pow(1.0 - clamp(dot(-d, n), 0.0, 1.0), 5.0);
        vec3 inner = reflect(refract(d, n, 1.0 / 2.417), -n);
        vec3 col = textureLod(envCube, reflect(d, n), 0.0).rgb * fr
                 + textureLod(envCube, normalize(inner), 0.0).rgb * (1.0 - fr) * 0.9;
        if (leaf) {
          // In the tight setting the facets pick up the darker metal around them.
          float facing = clamp(dot(-d,n),0.0,1.0);
          col = vec3(.20,.176,.15) + col * vec3(.46,.45,.46) * (.5 + .52 * facing);
        }
        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
}

let loader;
/** Load a model. `getBuffer(url)` (optional) supplies bytes that may already be downloaded. */
export function loadJewel(url, studio, decoderPath, { getBuffer } = {}) {
  if (!loader) loader = new GLTFLoader().setDRACOLoader(new DRACOLoader().setDecoderPath(decoderPath));
  const gold = goldMaterial(studio.env);
  const melee = meleeMaterial(studio.cube);
  const gltfReady = getBuffer
    ? getBuffer(url).then((buf) => loader.parseAsync(buf, url.slice(0, url.lastIndexOf('/') + 1)))
    : loader.loadAsync(url);
  return gltfReady.then((gltf) => {
    const root = gltf.scene;
    root.traverse((o) => {
      if (!o.isMesh) return;
      if (['GoldMirror', 'GoldSatin', 'Platinum'].includes(o.material.name)) {
        const metal = o.material;
        metal.envMap = studio.env;
        metal.envMapIntensity = 1.32;
        if (metal.name === 'Platinum') {
          metal.envMapIntensity = 0.55;
        } else if (metal.name === 'GoldSatin') {
          metal.emissive.setRGB(0.085, 0.035, 0.005);
          // Fine stippling anchored to the leaf, so the texture follows the metal.
          metal.onBeforeCompile = (shader) => {
            const varying = 'varying vec3 vGrain;\n';
            shader.vertexShader = varying + shader.vertexShader.replace(
              '#include <begin_vertex>', '#include <begin_vertex>\n vGrain = position;'
            );
            shader.fragmentShader = varying + shader.fragmentShader.replace(
              '#include <opaque_fragment>', `
                vec3 cell = fract(floor(vGrain * 20.0) * vec3(.1031, .1030, .0973));
                cell += dot(cell, cell.yzx + 33.33);
                float grain = fract((cell.x + cell.y) * cell.z);
                float strength = 1.0 - smoothstep(.05, .22, length(fwidth(vGrain)));
                outgoingLight *= 1.0 + strength * (grain - .5) * 1.22;
                #include <opaque_fragment>`
            );
          };
        } else if (metal.name === 'GoldMirror') {
          // A wraparound warm reflector and narrow flags give the polished
          // shoulder continuous highlight bands, even as the ring rotates.
          metal.onBeforeCompile = (shader) => {
            shader.fragmentShader = shader.fragmentShader.replace(
              '#include <opaque_fragment>', `
                vec3 r = inverseTransformDirection(reflect(-normalize(vViewPosition), normal), viewMatrix);
                float y = dot(r, normalize(vec3(-.34,.92,.19)));
                float key = smoothstep(.1,.76,y);
                float strip = exp(-pow(abs(y-.42)*7.,2.));
                float rim = exp(-pow(abs(y+.64)*9.,2.));
                float flag = 1.-.986*exp(-pow(abs(y-.88)*40.,2.));
                vec3 bounce = vec3(1.,.545,.115)*(.39+.66*key+.19*r.x+.45*rim);
                outgoingLight = (outgoingLight*.69 + bounce + vec3(1.,.69,.23)*strip*.79)*flag;
                #include <opaque_fragment>`
            );
          };
        }
      } else if (o.material.name === 'Enamel') {
        o.material.envMap = studio.env;
        o.material.envMapIntensity = 0.18;
      } else if (o.material.name === 'TealVelvet') {
        o.material = new THREE.ShaderMaterial({
          name: 'TealVelvet',
          uniforms: { grainScale: { value: o.name === 'Velvet_display' ? 3 : 24 } },
          vertexShader: `
            varying vec3 N, P;
            varying float contact;
            void main() {
              N = normalMatrix * normal;
              P = position;
              contact = uv.x;
              gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
            }`,
          fragmentShader: `
            varying vec3 N, P;
            varying float contact;
            uniform float grainScale;
            void main() {
              vec3 n = normalize(N);
              float key = max(0., dot(n, normalize(vec3(-.62,.88,.55))));
              float rim = pow(1.-clamp(n.z,0.,1.), 3.);
              float grain = fract(sin(dot(floor(P*grainScale), vec3(12.98,78.23,37.1)))*43758.5453);
              vec3 cloth = vec3(.021,.067,.064)*(.32+1.32*key);
              cloth += vec3(.054,.091,.089)*rim*(.54+key);
              cloth *= (.89+.22*grain)*(.13+.87*contact);
              gl_FragColor = vec4(cloth,1.);
              #include <tonemapping_fragment>
              #include <colorspace_fragment>
            }`,
        });
      } else if (o.material.name === 'GoldPearl') {
        gold.color.setRGB(1, .82, .41);
        gold.roughness = .155;
        gold.envMapIntensity = 1.28;
        gold.emissive.setRGB(.04, .02, .004);
        // Keep a dark reflection between the two vertical studio lights.
        gold.onBeforeCompile = (shader) => {
          shader.fragmentShader = shader.fragmentShader.replace(
            '#include <opaque_fragment>', `
              vec3 ray = inverseTransformDirection(reflect(-normalize(vViewPosition), normal), viewMatrix);
              float shade = smoothstep(.03,.42,abs(ray.x+.19*ray.y+.18));
              outgoingLight *= .24+.86*shade;
              #include <opaque_fragment>`
          );
        };
        o.material = gold;
      } else if (o.material.name === 'GoldCurb') {
        gold.roughness = 0.235;
        gold.envMapIntensity = 1.22;
        gold.emissive.setRGB(0.085, 0.039, 0.008);
        o.material = gold;
      } else if (o.material.name === 'GoldBands') {
        // A softer reflection and warm fill keep the narrow flutes readable at card size.
        o.material = gold;
        gold.roughness = 0.26;
        gold.envMapIntensity = 1.22;
        gold.emissive.setRGB(0.081, 0.042, 0.012);
      } else if (/^(Recess|Inlay)$/.test(o.material.name)) {
        // Retain the darker metal in the openwork and engraved marks.
        o.material.envMap = studio.env;
      } else if (/melee/i.test(o.material.name)) {
        o.material = o.material.name === 'MeleeLeaf' ? meleeMaterial(studio.cube, true) : melee;
      } else if (/diamond/i.test(o.material.name)) {
        o.material = diamondMaterial(studio.cube, o.geometry);
        o.onBeforeRender = () => o.material.uniforms.localToWorld.value.setFromMatrix4(o.matrixWorld);
      } else {
        // "Gold_<pattern>": gold with an engraved relief drawn in the browser
        const pattern = /^gold_(\w+)/i.exec(o.material.name)?.[1];
        const map = pattern && patternNormalMap(pattern.toLowerCase());
        if (map) {
          o.material = gold.clone();
          o.material.normalMap = map;
          o.material.normalScale = new THREE.Vector2(0.9, 0.9);
        } else {
          o.material = gold;
        }
      }
    });
    // centre and normalise to unit size so every piece frames the same way
    const box = new THREE.Box3().setFromObject(root);
    const size = box.getSize(new THREE.Vector3());
    root.position.sub(box.getCenter(new THREE.Vector3()));
    const pivot = new THREE.Group();
    pivot.add(root);
    pivot.scale.setScalar(2 / Math.max(size.x, size.y, size.z));
    return pivot;
  });
}
