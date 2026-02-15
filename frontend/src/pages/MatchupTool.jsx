import { useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { useTeams, useMatchup } from '../hooks/useApi';
import { getTeamColor } from '../utils/teamColors';
import { formatScore } from '../utils/format';
import LoadingSpinner from '../components/LoadingSpinner';
import TeamBadge from '../components/TeamBadge';

export default function MatchupTool() {
  const { data: teams } = useTeams();
  const [team1Id, setTeam1Id] = useState('');
  const [team2Id, setTeam2Id] = useState('');
  const { data: matchup, loading } = useMatchup(team1Id, team2Id);

  const selectClass = "bg-surface-700 border border-surface-600 rounded-lg px-4 py-2.5 text-white focus:outline-none focus:ring-2 focus:ring-blue-500 w-full";

  const t1 = matchup?.[`team_${team1Id}`];
  const t2 = matchup?.[`team_${team2Id}`];
  const edge = matchup?.edge;

  const comparisonMetrics = t1 && t2 ? [
    { label: 'Composite Score', t1: t1.composite_score, t2: t2.composite_score },
    { label: 'Stat Score', t1: t1.stat_score, t2: t2.stat_score },
    { label: 'Fan Sentiment', t1: t1.fan_sentiment_score, t2: t2.fan_sentiment_score },
    { label: 'Natl Sentiment', t1: t1.national_sentiment_score, t2: t2.national_sentiment_score },
    { label: 'Momentum', t1: Math.max(0, t1.momentum_index + 50), t2: Math.max(0, t2.momentum_index + 50) },
  ] : [];

  const barData = comparisonMetrics.map(m => ({
    metric: m.label,
    team1: m.t1,
    team2: m.t2,
  }));

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-white">Matchup Comparison</h2>
        <p className="text-gray-400 text-sm mt-1">Select two teams for a side-by-side breakdown</p>
      </div>

      <div className="grid md:grid-cols-2 gap-4 mb-8">
        <div>
          <label className="text-xs text-gray-400 uppercase tracking-wider mb-1 block">Team 1</label>
          <select value={team1Id} onChange={e => setTeam1Id(e.target.value)} className={selectClass}>
            <option value="">Select a team...</option>
            {(teams || []).map(t => (
              <option key={t.id} value={t.id}>{t.name}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="text-xs text-gray-400 uppercase tracking-wider mb-1 block">Team 2</label>
          <select value={team2Id} onChange={e => setTeam2Id(e.target.value)} className={selectClass}>
            <option value="">Select a team...</option>
            {(teams || []).filter(t => String(t.id) !== team1Id).map(t => (
              <option key={t.id} value={t.id}>{t.name}</option>
            ))}
          </select>
        </div>
      </div>

      {loading && <LoadingSpinner message="Computing matchup..." />}

      {t1 && t2 && edge && (
        <div>
          {/* Edge banner */}
          <div className="bg-surface-800 border border-surface-600 rounded-xl p-6 mb-6 text-center">
            <p className="text-gray-400 text-sm uppercase tracking-wider mb-2">Predicted Edge</p>
            <div className="flex items-center justify-center gap-4">
              <TeamBadge name={t1.name} size="lg" />
              <div>
                <p className="text-3xl font-bold" style={{ color: getTeamColor(edge.favored_team_id === Number(team1Id) ? t1.name : t2.name) }}>
                  {edge.favored_team_id === Number(team1Id) ? t1.name : t2.name}
                </p>
                <p className="text-gray-400 text-sm">favored by {edge.margin.toFixed(1)} pts</p>
              </div>
              <TeamBadge name={t2.name} size="lg" />
            </div>
            <div className="flex justify-center gap-8 mt-4 text-sm">
              <span className="text-gray-400">Stat edge: <span className="text-white font-medium">{edge.stat_edge > 0 ? t1.name : t2.name} +{Math.abs(edge.stat_edge).toFixed(1)}</span></span>
              <span className="text-gray-400">Sentiment edge: <span className="text-white font-medium">{edge.sentiment_edge > 0 ? t1.name : t2.name} +{Math.abs(edge.sentiment_edge).toFixed(1)}</span></span>
              <span className="text-gray-400">Momentum edge: <span className="text-white font-medium">{edge.momentum_edge > 0 ? t1.name : t2.name} +{Math.abs(edge.momentum_edge).toFixed(1)}</span></span>
            </div>
          </div>

          {/* Comparison bars */}
          <div className="bg-surface-800 border border-surface-600 rounded-xl p-6 mb-6">
            <h3 className="text-sm font-semibold text-gray-300 mb-4">Side-by-Side Comparison</h3>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={barData} layout="vertical" margin={{ left: 100 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#282a3a" />
                <XAxis type="number" tick={{ fill: '#9ca3af', fontSize: 12 }} domain={[0, 100]} />
                <YAxis type="category" dataKey="metric" tick={{ fill: '#9ca3af', fontSize: 12 }} width={100} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#1e2030', border: '1px solid #282a3a', borderRadius: 8 }}
                />
                <Bar dataKey="team1" name={t1.name} fill={getTeamColor(t1.name)} barSize={16} radius={[0, 4, 4, 0]} />
                <Bar dataKey="team2" name={t2.name} fill={getTeamColor(t2.name)} barSize={16} radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Stat details side by side */}
          <div className="grid md:grid-cols-2 gap-4">
            {[{ team: t1, id: team1Id }, { team: t2, id: team2Id }].map(({ team, id }) => (
              <div key={id} className="bg-surface-800 border border-surface-600 rounded-xl p-4" style={{ borderTopColor: getTeamColor(team.name), borderTopWidth: 3 }}>
                <div className="flex items-center gap-3 mb-4">
                  <TeamBadge name={team.name} />
                  <div>
                    <p className="font-bold text-white">{team.name}</p>
                    <p className="text-xs text-gray-400">{team.record} | Rank #{team.power_rank}</p>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2 text-sm">
                  <div className="bg-surface-700 rounded-lg p-2">
                    <p className="text-[10px] text-gray-500">Composite</p>
                    <p className="font-bold text-white">{formatScore(team.composite_score)}</p>
                  </div>
                  <div className="bg-surface-700 rounded-lg p-2">
                    <p className="text-[10px] text-gray-500">Stats</p>
                    <p className="font-bold text-white">{formatScore(team.stat_score)}</p>
                  </div>
                  <div className="bg-surface-700 rounded-lg p-2">
                    <p className="text-[10px] text-gray-500">Fan Sentiment</p>
                    <p className="font-bold text-white">{formatScore(team.fan_sentiment_score)}</p>
                  </div>
                  <div className="bg-surface-700 rounded-lg p-2">
                    <p className="text-[10px] text-gray-500">National Sentiment</p>
                    <p className="font-bold text-white">{formatScore(team.national_sentiment_score)}</p>
                  </div>
                  <div className="bg-surface-700 rounded-lg p-2">
                    <p className="text-[10px] text-gray-500">Momentum</p>
                    <p className="font-bold text-white">{formatScore(team.momentum_index)}</p>
                  </div>
                  <div className="bg-surface-700 rounded-lg p-2">
                    <p className="text-[10px] text-gray-500">Divergence</p>
                    <p className={`font-bold ${team.divergence?.divergence_label === 'overrated' ? 'text-red-400' : team.divergence?.divergence_label === 'underrated' ? 'text-emerald-400' : 'text-gray-300'}`}>
                      {team.divergence?.divergence_label}
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {!team1Id && !team2Id && (
        <div className="text-center py-20 text-gray-500">
          <p className="text-lg">Select two teams above to compare</p>
        </div>
      )}
    </div>
  );
}
