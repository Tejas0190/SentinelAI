
import { useEffect, useRef, useState } from 'react'

import {
  BrainCircuit,
  FileText,
  ShieldCheck,
  ShieldAlert,
  Download,
  RefreshCw,
  LoaderCircle,
  AlertTriangle,
  Activity,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react'

import useSecureData from '../hooks/useSecureData'

import {
  apiRequest,
  ApiError,
  getErrorMessage,
} from '../services/api'

import './SecurityAnalytics.css'
import './IncidentReporting.css'


// ================================================
// DATA CONTRACTS
// ================================================

interface SecurityAlert {

  alert_id: number
  prediction_id: number
  severity: string
  status: string
  attack_probability: number
  source_file: string | null
  evidence_available: number

}

interface AlertResponse {

  total_records: number
  total_pages: number
  results: SecurityAlert[]

}

interface ReportingHealth {

  status: string
  service: string
  ollama_version: string
  configured_model: string
  analyst_review_required: boolean

}

interface IncidentReport {

  report_version: string
  generated_at: string
  report_status: string
  validation_status: string

  authoritative_evidence: {

    incident: {

      alert_id: number
      prediction_id: number
      severity: string
      status: string

    }

    detection: {

      model: string
      classification: string
      attack_probability_percent: number
      normal_probability_percent: number
      decision_threshold: number

    }

    unknown_information: string[]

    analyst_review_required: boolean

  }

  ai_analysis: {

    incident_title: string
    executive_summary: string
    incident_description: string
    potential_impact: string
    investigation_steps: string[]
    remediation_recommendations: string[]
    evidence_limitations: string[]
    analyst_review_required: boolean

  }

  review_warnings: string[]

  remediation_policy: string

  performance_metrics: {

    model: string
    completed: boolean
    thinking_present: boolean
    total_duration_seconds: number
    prompt_tokens: number
    generated_tokens: number
    tokens_per_second: number

  }

  analyst_review_required: boolean

}

interface ReportResponse {

  status: string
  alert_id: number
  report: IncidentReport

}


// ================================================
// REPORT EXPORT
// ================================================

function downloadFile(
  filename: string,
  content: string,
  contentType: string,
) {

  const blob = new Blob(
    [content],
    { type: contentType },
  )

  const url = URL.createObjectURL(blob)

  const anchor = document.createElement('a')

  anchor.href = url
  anchor.download = filename

  document.body.appendChild(anchor)

  anchor.click()
  anchor.remove()

  window.setTimeout(
    () => URL.revokeObjectURL(url),
    1000,
  )

}


// ================================================
// TEXT REPORT FORMATTER
// ================================================

function buildTextReport(report: IncidentReport) {

  const evidence = report.authoritative_evidence

  const incident = evidence.incident
  const detection = evidence.detection

  const analysis = report.ai_analysis

  const metrics = report.performance_metrics

  const numbered = (items: string[]) =>
    items.map(
      (item, index) => `${index + 1}. ${item}`
    ).join('\n')

  return [

    'SENTINELAI — AI INCIDENT REPORT',

    '='.repeat(65),

    'DRAFT — ANALYST REVIEW REQUIRED',

    `Report version: ${report.report_version}`,

    `Generated at: ${report.generated_at}`,

    `Validation: ${report.validation_status}`,

    '',

    'AUTHORITATIVE EVIDENCE',

    '-'.repeat(65),

    `Alert ID: ${incident.alert_id}`,

    `Prediction ID: ${incident.prediction_id}`,

    `Severity: ${incident.severity}`,

    `Status at generation: ${incident.status}`,

    `Model: ${detection.model}`,

    `Classification: ${detection.classification}`,

    `Attack probability: ${detection.attack_probability_percent}%`,

    `Normal probability: ${detection.normal_probability_percent}%`,

    `Decision threshold: ${detection.decision_threshold * 100}%`,

    '',

    'AI-GENERATED ANALYSIS',

    '-'.repeat(65),

    analysis.incident_title,

    '',

    'EXECUTIVE SUMMARY',

    analysis.executive_summary,

    '',

    'INCIDENT DESCRIPTION',

    analysis.incident_description,

    '',

    'POTENTIAL IMPACT',

    analysis.potential_impact,

    '',

    'INVESTIGATION STEPS',

    numbered(analysis.investigation_steps),

    '',

    'REMEDIATION RECOMMENDATIONS',

    numbered(analysis.remediation_recommendations),

    '',

    'EVIDENCE LIMITATIONS',

    numbered(analysis.evidence_limitations),

    '',

    'UNKNOWN INFORMATION',

    numbered(evidence.unknown_information),

    '',

    'REVIEW WARNINGS',

    numbered(report.review_warnings),

    '',

    'REMEDIATION POLICY',

    report.remediation_policy,

    '',

    'AI PERFORMANCE METRICS',

    `Model: ${metrics.model}`,

    `Generation completed: ${metrics.completed}`,

    `Thinking present: ${metrics.thinking_present}`,

    `Total duration: ${metrics.total_duration_seconds} seconds`,

    `Prompt tokens: ${metrics.prompt_tokens}`,

    `Generated tokens: ${metrics.generated_tokens}`,

    `Tokens per second: ${metrics.tokens_per_second}`,

    '',

    'Analyst review required: YES',

    'No remediation actions were executed.',

  ].join('\n')

}


// ================================================
// REUSABLE REPORT SECTION
// ================================================

function ReportSection({

  title,
  content,

}: {

  title: string
  content: string | string[]

}) {

  return (

    <section className="report-section">

      <h3>{title}</h3>

      {Array.isArray(content) ? (

        <ol>

          {content.map((item, index) => (

            <li key={index}>{item}</li>

          ))}

        </ol>

      ) : (

        <p>{content}</p>

      )}

    </section>

  )

}


// ================================================
// REPORTING WORKSPACE
// ================================================

export default function IncidentReporting({

  onUnauthorized,

}: {

  onUnauthorized: () => void

}) {

  const [page, setPage] = useState(1)

  const [severity, setSeverity] = useState('All')

  const [status, setStatus] = useState('All')

  const [selectedId, setSelectedId] =
    useState<number | null>(null)

  const [report, setReport] =
    useState<IncidentReport | null>(null)

  const [generating, setGenerating] = useState(false)

  const [generationError, setGenerationError] =
    useState('')

  const requestRef =
    useRef<AbortController | null>(null)


  useEffect(() => {

    return () => requestRef.current?.abort()

  }, [])


  // Retrieve alerts using the existing protected API.

  const parameters = new URLSearchParams({

    page: String(page),
    page_size: '20',
    severity,
    status,

  })


  const alerts = useSecureData<AlertResponse>(

    `/api/alerts?${parameters}`,

    onUnauthorized,

  )


  const health = useSecureData<ReportingHealth>(

    '/api/reporting/health',

    onUnauthorized,

  )


  const selectedAlert = alerts.data?.results.find(

    (alert) => alert.alert_id === selectedId

  )


  const isAvailable =
    health.data?.status === 'available'


  function resetSelection() {

    setSelectedId(null)
    setReport(null)
    setGenerationError('')

  }


  // ==============================================
  // GENERATE AI INCIDENT REPORT
  // ==============================================

  async function generateReport() {

    if (
      !selectedAlert
      || !selectedAlert.evidence_available
      || !isAvailable
      || generating
      || requestRef.current
    ) return

    const alertId = selectedAlert.alert_id

    const controller = new AbortController()

    requestRef.current = controller

    setGenerating(true)
    setGenerationError('')
    setReport(null)

    try {

      const response = await apiRequest<ReportResponse>(

        `/api/reporting/alerts/${alertId}/report`,

        {

          method: 'POST',

          signal: controller.signal,

        }

      )

      if (controller.signal.aborted) return

      if (
        response.status !== 'success'
        || response.alert_id !== alertId
        || response.report?.analyst_review_required !== true
      ) {

        throw new ApiError(
          502,
          'Invalid incident report received.',
        )

      }

      setReport(response.report)

    } catch (error) {

      if (controller.signal.aborted) return

      if (
        error instanceof ApiError
        && error.status === 401
      ) {

        onUnauthorized()

        return

      }

      setGenerationError(
        getErrorMessage(error)
      )

    } finally {

      requestRef.current = null

      if (!controller.signal.aborted) {

        setGenerating(false)

      }

    }

  }


  const evidence = report?.authoritative_evidence

  const analysis = report?.ai_analysis

  const metrics = report?.performance_metrics


  const statusChanged = Boolean(

    evidence

    && selectedAlert

    && evidence.incident.status !== selectedAlert.status

  )


  return (

    <div className="analytics-workspace">

      {/* PAGE HEADING */}

      <div className="analytics-heading">

        <div className="page-heading">

          <div className="section-label">

            GENERATIVE AI SECURITY ENGINE

          </div>

          <h1>AI Incident Reporting</h1>

          <p>

            Generate evidence-based incident reports
            using the local Qwen language model.

          </p>

        </div>

        <button

          className="refresh-button"

          disabled={generating || health.loading}

          onClick={health.refresh}

        >

          <RefreshCw size={15} />

          Refresh AI Status

        </button>

      </div>


      {/* AI ENGINE STATUS */}

      <section className="detection-panel">

        <div className="detection-panel-header">

          <BrainCircuit size={21} />

          <h2>AI Reporting Engine</h2>

        </div>

        <div className="detection-engine-grid">

          <div>

            <span>Configured Model</span>

            <strong>

              {health.data?.configured_model ?? '—'}

            </strong>

          </div>

          <div>

            <span>Ollama Version</span>

            <strong>

              {health.data?.ollama_version ?? '—'}

            </strong>

          </div>

          <div>

            <span>Reporting Service</span>

            <strong style={{

              color: health.loading

                ? '#94a3b8'

                : isAvailable

                  ? '#10b981'

                  : '#ef4444',

            }}>

              {health.loading
                ? 'Checking...'
                : isAvailable
                  ? 'Available'
                  : 'Unavailable'}

            </strong>

          </div>

          <div>

            <span>Human Review</span>

            <strong style={{ color: '#f59e0b' }}>

              Required

            </strong>

          </div>

        </div>

        {health.error && (

          <div className="analytics-error auth-error">

            {health.error}

          </div>

        )}

        <p className="detection-model-notice">

          Service availability does not guarantee
          successful model inference.

        </p>

      </section>


      {/* ALERT SELECTION */}

      <div className="report-selection-grid">

        <section className="detection-panel">

          <div className="detection-panel-header">

            <ShieldAlert size={19} />

            <h2>Select Security Alert</h2>

          </div>

          <div className="detection-panel-body">

            <div className="report-filter-grid">

              <select

                aria-label="Filter severity"

                value={severity}

                disabled={generating}

                onChange={(event) => {

                  setSeverity(event.target.value)
                  setPage(1)
                  resetSelection()

                }}

              >

                <option value="All">All severities</option>
                <option value="Critical">Critical</option>
                <option value="High">High</option>
                <option value="Medium">Medium</option>
                <option value="Low">Low</option>

              </select>


              <select

                aria-label="Filter alert status"

                value={status}

                disabled={generating}

                onChange={(event) => {

                  setStatus(event.target.value)
                  setPage(1)
                  resetSelection()

                }}

              >

                <option value="All">All statuses</option>
                <option value="New">New</option>
                <option value="Acknowledged">Acknowledged</option>
                <option value="Resolved">Resolved</option>

              </select>

            </div>


            <label htmlFor="report-alert">

              Security alert

            </label>

            <select

              id="report-alert"

              className="report-alert-select"

              value={selectedId ?? ''}

              disabled={generating || alerts.loading}

              onChange={(event) => {

                setSelectedId(

                  event.target.value
                    ? Number(event.target.value)
                    : null

                )

                setReport(null)
                setGenerationError('')

              }}

            >

              <option value="">

                {alerts.loading
                  ? 'Loading security alerts...'
                  : 'Select an alert'}

              </option>

              {alerts.data?.results.map((alert) => (

                <option

                  key={alert.alert_id}

                  value={alert.alert_id}

                  disabled={!alert.evidence_available}

                >

                  #{alert.alert_id} | {alert.severity}
                  {' | '}
                  {alert.status}

                  {!alert.evidence_available
                    ? ' | Evidence unavailable'
                    : ''}

                </option>

              ))}

            </select>


            <div className="analytics-pagination">

              <button

                className="refresh-button"

                disabled={page <= 1 || generating || alerts.loading}

                onClick={() => {

                  resetSelection()
                  setPage((value) => value - 1)

                }}

              >

                <ChevronLeft size={16} />

                Previous

              </button>

              <span>

                Page {page} / {alerts.data?.total_pages ?? '—'}

              </span>

              <button

                className="refresh-button"

                disabled={

                  generating

                  || alerts.loading

                  || page >= (alerts.data?.total_pages ?? 0)

                }

                onClick={() => {

                  resetSelection()
                  setPage((value) => value + 1)

                }}

              >

                Next

                <ChevronRight size={16} />

              </button>

            </div>


            <button

              className="refresh-button"

              disabled={generating || alerts.loading}

              onClick={alerts.refresh}

            >

              <RefreshCw size={15} />

              Refresh Alert List

            </button>


            {alerts.error && (

              <div className="auth-error">

                {alerts.error}

              </div>

            )}


            <button

              className="detection-run-button"

              disabled={

                !selectedAlert

                || !selectedAlert.evidence_available

                || !isAvailable

                || generating

              }

              onClick={generateReport}

            >

              {generating

                ? <LoaderCircle size={20} className="auth-spinner" />

                : <BrainCircuit size={20} />}

              {generating

                ? 'Generating Incident Report...'

                : report

                  ? 'Regenerate Incident Report'

                  : 'Generate AI Incident Report'}

            </button>

            <p className="detection-note">

              Report generation uses local AI inference.
              Actual processing time depends on system resources.

            </p>

          </div>

        </section>


        {/* SELECTED ALERT EVIDENCE */}

        <section className="detection-panel">

          <div className="detection-panel-header">

            <ShieldCheck size={19} />

            <h2>Selected Alert Evidence</h2>

          </div>

          {selectedAlert ? (

            <div className="detection-panel-body">

              {[

                ['Alert ID', `#${selectedAlert.alert_id}`],

                ['Prediction ID', `#${selectedAlert.prediction_id}`],

                ['Severity', selectedAlert.severity],

                ['Status', selectedAlert.status],

                ['Attack probability',
                  `${(selectedAlert.attack_probability * 100).toFixed(2)}%`],

                ['Source file',
                  selectedAlert.source_file ?? 'Unknown'],

              ].map(([label, value]) => (

                <div

                  className="detection-classification-summary"

                  key={label}

                >

                  <span>{label}</span>

                  <strong>{value}</strong>

                </div>

              ))}

            </div>

          ) : (

            <div className="analytics-empty">

              <ShieldCheck size={35} />

              Select an alert to review its evidence.

            </div>

          )}

        </section>

      </div>


      {generationError && (

        <div className="auth-error" role="alert">

          <AlertTriangle size={18} />

          {generationError}

        </div>

      )}


      {/* GENERATION STATE */}

      {generating && (

        <section className="detection-panel">

          <div className="report-generating" role="status">

            <LoaderCircle
              size={42}
              className="auth-spinner"
            />

            <h2>Generating Incident Report</h2>

            <p>

              Extracting evidence, performing local
              AI inference and validating the response.

            </p>

            <span>

              No remediation actions are being executed.

            </span>

          </div>

        </section>

      )}


      {/* GENERATED REPORT */}

      {report && evidence && analysis && metrics && (

        <section className="detection-panel">

          <div className="detection-panel-header">

            <FileText size={20} />

            <h2>

              Incident Report — Alert #{evidence.incident.alert_id}

            </h2>

          </div>

          <div className="report-body">

            <div className="report-review-warning">

              <AlertTriangle size={24} />

              <div>

                <strong>

                  Draft — Analyst Review Required

                </strong>

                <p>

                  AI-generated analysis must be independently
                  verified before any operational action.

                </p>

              </div>

            </div>


            {statusChanged && (

              <div className="auth-error">

                The current alert status differs from
                the status captured in this report.
                Regenerate the report if current evidence is required.

              </div>

            )}


            <div className="report-metadata">

              <span>

                Version: {report.report_version}

              </span>

              <span>

                Generated: {
                  new Date(report.generated_at).toLocaleString()
                }

              </span>

              <span>

                {report.validation_status}

              </span>

            </div>


            {/* AUTHORITATIVE EVIDENCE */}

            <div className="report-evidence">

              <h2>

                <ShieldCheck size={20} />

                Authoritative Evidence

              </h2>

              <div className="alert-evidence-grid">

                {[

                  ['Alert ID',
                    `#${evidence.incident.alert_id}`],

                  ['Prediction ID',
                    `#${evidence.incident.prediction_id}`],

                  ['Severity',
                    evidence.incident.severity],

                  ['Status at generation',
                    evidence.incident.status],

                  ['Detection model',
                    evidence.detection.model],

                  ['Classification',
                    evidence.detection.classification],

                  ['Attack probability',
                    `${evidence.detection.attack_probability_percent}%`],

                  ['Normal probability',
                    `${evidence.detection.normal_probability_percent}%`],

                  ['Decision threshold',
                    `${evidence.detection.decision_threshold * 100}%`],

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

            </div>


            {/* AI ANALYSIS */}

            <div className="report-analysis-heading">

              <BrainCircuit size={23} />

              <div>

                <span>AI-GENERATED ANALYSIS</span>

                <h2>{analysis.incident_title}</h2>

              </div>

            </div>


            <ReportSection

              title="Executive Summary"

              content={analysis.executive_summary}

            />

            <ReportSection

              title="Incident Description"

              content={analysis.incident_description}

            />

            <ReportSection

              title="Potential Impact"

              content={analysis.potential_impact}

            />

            <ReportSection

              title="Investigation Steps"

              content={analysis.investigation_steps}

            />

            <ReportSection

              title="Remediation Recommendations"

              content={analysis.remediation_recommendations}

            />

            <ReportSection

              title="Evidence Limitations"

              content={analysis.evidence_limitations}

            />

            <ReportSection

              title="Unknown Information"

              content={evidence.unknown_information}

            />

            <ReportSection

              title="Review Warnings"

              content={report.review_warnings}

            />

            <ReportSection

              title="Remediation Policy"

              content={report.remediation_policy}

            />


            {/* INFERENCE METRICS */}

            <div className="report-performance">

              <h2>

                <Activity size={19} />

                AI Performance Metrics

              </h2>

              <div className="report-metrics-grid">

                {[

                  ['Model', metrics.model],

                  ['Generation time',
                    `${metrics.total_duration_seconds} s`],

                  ['Prompt tokens',
                    metrics.prompt_tokens],

                  ['Generated tokens',
                    metrics.generated_tokens],

                  ['Generation speed',
                    `${metrics.tokens_per_second} tok/s`],

                  ['Generation completed',
                    metrics.completed ? 'Yes' : 'No'],

                ].map(([label, value]) => (

                  <div
                    className="report-metric"
                    key={label}
                  >

                    <span>{label}</span>

                    <strong>{value}</strong>

                  </div>

                ))}

              </div>

            </div>


            {/* EXPORT CONTROLS */}

            <div className="report-export-actions">

              <button

                className="refresh-button"

                onClick={() => downloadFile(

                  `sentinelai_incident_${evidence.incident.alert_id}.json`,

                  JSON.stringify(report, null, 2),

                  'application/json',

                )}

              >

                <Download size={17} />

                Export JSON Report

              </button>

              <button

                className="refresh-button"

                onClick={() => downloadFile(

                  `sentinelai_incident_${evidence.incident.alert_id}.txt`,

                  buildTextReport(report),

                  'text/plain;charset=utf-8',

                )}

              >

                <Download size={17} />

                Export Text Report

              </button>

            </div>

          </div>

        </section>

      )}


      <p className="detection-model-notice">

        Reports are advisory drafts. No network blocking,
        account disabling, host isolation or other
        remediation actions are executed automatically.
        Report drafts are retained only while this
        workspace remains mounted; export them before leaving.

      </p>

    </div>

  )

}
