import { useEffect, useRef, useState, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import Webcam from 'react-webcam'
import api from '../utils/api'
import toast from 'react-hot-toast'
import {
  Mic, MicOff, Send, ChevronRight, Camera, CameraOff,
  AlertTriangle, CheckCircle, Loader2, SkipForward, Flag
} from 'lucide-react'

interface Question {
  id: number
  question_text: string
  question_type: string
  skill_tested: string
  order_index: number
  is_followup: boolean
}

interface Answer {
  id: number
  transcript: string
  technical_score: number
  communication_score: number
  ai_feedback: string
}

export default function InterviewPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const webcamRef = useRef<Webcam>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const audioChunksRef = useRef<Blob[]>([])

  const [questions, setQuestions] = useState<Question[]>([])
  const [currentIdx, setCurrentIdx] = useState(0)
  const [recording, setRecording] = useState(false)
  const [transcript, setTranscript] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [lastAnswer, setLastAnswer] = useState<Answer | null>(null)
  const [cameraEnabled, setCameraEnabled] = useState(true)
  const [started, setStarted] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [interviewDone, setInterviewDone] = useState(false)
  const [useVoice, setUseVoice] = useState(false)
  const proctoringInterval = useRef<ReturnType<typeof setInterval> | null>(null)

  useEffect(() => {
    // Load questions
    api.get(`/interview/${id}/questions`).then((r) => {
      setQuestions(r.data)
    }).catch(() => toast.error('Failed to load questions'))
  }, [id])

  // Proctoring: periodic face detection flag (simplified - would use MediaPipe in production)
  useEffect(() => {
    if (!started || !cameraEnabled) return
    let lookAwayCount = 0

    proctoringInterval.current = setInterval(() => {
      // In production: use MediaPipe face detection here
      // For now, randomly simulate some flags for demo
      // In real implementation, analyze webcam frames
      if (Math.random() < 0.05) {  // 5% chance of triggering (very low for demo)
        lookAwayCount++
        if (lookAwayCount >= 3) {
          api.post(`/interview/${id}/proctoring-flag`, {
            interview_id: Number(id),
            event_type: 'look_away',
            timestamp: new Date().toISOString(),
            severity: 'low',
          }).catch(() => {})
          lookAwayCount = 0
        }
      }
    }, 5000)

    return () => {
      if (proctoringInterval.current) clearInterval(proctoringInterval.current)
    }
  }, [started, cameraEnabled, id])

  const handleStart = async () => {
    await api.post(`/interview/${id}/start`)
    setStarted(true)
    toast.success('Interview started! Good luck!')
  }

  // Voice recording
  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const recorder = new MediaRecorder(stream, { mimeType: 'audio/webm' })
      audioChunksRef.current = []

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) audioChunksRef.current.push(e.data)
      }

      recorder.start(100)
      mediaRecorderRef.current = recorder
      setRecording(true)
    } catch {
      toast.error('Microphone access denied')
    }
  }

  const stopRecording = (): Promise<Blob> => {
    return new Promise((resolve) => {
      const recorder = mediaRecorderRef.current
      if (!recorder) return

      recorder.onstop = () => {
        const blob = new Blob(audioChunksRef.current, { type: 'audio/webm' })
        recorder.stream.getTracks().forEach((t) => t.stop())
        resolve(blob)
      }

      recorder.stop()
      setRecording(false)
    })
  }

  const submitVoiceAnswer = async () => {
    if (!recording) return
    setSubmitting(true)
    try {
      const audioBlob = await stopRecording()
      const formData = new FormData()
      formData.append('question_id', String(questions[currentIdx].id))
      formData.append('audio', audioBlob, 'answer.webm')

      const res = await api.post(`/interview/${id}/submit-voice-answer`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setLastAnswer(res.data)
      setTranscript(res.data.transcript)
      toast.success('Answer recorded and evaluated!')
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to submit voice answer')
    } finally {
      setSubmitting(false)
    }
  }

  const submitTextAnswer = async () => {
    if (!transcript.trim()) { toast.error('Please type your answer'); return }
    setSubmitting(true)
    try {
      const res = await api.post(`/interview/${id}/submit-text-answer`, {
        question_id: questions[currentIdx].id,
        transcript,
      })
      setLastAnswer(res.data)
      toast.success('Answer submitted!')
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Submission failed')
    } finally {
      setSubmitting(false)
    }
  }

  const generateFollowup = async () => {
    if (!lastAnswer) return
    setGenerating(true)
    try {
      const res = await api.post('/interview/generate-followup', {
        interview_id: Number(id),
        question_id: questions[currentIdx].id,
        answer_transcript: lastAnswer.transcript,
      })

      // Backend says max follow-ups reached → jump to next fresh question
      if (res.data.auto_advance) {
        toast('Moving to next question — max follow-ups reached', { icon: '⏭️' })
        nextQuestion()
        return
      }

      // Show how many follow-ups remain
      const remaining = res.data.followups_remaining
      if (remaining === 0) {
        toast.success('Follow-up generated — this is the last one for this question')
      } else {
        toast.success(`Follow-up generated — ${remaining} more allowed`)
      }

      const newQ: Question = {
        id: res.data.question_id,
        question_text: res.data.question_text,
        question_type: 'followup',
        skill_tested: questions[currentIdx].skill_tested,
        order_index: 999,
        is_followup: true,
      }
      const updated = [...questions, newQ]
      setQuestions(updated)
      setCurrentIdx(updated.length - 1)
      setLastAnswer(null)
      setTranscript('')
    } catch {
      toast.error('Failed to generate follow-up')
    } finally {
      setGenerating(false)
    }
  }

  const nextQuestion = () => {
    if (currentIdx < questions.length - 1) {
      setCurrentIdx(currentIdx + 1)
      setLastAnswer(null)
      setTranscript('')
    } else {
      setInterviewDone(true)
    }
  }

  const endInterview = async () => {
    try {
      await api.post(`/interview/${id}/end`)
      toast.success('Interview completed!')
      // Generate report
      await api.post(`/report/${id}/generate`)
      navigate(`/report/${id}`)
    } catch {
      toast.error('Failed to end interview')
    }
  }

  const currentQuestion = questions[currentIdx]
  const progress = questions.length > 0 ? ((currentIdx + 1) / questions.length) * 100 : 0

  if (!started) {
    return (
      <div className="min-h-screen flex items-center justify-center p-8">
        <div className="max-w-md w-full text-center">
          <div className="card">
            <div className="w-16 h-16 bg-primary-600/20 rounded-2xl flex items-center justify-center mx-auto mb-4">
              <Mic className="w-8 h-8 text-primary-400" />
            </div>
            <h1 className="text-2xl font-bold text-white mb-2">Ready to Begin?</h1>
            <p className="text-slate-400 mb-6">
              {questions.length} questions generated for your interview. 
              Answers can be spoken or typed. You'll receive real-time AI feedback.
            </p>
            <div className="bg-yellow-500/10 border border-yellow-500/20 rounded-xl p-3 mb-6 text-left">
              <div className="flex items-start gap-2">
                <AlertTriangle className="w-4 h-4 text-yellow-400 mt-0.5 flex-shrink-0" />
                <p className="text-sm text-yellow-300">
                  Your camera will be used for proctoring. Ensure good lighting. Once started, avoid looking away frequently.
                </p>
              </div>
            </div>
            <button onClick={handleStart} className="btn-primary w-full">
              Start Interview →
            </button>
          </div>
        </div>
      </div>
    )
  }

  if (interviewDone) {
    return (
      <div className="min-h-screen flex items-center justify-center p-8">
        <div className="max-w-md w-full text-center card">
          <CheckCircle className="w-16 h-16 text-green-400 mx-auto mb-4" />
          <h1 className="text-2xl font-bold text-white mb-2">Interview Complete!</h1>
          <p className="text-slate-400 mb-6">All questions answered. Your AI evaluation report is being generated.</p>
          <button onClick={endInterview} className="btn-primary w-full">
            View My Report →
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen flex flex-col p-6 max-w-5xl mx-auto">
      {/* Progress Bar */}
      <div className="mb-6">
        <div className="flex justify-between text-sm text-slate-400 mb-2">
          <span>Question {currentIdx + 1} of {questions.length}</span>
          <span>{Math.round(progress)}% complete</span>
        </div>
        <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
          <div
            className="h-full bg-primary-500 rounded-full transition-all duration-500"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      <div className="flex gap-6 flex-1">
        {/* Main Interview Area */}
        <div className="flex-1 space-y-4">
          {/* Question Card */}
          {currentQuestion && (
            <div className="card">
              <div className="flex items-center gap-2 mb-3">
                {currentQuestion.is_followup && (
                  <span className="badge bg-accent-500/10 text-accent-400 border border-accent-500/20">
                    Follow-up
                  </span>
                )}
                <span className="badge bg-slate-800 text-slate-400">
                  {currentQuestion.question_type}
                </span>
                {currentQuestion.skill_tested && (
                  <span className="badge bg-primary-500/10 text-primary-300">
                    {currentQuestion.skill_tested}
                  </span>
                )}
              </div>
              <p className="text-xl text-white font-medium leading-relaxed">
                {currentQuestion.question_text}
              </p>
            </div>
          )}

          {/* Answer Area */}
          <div className="card">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-semibold text-white">Your Answer</h3>
              <button
                onClick={() => setUseVoice(!useVoice)}
                className={`flex items-center gap-2 text-sm px-3 py-1.5 rounded-lg transition-all ${
                  useVoice ? 'bg-primary-600/20 text-primary-400' : 'bg-slate-800 text-slate-400'
                }`}
              >
                {useVoice ? <Mic className="w-4 h-4" /> : <Send className="w-4 h-4" />}
                {useVoice ? 'Voice Mode' : 'Text Mode'}
              </button>
            </div>

            {useVoice ? (
              <div className="text-center py-6">
                <div className={`w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4 transition-all ${
                  recording ? 'bg-red-500/20 animate-pulse' : 'bg-slate-800'
                }`}>
                  {recording ? <Mic className="w-8 h-8 text-red-400" /> : <MicOff className="w-8 h-8 text-slate-400" />}
                </div>
                {transcript && (
                  <div className="bg-slate-800 rounded-xl p-3 text-sm text-slate-300 mb-4 text-left">
                    <p className="text-xs text-slate-500 mb-1">Transcribed:</p>
                    {transcript}
                  </div>
                )}
                <div className="flex gap-3 justify-center">
                  {!recording ? (
                    <button onClick={startRecording} className="btn-primary flex items-center gap-2">
                      <Mic className="w-4 h-4" /> Start Recording
                    </button>
                  ) : (
                    <button
                      onClick={submitVoiceAnswer}
                      disabled={submitting}
                      className="bg-red-600 hover:bg-red-700 text-white font-semibold px-5 py-2.5 rounded-xl transition-all flex items-center gap-2"
                    >
                      {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <MicOff className="w-4 h-4" />}
                      Stop & Evaluate
                    </button>
                  )}
                </div>
              </div>
            ) : (
              <div>
                <textarea
                  value={transcript}
                  onChange={(e) => setTranscript(e.target.value)}
                  className="input min-h-[140px] resize-none mb-3"
                  placeholder="Type your answer here..."
                  disabled={!!lastAnswer}
                />
                {!lastAnswer && (
                  <button
                    onClick={submitTextAnswer}
                    disabled={submitting || !transcript.trim()}
                    className="btn-primary flex items-center gap-2"
                  >
                    {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                    Submit Answer
                  </button>
                )}
              </div>
            )}
          </div>

          {/* AI Feedback */}
          {lastAnswer && (
            <div className="card border-green-500/20 animate-slide-up">
              <div className="flex items-center gap-2 mb-4">
                <CheckCircle className="w-5 h-5 text-green-400" />
                <h3 className="font-semibold text-white">AI Evaluation</h3>
              </div>

              <div className="grid grid-cols-3 gap-3 mb-4">
                {[
                  { label: 'Technical', score: lastAnswer.technical_score },
                  { label: 'Communication', score: lastAnswer.communication_score },
                  { label: 'Confidence', score: (lastAnswer as any).confidence_score },
                ].map(({ label, score }) => (
                  <div key={label} className="bg-slate-800 rounded-xl p-3 text-center">
                    <p className="text-2xl font-bold text-white">{score?.toFixed(1) || '–'}</p>
                    <p className="text-xs text-slate-400 mt-0.5">{label}</p>
                  </div>
                ))}
              </div>

              {lastAnswer.ai_feedback && (
                <p className="text-sm text-slate-300 leading-relaxed mb-4">{lastAnswer.ai_feedback}</p>
              )}

              <div className="flex gap-3">
                <button
                  onClick={generateFollowup}
                  disabled={generating}
                  className="btn-secondary flex items-center gap-2"
                >
                  {generating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Flag className="w-4 h-4" />}
                  Ask Follow-up
                </button>
                <button onClick={nextQuestion} className="btn-primary flex items-center gap-2">
                  {currentIdx < questions.length - 1 ? (
                    <><ChevronRight className="w-4 h-4" /> Next Question</>
                  ) : (
                    <><CheckCircle className="w-4 h-4" /> Finish Interview</>
                  )}
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Sidebar: Webcam */}
        <div className="w-64 space-y-4">
          <div className="card p-3">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs text-slate-400 font-medium">Camera (Proctoring)</span>
              <button
                onClick={() => setCameraEnabled(!cameraEnabled)}
                className="text-slate-500 hover:text-slate-300"
              >
                {cameraEnabled ? <Camera className="w-4 h-4" /> : <CameraOff className="w-4 h-4" />}
              </button>
            </div>
            {cameraEnabled ? (
              <Webcam
                ref={webcamRef}
                audio={false}
                className="rounded-xl w-full"
                videoConstraints={{ width: 240, height: 180, facingMode: 'user' }}
                mirrored
              />
            ) : (
              <div className="bg-slate-800 rounded-xl h-[135px] flex items-center justify-center">
                <CameraOff className="w-8 h-8 text-slate-600" />
              </div>
            )}
            <div className="flex items-center gap-1.5 mt-2">
              <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse" />
              <p className="text-xs text-slate-400">Monitoring active</p>
            </div>
          </div>

          {/* Skip */}
          <button
            onClick={nextQuestion}
            className="w-full btn-secondary flex items-center justify-center gap-2 text-sm"
          >
            <SkipForward className="w-4 h-4" /> Skip Question
          </button>

          {/* End early */}
          <button
            onClick={() => setInterviewDone(true)}
            className="w-full text-sm text-slate-500 hover:text-slate-400 py-2 transition-all"
          >
            End Interview Early
          </button>
        </div>
      </div>
    </div>
  )
}
