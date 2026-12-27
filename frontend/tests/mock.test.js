import { describe, expect, it } from 'vitest'
import { toAnswer } from '../src/shared/api/client.js'
import { buildReply } from '../src/shared/api/mock.js'
import { STRINGS } from '../src/shared/i18n/strings.js'

const ask = (message, language = 'auto') => toAnswer(buildReply(message, language))

describe('mock replies', () => {
  const examples = Object.values(STRINGS).flatMap((set) => set.examples)

  it.each(examples)('answers the example "%s"', (question) => {
    expect(ask(question).type).toBe('answer')
  })

  it('every suggestion it offers leads to an answer', () => {
    for (const language of ['en', 'hi', 'mr']) {
      const offered = [
        ...ask('Is groundwater safe?', language).suggestions,
        ...ask('zzz', language).suggestions,
      ]
      expect(offered.length).toBeGreaterThan(0)
      for (const question of offered) expect(ask(question, language).type, question).toBe('answer')
    }
  })

  it('answers in the language of the question, unless one is chosen', () => {
    expect(ask('नाशिक जिल्ह्यात भूजल किती सुरक्षित आहे?').language).toBe('mr')
    expect(ask('जलगाँव के कौन से तालुके अति-दोहित हैं?').language).toBe('hi')
    expect(ask('नाशिक जिल्ह्यात भूजल किती सुरक्षित आहे?', 'en').language).toBe('en')
  })

  it('labels every reply as sample', () => {
    expect(ask('Compare Pune and Nashik').warnings[0]).toMatch(/sample/i)
  })

  it('cites no source for the made-up ocean profile', () => {
    const answer = ask('Salinity with depth in the Arabian Sea')
    expect(answer.chart.kind).toBe('profile')
    expect(answer.sources).toEqual([])
    expect(answer.warnings.join(' ')).toMatch(/made-up/i)
  })

  it('refuses a forecast', () => {
    expect(ask('Will Pune run out of water in 2030?').type).toBe('refuse')
  })

  it('has the same interface strings in all three languages', () => {
    const keys = Object.keys(STRINGS.en).sort()
    expect(Object.keys(STRINGS.hi).sort()).toEqual(keys)
    expect(Object.keys(STRINGS.mr).sort()).toEqual(keys)
  })
})
