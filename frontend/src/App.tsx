import { useState } from 'react'

const MAX_QUERY_LENGTH = 300

type CharacterCountProps = {
  used: number
  max: number
}

function CharacterCount({ used, max }: CharacterCountProps) {
  return (
    <p>
      {used} / {max} characters
    </p>
  )
}

function App() {
  const [query, setQuery] = useState('')

  return (
    <main>
      <h1>Restaurant Finder</h1>
      <label htmlFor="query">What are you looking for?</label>
      <input
        id="query"
        value={query}
        maxLength={MAX_QUERY_LENGTH}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="e.g. ramen in Capitol Hill, open now"
      />
      <CharacterCount used={query.length} max={MAX_QUERY_LENGTH} />
      <p>You typed: {query || '(nothing yet)'}</p>
    </main>
  )
}

export default App
