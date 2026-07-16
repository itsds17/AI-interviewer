import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import api from '../utils/api'

interface User {
  id: number
  email: string
  full_name: string
  role: string
}

interface AuthState {
  user: User | null
  token: string | null
  isAuthenticated: boolean
  login: (email: string, password: string) => Promise<void>
  register: (data: { email: string; full_name: string; password: string; role: string }) => Promise<void>
  logout: () => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      isAuthenticated: false,

      login: async (email, password) => {
        const res = await api.post('/auth/login', { email, password })
        const { access_token, user } = res.data
        set({ token: access_token, user, isAuthenticated: true })
        api.defaults.headers.common['Authorization'] = `Bearer ${access_token}`
      },

      register: async (data) => {
        const res = await api.post('/auth/register', data)
        const { access_token, user } = res.data
        set({ token: access_token, user, isAuthenticated: true })
        api.defaults.headers.common['Authorization'] = `Bearer ${access_token}`
      },

      logout: () => {
        set({ user: null, token: null, isAuthenticated: false })
        delete api.defaults.headers.common['Authorization']
      },
    }),
    {
      name: 'ai-interviewer-auth',
      onRehydrateStorage: () => (state) => {
        if (state?.token) {
          api.defaults.headers.common['Authorization'] = `Bearer ${state.token}`
        }
      },
    }
  )
)
