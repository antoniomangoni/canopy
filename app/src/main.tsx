import { StrictMode, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import '../../design-system/tokens.css'
import './styles/app.css'
import { dataSource } from './data'
import { assetUrl } from './design'
import { useRecord } from './record'
import { Day } from './pages/Day'
import { Connections } from './pages/Connections'
import { Flags } from './pages/Flags'
import { Log } from './pages/Log'

const TITLES: { [path: string]: string } = { '/': 'Day', '/connections': 'Connections', '/flags': 'Flags', '/log': 'Log' }

function Title({ open }: { open: number }) {
  const { pathname } = useLocation()
  useEffect(() => {
    document.title = `${open ? `(${open}) ` : ''}${TITLES[pathname] ?? 'Canopy'} · Canopy`
  }, [pathname, open])
  return null
}

function App() {
  const { record, error, reload } = useRecord()
  const open = record?.flags.filter((f) => f.status === 'open').length ?? 0
  const intact = record?.chain ? record.chain.ok && record.chain.heads_ok : undefined

  return (
    <BrowserRouter>
      <Title open={open} />
      <header className="header">
        <img className="wordmark" src={assetUrl('logo/canopy-wordmark-light')} alt="Canopy" />
        <nav className="nav">
          <NavLink to="/" end>Day</NavLink>
          <NavLink to="/connections">Connections</NavLink>
          <NavLink to="/flags">Flags{open > 0 && <span className="count">{open}</span>}</NavLink>
          <NavLink to="/log">Log</NavLink>
        </nav>
        <span className="header-right">
          {intact !== undefined && (
            <span className={intact ? 'status' : 'status status-bad'}>
              <span className={intact ? 'status-dot' : 'status-dot status-dot-bad'} />
              {intact ? 'Record intact' : 'Record changed'}
            </span>
          )}
          <span className="source-tag">{dataSource === 'mock' ? 'seed data' : 'live'}</span>
        </span>
      </header>
      <main className="page">
        {error && <p className="error">Couldn't load the record: {error.message}</p>}
        {!error && !record && <p className="empty">Loading the record…</p>}
        {record && (
          <Routes>
            <Route path="/" element={<Day record={record} />} />
            <Route path="/connections" element={<Connections record={record} />} />
            <Route path="/flags" element={<Flags record={record} reload={reload} />} />
            <Route path="/log" element={<Log record={record} />} />
          </Routes>
        )}
      </main>
    </BrowserRouter>
  )
}

createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
