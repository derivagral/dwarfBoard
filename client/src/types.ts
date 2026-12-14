export type Milestone = 18 | 30 | 36 | 75 | 100 | 125 | 200;

export type LeaderboardVariantKey = 'regular' | 'hardcore' | 'ssf';

export interface SkillMods {
  goblet?: string;
  weapon?: string;
  horn?: string;
  belt?: string;
  trinket?: string;
}

export interface Equipment {
  amulet?: string;
  bracer?: string;
  helmet?: string;
  relic?: string;
  boots?: string;
  rings1?: string;
  rings2?: string;
}

export interface LeaderboardPlayer {
  id?: string;
  subclass?: string;
  primary?: string;
  secondary?: string;
  account: string;
  character: string;
  className: string;
  stance: string;
  buildScore: number;
  ruptureLevel: number;
  seenMinutesEstimate: number;
  seenTimePerRupture: number;
  dungeons: Record<string, number>;
  dungeonFirstSeen: Record<string, string>;
  isOnline?: boolean;
  zone?: string;
  lastSeenAt?: string;
  variantHistory?: string[];
  skillName?: string;
  skillModifierCount?: number;
  skillMods?: SkillMods;
  equipment?: Equipment;
}

export interface LeaderboardPayload {
  seasonId?: string;
  generatedAt?: string;
  variants: Record<LeaderboardVariantKey, LeaderboardPlayer[]>;
}
