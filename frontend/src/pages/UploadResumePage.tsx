import { useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { useNavigate } from 'react-router-dom'
import api from '../utils/api'
import toast from 'react-hot-toast'
import { Upload, FileText, CheckCircle, X, Loader2, ArrowRight } from 'lucide-react'

interface ParsedResume {
  name?: string
  email?: string
  skills?: string[]
  education?: any[]
  experience?: any[]
  projects?: any[]
}

export default function UploadResumePage() {
  const navigate = useNavigate()
  const [file, setFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [parsed, setParsed] = useState<ParsedResume | null>(null)
  const [resumeId, setResumeId] = useState<number | null>(null)

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles[0]) {
      setFile(acceptedFiles[0])
      setParsed(null)
    }
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'application/msword': ['.doc'],
    },
    maxFiles: 1,
    maxSize: 10 * 1024 * 1024,
  })

  const handleUpload = async () => {
    if (!file) return
    setUploading(true)
    const formData = new FormData()
    formData.append('file', file)

    try {
      const res = await api.post('/resume/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setParsed(res.data.parsed_data)
      setResumeId(res.data.id)
      toast.success('Resume uploaded and analyzed!')
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="p-8 max-w-3xl mx-auto">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-white">Upload Resume</h1>
        <p className="text-slate-400 mt-1">AI will parse and extract your skills, experience, and projects</p>
      </div>

      {/* Dropzone */}
      {!parsed && (
        <div
          {...getRootProps()}
          className={`border-2 border-dashed rounded-2xl p-12 text-center cursor-pointer transition-all ${
            isDragActive
              ? 'border-primary-500 bg-primary-500/5'
              : 'border-slate-700 hover:border-slate-500 hover:bg-slate-800/50'
          }`}
        >
          <input {...getInputProps()} />
          <Upload className="w-12 h-12 text-slate-500 mx-auto mb-4" />
          {file ? (
            <div>
              <p className="text-white font-semibold">{file.name}</p>
              <p className="text-sm text-slate-400 mt-1">{(file.size / 1024).toFixed(1)} KB</p>
            </div>
          ) : (
            <div>
              <p className="text-white font-semibold">Drop your resume here</p>
              <p className="text-sm text-slate-400 mt-1">or click to browse — PDF, DOCX supported</p>
            </div>
          )}
        </div>
      )}

      {file && !parsed && (
        <div className="flex gap-3 mt-4">
          <button
            onClick={handleUpload}
            disabled={uploading}
            className="btn-primary flex items-center gap-2"
          >
            {uploading ? (
              <><Loader2 className="w-4 h-4 animate-spin" /> Analyzing...</>
            ) : (
              <><Upload className="w-4 h-4" /> Upload & Analyze</>
            )}
          </button>
          <button onClick={() => setFile(null)} className="btn-secondary flex items-center gap-2">
            <X className="w-4 h-4" /> Remove
          </button>
        </div>
      )}

      {/* Parsed Result */}
      {parsed && (
        <div className="space-y-4 animate-fade-in">
          <div className="flex items-center gap-3 mb-6">
            <CheckCircle className="w-6 h-6 text-green-400" />
            <h2 className="text-lg font-semibold text-white">Resume Analyzed Successfully</h2>
          </div>

          {/* Name & Email */}
          <div className="card">
            <h3 className="text-sm font-semibold text-slate-400 uppercase tracking-wider mb-3">Profile</h3>
            <p className="text-xl font-bold text-white">{parsed.name}</p>
            {parsed.email && <p className="text-slate-400 mt-1">{parsed.email}</p>}
          </div>

          {/* Skills */}
          {parsed.skills && parsed.skills.length > 0 && (
            <div className="card">
              <h3 className="text-sm font-semibold text-slate-400 uppercase tracking-wider mb-3">
                Skills ({parsed.skills.length})
              </h3>
              <div className="flex flex-wrap gap-2">
                {parsed.skills.map((skill) => (
                  <span key={skill} className="badge bg-primary-500/10 text-primary-300 border border-primary-500/20">
                    {skill}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Experience */}
          {parsed.experience && parsed.experience.length > 0 && (
            <div className="card">
              <h3 className="text-sm font-semibold text-slate-400 uppercase tracking-wider mb-3">
                Experience ({parsed.experience.length})
              </h3>
              <div className="space-y-3">
                {parsed.experience.map((exp, i) => (
                  <div key={i} className="border-l-2 border-primary-600 pl-4">
                    <p className="font-semibold text-white">{exp.title}</p>
                    <p className="text-sm text-slate-400">{exp.company} • {exp.duration}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Projects */}
          {parsed.projects && parsed.projects.length > 0 && (
            <div className="card">
              <h3 className="text-sm font-semibold text-slate-400 uppercase tracking-wider mb-3">
                Projects ({parsed.projects.length})
              </h3>
              <div className="space-y-3">
                {parsed.projects.map((proj, i) => (
                  <div key={i}>
                    <p className="font-semibold text-white">{proj.name}</p>
                    <p className="text-sm text-slate-400">{proj.description}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="flex gap-3">
            <button
              onClick={() => navigate(`/setup-interview?resume_id=${resumeId}`)}
              className="btn-primary flex items-center gap-2"
            >
              Start Interview <ArrowRight className="w-4 h-4" />
            </button>
            <button onClick={() => { setFile(null); setParsed(null) }} className="btn-secondary">
              Upload Another
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
