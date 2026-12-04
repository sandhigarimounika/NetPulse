import { useEffect, useMemo, useState } from 'react'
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
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const loadDevices = async () => {
      try {
        setLoading(true)
        setError('')
        const response = await fetch('/devices')
        if (!response.ok) throw new Error(`GET /devices returned ${response.status}`)
        const data: Device[] = await response.json()
        setDevices(data)
      } catch (caught) {
        setError(caught instanceof Error ? caught.message : 'Unable to load devices')
      } finally {
        setLoading(false)
      }
    }
    void loadDevices()
  }, [])

  const counts = useMemo(() => ({
    total: devices.length,
    online: devices.filter((device) => device.status === 'online').length,
    offline: devices.filter((device) => device.status === 'offline').length,
  }), [devices])

  return (
    <main className="dashboard">
      <header>
        <p className="eyebrow">Network Monitoring</p>
        <h1>NetPulse</h1>
      </header>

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
