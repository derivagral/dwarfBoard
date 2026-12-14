import { useEffect, useState } from 'react';

import './styles.css';
import { read, standings, utcDate, type Index } from './archive';
import { LeaderboardPlayer, LeaderboardVariantKey, Milestone } from './types';

const milestones: Milestone[] = [18, 30, 36, 75, 100, 125, 200];
const variants: Array<{ key: LeaderboardVariantKey; label: string }> = [
  { key: 'regular', label: 'Regular' },
  { key: 'hardcore', label: 'Hardcore' },
  { key: 'ssf', label: 'SSF' },
];

function hasCleared(playerRupture: number, milestone: Milestone): boolean {
  return playerRupture >= milestone;
}

/** Return dungeon entries sorted by first-observed timestamp (earliest first). */
function sortedDungeons(player: LeaderboardPlayer): Array<[string, number]> {
  return Object.entries(player.dungeons).sort((a, b) => {
    const tsA = player.dungeonFirstSeen[a[0]] ?? '';
    const tsB = player.dungeonFirstSeen[b[0]] ?? '';
    if (tsA !== tsB) return tsA < tsB ? -1 : 1;
    return a[0].localeCompare(b[0]);
  });
}

function displayName(value?: string): string {
  if (!value) return '—';
  return value.replace(/([a-z0-9])([A-Z])/g, '$1 $2')
    .replace(/([A-Z]+)([A-Z][a-z])/g, '$1 $2')
    .split(/[\s_-]+/).filter(Boolean)
    .map((word, i) => {
      if (i && /^(a|an|and|of|the|to|in|for)$/i.test(word)) return word.toLowerCase();
      return word.charAt(0).toUpperCase() + word.slice(1);
    }).join(' ');
}

function buildTooltipText(player: LeaderboardPlayer): string {
  const lines = ['Dungeon clears (by first observation):'];
  for (const [name, count] of sortedDungeons(player)) {
    lines.push(`- ${displayName(name)}: ${count}`);
  }
  lines.push('', 'Rupture milestones:');
  for (const m of milestones) lines.push(`- r${m}: ${hasCleared(player.ruptureLevel, m) ? 'cleared' : 'pending'}`);
  return lines.join('\n');
}

/** Title-case a normalized stance value (e.g. "sword" → "Sword"). */
function stanceDisplayName(stance: string): string {
  if (!stance || stance === 'unknown') return 'Unknown';
  return stance.charAt(0).toUpperCase() + stance.slice(1);
}

