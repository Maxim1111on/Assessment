import { Draggable } from '@hello-pangea/dnd'
import { formatDistanceToNow } from 'date-fns'
import { CHANNEL_BADGES } from '@/lib/constants'

function formatFollowers(count) {
  if (!count) return null
  if (count >= 1000000) return `${(count / 1000000).toFixed(1)}M`
  if (count >= 1000) return `${(count / 1000).toFixed(0)}K`
  return count.toString()
}

export default function ProspectCard({ prospect, index, onClick }) {
  const lastAction = prospect.last_action_at || prospect.updated_at
  const daysAgo = lastAction
    ? formatDistanceToNow(new Date(lastAction), { addSuffix: true })
    : null

  // Determine platform badge from available contact info
  const platform = prospect.email
    ? 'email'
    : prospect.instagram_handle
    ? 'instagram_dm'
    : prospect.linkedin_url
    ? 'linkedin'
    : null

  const badge = platform ? CHANNEL_BADGES[platform] : null

  return (
    <Draggable draggableId={prospect.id} index={index}>
      {(provided, snapshot) => (
        <div
          ref={provided.innerRef}
          {...provided.draggableProps}
          {...provided.dragHandleProps}
          onClick={onClick}
          className={`bg-white rounded-lg border border-slate-200 p-3 cursor-pointer select-none transition-all ${
            snapshot.isDragging
              ? 'shadow-card-drag rotate-1 border-brand-200'
              : 'shadow-card hover:shadow-card-hover hover:border-slate-300'
          }`}
        >
          {/* Name + business */}
          <div className="mb-2">
            <p className="text-sm font-medium text-slate-900 leading-tight">{prospect.name}</p>
            {prospect.business_name && (
              <p className="text-xs text-slate-500 mt-0.5 truncate">{prospect.business_name}</p>
            )}
          </div>

          {/* Badges row */}
          <div className="flex items-center gap-1.5 flex-wrap">
            {badge && (
              <span className={`text-xs px-1.5 py-0.5 rounded border font-medium ${badge.color}`}>
                {badge.label}
              </span>
            )}

            {prospect.follower_count && (
              <span className="text-xs text-slate-400">
                {formatFollowers(prospect.follower_count)}
              </span>
            )}

            {prospect.avg_engagement_rate && (
              <span className="text-xs text-slate-400">
                {prospect.avg_engagement_rate.toFixed(1)}%
              </span>
            )}
          </div>

          {/* Footer */}
          {daysAgo && (
            <p className="text-xs text-slate-400 mt-2 border-t border-slate-100 pt-2">
              {daysAgo}
            </p>
          )}
        </div>
      )}
    </Draggable>
  )
}
