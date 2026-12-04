import {
  createContext,
  useContext,
  useMemo,
  useState,
  type ReactNode,
  type FormEvent,
} from 'react'

type Profile = {
  id: number
  username: string
  role: 'admin' | 'viewer'
  is_active: boolean
  created_at: string
}

type AuthContextValue = {
  token: string | null
  profile: Profile | null
  login: (username: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null)
  const [profile, setProfile] = useState<Profile | null>(null)

  const login = async (username: string, password: string) => {
    const loginResponse = await fetch('/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    })
    if (!loginResponse.ok) {
      throw new Error('Invalid username or password')
    }
    const loginData = await loginResponse.json() as { access_token: string }

    const profileResponse = await fetch('/auth/me', {
      headers: { Authorization: `Bearer ${loginData.access_token}` },
    })
    if (!profileResponse.ok) {
      throw new Error('Unable to load user profile')
    }
    const profileData = await profileResponse.json() as Profile
    setToken(loginData.access_token)
    setProfile(profileData)
  }

  const logout = () => {
    setToken(null)
    setProfile(null)
  }

  const value = useMemo(
    () => ({ token, profile, login, logout }),
    [token, profile],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider')
  return context
}

export async function authFetch(
  token: string,
  input: RequestInfo | URL,
  init: RequestInit = {},
) {
  const headers = new Headers(init.headers)
  headers.set('Authorization', `Bearer ${token}`)
  return fetch(input, { ...init, headers })
}

export function LoginPage() {
  const { login } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      await login(username, password)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Unable to sign in')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="login-page">
      <section className="login-card" aria-labelledby="login-heading">
        <p className="login-brand">NETPULSE</p>
        <h1 id="login-heading">Sign in</h1>
        <p>Access the NetPulse network dashboard.</p>
        <form onSubmit={submit}>
          <label>
            Username
            <input
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              autoComplete="username"
              required
            />
          </label>
          <label>
            Password
            <div className="password-field">
              <input
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
                required
              />
              <button
                type="button"
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                onClick={() => setShowPassword((visible) => !visible)}
              >
                {showPassword ? 'Hide' : 'Show'}
              </button>
            </div>
          </label>
          {error && <p role="alert" className="login-error">{error}</p>}
          <button type="submit" disabled={loading}>
            {loading ? 'Signing in...' : 'Sign in'}
          </button>
        </form>
      </section>
    </main>
  )
}
