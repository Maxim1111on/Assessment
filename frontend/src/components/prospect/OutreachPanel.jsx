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

  async function handleSendEmail() {
    setSending(true)
    try {
      await apiClient.post(`/api/outreach/send/${prospect.id}`, { channel: 'email' })
      toast.success('Email queued for sending')
      setTimeout(fetchHistory, 2000)
    } catch {
      toast.error('Failed to send email')
    } finally {
      setSending(false)
    }
  }

  async function handleGenerateOutreach() {
    setSending(true)
    try {
      await apiClient.post(`/api/outreach/send/${prospect.id}`, { channel: 'instagram_dm' })
      toast.success('Outreach generated')
      setTimeout(fetchHistory, 2000)
    } catch {
      toast.error('Failed to generate outreach')
    } finally {
      setSending(false)
    }
  }

  function copyToClipboard(text, id) {
    navigator.clipboard.writeText(text)
    setCopiedId(id)
    toast.success('Copied!')
    setTimeout(() => setCopiedId(null), 2000)
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center p-12">
        <div className="w-6 h-6 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  const instagramDMs = messages.filter((m) => m.channel === 'instagram_dm' && m.status === 'pending')

  return (
    <div className="p-5 space-y-5">
      {/* Actions */}
      <div className="flex gap-2">
        {prospect.email && (
          <button
            onClick={handleSendEmail}
            disabled={sending}
            className="flex-1 py-2 px-3 bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors"
          >
            Send Email
          </button>
        )}
        <button
          onClick={handleGenerateOutreach}
          disabled={sending}
          className="flex-1 py-2 px-3 border border-slate-200 hover:bg-slate-50 disabled:opacity-50 text-slate-700 text-sm font-medium rounded-lg transition-colors"
        >
          Generate DM Copy
        </button>
      </div>

      {/* Instagram DM copy to paste */}
      {instagramDMs.map((dm) => (
        <div key={dm.id} className="bg-pink-50 border border-pink-200 rounded-lg p-4">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-semibold text-pink-600">Instagram DM — Copy & Paste</span>
            <button
              onClick={() => copyToClipboard(dm.body, dm.id)}
              className="text-xs text-pink-600 hover:text-pink-700 font-medium"
            >
              {copiedId === dm.id ? 'Copied!' : 'Copy'}
            </button>
          </div>
          <p className="text-sm text-slate-700 whitespace-pre-wrap">{dm.body}</p>
        </div>
      ))}

      {/* Message history */}
      {messages.length === 0 ? (
        <div className="text-center py-6">
          <p className="text-sm text-slate-500">No outreach sent yet</p>
        </div>
      ) : (
        <div>
          <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">History</h3>
          <div className="space-y-3">
            {messages.filter((m) => m.status !== 'pending').map((msg) => (
              <MessageItem key={msg.id} message={msg} />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function MessageItem({ message }) {
  const [expanded, setExpanded] = useState(false)
  const badge = CHANNEL_BADGES[message.channel]
  const statusColor = {
    sent: 'text-blue-600',
    delivered: 'text-green-600',
    opened: 'text-purple-600',
    replied: 'text-green-700 font-medium',
    bounced: 'text-red-500',
    failed: 'text-red-500',
  }[message.status] || 'text-slate-500'

  return (
    <div className="border border-slate-200 rounded-lg overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between p-3 hover:bg-slate-50 transition-colors text-left"
      >
        <div className="flex items-center gap-2">
          <span className={`text-xs px-1.5 py-0.5 rounded border font-medium ${badge?.color}`}>
            {badge?.label}
          </span>
          {message.subject && (
            <span className="text-sm text-slate-700 truncate max-w-48">{message.subject}</span>
          )}
          {!message.subject && (
            <span className="text-sm text-slate-500 truncate max-w-48">{message.body.slice(0, 50)}...</span>
          )}
        </div>
        <div className="flex items-center gap-2 flex-shrink-0">
          <span className={`text-xs ${statusColor}`}>{message.status}</span>
          <svg
            className={`w-4 h-4 text-slate-400 transition-transform ${expanded ? 'rotate-180' : ''}`}
            fill="none" viewBox="0 0 24 24" stroke="currentColor"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </div>
      </button>

      {expanded && (
        <div className="p-3 border-t border-slate-200 bg-slate-50 space-y-3">
          <p className="text-sm text-slate-700 whitespace-pre-wrap">{message.body}</p>

          {message.reply_text && (
            <div className="bg-white border border-slate-200 rounded-lg p-3">
              <div className="flex items-center gap-2 mb-1">
                <span className="text-xs font-semibold text-slate-500">Their reply</span>
                {message.reply_sentiment && (
                  <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${SENTIMENT_COLORS[message.reply_sentiment]}`}>
                    {message.reply_sentiment}
                  </span>
                )}
              </div>
              <p className="text-sm text-slate-700">{message.reply_text}</p>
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
