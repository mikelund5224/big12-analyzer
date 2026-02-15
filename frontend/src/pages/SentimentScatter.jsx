import { useMemo } from 'react';
import { ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { useDivergence } from '../hooks/useApi';
import { getTeamColor } from '../utils/teamColors';
import LoadingSpinner from '../components/LoadingSpinner';

function CustomTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const d = payload[0].payload;
  return (
    <div className="bg-surface-800 border border-surface-600 rounded-lg p-3 shadow-xl">
      <p className="font-bold text-white mb-1">{d.team_name}</p>
      <p className="text-xs text-gray-400">Stat Rank: #{d.power_rank}</p>
      <p className="text-xs text-gray-400">Stat Score: {d.stat_score?.toFixed(1)}</p>
      <p className="text-xs text-gray-400">Perception: {d.perception_score?.toFixed(1)}</p>
      <p className={`text-xs font-medium mt-1 ${d.divergence_label === 'overrated' ? 'text-red-400' : d.divergence_label === 'underrated' ? 'text-emerald-400' : 'text-gray-400'}`}>
        {d.divergence_label?.toUpperCase()} (div: {d.divergence?.toFixed(1)})
      </p>
    </div>
  );
}

export default function SentimentScatter() {
  const { data, loading, error } = useDivergence();

  const chartData = useMemo(() => {
    if (!data) return [];
    return data.map(d => ({
      ...d,
      x: d.stat_score,
      y: d.perception_score,
    }));
  }, [data]);

  if (loading) return <LoadingSpinner message="Computing divergence..." />;
  if (error) return <div className="text-red-400 text-center py-10">Error: {error}</div>;

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-white">Sentiment vs Reality</h2>
        <p className="text-gray-400 text-sm mt-1">
          X-axis: statistical performance score. Y-axis: combined perception score.
          Teams above the diagonal are overrated; below are underrated.
        </p>
      </div>

      <div className="bg-surface-800 border border-surface-600 rounded-xl p-6">
        <ResponsiveContainer width="100%" height={500}>
          <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#282a3a" />
            <XAxis
              type="number"
              dataKey="x"
              name="Stat Score"
              tick={{ fill: '#9ca3af', fontSize: 12 }}
              label={{ value: 'Statistical Score', position: 'bottom', fill: '#9ca3af', fontSize: 12 }}
              domain={[0, 100]}
            />
            <YAxis
              type="number"
              dataKey="y"
              name="Perception"
              tick={{ fill: '#9ca3af', fontSize: 12 }}
              label={{ value: 'Perception Score', angle: -90, position: 'left', fill: '#9ca3af', fontSize: 12 }}
              domain={[0, 100]}
            />
            <Tooltip content={<CustomTooltip />} />
            <Scatter data={chartData} shape="circle">
              {chartData.map((entry) => {
                const isOutlier = entry.divergence_label !== 'neutral';
                return (
                  <Cell
                    key={entry.team_id}
                    fill={getTeamColor(entry.team_name)}
                    r={isOutlier ? 10 : 7}
                    stroke={isOutlier ? '#fff' : 'none'}
                    strokeWidth={isOutlier ? 2 : 0}
                  />
                );
              })}
            </Scatter>
          </ScatterChart>
        </ResponsiveContainer>

        {/* Legend */}
        <div className="flex flex-wrap gap-4 mt-4 justify-center">
          {chartData.map(d => (
            <div key={d.team_id} className="flex items-center gap-1.5">
              <div className="w-3 h-3 rounded-full" style={{ backgroundColor: getTeamColor(d.team_name) }} />
              <span className="text-xs text-gray-400">{d.team_name}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Outliers callout */}
      <div className="grid md:grid-cols-2 gap-4 mt-6">
        <div className="bg-surface-800 border border-surface-600 rounded-xl p-4">
          <h3 className="text-sm font-semibold text-emerald-400 mb-3">Underrated Teams</h3>
          {data?.filter(d => d.divergence_label === 'underrated').length === 0 && (
            <p className="text-gray-500 text-sm">No significantly underrated teams</p>
          )}
          {data?.filter(d => d.divergence_label === 'underrated').map(d => (
            <div key={d.team_id} className="flex items-center justify-between py-2 border-b border-surface-700 last:border-0">
              <span className="text-gray-200 font-medium">{d.team_name}</span>
              <span className="text-emerald-400 text-sm">
                Stats: {d.stat_score?.toFixed(1)} vs Perception: {d.perception_score?.toFixed(1)}
              </span>
            </div>
          ))}
        </div>
        <div className="bg-surface-800 border border-surface-600 rounded-xl p-4">
          <h3 className="text-sm font-semibold text-red-400 mb-3">Overrated Teams</h3>
          {data?.filter(d => d.divergence_label === 'overrated').length === 0 && (
            <p className="text-gray-500 text-sm">No significantly overrated teams</p>
          )}
          {data?.filter(d => d.divergence_label === 'overrated').map(d => (
            <div key={d.team_id} className="flex items-center justify-between py-2 border-b border-surface-700 last:border-0">
              <span className="text-gray-200 font-medium">{d.team_name}</span>
              <span className="text-red-400 text-sm">
                Perception: {d.perception_score?.toFixed(1)} vs Stats: {d.stat_score?.toFixed(1)}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
