import { useState, useEffect } from 'react'
import { useBoard } from '@/context/BoardContext'
import AuditPanel from './AuditPanel'
import OutreachPanel from './OutreachPanel'
import { STATUS_COLORS, CHANNEL_BADGES } from '@/lib/constants'
import { formatDistanceToNow } from 'date-fns'
import apiClient from '@/lib/apiClient'
import toast from 'react-hot-toast'

const TABS = [
  { id: 'detail', label: 'Detail' },
  { id: 'audit', label: 'Audit' },
  { id: 'outreach', label: 'Outreach' },
]

function formatFollowers(count) {
  if (!count) return '—'
  if (count >= 1000000) return `${(count / 1000000).toFixed(1)}M`
  if (count >= 1000) return `${(count / 1000).toFixed(0)}K`
  return count.toString()
}

export default function ProspectDrawer({ prospect: initialProspect, onClose, onUpdate }) {
  const [activeTab, setActiveTab] = useState('detail')
  const [prospect, setProspect] = useState(initialProspect)
  const { deleteProspect } = useBoard()

  // Sync if parent updates
  useEffect(() => {
    setProspect(initialProspect)
  }, [initialProspect])

  const statusColor = STATUS_COLORS[prospect.status] || STATUS_COLORS.identified

  async function handleDelete() {
    if (!confirm('Delete this prospect? This cannot be undone.')) return
    try {
      await deleteProspect(prospect.id)
      onClose()
      toast.success('Prospect deleted')
    } catch {
      toast.error('Failed to delete')
    }
  }

  async function handleTriggerAudit() {
    try {
      await apiClient.post(`/api/audits/trigger/${prospect.id}`)
      toast.success('Audit triggered — check back in a moment')
      setActiveTab('audit')
    } catch {
      toast.error('Failed to trigger audit')
    }
  }

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/20 z-40"
        onClick={onClose}
      />

      {/* Drawer */}
      <div className="fixed right-0 top-0 h-full w-full max-w-lg bg-white z-50 shadow-2xl flex flex-col">
        {/* Header */}
        <div className="px-5 pt-5 pb-4 border-b border-slate-200">
          <div className="flex items-start justify-between">
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${statusColor.bg} ${statusColor.text}`}>
                  {prospect.status.charAt(0).toUpperCase() + prospect.status.slice(1)}
                </span>
                {prospect.niche && (
                  <span className="text-xs text-slate-400">{prospect.niche}</span>
                )}
              </div>
              <h2 className="text-lg font-semibold text-slate-900 truncate">{prospect.name}</h2>
              {prospect.business_name && (
                <p className="text-sm text-slate-500">{prospect.business_name}</p>
              )}
            </div>

            <button
              onClick={onClose}
              className="ml-3 p-1.5 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
            >
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          {/* Quick stats */}
          <div className="flex items-center gap-4 mt-3 text-xs text-slate-500">
            {prospect.follower_count && (
              <span>{formatFollowers(prospect.follower_count)} followers</span>
            )}
            {prospect.avg_engagement_rate && (
              <span>{prospect.avg_engagement_rate.toFixed(1)}% engagement</span>
            )}
            {prospect.created_at && (
              <span>Added {formatDistanceToNow(new Date(prospect.created_at), { addSuffix: true })}</span>
            )}
          </div>
        </div>

        {/* Tabs */}
        <div className="flex border-b border-slate-200 px-5">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-1 py-3 text-sm font-medium mr-5 border-b-2 transition-colors ${
                activeTab === tab.id
                  ? 'border-brand-600 text-brand-600'
                  : 'border-transparent text-slate-500 hover:text-slate-700'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Tab content */}
        <div className="flex-1 overflow-y-auto">
          {activeTab === 'detail' && (
            <DetailTab prospect={prospect} onTriggerAudit={handleTriggerAudit} onDelete={handleDelete} />
          )}
          {activeTab === 'audit' && (
            <AuditPanel prospectId={prospect.id} />
          )}
          {activeTab === 'outreach' && (
            <OutreachPanel prospect={prospect} />
          )}
        </div>
      </div>
    </>
  )
}

function DetailTab({ prospect, onTriggerAudit, onDelete }) {
  const rows = [
    { label: 'Email', value: prospect.email, href: prospect.email ? `mailto:${prospect.email}` : null },
    { label: 'Instagram', value: prospect.instagram_handle ? `@${prospect.instagram_handle}` : null, href: prospect.instagram_url },
    { label: 'LinkedIn', value: prospect.linkedin_url ? 'View profile' : null, href: prospect.linkedin_url },
    { label: 'Website', value: prospect.website_url, href: prospect.website_url },
    { label: 'Source', value: prospect.source },
    { label: 'Posts/week', value: prospect.posts_per_week },
  ].filter((r) => r.value)

  return (
    <div className="p-5 space-y-5">
      {/* Contact info */}
      <div>
        <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">Contact</h3>
        <div className="space-y-2">
          {rows.map((row) => (
            <div key={row.label} className="flex items-center justify-between text-sm">
              <span className="text-slate-500 w-24 flex-shrink-0">{row.label}</span>
              {row.href ? (
                <a
                  href={row.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-brand-600 hover:underline truncate ml-2"
                >
                  {row.value}
                </a>
              ) : (
                <span className="text-slate-700 truncate ml-2">{row.value}</span>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Notes */}
      {prospect.notes && (
        <div>
          <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Notes</h3>
          <p className="text-sm text-slate-600 whitespace-pre-wrap">{prospect.notes}</p>
        </div>
      )}

      {/* Actions */}
      <div className="pt-4 border-t border-slate-200 space-y-2">
        {prospect.status === 'identified' && (
          <button
            onClick={onTriggerAudit}
            className="w-full py-2 px-4 bg-brand-600 hover:bg-brand-700 text-white text-sm font-medium rounded-lg transition-colors"
          >
            Run Content Audit
          </button>
        )}
        <button
          onClick={onDelete}
          className="w-full py-2 px-4 border border-red-200 text-red-600 hover:bg-red-50 text-sm font-medium rounded-lg transition-colors"
        >
          Delete Prospect
        </button>
      </div>
    </div>
  )
}
