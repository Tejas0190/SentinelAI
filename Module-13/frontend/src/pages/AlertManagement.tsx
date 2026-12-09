
import { useEffect, useRef, useState } from 'react'

import {
  Bell,
  ShieldAlert,
  Search,
  CheckCircle,
  Clock,
  RefreshCw,
  Download,
  LoaderCircle,
  ChevronLeft,
  ChevronRight,
  AlertTriangle,
  X,
} from 'lucide-react'

import useSecureData from '../hooks/useSecureData'

import {
  apiRequest,
  ApiError,
  getErrorMessage,
} from '../services/api'

import './SecurityAnalytics.css'
import './AlertManagement.css'


// ================================================
// DATA CONTRACT
// ================================================

type Severity = 'Critical' | 'High' | 'Medium' | 'Low'

type AlertStatus = 'New' | 'Acknowledged' | 'Resolved'


interface SecurityAlert {

  alert_id: number
  prediction_id: number
  severity: Severity
  title: string
  description: string
  status: AlertStatus
  source_file: string | null
  attack_probability: number
  created_at: string
  acknowledged_at: string | null
  resolved_at: string | null
  label: string | null
  normal_probability: number | null
  threshold: number | null
  record_index: number | null
  evidence_available: number

}


interface AlertResponse {

  summary: {

    total_alerts: number
    new_alerts: number
    acknowledged_alerts: number
    resolved_alerts: number

  }

  total_records: number
  page: number
  page_size: number
  total_pages: number
  results: SecurityAlert[]

}


const severityColors: Record<Severity, string> = {

  Critical: '#ef4444',
  High: '#f97316',
  Medium: '#f59e0b',
  Low: '#38bdf8',

}


const PAGE_SIZE = 20


function formatDate(value: string | null) {

  return value
    ? new Date(value).toLocaleString()
    : '—'

}


function percentage(value: number | null) {

  return value === null
    ? 'Unavailable'
    : `${(value * 100).toFixed(2)}%`

}


// ================================================
// ALERT MANAGEMENT WORKSPACE
// ================================================

