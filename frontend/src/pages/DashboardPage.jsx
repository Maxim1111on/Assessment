import { useState } from 'react'
import { useAuth } from '@/context/AuthContext'
import { useBoard } from '@/context/BoardContext'
import KanbanBoard from '@/components/board/KanbanBoard'
import ProspectDrawer from '@/components/prospect/ProspectDrawer'
import AddProspectModal from '@/components/modals/AddProspectModal'
import BoardTabs from '@/components/board/BoardTabs'

export default function DashboardPage() {
  const { profile, logout, isAdmin } = useAuth()
  const { activeBoard, setActiveBoard, refetch } = useBoard()
  const [selectedProspect, setSelectedProspect] = useState(null)
  const [showAddModal, setShowAddModal] = useState(false)

  function handleBoardChange(board) {
    if (!isAdmin && profile?.board_owner && profile.board_owner !== board) return
    setActiveBoard(board)
  }

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Top bar */}
      <header className="bg-white border-b border-slate-200 px-4 h-14 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-3">
          <div className="flex items-center justify-center w-7 h-7 rounded-lg bg-brand-600">
            <svg className="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          </div>
          <span className="font-semibold text-slate-900 text-sm">Hypnotiic</span>
        </div>

        <BoardTabs
          activeBoard={activeBoard}
          onBoardChange={handleBoardChange}
          isAdmin={isAdmin}
          userBoard={profile?.board_owner}
        />

        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowAddModal(true)}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-brand-600 hover:bg-brand-700 text-white text-xs font-medium rounded-lg transition-colors"
          >
            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
            Add Prospect
          </button>

          <div className="flex items-center gap-2 pl-2 border-l border-slate-200">
            <span className="text-xs text-slate-500">{profile?.email}</span>
            <button
              onClick={logout}
              className="text-xs text-slate-400 hover:text-slate-600 transition-colors"
            >
              Sign out
            </button>
          </div>
        </div>
      </header>

      {/* Board */}
      <main className="flex-1 overflow-hidden">
        <KanbanBoard onCardClick={setSelectedProspect} />
      </main>

      {/* Prospect drawer */}
      {selectedProspect && (
        <ProspectDrawer
          prospect={selectedProspect}
          onClose={() => setSelectedProspect(null)}
          onUpdate={refetch}
        />
      )}

      {/* Add prospect modal */}
      {showAddModal && (
        <AddProspectModal
          onClose={() => setShowAddModal(false)}
          onAdded={() => {
            setShowAddModal(false)
            refetch()
          }}
        />
      )}
    </div>
  )
}