export default function App() {
  const [index, setIndex] = useState<Index>({});
  const [variant, setVariant] = useState('ssf');
  const [stamp, setStamp] = useState('');
  const [query, setQuery] = useState('');
  const [players, setPlayers] = useState<LeaderboardPlayer[] | null>(null);
  const [error, setError] = useState('');
  const [openClearsKey, setOpenClearsKey] = useState<string | null>(null);
  const selected = Object.keys(index)[0];
  const boards = index[selected] ?? {};
  const league = boards[variant] ? variant : Object.keys(boards)[0];
  const dates = boards[league] ?? [];
  const at = stamp || dates[dates.length - 1];

  useEffect(() => {
    read<Index>('leaderboard.json').then(setIndex).catch(() => setError('Could not load season index.'));
  }, []);

  useEffect(() => {
    if (!at) return;
    let active = true;
    setPlayers(null);
    setError('');
    standings(selected, league, at).then(rows => {
      if (active) setPlayers(rows);
    }).catch(() => { if (active) setError('This snapshot could not be loaded.'); });
    return () => { active = false; };
  }, [selected, league, at]);

  const needle = query.trim().toLowerCase();
  const results = (players ?? []).map((player, i) => ({ player, rank: i + 1 }))
    .filter(({ player: p }) => !needle || [p.account, p.character, p.stance, p.zone, p.subclass, p.primary, p.secondary]
      .some(value => value && (value.toLowerCase().includes(needle) || displayName(value).toLowerCase().includes(needle))));

  return (
    <main className="page">
      <header className="header">
        <p className="eyebrow">DWARVEN REALMS / CURRENT SEASON</p>
        <h1>dwarfBoard</h1>
        {dates.length > 0 && <p className="subtle">Partial coverage from {utcDate(dates[0])} · {dates.length} scans</p>}
        <div className="controls">
          <label>Snapshot<select value={at ?? ''} onChange={e => setStamp(e.target.value)}>
            {[...dates].reverse().map((d, i) => (
              <option key={d} value={d}>{utcDate(d)} · Scan {dates.length - i}</option>
            ))}
          </select></label>
          <label>Search<input type="search" placeholder="Player, zone, stance, subclass or sigil" value={query}
            onChange={e => setQuery(e.target.value)} /></label>
        </div>
      </header>
      <section className="variantTabs" aria-label="Leaderboard type">
        {variants.filter(v => boards[v.key]).map(({ key, label }) => (
          <button key={key} className={`variantTab ${league === key ? 'active' : ''}`}
            aria-pressed={league === key} onClick={() => { setVariant(key); setStamp(''); }}>
            {label}
          </button>
        ))}
      </section>
      <p className="subtle" role="status">{error || (players
        ? `${results.length} of ${players.length} ranked players · Green dots indicate online at capture · Clears ordered by first observation`
        : 'Loading archive…')}</p>
      <p className="subtle">Estimated online time through this snapshot counts half an interval when status changes.
        Missing samples and gaps over 45 minutes are excluded. A dash means insufficient data.</p>
      <section className="scroll">
        <table className="leaderboard">
          <thead>
            <tr>
              <th>#</th>
              <th>Account</th>
              <th>Character</th>
              <th>Stance</th>
              <th>Zone</th>
              <th>Level</th>
              <th>Build</th>
              <th>Rupture</th>

              <th>Est. online</th>
              <th>Clears</th>
            </tr>
          </thead>
          <tbody>
            {results.map(({ player, rank }) => {
              const rowKey = player.id!;
              const dungeonEntries = sortedDungeons(player);
              return (
                <tr key={rowKey}>
                  <td>{rank}</td>
                  <td>
                    {player.account}
                  </td>
                  <td>
                    {player.character}
                    {player.isOnline && <span className="online-dot" title="Online at capture" />}
                  </td>
                  <td>{stanceDisplayName(player.stance)}</td>
                  <td>{displayName(player.zone)}</td>
                  <td>{player.buildScore}</td>
                  <td>
                    <strong>{displayName(player.subclass)}</strong>
                    {[player.primary, player.secondary].map((value, i) => value &&
                      <div key={i} className="subtle">{i ? 'Secondary' : 'Primary'} · {displayName(value)}</div>)}
                  </td>
                  <td>{player.ruptureLevel}</td>
                  <td>{player.seenMinutesEstimate < 0 ? '—' :
                    player.seenMinutesEstimate > 0 && player.seenMinutesEstimate < 1 ? '<1m' :
                    Math.round(player.seenMinutesEstimate).toLocaleString() + 'm'}</td>
                  <td>
                    <button
                      className="badge"
                      type="button"
                      onClick={() => setOpenClearsKey(openClearsKey === rowKey ? null : rowKey)}
                      title={buildTooltipText(player)}
                    >
                      {dungeonEntries.length} dungeon{dungeonEntries.length !== 1 ? 's' : ''}
                    </button>
                    {openClearsKey === rowKey && (
                      <div className="inlineTooltip">
                        <strong>Dungeon clears (first observation order)</strong>
                        <ul>
                          {dungeonEntries.map(([name, count]) => (
                            <li key={name}>
                              <span>{displayName(name)}:</span> {count} <small>{utcDate(player.dungeonFirstSeen[name])}</small>
                            </li>
                          ))}
                        </ul>
                        {dungeonEntries.length === 0 && <p className="subtle">No dungeon clears recorded</p>}
                      </div>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>
    </main>
  );
}
