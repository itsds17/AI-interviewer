import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import api from '../utils/api'
import {
  RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, Tooltip, Cell
} from 'recharts'
import { CheckCircle, XCircle, AlertCircle, Download, ArrowLeft, TrendingUp } from 'lucide-react'

interface Report {
  id: number
  interview_id: number
  technical_score: number
  communication_score: number
  confidence_score: number
  problem_solving_score: number
  overall_score: number
  recommendation: string
  strengths: string[]
  weaknesses: string[]
  detailed_feedback: string
  skill_scores: Record<string, number>
  generated_at: string
}

const recommendationConfig: Record<string, { color: string; bg: string; icon: typeof CheckCircle; label: string }> = {
  'Strong Hire': { color: 'text-green-400', bg: 'bg-green-500/10 border-green-500/30', icon: CheckCircle, label: 'Strong Hire' },
  'Hire': { color: 'text-blue-400', bg: 'bg-blue-500/10 border-blue-500/30', icon: CheckCircle, label: 'Hire' },
  'Maybe': { color: 'text-yellow-400', bg: 'bg-yellow-500/10 border-yellow-500/30', icon: AlertCircle, label: 'Maybe' },
  'No Hire': { color: 'text-red-400', bg: 'bg-red-500/10 border-red-500/30', icon: XCircle, label: 'No Hire' },
}

const scoreColor = (score: number) => {
  if (score >= 8) return '#10b981'
  if (score >= 6) return '#3b82f6'
  if (score >= 4) return '#f59e0b'
  return '#ef4444'
}

