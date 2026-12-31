import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { toAnswer } from '../../shared/api/client.js'
import { I18nProvider } from '../../shared/i18n/I18nContext.jsx'
import Turn from '../chat/Turn.jsx'

afterEach(cleanup)

const web = {
  text: 'Some <script>window.hacked = 1</script> **text**',
  links: [
    { title: 'Good page', url: 'https://example.org/a' },
    { title: 'Plain page', url: 'http://example.org/b' },
    { title: 'Script page', url: 'javascript:alert(1)' },
  ],
  ours: 'Our figure is elsewhere.',
}
const show = (body, lang = 'en') =>
  render(
    <I18nProvider lang={lang}>
      <Turn
        turn={{
          id: 't1',
          question: 'q',
          status: 'done',
          response: toAnswer({ type: 'refuse', language: 'en', text: 'I cannot answer that.', ...body }),
        }}
      />
    </I18nProvider>,
  )

describe('web search card', () => {
  it('shows under a refusal with its warning and our line', () => {
    show({ web })
    expect(screen.getByText('I cannot answer that.')).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'From a web search' })).toBeTruthy()
    expect(
      screen.getByText('Written by AI. Not checked. Not from our data. Your question was sent to Groq.'),
    ).toBeTruthy()
    expect(screen.getByText('From our data')).toBeTruthy()
    expect(screen.getByText('Our figure is elsewhere.')).toBeTruthy()
  })

  it('keeps script and markup as inert text', () => {
    const { container } = show({ web })
    expect(screen.getByText(web.text)).toBeTruthy()
    expect(container.querySelector('script, strong')).toBeNull()
  })

  it('keeps only https links and names the site', () => {
    show({ web })
    const links = screen.getAllByRole('link')
    expect(links).toHaveLength(1)
    expect(links[0].getAttribute('href')).toBe('https://example.org/a')
    expect(links[0].getAttribute('target')).toBe('_blank')
    expect(links[0].getAttribute('rel')).toBe('noopener noreferrer')
    expect(links[0].textContent).toContain('example.org')
    expect(screen.queryByText('Plain page')).toBeNull()
  })

  it('has no line from our data when there is none', () => {
    show({ web: { ...web, ours: null } })
    expect(screen.queryByText('From our data')).toBeNull()
  })

  it.each([
    ['hi', 'वेब खोज से'],
    ['mr', 'वेब शोधातून'],
  ])('is labelled in %s', (lang, heading) => {
    show({ web }, lang)
    expect(screen.getByRole('heading', { name: heading })).toBeTruthy()
  })

  it.each([
    ['without the field', {}],
    ['with a broken field', { web: { text: '', links: 'x' } }],
    ['on an answer', { type: 'answer', web }],
  ])('is absent %s', (_, body) => {
    show(body)
    expect(screen.queryByRole('heading', { name: 'From a web search' })).toBeNull()
  })
})
