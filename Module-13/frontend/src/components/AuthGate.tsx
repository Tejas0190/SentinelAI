
import {
  useCallback,
  useEffect,
  useState,
} from 'react'

import type {
  FormEvent,
  ReactNode,
} from 'react'

import {
  ShieldCheck,
  LockKeyhole,
  User,
  Eye,
  EyeOff,
  ArrowRight,
  LoaderCircle,
  AlertCircle,
  Activity,
} from 'lucide-react'

import {
  apiRequest,
  ApiError,
  getErrorMessage,
} from '../services/api'

import './AuthGate.css'


// ================================================
// AUTHENTICATION TYPES
// ================================================

interface SessionResponse {

  authenticated: boolean
  username: string

}

interface AuthControls {

  username: string

  logout: () => Promise<void>

  onUnauthorized: () => void

}

type AuthStatus =

  | 'checking'
  | 'authenticated'
  | 'unauthenticated'
  | 'unavailable'


// ================================================
// LOGIN SCREEN
// ================================================

function LoginPage({

  onLogin,

}: {

  onLogin: (username: string) => void

}) {

  const [username, setUsername] = useState('')

  const [password, setPassword] = useState('')

  const [showPassword, setShowPassword] =
    useState(false)

  const [loading, setLoading] =
    useState(false)

  const [error, setError] =
    useState('')


  async function handleLogin(
    event: FormEvent<HTMLFormElement>
  ) {

    event.preventDefault()

    if (loading) return

    setError('')
    setLoading(true)

    try {

      const session =
        await apiRequest<SessionResponse>(

          '/api/auth/login',

          {

            method: 'POST',

            body: JSON.stringify({

              username,
              password,

            }),

          }

        )

      if (!session.authenticated) {

        throw new ApiError(
          401,
          'Authentication failed.'
        )

      }

      onLogin(session.username)

    } catch (error) {

      setError(getErrorMessage(error))

    } finally {

      setPassword('')
      setShowPassword(false)
      setLoading(false)

    }

  }


  return (

    <main className="auth-screen">

      <div className="auth-background-grid" />

      <section className="auth-card">

        <div className="auth-brand">

          <div className="auth-brand-icon">

            <ShieldCheck
              size={38}
              strokeWidth={1.5}
            />

          </div>

          <h1>
            SENTINEL<span>AI</span>
          </h1>

          <p>SECURITY OPERATIONS CENTER</p>

        </div>

        <div className="auth-divider" />

        <div className="auth-heading">

          <h2>Secure Access</h2>

          <p>
            Authenticate to access your
            security operations workspace.
          </p>

        </div>

        <form
          className="auth-form"
          onSubmit={handleLogin}
        >

          <label htmlFor="username">

            Username

          </label>

          <div className="auth-input-wrapper">

            <User size={17} />

            <input
              id="username"
              type="text"
              autoComplete="username"
              placeholder="Enter your username"
              value={username}
              maxLength={256}
              required
              disabled={loading}
              onChange={(event) =>
                setUsername(event.target.value)
              }
            />

          </div>

          <label htmlFor="password">

            Password

          </label>

          <div className="auth-input-wrapper">

            <LockKeyhole size={17} />

            <input
              id="password"
              type={
                showPassword ? 'text' : 'password'
              }
              autoComplete="current-password"
              placeholder="Enter your password"
              value={password}
              maxLength={1024}
              required
              disabled={loading}
              onChange={(event) =>
                setPassword(event.target.value)
              }
            />

            <button
              type="button"
              className="auth-password-toggle"
              aria-label={
                showPassword
                  ? 'Hide password'
                  : 'Show password'
              }
              disabled={loading}
              onClick={() =>
                setShowPassword(!showPassword)
              }
            >

              {showPassword
                ? <EyeOff size={17} />
                : <Eye size={17} />
              }

            </button>

          </div>

          {error && (

            <div
              className="auth-error"
              role="alert"
            >

              <AlertCircle size={17} />

              <span>{error}</span>

            </div>

          )}

          <button
            type="submit"
            className="auth-submit"
            disabled={loading}
          >

            {loading ? (

              <>

                <LoaderCircle
                  className="auth-spinner"
                  size={18}
                />

                Authenticating...

              </>

            ) : (

              <>

                Access Command Center

                <ArrowRight size={18} />

              </>

            )}

          </button>

        </form>

        <div className="auth-security-notice">

          <LockKeyhole size={15} />

          Authorized access only

        </div>

        <footer className="auth-footer">

          SENTINELAI V2.0 · LOCAL SOC

        </footer>

      </section>

    </main>

  )

}


// ================================================
// AUTHENTICATION GATE
// ================================================

export default function AuthGate({

  children,

}: {

  children: (auth: AuthControls) => ReactNode

}) {

  const [status, setStatus] =
    useState<AuthStatus>('checking')

  const [username, setUsername] =
    useState('')

  const [retry, setRetry] =
    useState(0)


  useEffect(() => {

    const controller = new AbortController()

    apiRequest<SessionResponse>(

      '/api/auth/session',

      {
        signal: controller.signal,
      }

    )

      .then((session) => {

        if (controller.signal.aborted) return

        if (session.authenticated) {

          setUsername(session.username)

          setStatus('authenticated')

        } else {

          setStatus('unauthenticated')

        }

      })

      .catch((error) => {

        if (controller.signal.aborted) return

        setStatus(

          error instanceof ApiError
            && error.status === 401

            ? 'unauthenticated'

            : 'unavailable'

        )

      })

    return () => controller.abort()

  }, [retry])


  const onUnauthorized = useCallback(() => {

    setUsername('')

    setStatus('unauthenticated')

  }, [])


  function handleLogin(name: string) {

    setUsername(name)

    setStatus('authenticated')

  }


  async function logout() {

    await apiRequest(

      '/api/auth/logout',

      {
        method: 'POST',
      }

    )

    onUnauthorized()

  }


  if (status === 'checking') {

    return (

      <main className="auth-screen">

        <div className="auth-loading">

          <LoaderCircle
            size={30}
            className="auth-spinner"
          />

          <span>Validating secure session...</span>

        </div>

      </main>

    )

  }


  if (status === 'unavailable') {

    return (

      <main className="auth-screen">

        <section className="auth-card">

          <div className="auth-loading">

            <Activity size={30} />

            <h2>Gateway Unavailable</h2>

            <p>
              Verify that the SentinelAI backend
              is running on port 8001.
            </p>

            <button
              className="auth-submit"
              onClick={() => {

                setStatus('checking')

                setRetry((value) => value + 1)

              }}
            >

              Retry Connection

            </button>

          </div>

        </section>

      </main>

    )

  }


  if (status === 'unauthenticated') {

    return <LoginPage onLogin={handleLogin} />

  }


  return children({

    username,

    logout,

    onUnauthorized,

  })

}
