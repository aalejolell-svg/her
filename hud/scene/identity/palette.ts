/**
 * Paleta Stark confirmada (24/11/2026). Única fuente de color del HUD.
 * El violeta es solo acento especial (espera de confirmación); el ámbar y el
 * rojo se reservan para alertas reales.
 */
export const PALETTE = {
  spaceBlack: '#05080D',
  deepBlue: '#0B1726',
  electricBlue: '#087BFF',
  cyan: '#00CFFF',
  iceWhite: '#BDEFFF',
  violetAccent: '#8A5CFF',
  alertAmber: '#FFB547',
  alertRed: '#FF4D5E',
} as const;

export type PaletteKey = keyof typeof PALETTE;

/** Color hex → [r, g, b] lineales 0..1 (para sombreadores). */
export function hexToLinear(hex: string): [number, number, number] {
  const n = Number.parseInt(hex.replace('#', ''), 16);
  const srgb = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((c) => c / 255);
  return srgb.map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)) as [number, number, number];
}
