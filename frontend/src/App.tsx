import { Routes, Route } from 'react-router-dom'
import { Navbar } from './components/Navbar'
import { Dashboard } from './pages/Dashboard'
import { MatchDetail } from './pages/MatchDetail'
import { About } from './pages/About'

export default function App() {
  return (
    <div className="min-h-screen">
      <Navbar />
      <main>
        <Routes>
          <Route path="/"          element={<Dashboard />} />
          <Route path="/match/:id" element={<MatchDetail />} />
          <Route path="/about"     element={<About />} />
        </Routes>
      </main>
    </div>
  )
}
