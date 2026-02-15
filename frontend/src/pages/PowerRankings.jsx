import { useState, useMemo } from 'react';
import { Link } from 'react-router-dom';
import { useRankings } from '../hooks/useApi';
import { getTeamColor } from '../utils/teamColors';
import { formatScore, formatRankChange } from '../utils/format';
import LoadingSpinner from '../components/LoadingSpinner';
import TeamBadge from '../components/TeamBadge';

const SORT_KEYS = [
  { key: 'power_rank', label: 'Rank' },
  { key: 'composite_score', label: 'Composite' },
  { key: 'stat_score', label: 'Stats' },
  { key: 'fan_sentiment_score', label: 'Fan Sent.' },
  { key: 'national_sentiment_score', label: 'Natl Sent.' },
  { key: 'momentum_index', label: 'Momentum' },
];

export default function PowerRankings() {
  const { data: rankings, loading, error } = useRankings();
  const [sortKey, setSortKey] = useState('power_rank');
  const [sortAsc, setSortAsc] = useState(true);

  const sorted = useMemo(() => {
    if (!rankings) return [];
    const copy = [...rankings];
    copy.sort((a, b) => {
      const aVal = a[sortKey] ?? 0;
      const bVal = b[sortKey] ?? 0;
      if (sortKey === 'power_rank') return sortAsc ? aVal - bVal : bVal - aVal;
      return sortAsc ? bVal - aVal : aVal - bVal;
    });
    return copy;
  }, [rankings, sortKey, sortAsc]);

  function handleSort(key) {
    if (key === sortKey) {
      setSortAsc(!sortAsc);
    } else {
      setSortKey(key);
      setSortAsc(key === 'power_rank');
    }
  }

  if (loading) return <LoadingSpinner message="Computing power rankings..." />;
  if (error) return <div className="text-red-400 text-center py-10">Error: {error}</div>;

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-white">Power Rankings</h2>
        <p className="text-gray-400 text-sm mt-1">
          Composite score: 60% on-field stats + 20% fan sentiment + 20% national sentiment
        </p>
      </div>

      {/* Desktop table */}
      <div className="hidden md:block bg-surface-800 border border-surface-600 rounded-xl overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="border-b border-surface-600">
              {SORT_KEYS.map(({ key, label }) => (
                <th
                  key={key}
                  onClick={() => handleSort(key)}
                  className="px-4 py-3 text-left text-xs font-semibold text-gray-400 uppercase tracking-wider cursor-pointer hover:text-white transition-colors"
                >
                  {label}
                  {sortKey === key && (
                    <span className="ml-1 text-blue-400">{sortAsc ? (key === 'power_rank' ? '▲' : '▼') : (key === 'power_rank' ? '▼' : '▲')}</span>
                  )}
                </th>
              ))}
              <th className="px-4 py-3 text-left text-xs font-semibold text-gray-400 uppercase tracking-wider">
                Record
              </th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-gray-400 uppercase tracking-wider">
                W/W Change
              </th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((team, i) => {
              const color = getTeamColor(team.team_name);
              const change = formatRankChange(team.rank_change);
              return (
                <tr
                  key={team.team_id}
                  className="border-b border-surface-700/50 hover:bg-surface-700/30 transition-colors"
                >
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-3">
                      <span className="text-lg font-bold text-gray-500 w-6 text-right">
                        {team.power_rank}
                      </span>
                      <TeamBadge name={team.team_name} />
                      <Link
                        to={`/team/${team.team_id}`}
                        className="font-semibold text-white hover:underline"
                        style={{ color }}
                      >
                        {team.team_name}
                      </Link>
                    </div>
                  </td>
                  <td className="px-4 py-3 font-bold text-white">{formatScore(team.composite_score)}</td>
                  <td className="px-4 py-3 text-gray-300">{formatScore(team.stat_score)}</td>
                  <td className="px-4 py-3 text-gray-300">{formatScore(team.fan_sentiment_score)}</td>
                  <td className="px-4 py-3 text-gray-300">{formatScore(team.national_sentiment_score)}</td>
                  <td className="px-4 py-3">
                    <span className={team.momentum_index > 10 ? 'text-emerald-400' : team.momentum_index < -10 ? 'text-red-400' : 'text-gray-400'}>
                      {formatScore(team.momentum_index)}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-medium text-gray-300">
                    {team.wins}-{team.losses}
                  </td>
                  <td className="px-4 py-3">
                    {change ? (
                      <span className={`font-medium ${change.class}`}>
                        {change.arrow} {Math.abs(team.rank_change)}
                      </span>
                    ) : (
                      <span className="text-gray-500">—</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Mobile cards */}
      <div className="md:hidden space-y-3">
        {sorted.map(team => {
          const color = getTeamColor(team.team_name);
          const change = formatRankChange(team.rank_change);
          return (
            <Link
              key={team.team_id}
              to={`/team/${team.team_id}`}
              className="block bg-surface-800 border border-surface-600 rounded-xl p-4 transition-card"
            >
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-3">
                  <span className="text-xl font-bold text-gray-500">#{team.power_rank}</span>
                  <TeamBadge name={team.team_name} />
                  <div>
                    <p className="font-bold" style={{ color }}>{team.team_name}</p>
                    <p className="text-xs text-gray-400">{team.wins}-{team.losses}</p>
                  </div>
                </div>
                <div className="text-right">
                  <p className="text-lg font-bold text-white">{formatScore(team.composite_score)}</p>
                  {change && <p className={`text-xs font-medium ${change.class}`}>{change.arrow} {Math.abs(team.rank_change)}</p>}
                </div>
              </div>
              <div className="grid grid-cols-4 gap-2 text-center">
                <div>
                  <p className="text-[10px] text-gray-500 uppercase">Stats</p>
                  <p className="text-sm font-semibold text-gray-300">{formatScore(team.stat_score)}</p>
                </div>
                <div>
                  <p className="text-[10px] text-gray-500 uppercase">Fan</p>
                  <p className="text-sm font-semibold text-gray-300">{formatScore(team.fan_sentiment_score)}</p>
                </div>
                <div>
                  <p className="text-[10px] text-gray-500 uppercase">National</p>
                  <p className="text-sm font-semibold text-gray-300">{formatScore(team.national_sentiment_score)}</p>
                </div>
                <div>
                  <p className="text-[10px] text-gray-500 uppercase">Momentum</p>
                  <p className={`text-sm font-semibold ${team.momentum_index > 10 ? 'text-emerald-400' : team.momentum_index < -10 ? 'text-red-400' : 'text-gray-400'}`}>
                    {formatScore(team.momentum_index)}
                  </p>
                </div>
              </div>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