export default function ReportPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [report, setReport] = useState<Report | null>(null)
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)

  useEffect(() => {
    const load = async () => {
      try {
        const res = await api.get(`/report/${id}`)
        setReport(res.data)
      } catch (err: any) {
        if (err.response?.status === 404) {
          // Generate report
          setGenerating(true)
          try {
            const gen = await api.post(`/report/${id}/generate`)
            setReport(gen.data)
          } catch {
            // Handle error
          } finally {
            setGenerating(false)
          }
        }
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [id])

  if (loading || generating) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="w-12 h-12 border-2 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-slate-400">{generating ? 'Generating your evaluation report...' : 'Loading report...'}</p>
        </div>
      </div>
    )
  }

  if (!report) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <XCircle className="w-12 h-12 text-red-400 mx-auto mb-3" />
          <p className="text-white">Report not found</p>
          <button onClick={() => navigate('/dashboard')} className="btn-secondary mt-4">
            Back to Dashboard
          </button>
        </div>
      </div>
    )
  }

  const rec = recommendationConfig[report.recommendation] || recommendationConfig['Maybe']
  const RecIcon = rec.icon

  const radarData = [
    { subject: 'Technical', score: report.technical_score, fullMark: 10 },
    { subject: 'Communication', score: report.communication_score, fullMark: 10 },
    { subject: 'Confidence', score: report.confidence_score, fullMark: 10 },
    { subject: 'Problem Solving', score: report.problem_solving_score, fullMark: 10 },
  ]

  const skillData = Object.entries(report.skill_scores || {}).map(([name, score]) => ({ name, score }))

  return (
    <div className="p-8 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <button
            onClick={() => navigate('/dashboard')}
            className="flex items-center gap-2 text-slate-400 hover:text-white mb-3 transition-all"
          >
            <ArrowLeft className="w-4 h-4" /> Back to Dashboard
          </button>
          <h1 className="text-2xl font-bold text-white">Interview Report</h1>
          <p className="text-slate-400 mt-1">AI-generated evaluation</p>
        </div>
        <button className="btn-secondary flex items-center gap-2">
          <Download className="w-4 h-4" /> Export PDF
        </button>
      </div>

      {/* Overall Score + Recommendation */}
      <div className="grid grid-cols-3 gap-4 mb-6">
        <div className="card col-span-1 text-center">
          <p className="text-sm text-slate-400 mb-2">Overall Score</p>
          <p className={`text-5xl font-black`} style={{ color: scoreColor(report.overall_score) }}>
            {report.overall_score.toFixed(1)}
          </p>
          <p className="text-slate-400 text-sm mt-1">out of 10</p>
        </div>

        <div className={`card col-span-2 border ${rec.bg} flex items-center gap-4`}>
          <div className={`w-14 h-14 rounded-2xl flex items-center justify-center ${rec.bg}`}>
            <RecIcon className={`w-8 h-8 ${rec.color}`} />
          </div>
          <div>
            <p className="text-sm text-slate-400 mb-1">Recommendation</p>
            <p className={`text-3xl font-black ${rec.color}`}>{report.recommendation}</p>
          </div>
        </div>
      </div>

      {/* Score Cards */}
      <div className="grid grid-cols-4 gap-3 mb-6">
        {[
          { label: 'Technical', score: report.technical_score },
          { label: 'Communication', score: report.communication_score },
          { label: 'Confidence', score: report.confidence_score },
          { label: 'Problem Solving', score: report.problem_solving_score },
        ].map(({ label, score }) => (
          <div key={label} className="card text-center">
            <p className="text-xs text-slate-400 mb-2">{label}</p>
            <p className="text-2xl font-bold" style={{ color: scoreColor(score) }}>
              {score.toFixed(1)}
            </p>
            <div className="h-1 bg-slate-800 rounded-full mt-2 overflow-hidden">
              <div
                className="h-full rounded-full transition-all"
                style={{ width: `${score * 10}%`, backgroundColor: scoreColor(score) }}
              />
            </div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-2 gap-4 mb-6">
        {/* Radar */}
        <div className="card">
          <h3 className="font-semibold text-white mb-4 flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-primary-400" />
            Competency Radar
          </h3>
          <ResponsiveContainer width="100%" height={220}>
            <RadarChart data={radarData}>
              <PolarGrid stroke="#1e293b" />
              <PolarAngleAxis dataKey="subject" tick={{ fill: '#94a3b8', fontSize: 12 }} />
              <Radar name="Score" dataKey="score" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.3} />
            </RadarChart>
          </ResponsiveContainer>
        </div>

        {/* Skill Scores */}
        {skillData.length > 0 && (
          <div className="card">
            <h3 className="font-semibold text-white mb-4">Skill Breakdown</h3>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={skillData} layout="vertical">
                <XAxis type="number" domain={[0, 10]} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis dataKey="name" type="category" tick={{ fill: '#94a3b8', fontSize: 11 }} width={80} />
                <Tooltip
                  contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8 }}
                  labelStyle={{ color: '#fff' }}
                />
                <Bar dataKey="score" radius={[0, 4, 4, 0]}>
                  {skillData.map((entry, i) => (
                    <Cell key={i} fill={scoreColor(entry.score)} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* Strengths & Weaknesses */}
      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="card">
          <h3 className="font-semibold text-white mb-3 flex items-center gap-2">
            <CheckCircle className="w-4 h-4 text-green-400" /> Strengths
          </h3>
          <ul className="space-y-2">
            {report.strengths.map((s, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-slate-300">
                <span className="text-green-400 mt-0.5">✓</span> {s}
              </li>
            ))}
          </ul>
        </div>
        <div className="card">
          <h3 className="font-semibold text-white mb-3 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-yellow-400" /> Areas to Improve
          </h3>
          <ul className="space-y-2">
            {report.weaknesses.map((w, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-slate-300">
                <span className="text-yellow-400 mt-0.5">△</span> {w}
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Detailed Feedback */}
      <div className="card">
        <h3 className="font-semibold text-white mb-3">Detailed Feedback</h3>
        <p className="text-slate-300 leading-relaxed">{report.detailed_feedback}</p>
      </div>
    </div>
  )
}
