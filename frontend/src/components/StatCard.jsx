export default function StatCard({ label, value, subtitle, color, className = '' }) {
  return (
    <div className={`bg-surface-800 border border-surface-600 rounded-xl p-4 ${className}`}>
      <p className="text-xs text-gray-400 uppercase tracking-wider mb-1">{label}</p>
      <p className="text-2xl font-bold" style={{ color: color || '#e5e7eb' }}>
        {value}
      </p>
      {subtitle && <p className="text-xs text-gray-500 mt-1">{subtitle}</p>}
    </div>
  );
}
