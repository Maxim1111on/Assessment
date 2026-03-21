import { useState } from 'react'
import { useBoard } from '@/context/BoardContext'
import toast from 'react-hot-toast'

export default function AddProspectModal({ onClose, onAdded }) {
  const { addProspect, activeBoard } = useBoard()
  const [loading, setLoading] = useState(false)
  const [form, setForm] = useState({
    name: '',
    business_name: '',
    niche: '',
    email: '',
    instagram_handle: '',
    linkedin_url: '',
    website_url: '',
    follower_count: '',
    notes: '',
  })

  function handleChange(e) {
    setForm((prev) => ({ ...prev, [e.target.name]: e.target.value }))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    if (!form.name.trim()) return
    setLoading(true)
    try {
      const data = {
        ...form,
        board_owner: activeBoard,
        follower_count: form.follower_count ? parseInt(form.follower_count) : undefined,
      }
      // Remove empty strings
      Object.keys(data).forEach((k) => {
        if (data[k] === '' || data[k] === undefined) delete data[k]
      })
      await addProspect(data)
      toast.success('Prospect added')
      onAdded()
    } catch {
      toast.error('Failed to add prospect')
    } finally {
      setLoading(false)
    }
  }

  const fields = [
    { name: 'name', label: 'Name *', type: 'text', placeholder: 'John Smith', required: true },
    { name: 'business_name', label: 'Business', type: 'text', placeholder: 'JSmith Coaching' },
    { name: 'niche', label: 'Niche', type: 'text', placeholder: 'Business Coach' },
    { name: 'email', label: 'Email', type: 'email', placeholder: 'john@example.com' },
    { name: 'instagram_handle', label: 'Instagram', type: 'text', placeholder: 'johnsmith_coach' },
    { name: 'linkedin_url', label: 'LinkedIn URL', type: 'url', placeholder: 'https://linkedin.com/in/...' },
    { name: 'website_url', label: 'Website', type: 'url', placeholder: 'https://...' },
    { name: 'follower_count', label: 'Followers', type: 'number', placeholder: '50000' },
  ]

  return (
    <>
      <div className="fixed inset-0 bg-black/30 z-50 flex items-center justify-center px-4">
        <div className="bg-white rounded-xl w-full max-w-md shadow-2xl">
          {/* Header */}
          <div className="flex items-center justify-between px-5 py-4 border-b border-slate-200">
            <h2 className="text-base font-semibold text-slate-900">Add Prospect</h2>
            <button
              onClick={onClose}
              className="p-1.5 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg"
            >
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="p-5">
            <div className="grid grid-cols-2 gap-3">
              {fields.map((field) => (
                <div key={field.name} className={field.name === 'name' ? 'col-span-2' : ''}>
                  <label className="block text-xs font-medium text-slate-600 mb-1">{field.label}</label>
                  <input
                    name={field.name}
                    type={field.type}
                    placeholder={field.placeholder}
                    required={field.required}
                    value={form[field.name]}
                    onChange={handleChange}
                    className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-transparent"
                  />
                </div>
              ))}
              <div className="col-span-2">
                <label className="block text-xs font-medium text-slate-600 mb-1">Notes</label>
                <textarea
                  name="notes"
                  rows={2}
                  placeholder="Any notes..."
                  value={form.notes}
                  onChange={handleChange}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-transparent resize-none"
                />
              </div>
            </div>

            <div className="flex gap-2 mt-4">
              <button
                type="button"
                onClick={onClose}
                className="flex-1 py-2 border border-slate-200 text-slate-600 text-sm font-medium rounded-lg hover:bg-slate-50 transition-colors"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={loading}
                className="flex-1 py-2 bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors"
              >
                {loading ? 'Adding...' : 'Add Prospect'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </>
  )
}
