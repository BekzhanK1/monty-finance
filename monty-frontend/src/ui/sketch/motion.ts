import { seededRandom } from './geometry';

/** none: a still drawing; draw: the pencil draws it once on mount; boil: the lines keep trembling. */
export type SketchMotion = 'none' | 'draw' | 'boil';

/** A stable seed from text, so each category or tile keeps its own wobble. */
export function seedOf(text: string): number {
  let h = 7;
  for (let i = 0; i < text.length; i++) h = (h * 31 + text.charCodeAt(i)) | 0;
  return Math.abs(h);
}

/**
 * Seeds for each frame (three for a boil, else one) and each pass within it.
 * Passes differ a lot so two outlines never sit on top of each other.
 */
export function frameSeeds(seed: number, motion: SketchMotion, passes: number): number[][] {
  const frames = motion === 'boil' ? 3 : 1;
  const rand = seededRandom(seed);
  return Array.from({ length: frames }, () => Array.from({ length: passes }, () => Math.floor(rand() * 1e6)));
}
