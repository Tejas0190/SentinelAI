
import ReactECharts from 'echarts-for-react'
import type { EChartsOption } from 'echarts'
import { Link } from 'react-router-dom'

import {
  ShieldCheck,
  Activity,
  Bell,
  Database,
  Server,
  BrainCircuit,
  BarChart3,
} from 'lucide-react'

import ThreatGlobe from '../components/ThreatGlobe'
import './CommandCenter.css'


// ================================================
// BACKEND DATA CONTRACT
// ================================================

type Severity = 'Critical' | 'High' | 'Medium' | 'Low'

type ServiceState =
  | 'available'
  | 'unavailable'
  | 'unknown'

export interface DashboardSnapshot {

  total_predictions: number

  total_threats: number

  open_alerts: number

  critical_alerts: number

  severity_distribution: Record<Severity, number>

  timeline: {

    date: string
    attacks: number
    normal: number

  }[]

  recent_alerts: {

    alert_id: number
    title: string
    severity: Severity
    status: string
    created_at: string

  }[]

  services: {

    detection_api: ServiceState
    detection_model: ServiceState
    database: ServiceState
    reporting_api: ServiceState

  }

}


// ================================================
// VISUAL CONFIGURATION
// ================================================

const severityColors = {

  Critical: '#ef4444',
  High: '#f97316',
  Medium: '#f59e0b',
  Low: '#38bdf8',

}

const severities: Severity[] = [

  'Critical',
  'High',
  'Medium',
  'Low',

]


function formatNumber(value?: number) {

  return value === undefined
    ? '—'
    : value.toLocaleString()

}


// ================================================
// EMPTY DATA STATE
// ================================================

function EmptyState({ message }: { message: string }) {

  return (

    <div className="soc-empty">

      <Database size={24} strokeWidth={1.3} />

      <span>{message}</span>

    </div>

  )

}


// ================================================
// COMMAND CENTER
// ================================================

