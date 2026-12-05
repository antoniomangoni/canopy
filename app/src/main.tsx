import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, NavLink, Route, Routes } from 'react-router-dom'
import '../../design-system/tokens.css'
import './styles/app.css'
import { dataSource } from './data'
import { assetUrl } from './design'
import { Home } from './pages/Home'
import { Flags } from './pages/Flags'
import { FlagDetail } from './pages/FlagDetail'
import { Log } from './pages/Log'
import { Week } from './pages/Week'

function App() {
  return (
    <BrowserRouter>
      <header className="header">
        <NavLink to="/" aria-label="Canopy, today">
          <img className="wordmark" src={assetUrl('logo/canopy-wordmark-light')} alt="Canopy" />
        </NavLink>
        <nav className="nav">
          <NavLink to="/" end>Today</NavLink>
          <NavLink to="/week">Week</NavLink>
          <NavLink to="/flags">Flags</NavLink>
          <NavLink to="/log">Log</NavLink>
        </nav>
        <span className="source-tag" title={dataSource === 'mock' ? 'Built-in seed data; no database connected' : 'Reading Supabase'}>
          {dataSource === 'mock' ? 'seed data' : 'live'}
        </span>
      </header>
      <main className="page">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/flags" element={<Flags />} />
          <Route path="/flags/:flagId" element={<FlagDetail />} />
          <Route path="/week" element={<Week />} />
          <Route path="/log" element={<Log />} />
        </Routes>
      </main>
    </BrowserRouter>
  )
}

createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
