import { useState, useEffect, useCallback } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useDropzone } from 'react-dropzone'
import api from '../utils/api'
import toast from 'react-hot-toast'
import { Briefcase, FileText, Cpu, Users, Layers, Loader2, ArrowRight, Upload, X, CheckCircle } from 'lucide-react'
import clsx from 'clsx'

const interviewTypes = [
  { value: 'technical', label: 'Technical', icon: Cpu, desc: 'Coding, system design, algorithms' },
  { value: 'hr', label: 'HR / Behavioral', icon: Users, desc: 'Situational, culture fit, goals' },
  { value: 'mixed', label: 'Mixed', icon: Layers, desc: '60% technical, 40% behavioral' },
]

export default function InterviewSetupPage() {
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [jobRole, setJobRole] = useState('')
  const [jobDescriptionText, setJobDescriptionText] = useState('')
  const [jdFile, setJdFile] = useState<File | null>(null)
  const [jdInputMode, setJdInputMode] = useState<'paste' | 'upload'>('paste')
  const [interviewType, setInterviewType] = useState('mixed')
  const [resumeId, setResumeId] = useState<number | null>(null)
  const [resumes, setResumes] = useState<any[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const rid = params.get('resume_id')
    if (rid) setResumeId(Number(rid))
    api.get('/resume/my-resumes').then((r) => setResumes(r.data)).catch(() => {})
  }, [params])

  // JD file dropzone
  const onDropJD = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles[0]) setJdFile(acceptedFiles[0])
  }, [])

  const { getRootProps: getJDRootProps, getInputProps: getJDInputProps, isDragActive: isJDDragActive } = useDropzone({
    onDrop: onDropJD,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'text/plain': ['.txt'],
    },
    maxFiles: 1,
    maxSize: 5 * 1024 * 1024,
  })

  const handleCreate = async () => {
    if (!jobRole.trim()) { toast.error('Please enter a job role'); return }

    const hasJD = jdInputMode === 'paste' ? jobDescriptionText.trim() : jdFile
    if (!hasJD) {
      toast.error('Please provide a Job Description — it improves question quality significantly')
      return
    }

    setLoading(true)
    try {
      // If JD is a file, send as multipart; otherwise send JSON
      let res
      if (jdInputMode === 'upload' && jdFile) {
        const formData = new FormData()
        formData.append('job_role', jobRole)
        formData.append('interview_type', interviewType)
        if (resumeId) formData.append('resume_id', String(resumeId))
        formData.append('jd_file', jdFile)
        res = await api.post('/interview/create-with-jd', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        })
      } else {
        res = await api.post('/interview/create', {
          job_role: jobRole,
          job_description: jobDescriptionText,
          interview_type: interviewType,
          resume_id: resumeId || null,
        })
      }
      toast.success('Questions generated from your Resume + JD!')
      navigate(`/interview/${res.data.id}`)
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to create interview')
    } finally {
      setLoading(false)
    }
  }

  const jdProvided = jdInputMode === 'paste' ? jobDescriptionText.trim().length > 0 : !!jdFile

  return (
    <div className="p-8 max-w-2xl mx-auto">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-white">Set Up Interview</h1>
        <p className="text-slate-400 mt-1">AI generates questions from your Resume + Job Description</p>
      </div>

      <div className="space-y-6">
        {/* Job Role */}
        <div>
          <label className="label">Job Role *</label>
          <div className="relative">
            <Briefcase className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <input
              value={jobRole}
              onChange={(e) => setJobRole(e.target.value)}
              className="input pl-10"
              placeholder="e.g. Senior AI Engineer, ML Scientist, LLM Researcher"
            />
          </div>
        </div>

        {/* Resume */}
        <div>
          <label className="label">Resume {resumes.length === 0 ? '(no resumes uploaded yet)' : '(optional)'}</label>
          <div className="relative">
            <FileText className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <select
              value={resumeId ?? ''}
              onChange={(e) => setResumeId(e.target.value ? Number(e.target.value) : null)}
              className="input pl-10"
            >
              <option value="">No resume — use JD only</option>
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>{r.filename}</option>
              ))}
            </select>
          </div>
          {resumes.length === 0 && (
            <p className="text-xs text-slate-500 mt-1.5">
              <span
                className="text-primary-400 cursor-pointer hover:underline"
                onClick={() => navigate('/upload-resume')}
              >
                Upload your resume
              </span>{' '}
              for personalised questions based on your actual skills and projects.
            </p>
          )}
        </div>

        {/* ── JD Section ── */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <label className="label mb-0">
              Job Description *{' '}
              <span className="text-primary-400 font-normal">(required — used to generate targeted questions)</span>
            </label>
          </div>

          {/* Toggle paste / upload */}
          <div className="flex gap-2 mb-3">
            {(['paste', 'upload'] as const).map((mode) => (
              <button
                key={mode}
                type="button"
                onClick={() => { setJdInputMode(mode); setJdFile(null); setJobDescriptionText('') }}
                className={clsx(
                  'px-4 py-1.5 rounded-lg text-sm font-medium transition-all border',
                  jdInputMode === mode
                    ? 'bg-primary-600/20 border-primary-500 text-primary-300'
                    : 'bg-slate-800 border-slate-700 text-slate-400 hover:border-slate-500'
                )}
              >
                {mode === 'paste' ? '✏️  Paste Text' : '📄  Upload File'}
              </button>
            ))}
          </div>

          {jdInputMode === 'paste' ? (
            <textarea
              value={jobDescriptionText}
              onChange={(e) => setJobDescriptionText(e.target.value)}
              className="input min-h-[160px] resize-y font-mono text-sm"
              placeholder="Paste the full job description here...

Example:
We are looking for a Senior AI Engineer with experience in:
• LLM fine-tuning and prompt engineering
• RAG pipelines using LangChain / LlamaIndex
• Python, FastAPI, and cloud deployment (AWS / GCP)
..."
            />
          ) : (
            <div>
              {!jdFile ? (
                <div
                  {...getJDRootProps()}
                  className={clsx(
                    'border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all',
                    isJDDragActive
                      ? 'border-primary-500 bg-primary-500/5'
                      : 'border-slate-700 hover:border-slate-500 hover:bg-slate-800/50'
                  )}
                >
                  <input {...getJDInputProps()} />
                  <Upload className="w-8 h-8 text-slate-500 mx-auto mb-3" />
                  <p className="text-white font-medium">Drop JD file here</p>
                  <p className="text-sm text-slate-400 mt-1">PDF, DOCX, or TXT — max 5 MB</p>
                </div>
              ) : (
                <div className="flex items-center gap-3 p-4 bg-green-500/10 border border-green-500/20 rounded-xl">
                  <CheckCircle className="w-5 h-5 text-green-400 flex-shrink-0" />
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-white truncate">{jdFile.name}</p>
                    <p className="text-xs text-slate-400">{(jdFile.size / 1024).toFixed(1)} KB</p>
                  </div>
                  <button onClick={() => setJdFile(null)} className="text-slate-400 hover:text-red-400 transition-all">
                    <X className="w-4 h-4" />
                  </button>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Interview Type */}
        <div>
          <label className="label">Interview Type</label>
          <div className="grid grid-cols-3 gap-3">
            {interviewTypes.map(({ value, label, icon: Icon, desc }) => (
              <button
                key={value}
                type="button"
                onClick={() => setInterviewType(value)}
                className={clsx(
                  'p-4 rounded-xl border text-left transition-all',
                  interviewType === value
                    ? 'border-primary-500 bg-primary-500/10'
                    : 'border-slate-700 bg-slate-800/50 hover:border-slate-600'
                )}
              >
                <Icon className={clsx('w-5 h-5 mb-2', interviewType === value ? 'text-primary-400' : 'text-slate-400')} />
                <p className={clsx('font-semibold text-sm', interviewType === value ? 'text-white' : 'text-slate-300')}>
                  {label}
                </p>
                <p className="text-xs text-slate-500 mt-0.5">{desc}</p>
              </button>
            ))}
          </div>
        </div>

        {/* Info box — shows what AI will use */}
        <div className={clsx(
          'rounded-xl p-4 border text-sm transition-all',
          resumeId && jdProvided
            ? 'bg-green-500/10 border-green-500/20 text-green-300'
            : jdProvided
            ? 'bg-accent-600/10 border-accent-600/20 text-accent-300'
            : 'bg-slate-800 border-slate-700 text-slate-400'
        )}>
          {resumeId && jdProvided
            ? '✅ AI will generate questions grounded in both your Resume AND the Job Description — maximum personalisation.'
            : jdProvided
            ? '⚡ AI will generate questions from the Job Description. Add your resume for even more tailored questions.'
            : '📋 Provide a Job Description (required) so the AI can generate role-specific questions.'}
        </div>

        <button
          onClick={handleCreate}
          disabled={loading || !jobRole.trim() || !jdProvided}
          className="btn-primary w-full flex items-center justify-center gap-2"
        >
          {loading ? (
            <><Loader2 className="w-4 h-4 animate-spin" /> Generating Questions from Resume + JD...</>
          ) : (
            <>Generate Questions & Start Interview <ArrowRight className="w-4 h-4" /></>
          )}
        </button>
      </div>
    </div>
  )
}
