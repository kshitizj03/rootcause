import { render, screen } from '@testing-library/react'
import { it, expect } from 'vitest'
import { Hero } from './Hero'

it('asks the question and says what RootCause does', () => {
  const { container } = render(<Hero />)
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Which service?')
  expect(container.querySelector('.sub')).toHaveTextContent(/metrics, traces and logs of a recorded outage/)
})
