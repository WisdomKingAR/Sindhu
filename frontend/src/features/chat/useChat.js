import { useCallback, useRef, useState } from 'react'
import { askQuestion } from '../../shared/api/client.js'
import { loadFontFor } from '../../shared/i18n/languages.js'
import { getSessionId } from '../../shared/session.js'

export const MAX_LENGTH = 500

// A turn is one question and what came back for it.
export function useChat(language) {
  const [turns, setTurns] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [pending, setPending] = useState(false)
  const busy = useRef(false)
  const counter = useRef(0)

  const run = useCallback(async (turn) => {
    busy.current = true
    setPending(true)
    const update = (patch) =>
      setTurns((list) => list.map((item) => (item.id === turn.id ? { ...item, ...patch } : item)))
    update({ status: 'loading', error: null })
    try {
      const response = await askQuestion({
        sessionId: getSessionId(),
        message: turn.question,
        language: turn.language,
      })
      loadFontFor(response.language)
      update({
        status: 'done',
        response,
        // The detected language only describes the question when nothing was forced.
        questionLang: turn.questionLang ?? (turn.language === 'auto' ? response.language : null),
      })
      if (response.type === 'answer') setSelectedId(turn.id)
      return true
    } catch (error) {
      update({ status: 'error', error: error.code ?? 'INTERNAL_ERROR' })
      return false
    } finally {
      busy.current = false
      setPending(false)
    }
  }, [])

  const send = useCallback(
    (text, questionLang = null) => {
      const question = text.trim().slice(0, MAX_LENGTH)
      if (!question || busy.current) return Promise.resolve(false)
      counter.current += 1
      const turn = {
        id: `turn-${counter.current}`,
        question,
        questionLang,
        language,
        status: 'loading',
      }
      setTurns((list) => [...list, turn])
      return run(turn)
    },
    [language, run],
  )

  const retry = useCallback((turn) => (busy.current ? null : run(turn)), [run])

  return { turns, selectedId, select: setSelectedId, pending, send, retry }
}
