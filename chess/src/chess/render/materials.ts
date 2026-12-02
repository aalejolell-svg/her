/**
 * Sombreadores holográficos del ajedrez (GLSL para WebGLRenderer).
 * Todo es luz: borde de Fresnel, líneas de barrido, banda de escaneo y
 * disolución por ruido para las capturas.
 */
import * as THREE from 'three';
import { PALETTE } from '@jarvis/hud-scene';

export const C = {
  space: new THREE.Color(PALETTE.spaceBlack),
  deep: new THREE.Color(PALETTE.deepBlue),
  blue: new THREE.Color(PALETTE.electricBlue),
  cyan: new THREE.Color(PALETTE.cyan),
  ice: new THREE.Color(PALETTE.iceWhite),
  red: new THREE.Color(PALETTE.alertRed),
  violet: new THREE.Color(PALETTE.violetAccent),
};

const NOISE = /* glsl */ `
float hash(vec3 p){ p = fract(p*0.3183099+.1); p *= 17.0; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float noise(vec3 x){
  vec3 i = floor(x); vec3 f = fract(x); f = f*f*(3.0-2.0*f);
  return mix(mix(mix(hash(i+vec3(0,0,0)),hash(i+vec3(1,0,0)),f.x), mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x), mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z);
}`;

export interface PieceUniforms {
  [k: string]: THREE.IUniform;
  uTime: { value: number };
  uRim: { value: THREE.Color };
  uFill: { value: THREE.Color };
  uFillStrength: { value: number };
  uOpacity: { value: number };
  uDissolve: { value: number };
  uHighlight: { value: number };
  uSeed: { value: number };
}

