import { useState, useEffect } from 'react'
import apiClient from '@/lib/apiClient'

export default function AuditPanel({ prospectId }) {
  const [audit, setAudit] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchAudit()
  }, [prospectId])

  async function fetchAudit() {
    setLoading(true)
    try {
      const response = await apiClient.get(`/api/audits/${prospectId}`)
      setAudit(response.data)
    } catch (err) {
      if (err.response?.status !== 404) console.error(err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center p-12">
        <div className="w-6 h-6 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  if (!audit) {
    return (
      <div className="p-5 text-center">
        <div className="w-12 h-12 bg-slate-100 rounded-full flex items-center justify-center mx-auto mb-3">
          <svg className="w-6 h-6 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
        </div>
        <p className="text-sm font-medium text-slate-700">No audit yet</p>
        <p className="text-xs text-slate-500 mt-1">Run a content audit from the Detail tab</p>
      </div>
    )
  }

  return (
    <div className="p-5 space-y-5">
      {/* Scores */}
      <div className="grid grid-cols-2 gap-3">
        <ScoreCard label="Overall Score" score={audit.overall_score} max={100} />
        <ScoreCard label="Hook Quality" score={audit.hook_quality_score} max={10} />
      </div>

      {/* One-line insight */}
      {audit.one_line_insight && (
        <div className="bg-brand-50 border border-brand-200 rounded-lg p-4">
          <p className="text-xs font-semibold text-brand-600 uppercase tracking-wider mb-1">Key Insight</p>
          <p className="text-sm text-slate-800 italic">"{audit.one_line_insight}"</p>
        </div>
      )}

      {/* Top weakness */}
      {audit.top_weakness && (
        <div>
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-1">Top Weakness</p>
          <p className="text-sm text-slate-700">{audit.top_weakness}</p>
        </div>
      )}

      {/* Engagement pattern */}
      {audit.engagement_pattern && (
        <div>
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-1">Engagement Pattern</p>
          <p className="text-sm text-slate-700">{audit.engagement_pattern}</p>
        </div>
      )}

      {/* Content breakdown */}
      {audit.content_type_breakdown && (
        <div>
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Content Mix</p>
          <div className="space-y-1.5">
            {Object.entries(audit.content_type_breakdown).map(([type, pct]) => (
              <div key={type} className="flex items-center gap-2 text-xs">
                <span className="w-28 text-slate-500 capitalize">{type.replace('_', ' ')}</span>
                <div className="flex-1 bg-slate-100 rounded-full h-1.5">
                  <div
                    className="bg-brand-500 h-1.5 rounded-full"
                    style={{ width: pct }}
                  />
                </div>
                <span className="text-slate-600 w-8 text-right">{pct}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Full audit text */}
      {audit.full_audit_text && (
        <div>
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Full Audit</p>
          <p className="text-sm text-slate-700 whitespace-pre-wrap leading-relaxed">{audit.full_audit_text}</p>
        </div>
      )}

      <p className="text-xs text-slate-400 pt-2 border-t border-slate-100">
        {audit.posts_analyzed} posts analysed · Audited {new Date(audit.audited_at).toLocaleDateString()}
      </p>
    </div>
  )
}

function ScoreCard({ label, score, max }) {
  const pct = score != null ? Math.round((score / max) * 100) : 0
  const color = pct >= 70 ? 'text-green-600' : pct >= 40 ? 'text-amber-600' : 'text-red-500'

  return (
    <div className="bg-slate-50 rounded-lg p-3 text-center">
      <p className="text-xs text-slate-500 mb-1">{label}</p>
      <p className={`text-2xl font-bold ${color}`}>
        {score != null ? score : '—'}
        <span className="text-sm font-normal text-slate-400">/{max}</span>
      </p>
    </div>
  )
}
