import { render, screen } from '@testing-library/react'
import { it, expect, vi, afterEach } from 'vitest'
import { useReducedMotion } from 'motion/react'
import { Results } from './Results'
import { fixtureIndex } from '../test/fixture'
import { at, forestDomain, vsRuleRows, mainSolvers, overallOf } from '../lib/results'

vi.mock('motion/react', async (orig) => ({ ...(await orig<typeof import('motion/react')>()), useReducedMotion: vi.fn(() => false) }))

afterEach(() => vi.mocked(useReducedMotion).mockReturnValue(false))

const rows = (c: HTMLElement) => [...c.querySelectorAll<HTMLElement>('.frow')]

it('heading comes from heroAnswer', () => {
  render(<Results data={fixtureIndex()} />)
  expect(screen.getByRole('heading', { name: 'Only the strongest models.' })).toBeInTheDocument()
})

it('shows only the agents that stand out from the rule, and counts the rest', () => {
  const { container } = render(<Results data={fixtureIndex()} />)
  expect(rows(container).map((r) => r.dataset.strength)).toEqual(['clear'])
  expect(container.querySelector('.after')).toHaveTextContent("The other agent can't be told apart from the rule.")
  expect(rows(container)[0]).toHaveTextContent('Claude Opus 5.5')
  expect(rows(container)[0]).toHaveTextContent('+0.90')
})

it('a suggestive row carries the tag', () => {
  const d = fixtureIndex()
  const p = d.paired.find((x) => x.a === 'agent-v1-nemotron')!
  p.ci = [0.1, 0.7]
  p.p = 0.09
  const { container } = render(<Results data={d} />)
  const r = rows(container)[1]
  expect(r.dataset.strength).toBe('suggestive')
  expect(r).toHaveTextContent('suggestive')
  expect(rows(container)[0]).not.toHaveTextContent('suggestive')
})

it('shows the best agents when none stands out', () => {
  const d = fixtureIndex()
  d.paired.forEach((p) => { p.ci = [-0.2, 0.6] })
  const { container } = render(<Results data={d} />)
  expect(rows(container).map((r) => r.dataset.strength)).toEqual(['none', 'none'])
  expect(container.querySelector('.after')).not.toHaveTextContent('The other')
})

it('under reduced motion bars render at their final width', () => {
  vi.mocked(useReducedMotion).mockReturnValue(true)
  const d = fixtureIndex()
  const { container } = render(<Results data={d} />)
  const list = vsRuleRows(d, mainSolvers(d, overallOf(d)))
  const dom = forestDomain(list.slice(0, 1))
  const bar = rows(container)[0].querySelector<HTMLElement>('.bar')!
  expect(bar.style.left).toBe(at(list[0].ci[0], dom))
  expect(bar.style.width).toBe(`${(parseFloat(at(list[0].ci[1], dom)) - parseFloat(at(list[0].ci[0], dom))).toFixed(2)}%`)
})

it('the intro counts the fault incidents the chart compares on', () => {
  render(<Results data={fixtureIndex()} />)
  expect(screen.getByText(/on the same 2 recorded outages/)).toBeInTheDocument()
})

it('each interval says its verdict in words', () => {
  render(<Results data={fixtureIndex()} />)
  expect(screen.getByRole('img', { name: /Claude Opus 5\.5: clearly better than the rule, \+0\.90 \(95% interval \+0\.50 to \+1\.00\)/ })).toBeInTheDocument()
})
