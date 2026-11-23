import { setupServer } from 'msw/node'

// A fake API at the network layer: the app's real fetch calls reach it, so tests exercise client.ts too.
// Each test registers the responses it needs with server.use(...).
export const server = setupServer()
