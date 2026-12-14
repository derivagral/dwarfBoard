import { normalizeRows } from './normalize';
import type { LeaderboardPlayer } from './types';

export type Index = Record<string, Record<string, string[]>>;
type Frame = { stamp: string; order?: string[]; changed: LeaderboardPlayer[] };

declare global {
  interface Window { dwarfBoardFiles?: Record<string, unknown> }
}

export async function read<T>(path: string): Promise<T> {
  if (window.dwarfBoardFiles) {
    if (!Object.hasOwnProperty.call(window.dwarfBoardFiles, path)) throw Error(path);
    return window.dwarfBoardFiles[path] as T;
  }
  const response = await fetch('./' + path, { cache: 'no-cache' });
  if (!response.ok) throw Error(path);
  return response.json();
}

export async function standings(season: string, league: string, at: string) {
  const frames = await read<Frame[]>(`boards/${season}-${league}-${at.slice(0,8)}.json`);
  const players = new Map<string, LeaderboardPlayer>();
  let order: string[] = [];
  for (const frame of frames) {
    for (const row of frame.changed) players.set(row.id!, row);
    order = frame.order ?? order;
    if (frame.stamp === at) {
      const rows = order.map(id => players.get(id));
      if (rows.includes(undefined)) throw Error('Incomplete snapshot');
      return normalizeRows(rows);
    }
  }
  throw Error('Missing snapshot');
}

export function utcDate(stamp?: string) {
  return stamp ? stamp.slice(0, 8).replace(/^(....)(..)(..)$/, '$1-$2-$3') : '—';
}
