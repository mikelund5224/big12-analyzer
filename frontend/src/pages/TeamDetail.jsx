import { useParams, Link } from 'react-router-dom';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
} from 'recharts';
import { useTeam, useRankings, useSentimentTrend, useSentimentPosts, useMediaArticles } from '../hooks/useApi';
import { getTeamColor } from '../utils/teamColors';
import { formatScore } from '../utils/format';
import LoadingSpinner from '../components/LoadingSpinner';
import StatCard from '../components/StatCard';

export default function TeamDetail() {
  const { teamId } = useParams();
  const { data: team, loading: teamLoading } = useTeam(teamId);
  const { data: rankings } = useRankings();
  const { data: trend } = useSentimentTrend(teamId);
  const { data: posts } = useSentimentPosts(teamId);
  const { data: articles } = useMediaArticles(teamId);

  if (teamLoading) return <LoadingSpinner message="Loading team data..." />;
  if (!team) return <div className="text-red-400 text-center py-10">Team not found</div>;

  const color = getTeamColor(team.name);
  const teamRank = rankings?.find(r => r.team_id === Number(teamId));

  const radarData = teamRank ? [
    { metric: 'Stats', value: teamRank.stat_score, fullMark: 100 },
    { metric: 'Fan Sent.', value: teamRank.fan_sentiment_score, fullMark: 100 },
    { metric: 'Natl Sent.', value: teamRank.national_sentiment_score, fullMark: 100 },
    { metric: 'Momentum', value: Math.max(0, (teamRank.momentum_index + 100) / 2), fullMark: 100 },
    { metric: 'Win Rate', value: team.stats ? (team.stats.wins / Math.max(team.stats.wins + team.stats.losses, 1)) * 100 : 0, fullMark: 100 },
    { metric: 'Offense', value: team.stats ? Math.min(team.stats.points_per_game / 50 * 100, 100) : 0, fullMark: 100 },
  ] : [];

  const sentimentChartData = [];
  if (trend) {
    const fanMap = {};
    (trend.fan_trend || []).forEach(d => { fanMap[d.date] = d.avg_sentiment; });
    const mediaMap = {};
    (trend.media_trend || []).forEach(d => { mediaMap[d.date] = d.avg_sentiment; });
    const allDates = [...new Set([...Object.keys(fanMap), ...Object.keys(mediaMap)])].sort();
    allDates.forEach(date => {
      sentimentChartData.push({
        date: date.slice(5),
        fan: fanMap[date] != null ? Number((fanMap[date] * 100).toFixed(1)) : null,
        media: mediaMap[date] != null ? Number((mediaMap[date] * 100).toFixed(1)) : null,
      });
    });
  }

  return (
    <div>
      <Link to="/" className="text-gray-400 hover:text-white text-sm mb-4 inline-block">
        &larr; Back to Rankings
      </Link>

      {/* Team header */}
      <div className="bg-surface-800 border border-surface-600 rounded-xl p-6 mb-6" style={{ borderLeftColor: color, borderLeftWidth: 4 }}>
        <div className="flex items-center gap-4 mb-4">
          <div
            className="w-16 h-16 rounded-xl flex items-center justify-center font-bold text-white text-xl"
            style={{ backgroundColor: color }}
          >
            {team.abbreviation}
          </div>
          <div>
            <h2 className="text-2xl font-bold text-white">{team.name} {team.mascot}</h2>
            <div className="flex items-center gap-4 mt-1">
              {teamRank && <span className="text-lg font-bold" style={{ color }}>#{teamRank.power_rank}</span>}
              <span className="text-gray-400">
                {team.stats ? `${team.stats.wins}-${team.stats.losses}` : 'No record'}
              </span>
              <span className="text-gray-500 text-sm">{team.conference}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3 mb-6">
        <StatCard label="Composite" value={formatScore(teamRank?.composite_score)} color={color} />
        <StatCard label="Stat Score" value={formatScore(teamRank?.stat_score)} />
        <StatCard label="Fan Sentiment" value={formatScore(teamRank?.fan_sentiment_score)} />
        <StatCard label="Natl Sentiment" value={formatScore(teamRank?.national_sentiment_score)} />
        <StatCard label="Momentum" value={formatScore(teamRank?.momentum_index)} color={teamRank?.momentum_index > 10 ? '#34d399' : teamRank?.momentum_index < -10 ? '#f87171' : undefined} />
        <StatCard label="PPG" value={team.stats?.points_per_game || '—'} subtitle={`PAPG: ${team.stats?.points_allowed_per_game || '—'}`} />
      </div>

      <div className="grid md:grid-cols-2 gap-6 mb-6">
        {/* Sentiment trend chart */}
        <div className="bg-surface-800 border border-surface-600 rounded-xl p-4">
          <h3 className="text-sm font-semibold text-gray-300 mb-4">Sentiment Trend (30 Days)</h3>
          {sentimentChartData.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={sentimentChartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#282a3a" />
                <XAxis dataKey="date" tick={{ fill: '#9ca3af', fontSize: 11 }} />
                <YAxis tick={{ fill: '#9ca3af', fontSize: 11 }} domain={[-100, 100]} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#1e2030', border: '1px solid #282a3a', borderRadius: 8 }}
                  labelStyle={{ color: '#9ca3af' }}
                />
                <Line type="monotone" dataKey="fan" stroke={color} strokeWidth={2} dot={false} name="Fan Sentiment" />
                <Line type="monotone" dataKey="media" stroke="#60a5fa" strokeWidth={2} dot={false} name="Media Sentiment" />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-gray-500 text-sm text-center py-10">No trend data available</p>
          )}
        </div>

        {/* Radar chart */}
        <div className="bg-surface-800 border border-surface-600 rounded-xl p-4">
          <h3 className="text-sm font-semibold text-gray-300 mb-4">Team Profile</h3>
          {radarData.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <RadarChart data={radarData}>
                <PolarGrid stroke="#282a3a" />
                <PolarAngleAxis dataKey="metric" tick={{ fill: '#9ca3af', fontSize: 11 }} />
                <PolarRadiusAxis tick={false} domain={[0, 100]} />
                <Radar dataKey="value" stroke={color} fill={color} fillOpacity={0.25} strokeWidth={2} />
              </RadarChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-gray-500 text-sm text-center py-10">No profile data available</p>
          )}
        </div>
      </div>

      {/* Recent posts & articles */}
      <div className="grid md:grid-cols-2 gap-6">
        <div className="bg-surface-800 border border-surface-600 rounded-xl p-4">
          <h3 className="text-sm font-semibold text-gray-300 mb-3">Recent Fan Posts</h3>
          <div className="space-y-2 max-h-80 overflow-y-auto">
            {(posts || []).slice(0, 15).map(post => (
              <div key={post.id} className="bg-surface-700 rounded-lg p-3">
                <p className="text-sm text-gray-200 line-clamp-2">{post.title}</p>
                <div className="flex items-center gap-3 mt-1">
                  <span className={`text-xs font-medium ${post.sentiment_label === 'positive' ? 'text-emerald-400' : post.sentiment_label === 'negative' ? 'text-red-400' : 'text-yellow-400'}`}>
                    {post.sentiment_label}
                  </span>
                  <span className="text-xs text-gray-500">score: {post.score}</span>
                  <span className="text-xs text-gray-500">{post.subreddit && `r/${post.subreddit}`}</span>
                </div>
              </div>
            ))}
            {(!posts || posts.length === 0) && <p className="text-gray-500 text-sm">No posts collected yet</p>}
          </div>
        </div>

        <div className="bg-surface-800 border border-surface-600 rounded-xl p-4">
          <h3 className="text-sm font-semibold text-gray-300 mb-3">Media Coverage</h3>
          <div className="space-y-2 max-h-80 overflow-y-auto">
            {(articles || []).slice(0, 15).map(article => (
              <div key={article.id} className="bg-surface-700 rounded-lg p-3">
                <p className="text-sm text-gray-200 line-clamp-2">{article.headline}</p>
                <div className="flex items-center gap-3 mt-1">
                  <span className={`text-xs font-medium ${article.sentiment_label === 'positive' ? 'text-emerald-400' : article.sentiment_label === 'negative' ? 'text-red-400' : 'text-yellow-400'}`}>
                    {article.sentiment_label}
                  </span>
                  <span className="text-xs text-gray-500">{article.source}</span>
                </div>
              </div>
            ))}
            {(!articles || articles.length === 0) && <p className="text-gray-500 text-sm">No articles collected yet</p>}
          </div>
        </div>
      </div>
    </div>
  );
}
