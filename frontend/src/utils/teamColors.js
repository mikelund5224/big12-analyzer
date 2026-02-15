export const TEAM_COLORS = {
  'Arizona': '#CC0033',
  'Arizona State': '#8C1D40',
  'BYU': '#002E5D',
  'Baylor': '#154734',
  'Cincinnati': '#E00122',
  'Colorado': '#CFB87C',
  'Houston': '#C8102E',
  'Iowa State': '#C8102E',
  'Kansas': '#0051BA',
  'Kansas State': '#512888',
  'Oklahoma State': '#FF7300',
  'Oregon State': '#DC4405',
  'TCU': '#4D1979',
  'Texas Tech': '#CC0000',
  'UCF': '#BA9B37',
  'Utah': '#CC0000',
  'Washington State': '#981E32',
  'West Virginia': '#002855',
};

export const TEAM_SECONDARY_COLORS = {
  'Arizona': '#003366',
  'Arizona State': '#FFC627',
  'BYU': '#FFFFFF',
  'Baylor': '#FFB81C',
  'Cincinnati': '#000000',
  'Colorado': '#000000',
  'Houston': '#FFFFFF',
  'Iowa State': '#F1BE48',
  'Kansas': '#E8000D',
  'Kansas State': '#FFFFFF',
  'Oklahoma State': '#000000',
  'Oregon State': '#000000',
  'TCU': '#FFFFFF',
  'Texas Tech': '#000000',
  'UCF': '#000000',
  'Utah': '#FFFFFF',
  'Washington State': '#5E6A71',
  'West Virginia': '#EAAA00',
};

export function getTeamColor(teamName) {
  return TEAM_COLORS[teamName] || '#3b82f6';
}

export function getTeamSecondaryColor(teamName) {
  return TEAM_SECONDARY_COLORS[teamName] || '#1e293b';
}
