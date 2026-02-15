import { getTeamColor } from '../utils/teamColors';

export default function TeamBadge({ name, size = 'md' }) {
  const color = getTeamColor(name);
  const sizes = {
    sm: 'w-6 h-6 text-[8px]',
    md: 'w-8 h-8 text-[10px]',
    lg: 'w-12 h-12 text-sm',
  };

  const initials = name
    .split(' ')
    .map(w => w[0])
    .join('')
    .slice(0, 3);

  return (
    <div
      className={`${sizes[size]} rounded-lg flex items-center justify-center font-bold text-white shrink-0`}
      style={{ backgroundColor: color }}
    >
      {initials}
    </div>
  );
}
