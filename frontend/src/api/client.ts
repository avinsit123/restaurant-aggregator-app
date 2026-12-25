import type { Coords, SearchResponse } from './types'

const GENERIC_ERROR = 'Something went wrong. Please try again.'

export class ApiError extends Error {
  // 0 means no response arrived at all (offline, connection reset)
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

async function post<T>(path: string, body: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, GENERIC_ERROR)
  }

  // fetch only throws when no response arrives, so 404s and 500s must be checked here
  if (!response.ok) {
    throw new ApiError(response.status, await readErrorDetail(response))
  }
  return (await response.json()) as T
}

// FastAPI sends {"detail": "..."} for 404/500, but a list of validation errors for 422
async function readErrorDetail(response: Response): Promise<string> {
  try {
    const body = await response.json()
    return typeof body?.detail === 'string' ? body.detail : GENERIC_ERROR
  } catch {
    return GENERIC_ERROR
  }
}

export function startSearch(query: string, coords?: Coords): Promise<SearchResponse> {
  return post<SearchResponse>('/searches', { query, coords })
}

export function refineSearch(searchId: string, message: string, coords?: Coords): Promise<SearchResponse> {
  return post<SearchResponse>(`/searches/${searchId}/refinements`, { message, coords })
}
