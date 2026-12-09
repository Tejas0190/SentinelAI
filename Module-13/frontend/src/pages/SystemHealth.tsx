
import {
  Activity,
  Server,
  CheckCircle,
  AlertTriangle,
  HelpCircle,
  RefreshCw,
  ShieldCheck,
  Clock,
  LoaderCircle,
} from 'lucide-react'

import useSecureData from '../hooks/useSecureData'

import './SecurityAnalytics.css'
import './SystemHealth.css'


// ================================================
// DATA CONTRACT
// ================================================

type ServiceStatus =
  | 'available'
  | 'unavailable'
  | 'unknown'


interface ServiceHealth {

  name: string
  status: ServiceStatus
  detail: string
  response_time_ms: number | null

}


interface HealthResponse {

  overall_status: 'healthy' | 'degraded'

  checked_at: string

  gateway_uptime_seconds: number

  summary: {

    total: number
    available: number
    unavailable: number
    unknown: number

  }

  services: ServiceHealth[]

}


const statusColors: Record<ServiceStatus, string> = {

  available: '#10b981',

  unavailable: '#ef4444',

  unknown: '#94a3b8',

}


function formatUptime(seconds: number) {

  const hours = Math.floor(seconds / 3600)

  const minutes = Math.floor(
    (seconds % 3600) / 60
  )

  return `${hours}h ${minutes}m`

}


// ================================================
// SYSTEM HEALTH WORKSPACE
// ================================================

