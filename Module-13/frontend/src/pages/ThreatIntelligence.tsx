
import ReactECharts from 'echarts-for-react'

import type { EChartsOption } from 'echarts'

import {
  Activity,
  ShieldAlert,
  ShieldCheck,
  BarChart3,
  RefreshCw,
  LoaderCircle,
  Database,
} from 'lucide-react'

import useSecureData from '../hooks/useSecureData'

import './SecurityAnalytics.css'


interface IntelligenceResponse {

  total_predictions: number
  attacks: number
  normal: number
  attack_rate: number

  timeline: {

    date: string
    attacks: number
    normal: number

  }[]

  probability_distribution: {

    range: string
    count: number

  }[]

  severity_distribution: Record<string, number>

}


const chartAxis = {

  axisLabel: {
    color: '#8498a5',
    fontSize: 11,
  },

  axisLine: {
    lineStyle: {
      color: '#263944',
    },
  },

}


export default function ThreatIntelligence({

  onUnauthorized,

}: {

  onUnauthorized: () => void

}) {

  const {
    data,
    loading,
    error,
    refresh,
  } = useSecureData<IntelligenceResponse>(

    '/api/analytics/intelligence',

    onUnauthorized,

  )


  const metrics = [

    {
      title: 'Total Predictions',
      value: data?.total_predictions,
      icon: Activity,
      color: '#00d9d0',
    },

    {
      title: 'Attack Classifications',
      value: data?.attacks,
      icon: ShieldAlert,
      color: '#ef4444',
    },

    {
      title: 'Normal Classifications',
      value: data?.normal,
      icon: ShieldCheck,
      color: '#10b981',
    },

    {
      title: 'Attack Classification Rate',
      value: data
        ? data.total_predictions > 0
          ? `${data.attack_rate}%`
          : 'N/A'
        : undefined,
      icon: BarChart3,
      color: '#f59e0b',
    },

  ]


  // ==============================================
  // CLASSIFICATION DISTRIBUTION
  // ==============================================

  const classificationChart: EChartsOption = {

    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} ({d}%)',
    },

    legend: {
      bottom: 5,
      textStyle: {
        color: '#94a3b8',
      },
    },

    series: [

      {
        type: 'pie',

        radius: ['55%', '78%'],

        center: ['50%', '43%'],

        stillShowZeroSum: false,

        label: {
          color: '#dce7ee',
          formatter: '{d}%',
        },

        itemStyle: {
          borderWidth: 3,
          borderColor: '#0b1218',
        },

        data: [

          {
            name: 'Attack',
            value: data?.attacks ?? 0,
            itemStyle: { color: '#ef4444' },
          },

          {
            name: 'Normal',
            value: data?.normal ?? 0,
            itemStyle: { color: '#10b981' },
          },

        ],

      },

    ],

  }


  // ==============================================
  // ACTIVITY TIMELINE
  // ==============================================

  const timelineChart: EChartsOption = {

    color: ['#ef4444', '#00d9d0'],

    tooltip: {
      trigger: 'axis',
    },

    legend: {
      top: 8,
      textStyle: {
        color: '#94a3b8',
      },
    },

    grid: {
      left: 42,
      right: 20,
      top: 48,
      bottom: 35,
    },

    xAxis: {

      ...chartAxis,

      type: 'category',

      data: data?.timeline.map(
        (item) => item.date.slice(5)
      ) ?? [],

    },

    yAxis: {

      ...chartAxis,

      type: 'value',

      minInterval: 1,

      splitLine: {
        lineStyle: {
          color: '#203039',
          type: 'dashed',
        },
      },

    },

    series: [

      {
        name: 'Attack',
        type: 'line',
        data: data?.timeline.map(
          (item) => item.attacks
        ) ?? [],
        symbolSize: 6,
        lineStyle: { width: 2 },
        areaStyle: { opacity: 0.08 },
      },

      {
        name: 'Normal',
        type: 'line',
        data: data?.timeline.map(
          (item) => item.normal
        ) ?? [],
        symbolSize: 6,
        lineStyle: { width: 2 },
        areaStyle: { opacity: 0.06 },
      },

    ],

  }


  // ==============================================
  // ATTACK PROBABILITY DISTRIBUTION
  // ==============================================

  const probabilityChart: EChartsOption = {

    tooltip: {
      trigger: 'axis',
    },

    grid: {
      left: 42,
      right: 20,
      top: 25,
      bottom: 45,
    },

    xAxis: {

      ...chartAxis,

      type: 'category',

      data: data?.probability_distribution.map(
        (item) => item.range
      ) ?? [],

      axisLabel: {
        color: '#8498a5',
        fontSize: 10,
        interval: 0,
        rotate: 12,
      },

    },

    yAxis: {

      ...chartAxis,

      type: 'value',

      minInterval: 1,

      splitLine: {
        lineStyle: {
          color: '#203039',
        },
      },

    },

    series: [

      {
        name: 'Predictions',

        type: 'bar',

        barMaxWidth: 48,

        data: data?.probability_distribution.map(

          (item, index) => ({

            value: item.count,

            itemStyle: {

              color: [
                '#10b981',
                '#00d9d0',
                '#f59e0b',
                '#f97316',
                '#ef4444',
              ][index],

              borderRadius: [4, 4, 0, 0],

            },

          })

        ) ?? [],

      },

    ],

  }


  // ==============================================
  // ALERT SEVERITY
  // ==============================================

  const severityColors = [

    '#ef4444',
    '#f97316',
    '#f59e0b',
    '#38bdf8',

  ]

  const severities = [

    'Critical',
    'High',
    'Medium',
    'Low',

  ]


  const severityChart: EChartsOption = {

    tooltip: {
      trigger: 'axis',
    },

    grid: {
      left: 78,
      right: 35,
      top: 25,
      bottom: 35,
    },

    xAxis: {

      ...chartAxis,

      type: 'value',

      minInterval: 1,

      splitLine: {
        lineStyle: {
          color: '#203039',
        },
      },

    },

    yAxis: {

      ...chartAxis,

      type: 'category',

      inverse: true,

      data: severities,

    },

    series: [

      {

        name: 'Open alerts',

        type: 'bar',

        barMaxWidth: 25,

        label: {
          show: true,
          position: 'right',
          color: '#dce7ee',
        },

        data: severities.map(

          (severity, index) => ({

            value:
              data?.severity_distribution[severity] ?? 0,

            itemStyle: {

              color: severityColors[index],

              borderRadius: [0, 4, 4, 0],

            },

          })

        ),

      },

    ],

  }


  const charts = [

    {
      title: 'Classification Distribution',
      description: 'All stored predictions',
      option: classificationChart,
    },

    {
      title: 'Threat Activity Timeline',
      description: 'Last seven calendar days',
      option: timelineChart,
    },

    {
      title: 'Attack Probability Distribution',
      description: 'Model scores across all predictions',
      option: probabilityChart,
    },

    {
      title: 'Alert Severity Distribution',
      description: 'New and acknowledged alerts',
      option: severityChart,
    },

  ]


  return (

    <div className="analytics-workspace">

      <div className="analytics-heading">

        <div className="page-heading">

          <div className="section-label">

            SECURITY ANALYTICS ENGINE

          </div>

          <h1>Threat Intelligence</h1>

          <p>

            Analyze detection trends, model scores
            and security alert severity.

          </p>

        </div>

        <button

          className="refresh-button"

          onClick={refresh}

          disabled={loading}

        >

          <RefreshCw
            size={15}
            className={loading ? 'auth-spinner' : ''}
          />

          Refresh Analytics

        </button>

      </div>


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

                All-time stored predictions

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


      {loading ? (

        <section className="detection-panel">

          <div className="analytics-empty">

            <LoaderCircle
              size={30}
              className="auth-spinner"
            />

            Retrieving security analytics...

          </div>

        </section>

      ) : data && (

        <div className="analytics-chart-grid">

          {charts.map((chart) => (

            <section
              className="soc-panel"
              key={chart.title}
            >

              <div className="soc-panel-heading">

                <div>

                  <h2>{chart.title}</h2>

                  <span>{chart.description}</span>

                </div>

                <BarChart3
                  size={18}
                  color="#64748b"
                />

              </div>

              {data.total_predictions === 0
                && chart.title === 'Classification Distribution'

                ? (

                  <div className="analytics-empty">

                    <Database size={26} />

                    No prediction records available.

                  </div>

                ) : (

                  <ReactECharts

                    option={chart.option}

                    notMerge={true}

                    style={{ height: 300 }}

                  />

                )}

            </section>

          ))}

        </div>

      )}


      <section className="detection-panel">

        <div className="detection-panel-header">

          <Activity size={18} />

          <h2>Analytical Context</h2>

        </div>

        <p className="detection-model-notice">

          Analytics are calculated from stored SentinelAI
          predictions and security alerts. The attack
          classification rate is not model accuracy.
          Probability scores and classifications require
          independent analyst verification.

        </p>

      </section>

    </div>

  )

}
