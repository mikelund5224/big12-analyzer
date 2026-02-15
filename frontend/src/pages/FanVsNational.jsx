import { useMemo } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, Legend } from 'recharts';
import { useFanVsNational } from '../hooks/useApi';
import { getTeamColor } from '../utils/teamColors';
import { formatScore } from '../utils/format';
import LoadingSpinner from '../components/LoadingSpinner';
import TeamBadge from '../components/TeamBadge';

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-surface-800 border border-surface-600 rounded-lg p-3 shadow-xl">
      <p className="font-bold text-white mb-1">{label}</p>
      {payload.map(p => (
        <p key={p.name} className="text-xs" style={{ color: p.color }}>
          {p.name}: {p.value?.toFixed(1)}
        </p>
      ))}
    </div>
  );
}

export default function FanVsNational() {
  const { data, loading, error } = useFanVsNational();

  const chartData = useMemo(() => {
    if (!data) return [];
    return data.map(d => ({
      name: d.team_name,
      fan: d.fan_sentiment,
      national: d.national_sentiment,
      gap: d.gap,
      color: d.primary_color,
    }));
  }, [data]);

  if (loading) return <LoadingSpinner message="Loading sentiment comparison..." />;
  if (error) return <div className="text-red-400 text-center py-10">Error: {error}</div>;

  const biggestGaps = data ? [...data].sort((a, b) => Math.abs(b.gap) - Math.abs(a.gap)).slice(0, 5) : [];

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-white">Fan vs National Sentiment</h2>
        <p className="text-gray-400 text-sm mt-1">
          Compare how fans feel about their team vs how national media covers them.
          Bigger gaps suggest perception misalignment.
        </p>
      </div>

      {/* Chart */}
      <div className="bg-surface-800 border border-surface-600 rounded-xl p-6 mb-6">
        <ResponsiveContainer width="100%" height={450}>
          <BarChart data={chartData} margin={{ bottom: 60 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#282a3a" />
            <XAxis
              dataKey="name"
              tick={{ fill: '#9ca3af', fontSize: 11 }}
              angle={-45}
              textAnchor="end"
              height={80}
            />
            <YAxis tick={{ fill: '#9ca3af', fontSize: 12 }} domain={[0, 100]} />
            <Tooltip content={<CustomTooltip />} />
            <Legend
              wrapperStyle={{ paddingTop: 20 }}
              formatter={(value) => <span className="text-gray-300 text-sm">{value}</span>}
            />
            <Bar dataKey="fan" name="Fan Sentiment" fill="#3b82f6" barSize={14} radius={[4, 4, 0, 0]} />
            <Bar dataKey="national" name="National Sentiment" fill="#8b5cf6" barSize={14} radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Biggest gaps */}
      <div className="bg-surface-800 border border-surface-600 rounded-xl p-5">
        <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wider mb-4">
          Biggest Fan-Media Gaps
        </h3>
        <div className="space-y-3">
          {biggestGaps.map(team => {
            const fansHigher = team.gap > 0;
            return (
              <div key={team.team_id} className="bg-surface-700 rounded-lg p-4 flex items-center gap-4">
                <TeamBadge name={team.team_name} />
                <div className="flex-1">
                  <p className="font-semibold text-white">{team.team_name}</p>
                  <p className="text-xs text-gray-400">
                    Fan: {formatScore(team.fan_sentiment)} | National: {formatScore(team.national_sentiment)}
                  </p>
                </div>
                <div className="text-right">
                  <p className={`font-bold text-lg ${fansHigher ? 'text-blue-400' : 'text-purple-400'}`}>
                    {team.gap > 0 ? '+' : ''}{formatScore(team.gap)}
                  </p>
                  <p className="text-[10px] text-gray-500">
                    {fansHigher ? 'Fans more positive' : 'Media more positive'}
                  </p>
                </div>
                {/* Visual gap bar */}
                <div className="w-32 hidden md:block">
                  <div className="flex h-4 rounded-full overflow-hidden bg-surface-900">
                    <div
                      className="h-full"
                      style={{
                        width: `${Math.max(team.fan_sentiment, 5)}%`,
                        backgroundColor: '#3b82f6',
                      }}
                    />
                  </div>
                  <div className="flex h-4 rounded-full overflow-hidden bg-surface-900 mt-1">
                    <div
                      className="h-full"
                      style={{
                        width: `${Math.max(team.national_sentiment, 5)}%`,
                        backgroundColor: '#8b5cf6',
                      }}
                    />
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