export default function CommandCenter({

  data,

}: {

  data?: DashboardSnapshot

}) {


  // Security KPI configuration

  const metrics = [

    {
      title: 'Total Predictions',
      value: data?.total_predictions,
      icon: Activity,
      color: '#00d9d0',
      caption: 'Processed security records',
    },

    {
      title: 'Detected Threats',
      value: data?.total_threats,
      icon: ShieldCheck,
      color: '#ef4444',
      caption: 'Attack classifications',
    },

    {
      title: 'Open Alerts',
      value: data?.open_alerts,
      icon: Bell,
      color: '#f59e0b',
      caption: 'Awaiting resolution',
    },

    {
      title: 'Critical Alerts',
      value: data?.critical_alerts,
      icon: Activity,
      color: '#f97316',
      caption: 'Unresolved critical alerts',
    },

  ]


  // ==============================================
  // SEVERITY DISTRIBUTION CHART
  // ==============================================

  const severityOption: EChartsOption = {

    backgroundColor: 'transparent',

    animationDuration: 500,

    tooltip: {

      trigger: 'item',

    },

    series: [

      {

        type: 'pie',

        radius: ['65%', '84%'],

        center: ['50%', '50%'],

        avoidLabelOverlap: true,

        label: {
          show: false,
        },

        labelLine: {
          show: false,
        },

        itemStyle: {

          borderColor: '#0b1218',
          borderWidth: 3,
          borderRadius: 4,

        },

        data: severities.map((severity) => ({

          name: severity,

          value:
            data?.severity_distribution[severity] ?? 0,

          itemStyle: {

            color: severityColors[severity],

          },

        })),

      },

    ],

    graphic: [

      {

        type: 'text',

        left: 'center',

        top: '41%',

        style: {

          text: formatNumber(data?.open_alerts),

          fill: '#e2e8f0',

          fontSize: 27,

          fontWeight: 600,

        },

      },

      {

        type: 'text',

        left: 'center',

        top: '57%',

        style: {

          text: 'OPEN ALERTS',

          fill: '#64748b',

          fontSize: 10,

        },

      },

    ],

  }


  // ==============================================
  // THREAT ACTIVITY TIMELINE
  // ==============================================

  const timelineOption: EChartsOption = {

    backgroundColor: 'transparent',

    color: ['#ef4444', '#00d9d0'],

    tooltip: {

      trigger: 'axis',

      backgroundColor: '#111a22',

      borderColor: '#263944',

      textStyle: {
        color: '#e2e8f0',
      },

    },

    legend: {

      right: 10,

      top: 8,

      textStyle: {
        color: '#94a3b8',
      },

    },

    grid: {

      left: 48,
      right: 24,
      top: 50,
      bottom: 32,

    },

    xAxis: {

      type: 'category',

      boundaryGap: false,

      data: data?.timeline.map(
        (item) => item.date
      ) ?? [],

      axisLabel: {
        color: '#8498a5',
        fontSize: 10,
      },

      axisLine: {
        lineStyle: {
          color: '#263944',
        },
      },

    },

    yAxis: {

      type: 'value',

      min: 0,

      minInterval: 1,

      axisLabel: {
        color: '#8498a5',
      },

      splitLine: {

        lineStyle: {

          color: '#1b2933',

          type: 'dashed',

        },

      },

    },

    series: [

      {

        name: 'Detected Threats',

        type: 'line',

        data: data?.timeline.map(
          (item) => item.attacks
        ) ?? [],

        smooth: false,

        symbol: 'circle',

        symbolSize: 5,

        lineStyle: {
          width: 2,
        },

        areaStyle: {
          opacity: 0.08,
        },

      },

      {

        name: 'Normal Activity',

        type: 'line',

        data: data?.timeline.map(
          (item) => item.normal
        ) ?? [],

        smooth: false,

        symbol: 'circle',

        symbolSize: 5,

        lineStyle: {
          width: 2,
        },

        areaStyle: {
          opacity: 0.06,
        },

      },

    ],

  }


  // ==============================================
  // SYSTEM HEALTH CONFIGURATION
  // ==============================================

  const services = [

    {
      name: 'Detection API',
      icon: Server,
      description: 'FastAPI prediction service',
      state: data?.services.detection_api,
    },

    {
      name: 'Detection Model',
      icon: ShieldCheck,
      description: 'Random Forest classifier',
      state: data?.services.detection_model,
    },

    {
      name: 'Security Database',
      icon: Database,
      description: 'SQLite telemetry storage',
      state: data?.services.database,
    },

    {
      name: 'AI Reporting Service',
      icon: BrainCircuit,
      description: 'Qwen incident intelligence',
      state: data?.services.reporting_api,
    },

  ]


  return (

    <div className="soc-dashboard">

      {/* Dashboard heading */}

      <div className="soc-heading">

        <div>

          <div className="section-label">
            SECURITY OPERATIONS CENTER
          </div>

          <h1>SOC Command Center</h1>

          <p>
            Threat detection, security analytics
            and incident intelligence.
          </p>

        </div>

        <div className="soc-data-status">

          <span
            className={
              data ? 'status-available' : 'status-unknown'
            }
          />

          {data
            ? 'Telemetry loaded'
            : 'Awaiting backend connection'}

        </div>

      </div>


      {/* KPI cards */}

      <div className="soc-kpi-grid">

        {metrics.map((metric) => {

          const Icon = metric.icon

          return (

            <section
              className="soc-kpi-card"
              key={metric.title}
            >

              <div className="soc-kpi-heading">

                <span>{metric.title}</span>

                <Icon
                  size={19}
                  color={metric.color}
                  strokeWidth={1.7}
                />

              </div>

              <div
                className="soc-kpi-value"
                style={{ color: metric.color }}
              >

                {formatNumber(metric.value)}

              </div>

              <div className="soc-kpi-caption">

                {metric.caption}

              </div>

            </section>

          )

        })}

      </div>


      {/* Global threat globe and severity chart */}

      <div className="soc-visual-grid">

        <div className="soc-globe-wrapper">

          <ThreatGlobe />

        </div>

        <section className="soc-panel">

          <div className="soc-panel-heading">

            <h2>Alert Severity</h2>

            <span>Unresolved alerts</span>

          </div>

          {data ? (

            data.open_alerts > 0 ? (

              <ReactECharts
                option={severityOption}
                style={{ height: 250 }}
              />

            ) : (

              <EmptyState message="No unresolved alerts" />

            )

          ) : (

            <EmptyState message="Awaiting alert telemetry" />

          )}

          <div className="soc-severity-list">

            {severities.map((severity) => (

              <div
                className="soc-severity-row"
                key={severity}
              >

                <span
                  className="severity-dot"
                  style={{
                    backgroundColor:
                      severityColors[severity],
                  }}
                />

                <span>{severity}</span>

                <strong>

                  {formatNumber(
                    data?.severity_distribution[severity]
                  )}

                </strong>

              </div>

            ))}

          </div>

        </section>

      </div>


      {/* Threat activity chart */}

      <section className="soc-panel">

        <div className="soc-panel-heading">

          <div>

            <h2>Threat Activity Timeline</h2>

            <span>
              Attack and normal classifications · Last 7 days
            </span>

          </div>

          <BarChart3
            size={19}
            color="#64748b"
          />

        </div>

        {data && data.timeline.length > 0 ? (

          <ReactECharts
            option={timelineOption}
            style={{ height: 280 }}
          />

        ) : (

          <EmptyState
            message={
              data
                ? 'No activity during the selected period'
                : 'Awaiting prediction history'
            }
          />

        )}

      </section>


      {/* Alerts and infrastructure health */}

      <div className="soc-bottom-grid">

        <section className="soc-panel">

          <div className="soc-panel-heading">

            <div>

              <h2>Recent Security Alerts</h2>

              <span>Latest detection alerts</span>

            </div>

            <Link
              to="/alerts"
              className="soc-panel-link"
            >

              View all

            </Link>

          </div>

          {data && data.recent_alerts.length > 0 ? (

            <div className="soc-table-wrapper">

              <table className="soc-table">

                <thead>

                  <tr>

                    <th>Alert ID</th>
                    <th>Detection</th>
                    <th>Severity</th>
                    <th>Status</th>

                  </tr>

                </thead>

                <tbody>

                  {data.recent_alerts.map((alert) => (

                    <tr key={alert.alert_id}>

                      <td>#{alert.alert_id}</td>

                      <td>{alert.title}</td>

                      <td>

                        <span
                          className="soc-severity-tag"
                          style={{
                            color:
                              severityColors[alert.severity],
                            borderColor:
                              `${severityColors[alert.severity]}44`,
                            backgroundColor:
                              `${severityColors[alert.severity]}12`,
                          }}
                        >

                          {alert.severity}

                        </span>

                      </td>

                      <td>{alert.status}</td>

                    </tr>

                  ))}

                </tbody>

              </table>

            </div>

          ) : (

            <EmptyState
              message={
                data
                  ? 'No security alerts available'
                  : 'Awaiting security database'
              }
            />

          )}

        </section>


        {/* System Health */}

        <section className="soc-panel">

          <div className="soc-panel-heading">

            <div>

              <h2>System Health</h2>

              <span>Security service availability</span>

            </div>

            <Link
              to="/system-health"
              className="soc-panel-link"
            >

              Details

            </Link>

          </div>

          <div className="soc-service-list">

            {services.map((service) => {

              const Icon = service.icon

              const state = service.state ?? 'unknown'

              return (

                <div
                  className="soc-service-row"
                  key={service.name}
                >

                  <div className="soc-service-icon">

                    <Icon size={19} strokeWidth={1.5} />

                  </div>

                  <div className="soc-service-info">

                    <strong>{service.name}</strong>

                    <span>{service.description}</span>

                  </div>

                  <div className="soc-service-status">

                    <span className={`status-${state}`} />

                    {state === 'available'
                      ? 'Available'
                      : state === 'unavailable'
                        ? 'Unavailable'
                        : 'Unknown'}

                  </div>

                </div>

              )

            })}

          </div>

        </section>

      </div>


      {/* Footer */}

      <footer className="soc-dashboard-footer">

        <span>
          SentinelAI 2.0 · AI-Powered Threat Detection
        </span>

        <span>
          Local Security Operations Environment
        </span>

      </footer>

    </div>

  )

}
