import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store/authStore'
import api from '../utils/api'
import { PlayCircle, FileText, Clock, CheckCircle, TrendingUp, Upload, ChevronRight } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'

interface Interview {
  id: number
  job_role: string
  status: string
  interview_type: string
  created_at: string
}

const statusColors: Record<string, string> = {
  pending: 'bg-yellow-500/10 text-yellow-400 border-yellow-500/30',
  in_progress: 'bg-blue-500/10 text-blue-400 border-blue-500/30',
  completed: 'bg-green-500/10 text-green-400 border-green-500/30',
  cancelled: 'bg-red-500/10 text-red-400 border-red-500/30',
}

export default function DashboardPage() {
  const { user } = useAuthStore()
  const navigate = useNavigate()
  const [interviews, setInterviews] = useState<Interview[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get('/interview/my-interviews')
      .then((r) => setInterviews(r.data))
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [])

  const stats = {
    total: interviews.length,
    completed: interviews.filter((i) => i.status === 'completed').length,
    inProgress: interviews.filter((i) => i.status === 'in_progress').length,
  }

  return (
    <div className="p-8 max-w-6xl mx-auto">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-white">
          Welcome back, {user?.full_name?.split(' ')[0]} 👋
        </h1>
        <p className="text-slate-400 mt-1">Here's your interview activity</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-3 gap-4 mb-8">
        {[
          { label: 'Total Interviews', value: stats.total, icon: FileText, color: 'text-primary-400' },
          { label: 'Completed', value: stats.completed, icon: CheckCircle, color: 'text-green-400' },
          { label: 'In Progress', value: stats.inProgress, icon: Clock, color: 'text-yellow-400' },
        ].map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="card">
            <div className="flex items-center justify-between mb-3">
              <p className="text-sm text-slate-400">{label}</p>
              <Icon className={`w-5 h-5 ${color}`} />
            </div>
            <p className="text-3xl font-bold text-white">{value}</p>
          </div>
        ))}
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-2 gap-4 mb-8">
        <button
          onClick={() => navigate('/upload-resume')}
          className="card hover:border-primary-600/50 transition-all cursor-pointer text-left group"
        >
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 bg-primary-600/20 rounded-xl flex items-center justify-center group-hover:bg-primary-600/30 transition-all">
              <Upload className="w-6 h-6 text-primary-400" />
            </div>
            <div className="flex-1">
              <p className="font-semibold text-white">Upload Resume</p>
              <p className="text-sm text-slate-400">Let AI analyze your profile</p>
            </div>
            <ChevronRight className="w-5 h-5 text-slate-600 group-hover:text-slate-400 transition-all" />
          </div>
        </button>

        <button
          onClick={() => navigate('/setup-interview')}
          className="card hover:border-accent-600/50 transition-all cursor-pointer text-left group"
        >
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 bg-accent-600/20 rounded-xl flex items-center justify-center group-hover:bg-accent-600/30 transition-all">
              <PlayCircle className="w-6 h-6 text-accent-400" />
            </div>
            <div className="flex-1">
              <p className="font-semibold text-white">Start Interview</p>
              <p className="text-sm text-slate-400">Begin an AI-powered session</p>
            </div>
            <ChevronRight className="w-5 h-5 text-slate-600 group-hover:text-slate-400 transition-all" />
          </div>
        </button>
      </div>

      {/* Recent Interviews */}
      <div>
        <h2 className="text-lg font-semibold text-white mb-4">Recent Interviews</h2>
        {loading ? (
          <div className="card flex items-center justify-center h-32">
            <div className="animate-spin w-6 h-6 border-2 border-primary-500 border-t-transparent rounded-full" />
          </div>
        ) : interviews.length === 0 ? (
          <div className="card text-center py-12">
            <TrendingUp className="w-12 h-12 text-slate-600 mx-auto mb-3" />
            <p className="text-slate-400">No interviews yet. Start your first one!</p>
            <button
              onClick={() => navigate('/setup-interview')}
              className="btn-primary mt-4 inline-flex"
            >
              Start Interview
            </button>
          </div>
        ) : (
          <div className="space-y-3">
            {interviews.map((interview) => (
              <div
                key={interview.id}
                className="card hover:border-slate-700 transition-all cursor-pointer group"
                onClick={() =>
                  interview.status === 'completed'
                    ? navigate(`/report/${interview.id}`)
                    : navigate(`/interview/${interview.id}`)
                }
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 bg-slate-800 rounded-xl flex items-center justify-center">
                      <FileText className="w-5 h-5 text-slate-400" />
                    </div>
                    <div>
                      <p className="font-semibold text-white">{interview.job_role}</p>
                      <p className="text-sm text-slate-400">
                        {interview.interview_type} • {formatDistanceToNow(new Date(interview.created_at), { addSuffix: true })}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className={`badge border ${statusColors[interview.status] || 'bg-slate-700 text-slate-300'}`}>
                      {interview.status.replace('_', ' ')}
                    </span>
                    <ChevronRight className="w-4 h-4 text-slate-600 group-hover:text-slate-400 transition-all" />
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
