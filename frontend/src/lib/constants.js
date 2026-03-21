export const KANBAN_COLUMNS = [
  { id: 'identified', label: 'Identified', color: 'bg-slate-100 text-slate-600' },
  { id: 'audited', label: 'Audited', color: 'bg-blue-50 text-blue-600' },
  { id: 'contacted', label: 'Contacted', color: 'bg-amber-50 text-amber-600' },
  { id: 'replied', label: 'Replied', color: 'bg-purple-50 text-purple-600' },
  { id: 'booked', label: 'Booked', color: 'bg-green-50 text-green-600' },
]

export const BOARD_OWNERS = {
  MAX: 'max',
  KATHYA: 'kathya',
}

export const STATUS_COLORS = {
  identified: { bg: 'bg-slate-100', text: 'text-slate-600', dot: 'bg-slate-400' },
  audited: { bg: 'bg-blue-50', text: 'text-blue-600', dot: 'bg-blue-400' },
  contacted: { bg: 'bg-amber-50', text: 'text-amber-600', dot: 'bg-amber-400' },
  replied: { bg: 'bg-purple-50', text: 'text-purple-600', dot: 'bg-purple-400' },
  booked: { bg: 'bg-green-50', text: 'text-green-600', dot: 'bg-green-400' },
  archived: { bg: 'bg-red-50', text: 'text-red-600', dot: 'bg-red-400' },
}

export const CHANNEL_BADGES = {
  email: { label: 'Email', color: 'bg-sky-50 text-sky-600 border-sky-200' },
  instagram_dm: { label: 'Instagram', color: 'bg-pink-50 text-pink-600 border-pink-200' },
  linkedin: { label: 'LinkedIn', color: 'bg-blue-50 text-blue-700 border-blue-200' },
}

export const SENTIMENT_COLORS = {
  hot: 'bg-red-50 text-red-600',
  warm: 'bg-amber-50 text-amber-600',
  not_interested: 'bg-slate-50 text-slate-500',
}
