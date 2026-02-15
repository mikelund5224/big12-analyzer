import { Routes, Route, NavLink } from 'react-router-dom';
import PowerRankings from './pages/PowerRankings';
import TeamDetail from './pages/TeamDetail';
import SentimentScatter from './pages/SentimentScatter';
import MatchupTool from './pages/MatchupTool';
import WeeklyRecap from './pages/WeeklyRecap';
import FanVsNational from './pages/FanVsNational';

const navItems = [
  { path: '/', label: 'Power Rankings' },
  { path: '/scatter', label: 'Sentiment vs Reality' },
  { path: '/matchup', label: 'Matchup Tool' },
  { path: '/recap', label: 'Weekly Recap' },
  { path: '/fan-vs-national', label: 'Fan vs National' },
];

export default function App() {
  return (
    <div className="min-h-screen bg-surface-900">
      {/* Header */}
      <header className="bg-surface-800 border-b border-surface-600 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between">
          <NavLink to="/" className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg flex items-center justify-center font-extrabold text-white text-sm">
              B12
            </div>
            <div>
              <h1 className="text-lg font-bold text-white leading-tight">Big 12 Analyzer</h1>
              <p className="text-xs text-gray-400">Football Analytics Platform</p>
            </div>
          </NavLink>
          <nav className="hidden md:flex items-center gap-1">
            {navItems.map(item => (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === '/'}
                className={({ isActive }) =>
                  `px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-blue-600/20 text-blue-400'
                      : 'text-gray-400 hover:text-white hover:bg-surface-700'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
          <a
            href="/api/export/csv"
            className="hidden md:inline-flex items-center gap-2 px-3 py-1.5 bg-surface-700 hover:bg-surface-600 text-gray-300 text-sm rounded-lg transition-colors border border-surface-600"
          >
            Export CSV
          </a>
        </div>
        {/* Mobile nav */}
        <nav className="md:hidden flex overflow-x-auto px-4 pb-2 gap-1">
          {navItems.map(item => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === '/'}
              className={({ isActive }) =>
                `px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition-colors ${
                  isActive
                    ? 'bg-blue-600/20 text-blue-400'
                    : 'text-gray-400 hover:text-white'
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 py-6">
        <Routes>
          <Route path="/" element={<PowerRankings />} />
          <Route path="/team/:teamId" element={<TeamDetail />} />
          <Route path="/scatter" element={<SentimentScatter />} />
          <Route path="/matchup" element={<MatchupTool />} />
          <Route path="/recap" element={<WeeklyRecap />} />
          <Route path="/fan-vs-national" element={<FanVsNational />} />
        </Routes>
      </main>
    </div>
  );
}
