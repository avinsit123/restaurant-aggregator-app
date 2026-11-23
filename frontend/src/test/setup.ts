import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterAll, afterEach, beforeAll } from 'vitest'
import { server } from './server'

// A request no test expected fails the test instead of silently hitting the network
beforeAll(() => server.listen({ onUnhandledFrame: 'error' }))

// Unmount whatever a test rendered and drop its fake responses, so the next test starts clean
afterEach(() => {
  cleanup()
  server.resetHandlers()
})

afterAll(() => server.close())
