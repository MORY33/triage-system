import { useState, useRef } from 'react'

export function useVoice(API, fetchIssues, fetchStats, selectedId, setDetail) {
  const [briefingPlaying, setBriefingPlaying] = useState(false)
  const [voiceState, setVoiceState] = useState('idle')
  const [voiceResult, setVoiceResult] = useState(null)
  const mediaRecorderRef = useRef(null)
  const chunksRef = useRef([])

  const handleBriefing = async () => {
    setBriefingPlaying(true)
    try {
      const res = await fetch(`${API}/api/briefing`, { cache: 'no-store' })
      if (!res.ok) throw new Error('Briefing failed')
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const audio = new Audio(url)
      audio.onended = () => { setBriefingPlaying(false); URL.revokeObjectURL(url) }
      audio.onerror = () => { setBriefingPlaying(false); URL.revokeObjectURL(url) }
      audio.play().catch(() => { setBriefingPlaying(false); URL.revokeObjectURL(url) })
    } catch (e) {
      console.error('Briefing error', e)
      setBriefingPlaying(false)
    }
  }

  const handleVoiceCommand = async () => {
    if (voiceState === 'recording') {
      mediaRecorderRef.current?.stop()
      return
    }
    if (voiceState !== 'idle') return
    setVoiceResult(null)

    let stream
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    } catch (e) {
      setVoiceResult({ error: 'Brak dostępu do mikrofonu.' })
      return
    }

    const recorder = new MediaRecorder(stream)
    mediaRecorderRef.current = recorder
    chunksRef.current = []

    recorder.ondataavailable = e => { if (e.data.size > 0) chunksRef.current.push(e.data) }
    recorder.onstop = async () => {
      stream.getTracks().forEach(t => t.stop())
      setVoiceState('processing')
      const blob = new Blob(chunksRef.current, { type: 'audio/webm' })
      const form = new FormData()
      form.append('audio', blob, 'command.webm')
      try {
        const res = await fetch(`${API}/api/voice-command`, { method: 'POST', body: form })
        if (!res.ok) {
          const err = await res.json().catch(() => ({ detail: 'Błąd serwera' }))
          setVoiceResult({ error: err.detail })
        } else {
          const data = await res.json()
          setVoiceResult({ transcript: data.transcript, confirmation: data.confirmation })
          await fetchIssues()
          await fetchStats()
          if (selectedId) {
            const r = await fetch(`${API}/api/issues/${selectedId}`)
            setDetail(await r.json())
          }
        }
      } catch (e) {
        setVoiceResult({ error: 'Nie udało się połączyć z serwerem.' })
      } finally {
        setVoiceState('idle')
      }
    }

    recorder.start()
    setVoiceState('recording')
  }

  return {
    briefingPlaying,
    voiceState,
    voiceResult, setVoiceResult,
    handleBriefing,
    handleVoiceCommand,
  }
}
