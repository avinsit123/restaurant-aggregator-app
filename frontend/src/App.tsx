import { useState } from 'react'
import { HomeScreen } from './components/HomeScreen'

function App() {
  // Temporary: shows what SearchBar reported until step 3 calls the API
  const [lastQuery, setLastQuery] = useState<string | null>(null)

  return (
    <div className="min-h-screen bg-page text-zinc-900">
      <HomeScreen onSearch={setLastQuery} />
      {lastQuery && (
        <p role="status" className="pb-12 text-center text-sm text-stone-600">
          Would search for “{lastQuery}”. Calling the API comes in step 3.
        </p>
      )}
    </div>
  )
}

export default App
