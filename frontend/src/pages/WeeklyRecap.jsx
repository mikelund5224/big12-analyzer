import { useRankings, useWeeklyChanges } from '../hooks/useApi';
import { getTeamColor } from '../utils/teamColors';
import { formatScore } from '../utils/format';
import LoadingSpinner from '../components/LoadingSpinner';
import TeamBadge from '../components/TeamBadge';

export default function WeeklyRecap() {
  const { data: rankings, loading: rankLoading } = useRankings();
  const { data: changesData, loading: changeLoading } = useWeeklyChanges();

  if (rankLoading) return <LoadingSpinner message="Loading recap..." />;

  const moversUp = rankings
    ? [...rankings].filter(t => t.momentum_index > 5).sort((a, b) => b.momentum_index - a.momentum_index).slice(0, 5)
    : [];
  const moversDown = rankings
    ? [...rankings].filter(t => t.momentum_index < -5).sort((a, b) => a.momentum_index - b.momentum_index).slice(0, 5)
    : [];

  const overrated = rankings
    ? rankings.filter(t => t.divergence?.divergence_label === 'overrated').sort((a, b) => b.divergence.divergence - a.divergence.divergence)
    : [];
  const underrated = rankings
    ? rankings.filter(t => t.divergence?.divergence_label === 'underrated').sort((a, b) => a.divergence.divergence - b.divergence.divergence)
    : [];

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-white">Weekly Recap</h2>
        <p className="text-gray-400 text-sm mt-1">Biggest movers, sentiment shifts, and bold predictions</p>
      </div>

      <div className="grid md:grid-cols-2 gap-6 mb-6">
        {/* Trending Up */}
        <div className="bg-surface-800 border border-surface-600 rounded-xl p-5">
          <h3 className="text-sm font-semibold text-emerald-400 uppercase tracking-wider mb-4 flex items-center gap-2">
            <span className="text-lg">&#9650;</span> Trending Up
          </h3>
          {moversUp.length === 0 && <p className="text-gray-500 text-sm">No significant upward trends</p>}
          <div className="space-y-3">
            {moversUp.map((team, i) => (
              <div key={team.team_id} className="flex items-center gap-3 bg-surface-700 rounded-lg p-3">
                <span className="text-emerald-400 font-bold text-lg w-6 text-center">{i + 1}</span>
                <TeamBadge name={team.team_name} />
                <div className="flex-1">
                  <p className="font-semibold text-white">{team.team_name}</p>
                  <p className="text-xs text-gray-400">{team.wins}-{team.losses} | Rank #{team.power_rank}</p>
                </div>
                <div className="text-right">
                  <p className="text-emerald-400 font-bold">+{formatScore(team.momentum_index)}</p>
                  <p className="text-[10px] text-gray-500">momentum</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Trending Down */}
        <div className="bg-surface-800 border border-surface-600 rounded-xl p-5">
          <h3 className="text-sm font-semibold text-red-400 uppercase tracking-wider mb-4 flex items-center gap-2">
            <span className="text-lg">&#9660;</span> Trending Down
          </h3>
          {moversDown.length === 0 && <p className="text-gray-500 text-sm">No significant downward trends</p>}
          <div className="space-y-3">
            {moversDown.map((team, i) => (
              <div key={team.team_id} className="flex items-center gap-3 bg-surface-700 rounded-lg p-3">
                <span className="text-red-400 font-bold text-lg w-6 text-center">{i + 1}</span>
                <TeamBadge name={team.team_name} />
                <div className="flex-1">
                  <p className="font-semibold text-white">{team.team_name}</p>
                  <p className="text-xs text-gray-400">{team.wins}-{team.losses} | Rank #{team.power_rank}</p>
                </div>
                <div className="text-right">
                  <p className="text-red-400 font-bold">{formatScore(team.momentum_index)}</p>
                  <p className="text-[10px] text-gray-500">momentum</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Bold Predictions */}
      <div className="bg-surface-800 border border-surface-600 rounded-xl p-5 mb-6">
        <h3 className="text-sm font-semibold text-yellow-400 uppercase tracking-wider mb-4">Bold Predictions</h3>
        <p className="text-gray-400 text-xs mb-4">Based on sentiment-stat divergence analysis</p>
        <div className="space-y-4">
          {underrated.slice(0, 3).map(team => (
            <div key={team.team_id} className="bg-surface-700 rounded-lg p-4 border-l-4 border-emerald-500">
              <div className="flex items-center gap-2 mb-1">
                <TeamBadge name={team.team_name} size="sm" />
                <span className="font-semibold text-white">{team.team_name}</span>
                <span className="text-xs px-2 py-0.5 bg-emerald-500/20 text-emerald-400 rounded-full">UNDERRATED</span>
              </div>
              <p className="text-sm text-gray-300">
                Statistical performance ({formatScore(team.stat_score)}) outpaces perception
                ({formatScore(team.divergence?.perception_score)}). Watch for this team to rise.
              </p>
            </div>
          ))}
          {overrated.slice(0, 3).map(team => (
            <div key={team.team_id} className="bg-surface-700 rounded-lg p-4 border-l-4 border-red-500">
              <div className="flex items-center gap-2 mb-1">
                <TeamBadge name={team.team_name} size="sm" />
                <span className="font-semibold text-white">{team.team_name}</span>
                <span className="text-xs px-2 py-0.5 bg-red-500/20 text-red-400 rounded-full">OVERRATED</span>
              </div>
              <p className="text-sm text-gray-300">
                Perception ({formatScore(team.divergence?.perception_score)}) is running ahead
                of stats ({formatScore(team.stat_score)}). Could be due for a correction.
              </p>
            </div>
          ))}
          {overrated.length === 0 && underrated.length === 0 && (
            <p className="text-gray-500 text-sm">No significant divergences detected this week.</p>
          )}
        </div>
      </div>

      {/* Top Sentiment Shifts */}
      <div className="bg-surface-800 border border-surface-600 rounded-xl p-5">
        <h3 className="text-sm font-semibold text-blue-400 uppercase tracking-wider mb-4">Top Sentiment Shifts</h3>
        <div className="grid md:grid-cols-3 gap-3">
          {rankings?.sort((a, b) => Math.abs(b.momentum_index) - Math.abs(a.momentum_index)).slice(0, 6).map(team => {
            const isPositive = team.momentum_index > 0;
            return (
              <div key={team.team_id} className="bg-surface-700 rounded-lg p-3 flex items-center gap-3">
                <TeamBadge name={team.team_name} size="sm" />
                <div className="flex-1">
                  <p className="text-sm font-medium text-white">{team.team_name}</p>
                  <p className="text-xs text-gray-400">Fan: {formatScore(team.fan_sentiment_score)}</p>
                </div>
                <span className={`text-sm font-bold ${isPositive ? 'text-emerald-400' : 'text-red-400'}`}>
                  {isPositive ? '+' : ''}{formatScore(team.momentum_index)}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
