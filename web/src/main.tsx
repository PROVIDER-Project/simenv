import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.tsx'
import { createHttpPlaybackSource } from './data/httpPlaybackSource.ts'

// Composition root: the only place a concrete DataSource is chosen. Recorded
// playback is the only data path; without its address there is nothing to show.
const playbackUrl = import.meta.env.VITE_PLAYBACK_API_BASE_URL
createRoot(document.getElementById('root')!).render(
  <StrictMode>
    {playbackUrl
      ? <App source={createHttpPlaybackSource(playbackUrl)} />
      : <p role="alert">Playback API not configured. Set VITE_PLAYBACK_API_BASE_URL to the
          playback API address, for example http://localhost:8001 (see web/README.md).</p>}
  </StrictMode>,
)