export default function AlertManagement({

  onUnauthorized,

}: {

  onUnauthorized: () => void

}) {

  const [page, setPage] = useState(1)

  const [severity, setSeverity] =
    useState<Severity | 'All'>('All')

  const [status, setStatus] =
    useState<AlertStatus | 'All'>('All')

  const [searchInput, setSearchInput] = useState('')

  const [search, setSearch] = useState('')

  const [selectedId, setSelectedId] =
    useState<number | null>(null)

  const [updating, setUpdating] = useState(false)

  const [actionError, setActionError] = useState('')

  const [success, setSuccess] = useState('')

  const actionRef = useRef<AbortController | null>(null)


  useEffect(() => {

    return () => actionRef.current?.abort()

  }, [])


  const parameters = new URLSearchParams({

    page: String(page),
    page_size: String(PAGE_SIZE),
    severity,
    status,
    search,

  })


  const {
    data,
    loading,
    error,
    refresh,
  } = useSecureData<AlertResponse>(

    `/api/alerts?${parameters}`,

    onUnauthorized,

  )


  const selectedAlert = data?.results.find(

    (alert) => alert.alert_id === selectedId

  )


  // ==============================================
  // ALERT LIFECYCLE UPDATE
  // ==============================================

  async function updateStatus(

    alert: SecurityAlert,

    nextStatus: 'Acknowledged' | 'Resolved',

  ) {

    if (updating || actionRef.current) return

    if (nextStatus === 'Resolved') {

      const confirmed = window.confirm(

        `Resolve alert #${alert.alert_id}? ` +
        'Confirm that your investigation and required review are complete.'

      )

      if (!confirmed) return

    }

    const controller = new AbortController()

    actionRef.current = controller

    setUpdating(true)
    setActionError('')
    setSuccess('')

    try {

      await apiRequest(

        `/api/alerts/${alert.alert_id}/status`,

        {

          method: 'PATCH',

          body: JSON.stringify({
            status: nextStatus,
          }),

          signal: controller.signal,

        }

      )

      if (controller.signal.aborted) return

      setSuccess(

        `Alert #${alert.alert_id} successfully ${nextStatus.toLowerCase()}.`

      )

      refresh()

    } catch (error) {

      if (controller.signal.aborted) return

      if (
        error instanceof ApiError
        && error.status === 401
      ) {

        onUnauthorized()

        return

      }

      setActionError(getErrorMessage(error))

      if (
        error instanceof ApiError
        && error.status === 409
      ) {

        refresh()

      }

    } finally {

      actionRef.current = null

      if (!controller.signal.aborted) {

        setUpdating(false)

      }

    }

  }


  // ==============================================
  // EVIDENCE EXPORT
  // ==============================================

  function exportEvidence(alert: SecurityAlert) {

    const evidence = {

      exported_at: new Date().toISOString(),

      review_notice:
        'Model-generated classification. Independent analyst verification required.',

      alert,

    }

    const blob = new Blob(

      [JSON.stringify(evidence, null, 2)],

      { type: 'application/json' },

    )

    const url = URL.createObjectURL(blob)

    const anchor = document.createElement('a')

    anchor.href = url

    anchor.download =
      `sentinelai_alert_${alert.alert_id}.json`

    document.body.appendChild(anchor)

    anchor.click()

    anchor.remove()

    window.setTimeout(
      () => URL.revokeObjectURL(url),
      1000,
    )

  }


  const metrics = [

    {
      title: 'Total Alerts',
      value: data?.summary.total_alerts,
      color: '#00d9d0',
      icon: Bell,
    },

    {
      title: 'New Alerts',
      value: data?.summary.new_alerts,
      color: '#ef4444',
      icon: ShieldAlert,
    },

    {
      title: 'Acknowledged',
      value: data?.summary.acknowledged_alerts,
      color: '#f59e0b',
      icon: Clock,
    },

    {
      title: 'Resolved',
      value: data?.summary.resolved_alerts,
      color: '#10b981',
      icon: CheckCircle,
    },

  ]


  return (

    <div className="analytics-workspace">

      {/* PAGE HEADING */}

      <div className="analytics-heading">

        <div className="page-heading">

          <div className="section-label">
            SECURITY INCIDENT OPERATIONS
          </div>

          <h1>Alert Management</h1>

          <p>
            Investigate security alerts, review evidence
            and manage their investigation lifecycle.
          </p>

        </div>

        <button

          className="refresh-button"

          onClick={refresh}

          disabled={loading || updating}

        >

          <RefreshCw size={15} />

          Refresh Alerts

        </button>

      </div>


      {/* ALERT KPI CARDS */}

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

                {metric.value?.toLocaleString() ?? '—'}

              </div>

              <div className="soc-kpi-caption">

                All stored security alerts

              </div>

            </section>

          )

        })}

      </div>


      {/* ACTION FEEDBACK */}

      {success && (

        <div
          className="alert-success"
          role="status"
        >

          <CheckCircle size={18} />

          {success}

        </div>

      )}


      {(error || actionError) && (

        <div className="auth-error" role="alert">

          {actionError || error}

        </div>

      )}


      {/* ALERT TABLE */}

      <section className="detection-panel">

        <div className="detection-panel-header">

          <Bell size={19} />

          <h2>Security Alert Queue</h2>

        </div>


        <div className="analytics-toolbar">

          <form

            className="analytics-search"

            onSubmit={(event) => {

              event.preventDefault()

              setPage(1)

              setSelectedId(null)

              setSearch(searchInput.trim())

            }}

          >

            <Search size={16} />

            <input

              type="search"

              placeholder="Alert ID, prediction ID or filename"

              aria-label="Search alerts"

              maxLength={255}

              value={searchInput}

              disabled={updating}

              onChange={(event) =>
                setSearchInput(event.target.value)
              }

            />

            <button
              className="refresh-button"
              type="submit"
              disabled={updating}
            >

              Search

            </button>

          </form>


          <select

            value={severity}

            aria-label="Filter alert severity"

            disabled={updating}

            onChange={(event) => {

              setPage(1)

              setSelectedId(null)

              setSeverity(
                event.target.value as Severity | 'All'
              )

            }}

          >

            <option value="All">All severities</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>

          </select>


          <select

            value={status}

            aria-label="Filter alert status"

            disabled={updating}

            onChange={(event) => {

              setPage(1)

              setSelectedId(null)

              setStatus(
                event.target.value as AlertStatus | 'All'
              )

            }}

          >

            <option value="All">All statuses</option>
            <option value="New">New</option>
            <option value="Acknowledged">Acknowledged</option>
            <option value="Resolved">Resolved</option>

          </select>


          <button

            className="refresh-button"

            disabled={updating}

            onClick={() => {

              setPage(1)
              setSeverity('All')
              setStatus('All')
              setSearch('')
              setSearchInput('')
              setSelectedId(null)
              setActionError('')
              setSuccess('')
              refresh()

            }}

          >

            Reset Filters

          </button>

        </div>


        {loading ? (

          <div className="analytics-empty">

            <LoaderCircle
              size={28}
              className="auth-spinner"
            />

            Retrieving security alerts...

          </div>

        ) : data && data.results.length > 0 ? (

          <div className="soc-table-wrapper">

            <table className="soc-table alert-table">

              <thead>

                <tr>

                  <th>Alert ID</th>
                  <th>Severity</th>
                  <th>Status</th>
                  <th>Attack Probability</th>
                  <th>Prediction ID</th>
                  <th>Created At</th>
                  <th>Investigation</th>

                </tr>

              </thead>

              <tbody>

                {data.results.map((alert) => (

                  <tr

                    key={alert.alert_id}

                    className={
                      selectedId === alert.alert_id
                        ? 'alert-selected-row'
                        : ''
                    }

                  >

                    <td>#{alert.alert_id}</td>

                    <td>

                      <span
                        className="soc-severity-tag"
                        style={{
                          color: severityColors[alert.severity],
                          borderColor:
                            `${severityColors[alert.severity]}55`,
                          backgroundColor:
                            `${severityColors[alert.severity]}12`,
                        }}
                      >

                        {alert.severity}

                      </span>

                    </td>

                    <td>

                      <span className={`alert-status ${
                        alert.status.toLowerCase()
                      }`}>

                        {alert.status}

                      </span>

                    </td>

                    <td>

                      {percentage(alert.attack_probability)}

                    </td>

                    <td>#{alert.prediction_id}</td>

                    <td>{formatDate(alert.created_at)}</td>

                    <td>

                      <button

                        className="refresh-button"

                        disabled={updating}

                        aria-pressed={
                          selectedId === alert.alert_id
                        }

                        onClick={() => {

                          setSelectedId(alert.alert_id)

                          setActionError('')
                          setSuccess('')

                        }}

                      >

                        <Search size={14} />

                        Investigate

                      </button>

                    </td>

                  </tr>

                ))}

              </tbody>

            </table>

          </div>

        ) : data && (

          <div className="analytics-empty">

            <Bell size={30} />

            No alerts match the selected filters.

          </div>

        )}


        {data && (

          <div className="analytics-pagination">

            <span>

              {data.total_records} matching alerts

            </span>

            <div>

              <button

                className="refresh-button"

                disabled={page <= 1 || updating}

                onClick={() => {

                  setPage((value) => value - 1)

                  setSelectedId(null)

                }}

              >

                <ChevronLeft size={15} />

                Previous

              </button>

              <span>

                Page {data.total_pages === 0 ? 0 : page}
                {' / '}
                {data.total_pages}

              </span>

              <button

                className="refresh-button"

                disabled={
                  page >= data.total_pages || updating
                }

                onClick={() => {

                  setPage((value) => value + 1)

                  setSelectedId(null)

                }}

              >

                Next

                <ChevronRight size={15} />

              </button>

            </div>

          </div>

        )}

      </section>


      {/* INVESTIGATION PANEL */}

      {selectedAlert && (

        <section className="detection-panel">

          <div className="detection-panel-header">

            <ShieldAlert size={20} />

            <h2>

              Investigation — Alert #{selectedAlert.alert_id}

            </h2>

            <button

              className="refresh-button alert-close"

              disabled={updating}

              aria-label="Close investigation"

              onClick={() => setSelectedId(null)}

            >

              <X size={17} />

            </button>

          </div>


          <div className="alert-investigation-body">

            <div className="alert-investigation-heading">

              <h2>{selectedAlert.title}</h2>

              <p>{selectedAlert.description}</p>

            </div>


            {!selectedAlert.evidence_available && (

              <div className="auth-error">

                <AlertTriangle size={18} />

                The associated prediction record is unavailable.
                Independent investigation is required.

              </div>

            )}


            <div className="alert-evidence-grid">

              {[
                ['Alert ID', `#${selectedAlert.alert_id}`],

                ['Prediction ID', `#${selectedAlert.prediction_id}`],

                ['Severity', selectedAlert.severity],

                ['Status', selectedAlert.status],

                ['Classification', selectedAlert.label ?? 'Unavailable'],

                ['Attack Probability',
                  percentage(selectedAlert.attack_probability)],

                ['Normal Probability',
                  percentage(selectedAlert.normal_probability)],

                ['Decision Threshold',
                  percentage(selectedAlert.threshold)],

                ['Source File',
                  selectedAlert.source_file ?? 'Unknown'],

                ['Record Index',
                  selectedAlert.record_index ?? '—'],

                ['Created At',
                  formatDate(selectedAlert.created_at)],

                ['Acknowledged At',
                  formatDate(selectedAlert.acknowledged_at)],

                ['Resolved At',
                  formatDate(selectedAlert.resolved_at)],

              ].map(([label, value]) => (

                <div
                  className="alert-evidence-item"
                  key={label}
                >

                  <span>{label}</span>

                  <strong>{value}</strong>

                </div>

              ))}

            </div>


            {/* INVESTIGATION LIFECYCLE */}

            <div className="alert-lifecycle">

              {([
                'New',
                'Acknowledged',
                'Resolved',
              ] as AlertStatus[]).map((stage, index) => {

                const stages = [
                  'New',
                  'Acknowledged',
                  'Resolved',
                ]

                const reached = index <= stages.indexOf(
                  selectedAlert.status
                )

                return (

                  <div
                    key={stage}
                    className={`alert-stage ${
                      reached ? 'reached' : ''
                    }`}
                  >

                    <CheckCircle size={18} />

                    {stage}

                  </div>

                )

              })}

            </div>


            <div className="alert-investigation-actions">

              {selectedAlert.status === 'New' && (

                <button

                  className="alert-acknowledge-button"

                  disabled={updating}

                  onClick={() =>
                    updateStatus(
                      selectedAlert,
                      'Acknowledged'
                    )
                  }

                >

                  <Clock size={17} />

                  Acknowledge Alert

                </button>

              )}


              {selectedAlert.status === 'Acknowledged' && (

                <button

                  className="alert-resolve-button"

                  disabled={updating}

                  onClick={() =>
                    updateStatus(
                      selectedAlert,
                      'Resolved'
                    )
                  }

                >

                  <CheckCircle size={17} />

                  Resolve Alert

                </button>

              )}


              {selectedAlert.status === 'Resolved' && (

                <span className="alert-status resolved">

                  Investigation closed

                </span>

              )}


              <button

                className="refresh-button"

                disabled={updating}

                onClick={() =>
                  exportEvidence(selectedAlert)
                }

              >

                <Download size={16} />

                Export Evidence

              </button>

            </div>


            {updating && (

              <p role="status">

                Updating alert status...

              </p>

            )}


            <p className="detection-model-notice">

              Attack predictions do not independently
              establish a confirmed security breach.
              Validate all findings before taking remediation
              actions. Resolving an alert does not perform
              automatic remediation.

            </p>

          </div>

        </section>

      )}

    </div>

  )

}