export default function SystemHealth({

  onUnauthorized,

}: {

  onUnauthorized: () => void

}) {

  const {

    data,
    loading,
    error,
    refresh,

  } = useSecureData<HealthResponse>(

    '/api/system/health',

    onUnauthorized,

  )


  const metrics = [

    {
      title: 'Monitored Components',
      value: data?.summary.total,
      color: '#00d9d0',
      icon: Server,
    },

    {
      title: 'Available',
      value: data?.summary.available,
      color: '#10b981',
      icon: CheckCircle,
    },

    {
      title: 'Unavailable',
      value: data?.summary.unavailable,
      color: '#ef4444',
      icon: AlertTriangle,
    },

    {
      title: 'Unknown',
      value: data?.summary.unknown,
      color: '#94a3b8',
      icon: HelpCircle,
    },

  ]


  const securityControls = [

    {
      name: 'Session Authentication',
      detail: 'Server-side authenticated sessions',
    },

    {
      name: 'Password Protection',
      detail: 'PBKDF2-SHA256 · 600,000 iterations',
    },

    {
      name: 'Cookie Protection',
      detail: 'HttpOnly · SameSite Strict',
    },

    {
      name: 'Request Origin Validation',
      detail: 'Allowed frontend origin enforced',
    },

    {
      name: 'Request Size Protection',
      detail: '2 MiB uploads · 16 KiB standard requests',
    },

    {
      name: 'Detection Rate Limiting',
      detail: '30 requests per minute through Module 10',
    },

    {
      name: 'AI Reporting Protection',
      detail: 'Concurrency and reporting rate limits',
    },

    {
      name: 'Internal API Credentials',
      detail: 'Server-side environment variables',
    },

    {
      name: 'Network Exposure',
      detail: 'Loopback-only local environment',
    },

    {
      name: 'AI Human Oversight',
      detail: 'Analyst review required; no automatic remediation',
    },

  ]


  return (

    <div className="analytics-workspace">

      <div className="analytics-heading">

        <div className="page-heading">

          <div className="section-label">

            INFRASTRUCTURE MONITORING

          </div>

          <h1>System Health</h1>

          <p>

            Monitor the availability and configuration
            of SentinelAI security infrastructure.

          </p>

        </div>

        <button

          className="refresh-button"

          onClick={refresh}

          disabled={loading}

        >

          <RefreshCw

            size={15}

            className={
              loading ? 'auth-spinner' : ''
            }

          />

          Refresh Health

        </button>

      </div>


      {/* OVERALL HEALTH */}

      <section className="system-overview">

        <Activity size={35} />

        <div>

          <span>Overall System Status</span>

          <h2 style={{

            color: !data

              ? '#94a3b8'

              : data.overall_status === 'healthy'

                ? '#10b981'

                : '#f59e0b',

          }}>

            {loading

              ? 'Checking infrastructure...'

              : !data

                ? 'Status unavailable'

                : data.overall_status === 'healthy'

                  ? 'All health checks passed'

                  : 'Degraded operation'}

          </h2>

          <p>

            {data

              ? `Last checked: ${
                  new Date(data.checked_at)
                    .toLocaleString()
                }`

              : 'Awaiting health diagnostics'}

          </p>

        </div>

        {data && (

          <div className="system-uptime">

            <Clock size={18} />

            <span>Gateway uptime</span>

            <strong>

              {formatUptime(
                data.gateway_uptime_seconds
              )}

            </strong>

          </div>

        )}

      </section>


      {/* SYSTEM KPIS */}

      <div className="soc-kpi-grid">

        {metrics.map((metric) => {

          const Icon = metric.icon

          return (

            <section

              className="soc-kpi-card"

              key={metric.title}

            >

              <div className="soc-kpi-heading">

                {metric.title}

                <Icon

                  size={19}

                  color={metric.color}

                />

              </div>

              <div

                className="soc-kpi-value"

                style={{ color: metric.color }}

              >

                {metric.value ?? '—'}

              </div>

              <div className="soc-kpi-caption">

                Latest health snapshot

              </div>

            </section>

          )

        })}

      </div>


      {error && (

        <div className="auth-error" role="alert">

          {error}

        </div>

      )}


      {/* SERVICE HEALTH */}

      <section className="detection-panel">

        <div className="detection-panel-header">

          <Server size={19} />

          <h2>Infrastructure Diagnostics</h2>

        </div>

        {loading ? (

          <div className="analytics-empty">

            <LoaderCircle

              size={30}

              className="auth-spinner"

            />

            Checking security services...

          </div>

        ) : data && (

          <div className="system-services">

            {data.services.map((service) => (

              <article

                className="system-service"

                key={service.name}

              >

                <div className="system-service-heading">

                  <Server size={22} />

                  <h3>{service.name}</h3>

                  <span

                    className="system-state"

                    style={{

                      color: statusColors[service.status],

                    }}

                  >

                    <span style={{

                      backgroundColor:
                        statusColors[service.status],

                    }} />

                    {service.status}

                  </span>

                </div>

                <p>{service.detail}</p>

                <div className="system-latency">

                  <span>Health probe duration</span>

                  <strong>

                    {service.response_time_ms === null

                      ? 'Not measured'

                      : `${service.response_time_ms} ms`}

                  </strong>

                </div>

              </article>

            ))}

          </div>

        )}

      </section>


      {/* SECURITY CONFIGURATION */}

      <section className="detection-panel">

        <div className="detection-panel-header">

          <ShieldCheck size={20} />

          <h2>Security Control Configuration</h2>

        </div>

        <div className="system-controls">

          {securityControls.map((control) => (

            <div

              className="system-control"

              key={control.name}

            >

              <ShieldCheck size={20} />

              <div>

                <strong>{control.name}</strong>

                <span>{control.detail}</span>

              </div>

              <small>Configured</small>

            </div>

          ))}

        </div>

        <p className="detection-model-notice">

          These controls describe the configured
          security architecture. Their effectiveness
          must be verified through security testing.

        </p>

      </section>


      <section className="detection-panel">

        <div className="detection-panel-header">

          <AlertTriangle size={19} />

          <h2>Environment Limitations</h2>

        </div>

        <div className="system-limitations">

          <p>

            SentinelAI is a local training environment
            using loopback HTTP communication.

          </p>

          <p>

            Service availability does not establish
            model accuracy or guarantee successful
            AI inference.

          </p>

          <p>

            Sessions and rate-limit counters are held
            in memory and reset when their respective
            backend processes restart.

          </p>

          <p>

            Production deployment requires HTTPS,
            persistent session management, operator
            audit logging and additional security review.

          </p>

        </div>

      </section>

    </div>

  )

}
