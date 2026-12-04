import { useEffect, useMemo, useState, type FormEvent } from 'react'
import './App.css'
import { LoginPage, authFetch, useAuth } from './auth'

type Device = {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

type Analytics = {
  total_devices: number
  online_devices: number
  offline_devices: number
  device_types: Record<'router' | 'switch' | 'server', { online: number; offline: number }>
  total_alerts: number
  repeated_alert_devices: Array<{ device_id: string; name: string; alert_count: number }>
  repeated_alert_device_count: number
  latest_alerts: Array<{ device_id: string; name: string; message: string; timestamp: string }>
}

function App() {
  const { token, profile, logout } = useAuth()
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
  const [analytics, setAnalytics] = useState<Analytics | null>(null)
  const [analyticsLoading, setAnalyticsLoading] = useState(true)
  const [analyticsError, setAnalyticsError] = useState('')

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
      if (!token) return
      const response = await authFetch(token, `/devices${params.size ? `?${params}` : ''}`)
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
      if (!token) return
      const response = await authFetch(token, '/devices')
      if (!response.ok) throw new Error(`GET /devices returned ${response.status}`)
      setFullDevices(await response.json() as Device[])
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Unable to load devices')
    }
  }

  useEffect(() => {
    if (token) void loadDevices()
  }, [token, search, statusFilter, typeFilter])

  useEffect(() => {
    if (token) void loadFullInventory()
  }, [token])

  const loadAnalytics = async () => {
    try {
      setAnalyticsLoading(true)
      setAnalyticsError('')
      if (!token) return
      const response = await authFetch(token, '/analytics/devices')
      if (!response.ok) throw new Error(`GET /analytics/devices returned ${response.status}`)
      setAnalytics(await response.json() as Analytics)
    } catch (caught) {
      setAnalyticsError(caught instanceof Error ? caught.message : 'Unable to load analytics')
    } finally {
      setAnalyticsLoading(false)
    }
  }

  useEffect(() => {
    if (token) void loadAnalytics()
  }, [token])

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

  const updateStatus = async (deviceId: string, status: 'online' | 'offline') => {
    if (!token) return
    try {
      const response = await authFetch(token, `/devices/${deviceId}/status`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status }),
      })
      if (!response.ok) {
        throw new Error(response.status === 403 ? 'Viewer permission required' : 'Unable to update status')
      }
      await Promise.all([loadDevices('', '', ''), loadFullInventory(), loadAnalytics()])
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Unable to update status')
    }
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
      if (!token) throw new Error('Sign in required')
      const response = await authFetch(token, '/devices', {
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
      await Promise.all([loadDevices('', '', ''), loadFullInventory(), loadAnalytics()])
    } catch (caught) {
      setFormError(caught instanceof Error ? caught.message : 'Network error.')
    } finally {
      setSubmitting(false)
    }
  }

  if (!token || !profile) {
    return <LoginPage />
  }

  return (
    <main className="dashboard">
      <header>
        <p className="eyebrow">Network Monitoring</p>
        <h1>NetPulse</h1>
        <div className="user-controls">
          <span>{profile.username} · {profile.role}</span>
          <button type="button" className="add-button" onClick={logout}>Logout</button>
        </div>
        {profile.role === 'admin' && (
          <button type="button" className="add-button" onClick={() => setShowForm(true)}>
            Add Device
          </button>
        )}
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

          {analyticsLoading && <p role="status" className="state">Loading analytics...</p>}
          {analyticsError && <p role="alert" className="state error">{analyticsError}</p>}
          {analytics && !analyticsLoading && (
            <section className="analytics" aria-label="NetPulse analytics">
              <h2>Device Analytics</h2>
              <div className="analytics-grid">
                {(['router', 'switch', 'server'] as const).map((type) => {
                  const counts = analytics.device_types[type]
                  const total = counts.online + counts.offline
                  const onlineWidth = total ? (counts.online / total) * 100 : 0
                  const offlineWidth = total ? (counts.offline / total) * 100 : 0
                  return (
                    <article className="bar-row" key={type}>
                      <div className="bar-label"><strong>{type}</strong><span>{total} devices</span></div>
                      <div className="stacked-bar" aria-label={`${type}: ${counts.online} online, ${counts.offline} offline`}>
                        {counts.online > 0 && <span className="bar-online" style={{ width: `${onlineWidth}%` }}>{counts.online}</span>}
                        {counts.offline > 0 && <span className="bar-offline" style={{ width: `${offlineWidth}%` }}>{counts.offline}</span>}
                      </div>
                    </article>
                  )
                })}
              </div>

              <h2>Alert Analytics</h2>
              <div className="alert-cards">
                <article><span>Total Alerts</span><strong>{analytics.total_alerts}</strong></article>
                <article><span>Repeated-Alert Devices</span><strong>{analytics.repeated_alert_device_count}</strong></article>
              </div>

              <div className="analytics-grid lower">
                <section>
                  <h3>Repeated-Alert Devices</h3>
                  {analytics.repeated_alert_devices.length === 0 ? (
                    <p className="state">No repeated-alert devices.</p>
                  ) : (
                    <table>
                      <thead><tr><th>ID</th><th>Name</th><th>Alerts</th></tr></thead>
                      <tbody>
                        {analytics.repeated_alert_devices.map((item) => (
                          <tr key={item.device_id}>
                            <td>{item.device_id}</td><td>{item.name}</td><td>{item.alert_count}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </section>
                <section>
                  <h3>Latest Alerts</h3>
                  {analytics.latest_alerts.length === 0 ? (
                    <p className="state">No alerts found.</p>
                  ) : (
                    <div className="latest-alerts">
                      {analytics.latest_alerts.map((alert) => (
                        <article key={`${alert.device_id}-${alert.timestamp}`}>
                          <strong>{alert.name}</strong>
                          <span>{alert.message}</span>
                          <time>{new Date(alert.timestamp).toLocaleString()}</time>
                        </article>
                      ))}
                    </div>
                  )}
                </section>
              </div>
            </section>
          )}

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
                      <td>
                        {profile.role === 'admin' ? (
                          <select
                            aria-label={`Status for ${device.name}`}
                            value={device.status}
                            onChange={(event) => void updateStatus(
                              device.device_id,
                              event.target.value as 'online' | 'offline',
                            )}
                          >
                            <option value="online">online</option>
                            <option value="offline">offline</option>
                          </select>
                        ) : (
                          <span className={`badge ${device.status}`}>{device.status}</span>
                        )}
                      </td>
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
