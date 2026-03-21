import { createContext, useContext, useState, useEffect } from 'react'
import { supabase } from '@/lib/supabaseClient'
import apiClient from '@/lib/apiClient'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // Check for existing session
    const token = localStorage.getItem('access_token')
    const savedProfile = localStorage.getItem('user_profile')
    if (token && savedProfile) {
      try {
        setProfile(JSON.parse(savedProfile))
        setUser({ token })
      } catch {
        localStorage.removeItem('access_token')
        localStorage.removeItem('user_profile')
      }
    }
    setLoading(false)
  }, [])

  async function login(email, password) {
    const response = await apiClient.post('/api/auth/login', { email, password })
    const data = response.data

    localStorage.setItem('access_token', data.access_token)
    const profileData = {
      user_id: data.user_id,
      email: data.email,
      role: data.role,
      board_owner: data.board_owner,
    }
    localStorage.setItem('user_profile', JSON.stringify(profileData))
    setUser({ token: data.access_token })
    setProfile(profileData)
    return profileData
  }

  async function logout() {
    try {
      await apiClient.post('/api/auth/logout')
    } catch {}
    localStorage.removeItem('access_token')
    localStorage.removeItem('user_profile')
    setUser(null)
    setProfile(null)
  }

  const isAdmin = profile?.role === 'admin'

  return (
    <AuthContext.Provider value={{ user, profile, loading, login, logout, isAdmin }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
