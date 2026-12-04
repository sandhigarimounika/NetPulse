import { useEffect, useMemo, useState, type FormEvent } from 'react'
import './App.css'

type Device = {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [fullDevices, setFullDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState('')
  const [success, setSuccess] = useState('')

  const loadDevices = async (
    searchValue = search,
    statusValue = statusFilter,
    typeValue = typeFilter,
  ) => {
    try {
      setLoading(true)
      setError('')
      const params = new URLSearchParams()
      if (searchValue) params.set('search', searchValue)
      if (statusValue) params.set('status', statusValue)
      if (typeValue) params.set('device_type', typeValue)
      const response = await fetch(`/devices${params.size ? `?${params}` : ''}`)
      if (!response.ok) throw new Error(`GET /devices returned ${response.status}`)
      setDevices(await response.json() as Device[])
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Unable to load devices')
    } finally {
      setLoading(false)
    }
  }

  const loadFullInventory = async () => {
    try {
      const response = await fetch('/devices')
      if (!response.ok) throw new Error(`GET /devices returned ${response.status}`)
      setFullDevices(await response.json() as Device[])
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Unable to load devices')
    }
  }

  useEffect(() => {
    void loadDevices()
  }, [search, statusFilter, typeFilter])

  useEffect(() => {
    void loadFullInventory()
  }, [])

  const counts = useMemo(() => ({
    total: fullDevices.length,
    online: fullDevices.filter((device) => device.status === 'online').length,
    offline: fullDevices.filter((device) => device.status === 'offline').length,
  }), [fullDevices])

  const clearFilters = () => {
    setSearch('')
    setStatusFilter('')
    setTypeFilter('')
  }

  const submitDevice = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setFormError('')
    setSuccess('')
    const form = new FormData(event.currentTarget)
    const body = {
      device_id: String(form.get('device_id') ?? '').trim(),
      name: String(form.get('name') ?? '').trim(),
      device_type: String(form.get('device_type') ?? ''),
      ip_address: String(form.get('ip_address') ?? '').trim(),
      status: String(form.get('status') ?? 'online'),
    }
    if (!body.device_id || !body.name || !body.device_type || !body.ip_address) {
      setFormError('All fields are required.')
      return
    }
    setSubmitting(true)
    try {
      const response = await fetch('/devices', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      })
      if (!response.ok) {
        const payload = await response.json().catch(() => null) as { detail?: unknown } | null
        const detail = typeof payload?.detail === 'string'
          ? payload.detail
          : 'Device registration failed.'
        throw new Error(detail)
      }
      setSuccess('Device registered successfully.')
      setShowForm(false)
      clearFilters()
      await Promise.all([loadDevices('', '', ''), loadFullInventory()])
    } catch (caught) {
      setFormError(caught instanceof Error ? caught.message : 'Network error.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="dashboard">
      <header>
        <p className="eyebrow">Network Monitoring</p>
        <h1>NetPulse</h1>
        <button type="button" className="add-button" onClick={() => setShowForm(true)}>
          Add Device
        </button>
      </header>

      {showForm && (
        <section className="form-panel" aria-labelledby="add-device-heading">
          <h2 id="add-device-heading">Register Device</h2>
          <form onSubmit={submitDevice}>
            <label>Device ID<input name="device_id" required /></label>
            <label>Device name<input name="name" required /></label>
            <label>Device type
              <select name="device_type" required defaultValue="">
                <option value="" disabled>Select type</option>
                <option value="router">Router</option>
                <option value="switch">Switch</option>
                <option value="server">Server</option>
              </select>
            </label>
            <label>IP address<input name="ip_address" required placeholder="192.168.80.10" /></label>
            <label>Status
              <select name="status" defaultValue="online">
                <option value="online">Online</option>
                <option value="offline">Offline</option>
              </select>
            </label>
            {formError && <p role="alert" className="form-error">{formError}</p>}
            <div className="form-actions">
              <button type="button" onClick={() => { setShowForm(false); setFormError('') }}>Cancel</button>
              <button type="submit" disabled={submitting}>{submitting ? 'Registering...' : 'Register Device'}</button>
            </div>
          </form>
        </section>
      )}

      {success && <p role="status" className="success">{success}</p>}

      {loading && <p role="status" className="state">Loading devices...</p>}
      {error && <p role="alert" className="state error">{error}</p>}
      {!loading && !error && devices.length === 0 && (
        <p role="status" className="state">No devices found.</p>
      )}

      {!loading && !error && (
        <>
          <section className="cards" aria-label="Device status summary">
            <article><span>Total Devices</span><strong>{counts.total}</strong></article>
            <article><span>Online Devices</span><strong className="online">{counts.online}</strong></article>
            <article><span>Offline Devices</span><strong className="offline">{counts.offline}</strong></article>
          </section>

          <section className="inventory" aria-labelledby="inventory-heading">
            <h2 id="inventory-heading">Device Inventory</h2>
            <div className="filters">
              <label>Search
                <input
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="Name, ID or IP"
                />
              </label>
              <label>Status
                <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
                  <option value="">All</option>
                  <option value="online">Online</option>
                  <option value="offline">Offline</option>
                </select>
              </label>
              <label>Device Type
                <select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value)}>
                  <option value="">All</option>
                  <option value="router">Router</option>
                  <option value="switch">Switch</option>
                  <option value="server">Server</option>
                </select>
              </label>
              <button type="button" onClick={clearFilters}>Clear Filters</button>
            </div>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr><th>ID</th><th>Name</th><th>Type</th><th>IP Address</th><th>Status</th></tr>
                </thead>
                <tbody>
                  {devices.map((device) => (
                    <tr key={device.device_id}>
                      <td>{device.device_id}</td>
                      <td>{device.name}</td>
                      <td>{device.device_type}</td>
                      <td>{device.ip_address}</td>
                      <td><span className={`badge ${device.status}`}>{device.status}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </main>
  )
}

export default App
