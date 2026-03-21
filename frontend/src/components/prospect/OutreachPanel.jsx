import { useState, useEffect } from 'react'
import apiClient from '@/lib/apiClient'
import { CHANNEL_BADGES, SENTIMENT_COLORS } from '@/lib/constants'
import { formatDistanceToNow } from 'date-fns'
import toast from 'react-hot-toast'

export default function OutreachPanel({ prospect }) {
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(true)
  const [sending, setSending] = useState(false)
  const [copiedId, setCopiedId] = useState(null)

  useEffect(() => {
    fetchHistory()
  }, [prospect.id])

  async function fetchHistory() {
    setLoading(true)
    try {
      const response = await apiClient.get(`/api/outreach/${prospect.id}/history`)
      setMessages(response.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  async function handleGenerateAll() {
    setSending(true)
    try {
      await apiClient.post(`/api/outreach/send/${prospect.id}`, { channel: 'all' })
      toast.success('Outreach generated — email sent, DM copy ready')
      setTimeout(fetchHistory, 2500)
    } catch {
      toast.error('Failed to generate outreach')
    } finally {
      setSending(false)
    }
  }

  function copyToClipboard(text, id) {
    navigator.clipboard.writeText(text)
    setCopiedId(id)
    toast.success('Copied to clipboard!')
    setTimeout(() => setCopiedId(null), 2000)
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center p-12">
        <div className="w-6 h-6 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  const emailMessages = messages.filter((m) => m.channel === 'email')
  const instagramDMs = messages.filter((m) => m.channel === 'instagram_dm')
  const hasOutreach = messages.length > 0

  return (
    <div className="p-5 space-y-5">

      {/* Generate button */}
      {!hasOutreach && (
        <div className="text-center py-4">
          <p className="text-sm text-slate-500 mb-4">
            Claude will write a personalised email and Instagram DM using the content audit.
            The email sends automatically. The DM copy is ready to paste.
          </p>
          <button
            onClick={handleGenerateAll}
            disabled={sending}
            className="px-5 py-2.5 bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors"
          >
            {sending ? 'Generating...' : 'Generate & Send Outreach'}
          </button>
        </div>
      )}

      {/* Instagram DM copy-paste block */}
      {instagramDMs.filter((m) => m.status === 'pending').map((dm) => (
        <div key={dm.id} className="bg-pink-50 border border-pink-200 rounded-lg p-4">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-pink-600">Instagram DM</span>
              <span className="text-xs text-pink-400">— copy and paste manually</span>
            </div>
            <button
              onClick={() => copyToClipboard(dm.body, dm.id)}
              className="text-xs font-medium px-2.5 py-1 bg-pink-600 hover:bg-pink-700 text-white rounded-md transition-colors"
            >
              {copiedId === dm.id ? 'Copied!' : 'Copy'}
            </button>
          </div>
          <p className="text-sm text-slate-700 whitespace-pre-wrap leading-relaxed">{dm.body}</p>
          {prospect.instagram_url && (
            <a
              href={prospect.instagram_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 mt-3 text-xs text-pink-600 hover:underline"
            >
              Open @{prospect.instagram_handle} on Instagram →
            </a>
          )}
        </div>
      ))}

      {/* Email history */}
      {emailMessages.length > 0 && (
        <div>
          <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">Emails</h3>
          <div className="space-y-2">
            {emailMessages.map((msg) => (
              <MessageItem key={msg.id} message={msg} onCopy={copyToClipboard} copiedId={copiedId} />
            ))}
          </div>
        </div>
      )}

      {/* Regenerate button if outreach already exists */}
      {hasOutreach && (
        <button
          onClick={handleGenerateAll}
          disabled={sending}
          className="w-full py-2 border border-slate-200 text-slate-500 hover:bg-slate-50 disabled:opacity-50 text-sm rounded-lg transition-colors"
        >
          {sending ? 'Generating...' : 'Regenerate Outreach'}
        </button>
      )}
    </div>
  )
}

function MessageItem({ message, onCopy, copiedId }) {
  const [expanded, setExpanded] = useState(false)
  const badge = CHANNEL_BADGES[message.channel]

  const statusColors = {
    sent: 'text-blue-500',
    delivered: 'text-green-500',
    opened: 'text-purple-600',
    replied: 'text-green-700 font-semibold',
    bounced: 'text-red-500',
    failed: 'text-red-500',
    pending: 'text-slate-400',
  }

  return (
    <div className="border border-slate-200 rounded-lg overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between p-3 hover:bg-slate-50 transition-colors text-left"
      >
        <div className="flex items-center gap-2 min-w-0">
          <span className={`text-xs px-1.5 py-0.5 rounded border font-medium flex-shrink-0 ${badge?.color}`}>
            {badge?.label}
          </span>
          <span className="text-sm text-slate-600 truncate">
            {message.subject || message.body?.slice(0, 50) + '...'}
          </span>
        </div>
        <div className="flex items-center gap-2 flex-shrink-0 ml-2">
          <span className={`text-xs ${statusColors[message.status] || 'text-slate-400'}`}>
            {message.status}
          </span>
          <svg
            className={`w-4 h-4 text-slate-400 transition-transform ${expanded ? 'rotate-180' : ''}`}
            fill="none" viewBox="0 0 24 24" stroke="currentColor"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </div>
      </button>

      {expanded && (
        <div className="p-3 border-t border-slate-100 bg-slate-50 space-y-3">
          <div className="flex justify-end">
            <button
              onClick={() => onCopy(message.body, message.id + '_body')}
              className="text-xs text-slate-500 hover:text-slate-700"
            >
              {copiedId === message.id + '_body' ? 'Copied!' : 'Copy text'}
            </button>
          </div>
          <p className="text-sm text-slate-700 whitespace-pre-wrap leading-relaxed">{message.body}</p>

          {/* Reply thread */}
          {message.reply_text && (
            <div className="bg-white border border-slate-200 rounded-lg p-3">
              <div className="flex items-center gap-2 mb-1.5">
                <span className="text-xs font-semibold text-slate-500">Their reply</span>
                {message.reply_sentiment && (
                  <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${SENTIMENT_COLORS[message.reply_sentiment] || ''}`}>
                    {message.reply_sentiment}
                  </span>
                )}
              </div>
              <p className="text-sm text-slate-700 italic">"{message.reply_text}"</p>
            </div>
          )}

          {message.sent_at && (
            <p className="text-xs text-slate-400">
              Sent {formatDistanceToNow(new Date(message.sent_at), { addSuffix: true })}
            </p>
          )}
        </div>
      )}
    </div>
  )
}
