import ThreatHistory from './pages/ThreatHistory'
import ThreatIntelligence from './pages/ThreatIntelligence'
import { useState } from 'react'
import ThreatDetection from './pages/ThreatDetection'
import AlertManagement from './pages/AlertManagement'
import IncidentReporting from './pages/IncidentReporting'
import SystemHealth from './pages/SystemHealth'
import {
  BrowserRouter,
  NavLink,
  Routes,
  Route,
  Navigate,
  useLocation,
} from 'react-router-dom'

import {
  ShieldCheck,
  LayoutDashboard,
  ScanLine,
  Layers,
  History,
  BarChart3,
  Bell,
  BrainCircuit,
  Activity,
  PanelLeftClose,
  PanelLeftOpen,
  User,
  LogOut,
} from 'lucide-react'

import AuthGate from './components/AuthGate'

import ConnectedCommandCenter
  from './pages/ConnectedCommandCenter'

import { getErrorMessage } from './services/api'


// ================================================
// NAVIGATION
// ================================================

const navigation = [

  {
    label: 'Command Center',
    path: '/',
    icon: LayoutDashboard,
  },

  {
    label: 'Threat Analysis',
    path: '/threat-analysis',
    icon: ScanLine,
  },

  {
    label: 'Batch Analysis',
    path: '/batch-analysis',
    icon: Layers,
  },

  {
    label: 'Threat History',
    path: '/threat-history',
    icon: History,
  },

  {
    label: 'Threat Intelligence',
    path: '/threat-intelligence',
    icon: BarChart3,
  },

  {
    label: 'Alert Management',
    path: '/alerts',
    icon: Bell,
  },

  {
    label: 'AI Incident Reporting',
    path: '/incident-reporting',
    icon: BrainCircuit,
  },

  {
    label: 'System Health',
    path: '/system-health',
    icon: Activity,
  },

]


// ================================================
// SIDEBAR
// ================================================

function Sidebar() {

  const [collapsed, setCollapsed] =
    useState(false)

  return (

    <aside
      className={`sidebar ${
        collapsed ? 'collapsed' : ''
      }`}
    >

      <div className="brand">

        <ShieldCheck
          className="brand-icon"
          size={32}
          strokeWidth={1.7}
          aria-hidden="true"
        />

        {!collapsed && (

          <div className="brand-text">

            <div className="brand-name">

              SENTINEL<span>AI</span>

            </div>

            <div className="brand-caption">

              SECURITY OPERATIONS

            </div>

          </div>

        )}

      </div>

      <nav
        className="navigation"
        aria-label="Main navigation"
      >

        {!collapsed && (

          <div className="nav-heading">

            WORKSPACE

          </div>

        )}

        {navigation.map((item) => {

          const Icon = item.icon

          return (

            <NavLink

              key={item.path}

              to={item.path}

              end={item.path === '/'}

              title={item.label}

              aria-label={item.label}

              className={({ isActive }) =>
                `nav-item ${
                  isActive ? 'active' : ''
                }`
              }

            >

              <Icon size={19} strokeWidth={1.7} />

              {!collapsed && (

                <span className="nav-label">

                  {item.label}

                </span>

              )}

            </NavLink>

          )

        })}

      </nav>

      <div className="sidebar-footer">

        <button

          type="button"

          aria-label={
            collapsed
              ? 'Expand sidebar'
              : 'Collapse sidebar'
          }

          aria-expanded={!collapsed}

          onClick={() =>
            setCollapsed(!collapsed)
          }

        >

          {collapsed
            ? <PanelLeftOpen size={18} />
            : <PanelLeftClose size={18} />
          }

          {!collapsed && (

            <span className="collapse-label">

              Collapse sidebar

            </span>

          )}

        </button>

      </div>

    </aside>

  )

}


// ================================================
// AUTHENTICATED TOPBAR
// ================================================

function Topbar({

  username,

  logout,

}: {

  username: string

  logout: () => Promise<void>

}) {

  const location = useLocation()

  const [loggingOut, setLoggingOut] =
    useState(false)

  const [error, setError] =
    useState('')

  const currentPage = navigation.find(

    (item) => item.path === location.pathname

  )


  async function handleLogout() {

    if (loggingOut) return

    setLoggingOut(true)

    setError('')

    try {

      await logout()

    } catch (error) {

      setError(getErrorMessage(error))

      setLoggingOut(false)

    }

  }


  return (

    <>

      <header className="topbar">

        <div className="breadcrumb">

          SentinelAI / {

            currentPage?.label ?? 'Workspace'

          }

        </div>

        <div className="topbar-actions">

          <div className="environment-label">

            LOCAL LAB · V2.0

          </div>

          <div className="operator-profile">

            <div className="operator-avatar">

              <User size={17} />

            </div>

            <span>{username}</span>

          </div>

          <button

            type="button"

            className="logout-button"

            disabled={loggingOut}

            onClick={handleLogout}

          >

            <LogOut size={15} />

            {loggingOut
              ? 'Signing out...'
              : 'Logout'}

          </button>

        </div>

      </header>

      {error && (

        <div
          className="auth-error"
          role="alert"
          style={{ margin: 16 }}
        >

          Logout failed: {error}

        </div>

      )}

    </>

  )

}


// ================================================
// PENDING WORKSPACES
// ================================================


// ================================================
// PROTECTED DASHBOARD
// ================================================

function DashboardLayout({

  username,

  logout,

  onUnauthorized,

}: {

  username: string

  logout: () => Promise<void>

  onUnauthorized: () => void

}) {

  return (

    <div className="app-shell">

      <Sidebar />

      <main className="main-workspace">

        <Topbar
          username={username}
          logout={logout}
        />

        <div className="workspace-content">

          <Routes>

            <Route
              path="/"
              element={

                <ConnectedCommandCenter
                  onUnauthorized={onUnauthorized}
                />

              }
            />

            <Route
  path="/threat-analysis"
  element={
    <ThreatDetection
      key="single"
      mode="single"
      onUnauthorized={onUnauthorized}
    />
  }
/>

<Route
  path="/batch-analysis"
  element={
    <ThreatDetection
      key="batch"
      mode="batch"
      onUnauthorized={onUnauthorized}
    />
  }
/>

<Route
  path="/threat-history"
  element={
    <ThreatHistory
      onUnauthorized={onUnauthorized}
    />
  }
/>

<Route
  path="/threat-intelligence"
  element={
    <ThreatIntelligence
      onUnauthorized={onUnauthorized}
    />
  }
/>

<Route
  path="/alerts"
  element={
    <AlertManagement
      onUnauthorized={onUnauthorized}
    />
  }
/>

<Route
  path="/incident-reporting"
  element={
    <IncidentReporting
      onUnauthorized={onUnauthorized}
    />
  }
/>

<Route
  path="/system-health"
  element={
    <SystemHealth
      onUnauthorized={onUnauthorized}
    />
  }
/>
          <Route

              path="*"

              element={<Navigate to="/" replace />}

            />

          </Routes>

        </div>

      </main>

    </div>

  )

}


// ================================================
// APPLICATION ENTRY POINT
// ================================================

export default function App() {

  return (

    <BrowserRouter>

      <AuthGate>

        {(auth) => (

          <DashboardLayout

            username={auth.username}

            logout={auth.logout}

            onUnauthorized={auth.onUnauthorized}

          />

        )}

      </AuthGate>

    </BrowserRouter>

  )

}
