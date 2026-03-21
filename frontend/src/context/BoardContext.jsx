import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { supabase } from '@/lib/supabaseClient'
import apiClient from '@/lib/apiClient'
import { KANBAN_COLUMNS } from '@/lib/constants'
import toast from 'react-hot-toast'

const BoardContext = createContext(null)

export function BoardProvider({ children }) {
  const [prospects, setProspects] = useState([])
  const [loading, setLoading] = useState(true)
  const [activeBoard, setActiveBoard] = useState('max')

  const fetchProspects = useCallback(async (boardOwner) => {
    setLoading(true)
    try {
      const response = await apiClient.get('/api/prospects', {
        params: { board_owner: boardOwner },
      })
      setProspects(response.data)
    } catch (err) {
      console.error('Failed to fetch prospects:', err)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchProspects(activeBoard)
  }, [activeBoard, fetchProspects])

  // Supabase real-time subscription
  useEffect(() => {
    const channel = supabase
      .channel('prospects_changes')
      .on(
        'postgres_changes',
        { event: '*', schema: 'public', table: 'prospects' },
        (payload) => {
          if (payload.eventType === 'INSERT') {
            if (payload.new.board_owner === activeBoard) {
              setProspects((prev) => [...prev, payload.new])
            }
          } else if (payload.eventType === 'UPDATE') {
            setProspects((prev) =>
              prev.map((p) => (p.id === payload.new.id ? payload.new : p))
            )
          } else if (payload.eventType === 'DELETE') {
            setProspects((prev) => prev.filter((p) => p.id !== payload.old.id))
          }
        }
      )
      .subscribe()

    return () => supabase.removeChannel(channel)
  }, [activeBoard])

  // Group prospects by status for each column
  const columnProspects = KANBAN_COLUMNS.reduce((acc, col) => {
    acc[col.id] = prospects
      .filter((p) => p.status === col.id)
      .sort((a, b) => a.position - b.position)
    return acc
  }, {})

  async function moveProspect(prospectId, newStatus, newPosition) {
    // Optimistic update
    const snapshot = [...prospects]
    setProspects((prev) =>
      prev.map((p) =>
        p.id === prospectId ? { ...p, status: newStatus, position: newPosition } : p
      )
    )

    try {
      await apiClient.patch(`/api/prospects/${prospectId}/move`, {
        status: newStatus,
        position: newPosition,
      })
    } catch (err) {
      // Rollback on failure
      setProspects(snapshot)
      toast.error('Failed to move card')
    }
  }

  async function addProspect(data) {
    const response = await apiClient.post('/api/prospects', {
      ...data,
      board_owner: activeBoard,
    })
    setProspects((prev) => [...prev, response.data])
    return response.data
  }

  async function updateProspect(id, data) {
    const response = await apiClient.patch(`/api/prospects/${id}`, data)
    setProspects((prev) => prev.map((p) => (p.id === id ? response.data : p)))
    return response.data
  }

  async function deleteProspect(id) {
    await apiClient.delete(`/api/prospects/${id}`)
    setProspects((prev) => prev.filter((p) => p.id !== id))
  }

  return (
    <BoardContext.Provider
      value={{
        prospects,
        columnProspects,
        loading,
        activeBoard,
        setActiveBoard,
        moveProspect,
        addProspect,
        updateProspect,
        deleteProspect,
        refetch: () => fetchProspects(activeBoard),
      }}
    >
      {children}
    </BoardContext.Provider>
  )
}

export function useBoard() {
  const ctx = useContext(BoardContext)
  if (!ctx) throw new Error('useBoard must be used within BoardProvider')
  return ctx
}