export function pieceMaterial(side: 'user' | 'jarvis'): THREE.ShaderMaterial {
  const user = side === 'user';
  const uniforms: PieceUniforms = {
    uTime: { value: 0 },
    uRim: { value: (user ? C.ice : C.cyan).clone() },
    uFill: { value: (user ? new THREE.Color('#3d8fe0') : new THREE.Color('#0a3a8a')).clone() },
    uFillStrength: { value: user ? 0.38 : 0.5 },
    uOpacity: { value: 1 },
    uDissolve: { value: 0 },
    uHighlight: { value: 0 },
    uSeed: { value: Math.random() * 10 },
  };
  return new THREE.ShaderMaterial({
    uniforms,
    transparent: true,
    depthWrite: true,
    side: THREE.FrontSide,
    vertexShader: /* glsl */ `
      varying vec3 vN; varying vec3 vV; varying vec3 vW; varying float vY;
      void main(){
        vec4 w = modelMatrix * vec4(position,1.0);
        vW = w.xyz; vY = position.y;
        vN = normalize(mat3(modelMatrix) * normal);
        vV = normalize(cameraPosition - w.xyz);
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: /* glsl */ `
      uniform float uTime, uFillStrength, uOpacity, uDissolve, uHighlight, uSeed;
      uniform vec3 uRim, uFill;
      varying vec3 vN; varying vec3 vV; varying vec3 vW; varying float vY;
      ${NOISE}
      void main(){
        float n = noise(vW*9.0 + uSeed);
        if (uDissolve > 0.0 && n < uDissolve) discard;
        float edge = uDissolve > 0.0 ? smoothstep(uDissolve+0.12, uDissolve, n) : 0.0;
        float fres = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), 2.4);
        float scan = smoothstep(0.55, 1.0, sin(vW.y*140.0 - uTime*3.0)) * 0.18;
        float band = exp(-pow((fract(vY*0.55 - uTime*0.22 + uSeed) - 0.5)*9.0, 2.0));
        float top = smoothstep(0.0, 1.2, vY);
        float flick = 0.94 + 0.06*sin(uTime*23.0 + uSeed*7.0);
        vec3 col = uFill * uFillStrength * (0.55 + 0.45*top);
        col += uRim * (fres*(uFillStrength < 0.45 ? 1.0 : 1.35) + scan + band*0.22);
        col += uRim * uHighlight * (0.35 + 0.65*fres);
        col += vec3(0.75,0.95,1.0) * edge * 2.2;
        float a = clamp(0.62 + fres*0.38 + edge, 0.0, 1.0) * uOpacity;
        gl_FragColor = vec4(col*flick, a);
      }`,
  });
}

export function edgeMaterial(side: 'user' | 'jarvis'): THREE.LineBasicMaterial {
  return new THREE.LineBasicMaterial({
    color: side === 'user' ? C.ice : C.cyan,
    transparent: true,
    opacity: side === 'user' ? 0.5 : 0.42,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
}

/**
 * Tablero: un único plano con la cuadrícula, casillas de vidrio, corchetes de esquina
 * y marcas por casilla leídas de una textura 8×8 (selección, destinos, jaque…).
 */
export function boardMaterial(marks: THREE.DataTexture): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: {
      uTime: { value: 0 },
      uMarks: { value: marks },
      uScan: { value: -1 },
      uThinking: { value: 0 },
      uReveal: { value: 1 },
      uLight: { value: new THREE.Color('#0b4fbf') },
      uDark: { value: C.deep.clone() },
      uLine: { value: C.cyan.clone() },
      uIce: { value: C.ice.clone() },
      uRed: { value: C.red.clone() },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
    fragmentShader: /* glsl */ `
      uniform float uTime, uScan, uThinking, uReveal;
      uniform sampler2D uMarks;
      uniform vec3 uLight, uDark, uLine, uIce, uRed;
      varying vec2 vUv;
      ${NOISE}
      void main(){
        vec2 g = vUv*8.0;
        vec2 cell = floor(g);
        vec2 f = fract(g);
        // Aparición: las casillas se encienden en onda desde el centro.
        float dist = length(cell - 3.5) / 5.0;
        float on = smoothstep(dist, dist + 0.25, uReveal * 1.3);
        if (on <= 0.001) discard;
        float light = mod(cell.x + cell.y, 2.0);
        vec3 base = mix(uDark*1.1, uLight*0.26, light);
        float shimmer = noise(vec3(cell*3.1, uTime*0.4)) * 0.1;
        // Aristas de cada casilla y corchetes en las esquinas.
        vec2 d = min(f, 1.0 - f);
        float edge = 1.0 - smoothstep(0.0, 0.025, min(d.x, d.y));
        vec2 c = step(d, vec2(0.16));
        float bracket = (1.0 - smoothstep(0.035, 0.05, min(d.x, d.y))) * c.x * c.y;
        vec4 m = texture2D(uMarks, (cell + 0.5) / 8.0);
        vec3 col = base * (0.85 + shimmer);
        float alpha = mix(0.5, 0.58, light);
        col += uLine * edge * 0.16 + uLine * bracket * 0.3;
        // R: 0.5 última jugada, 1.0 seleccionada.
        float last = step(0.25, m.r) * (1.0 - step(0.75, m.r));
        float sel = step(0.75, m.r);
        col += uLine * last * 0.32;
        col += uLine * sel * (0.28 + 0.1*sin(uTime*5.0)) + uIce * sel * (bracket * 1.4 + edge * 0.8);
        // G: destino legal (punto) ; B: captura (anillo) 1.0 / hover 0.5.
        float r = length(f - 0.5);
        float dot_ = (1.0 - smoothstep(0.1, 0.125, r)) * m.g;
        float ring = smoothstep(0.36, 0.38, r) * (1.0 - smoothstep(0.43, 0.45, r)) * step(0.75, m.b);
        float hover = step(0.25, m.b) * (1.0 - step(0.75, m.b));
        col += uIce * (dot_ * (1.0 + 0.3*sin(uTime*4.0)) + ring * 1.3);
        col += uLine * hover * (0.35 + bracket * 1.4);
        // A: jaque 1.0 (rojo de alerta real) ; pista 0.5.
        float check = step(0.75, m.a);
        float hint = step(0.25, m.a) * (1.0 - step(0.75, m.a));
        float pulse = 0.6 + 0.4*sin(uTime*6.0);
        col = mix(col, uRed * (0.9 + 0.8*(1.0 - r*1.6)) * pulse, check * 0.85);
        col += uIce * hint * (0.45 + 0.35*sin(uTime*3.0));
        // Barrido de escaneo mientras Jarvis piensa.
        float sweep = exp(-pow((vUv.y - uScan) * 22.0, 2.0)) * uThinking;
        col += uLine * sweep * 0.9;
        col += uLine * uThinking * 0.06 * step(0.92, noise(vec3(cell*7.0, floor(uTime*8.0))));
        alpha = clamp(alpha + edge*0.3 + bracket*0.3 + sel*0.3 + check*0.4 + sweep*0.4, 0.0, 1.0);
        gl_FragColor = vec4(col * on, alpha * on);
      }`,
  });
}

/** Partículas aditivas con tamaño por vértice y desvanecido suave. */
export function pointsMaterial(opts: { size?: number; twinkle?: boolean } = {}): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: { uTime: { value: 0 }, uSize: { value: opts.size ?? 1 }, uPixelRatio: { value: 1 }, uTwinkle: { value: opts.twinkle ? 1 : 0 } },
    vertexShader: /* glsl */ `
      attribute float aSize; attribute vec3 aColor; attribute float aAlpha;
      uniform float uTime, uSize, uPixelRatio, uTwinkle;
      varying vec3 vC; varying float vA;
      void main(){
        vec4 mv = modelViewMatrix * vec4(position,1.0);
        float tw = mix(1.0, 0.55 + 0.45*sin(uTime*1.7 + position.x*13.0 + position.z*7.0), uTwinkle);
        vC = aColor; vA = aAlpha * tw;
        gl_PointSize = aSize * uSize * uPixelRatio * (90.0 / -mv.z);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vC; varying float vA;
      void main(){
        vec2 p = gl_PointCoord - 0.5;
        float d = length(p);
        float a = smoothstep(0.5, 0.0, d);
        a = a*a * vA;
        if (a < 0.003) discard;
        gl_FragColor = vec4(vC * a, a);
      }`,
  });
}

/** Anillos del proyector: marcas de graduación que giran. */
export function ringMaterial(color: THREE.Color, ticks: number, opacity: number): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    uniforms: { uTime: { value: 0 }, uColor: { value: color }, uTicks: { value: ticks }, uOpacity: { value: opacity }, uSpeed: { value: 0.05 } },
    vertexShader: /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
    fragmentShader: /* glsl */ `
      uniform float uTime, uTicks, uOpacity, uSpeed; uniform vec3 uColor; varying vec2 vUv;
      void main(){
        float a = fract(vUv.x + uTime*uSpeed);
        float t = step(0.62, fract(a*uTicks));
        float major = step(0.9, fract(a*uTicks/5.0));
        float gap = step(0.08, fract(a*3.0));
        float v = (t*0.6 + major*0.9) * gap;
        float soft = sin(vUv.y*3.14159);
        gl_FragColor = vec4(uColor * v * soft * uOpacity, v * soft * uOpacity);
      }`,
  });
}

/** Haz de luz del proyector (cilindro abierto con degradé vertical). */
export function beamMaterial(): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    uniforms: { uTime: { value: 0 }, uColor: { value: C.blue.clone() }, uStrength: { value: 0.16 } },
    vertexShader: /* glsl */ `varying vec2 vUv; varying vec3 vN; varying vec3 vV;
      void main(){ vUv = uv; vec4 w = modelMatrix*vec4(position,1.0); vN = normalize(mat3(modelMatrix)*normal); vV = normalize(cameraPosition - w.xyz); gl_Position = projectionMatrix*viewMatrix*w; }`,
    fragmentShader: /* glsl */ `
      uniform float uTime, uStrength; uniform vec3 uColor; varying vec2 vUv; varying vec3 vN; varying vec3 vV;
      void main(){
        float side = 1.0 - abs(dot(normalize(vN), normalize(vV)));
        float grad = pow(vUv.y, 1.6);
        float streak = 0.7 + 0.3*sin(vUv.x*80.0 + uTime*0.6);
        float a = grad * side * streak * uStrength;
        gl_FragColor = vec4(uColor * a, a);
      }`,
  });
}

/** Composición final: el alfa sale de la luz (fondo transparente sobre el HUD). */
export const LUMA_ALPHA_SHADER = {
  uniforms: { tDiffuse: { value: null as THREE.Texture | null } },
  vertexShader: /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse; varying vec2 vUv;
    void main(){
      vec4 c = texture2D(tDiffuse, vUv);
      float l = max(c.r, max(c.g, c.b));
      gl_FragColor = vec4(c.rgb, clamp(max(c.a, l*1.15), 0.0, 1.0));
    }`,
};
