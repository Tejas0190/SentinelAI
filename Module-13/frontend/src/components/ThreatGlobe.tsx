import { useEffect, useRef, useState } from 'react'

import Globe from 'react-globe.gl'

import type { GlobeMethods } from 'react-globe.gl'

import {
  Globe as GlobeIcon,
  Pause,
  Play,
  Maximize2,
  Radar,
} from 'lucide-react'


// ================================================
// SIMULATED NETWORK LOCATIONS
// ================================================

const locations = [
  { name: 'New York', lat: 40.71, lng: -74.00 },
  { name: 'London', lat: 51.50, lng: -0.12 },
  { name: 'Frankfurt', lat: 50.11, lng: 8.68 },
  { name: 'Mumbai', lat: 19.07, lng: 72.87 },
  { name: 'Singapore', lat: 1.35, lng: 103.81 },
  { name: 'Tokyo', lat: 35.67, lng: 139.65 },
  { name: 'Sydney', lat: -33.86, lng: 151.20 },
  { name: 'Dubai', lat: 25.20, lng: 55.27 },
  { name: 'Toronto', lat: 43.65, lng: -79.38 },
  { name: 'São Paulo', lat: -23.55, lng: -46.63 },
  { name: 'Amsterdam', lat: 52.36, lng: 4.90 },
  { name: 'Paris', lat: 48.85, lng: 2.35 },
  { name: 'Seoul', lat: 37.56, lng: 126.97 },
  { name: 'Hong Kong', lat: 22.31, lng: 114.16 },
  { name: 'San Francisco', lat: 37.77, lng: -122.41 },
  { name: 'Cape Town', lat: -33.92, lng: 18.42 },
  { name: 'Bengaluru', lat: 12.97, lng: 77.59 },
  { name: 'Berlin', lat: 52.52, lng: 13.40 },
  { name: 'Stockholm', lat: 59.32, lng: 18.06 },
  { name: 'Los Angeles', lat: 34.05, lng: -118.24 },
]


// ================================================
// NETWORK VISUALIZATION COLORS
// ================================================

const connectionColors = [
  ['#007c91', '#00ffe1'],
  ['#123baf', '#4d8dff'],
  ['#741a65', '#ff42b3'],
  ['#006c68', '#24ffc4'],
]


const nodes = locations.map((location, index) => ({

  ...location,

  radius: index % 4 === 0 ? 0.55 : 0.3,

  color: index % 5 === 0
    ? '#ff70cc'
    : '#6affef',

}))


// ================================================
// SIMULATED NETWORK CONNECTIONS
// ================================================

const connections = Array.from(
  { length: 48 },
  (_, index) => {

    const sourceIndex = index % locations.length

    let targetIndex = (
      index * 7 + 3
    ) % locations.length

    if (sourceIndex === targetIndex) {

      targetIndex = (
        targetIndex + 1
      ) % locations.length

    }

    const source = locations[sourceIndex]

    const target = locations[targetIndex]

    return {

      startLat: source.lat,

      startLng: source.lng,

      endLat: target.lat,

      endLng: target.lng,

      source: source.name,

      destination: target.name,

      colors: connectionColors[
        index % connectionColors.length
      ],

      speed: 1800 + (index % 6) * 550,

      initialGap: (index % 8) / 8,

    }

  }
)


// ================================================
// PULSATING NETWORK ACTIVITY
// ================================================

const activityRings = nodes.filter(
  (_, index) => index % 3 === 0
)


// ================================================
// CINEMATIC THREAT GLOBE
// ================================================
type VisualizationMode = 'cinematic' | 'radar'

const radarConnections = connections.slice(0, 16)

export default function ThreatGlobe() {
    const [mode, setMode] = 
        useState<VisualizationMode>('cinematic')

const isRadar = mode === 'radar'

const visibleConnections = isRadar
  ? radarConnections
  : connections

  const globeRef = useRef<GlobeMethods | undefined>(
    undefined
  )

  const containerRef = useRef<HTMLDivElement>(null)

  const panelRef = useRef<HTMLElement>(null)

  const [dimensions, setDimensions] = useState({

    width: 0,

    height: 0,

  })

  const [paused, setPaused] = useState(
    () => window.matchMedia(
      '(prefers-reduced-motion: reduce)'
    ).matches
  )


  // Resize the globe with the dashboard.

  useEffect(() => {

    const container = containerRef.current

    if (!container) return

    const observer = new ResizeObserver(
      (entries) => {

        const entry = entries[0]

        if (!entry) return

        setDimensions({

          width: Math.floor(
            entry.contentRect.width
          ),

          height: Math.floor(
            entry.contentRect.height
          ),

        })

      }
    )

    observer.observe(container)

    return () => observer.disconnect()

  }, [])


  // Respect the rotation and animation controls.

  useEffect(() => {

    const globe = globeRef.current

    if (!globe) return

    globe.controls().autoRotate = !paused

  }, [paused])


  function configureGlobe() {

    const globe = globeRef.current

    if (!globe) return

    const controls = globe.controls()

    controls.autoRotate = !paused

    controls.autoRotateSpeed = 0.45

    controls.enableDamping = true

    controls.dampingFactor = 0.08

    controls.enableZoom = true

    controls.enablePan = false

    // Reduce unnecessary GPU rendering workload.

    globe.renderer().setPixelRatio(
      Math.min(window.devicePixelRatio, 1.5)
    )

    // Initial camera position.

    globe.pointOfView({

      lat: 24,

      lng: 35,

      altitude: 2.0,

    }, 0)

  }


  async function toggleFullscreen() {

    try {

      if (document.fullscreenElement) {

        await document.exitFullscreen()

      } else {

        await panelRef.current?.requestFullscreen()

      }

    } catch {

      console.warn(
        'Fullscreen mode is unavailable.'
      )

    }

  }


  return (

    <section
      className={`cinematic-globe-panel ${
  isRadar ? 'radar-mode' : 'cinematic-mode'
}`}
      ref={panelRef}
    >

      {/* Panel header */}

      <div className="cinematic-globe-header">

        <div className="cinematic-globe-title">

          <GlobeIcon
            size={20}
            strokeWidth={1.5}
          />

          <div>

            <h2>Global Threat Intelligence</h2>

            <p>Geospatial network visualization</p>

          </div>

        </div>

        <div className="globe-toolbar">

<div
  className="globe-mode-selector"
  role="group"
  aria-label="Globe visualization mode"
>

  <button
    type="button"
    className={`mode-button ${
      mode === 'cinematic' ? 'selected' : ''
    }`}
    onClick={() => setMode('cinematic')}
    aria-pressed={mode === 'cinematic'}
  >

    <GlobeIcon size={14} />

    Cinematic

  </button>

  <button
    type="button"
    className={`mode-button ${
      mode === 'radar' ? 'selected' : ''
    }`}
    onClick={() => setMode('radar')}
    aria-pressed={mode === 'radar'}
  >

    <Radar size={14} />

    Digital Radar

  </button>

</div>


          <span className="simulation-tag">

            SIMULATION

          </span>

          <button
            type="button"
            className="globe-control"
            onClick={() => setPaused(!paused)}
            title={paused ? 'Play' : 'Pause'}
            aria-label={
              paused
                ? 'Resume globe animation'
                : 'Pause globe animation'
            }
          >

            {paused
              ? <Play size={16} />
              : <Pause size={16} />
            }

          </button>

          <button
            type="button"
            className="globe-control"
            title="Toggle fullscreen"
            aria-label="Toggle fullscreen"
            onClick={toggleFullscreen}
          >

            <Maximize2 size={16} />

          </button>

        </div>

      </div>


      {/* WebGL globe */}

      <div
        ref={containerRef}
        className="cinematic-globe-canvas"
      >

        {dimensions.width > 0 &&
          dimensions.height > 0 && (

          <Globe

            ref={globeRef}

            width={dimensions.width}

            height={dimensions.height}

            globeImageUrl={
  isRadar
    ? '/textures/earth-radar.svg'
    : '/textures/earth-night.jpg'
}

            backgroundColor="rgba(0,0,0,0)"

            showAtmosphere={true}

            atmosphereColor={
  isRadar ? '#294dff' : '#00a8c6'
}

atmosphereAltitude={
  isRadar ? 0.16 : 0.13
}

            

            onGlobeReady={configureGlobe}

            pointsData={nodes}

            pointLat="lat"

            pointLng="lng"

            pointRadius={
  isRadar ? 0.22 : 'radius'
}

pointColor={
  isRadar ? () => '#c8e4ff' : 'color'
}

pointAltitude={
  isRadar ? 0.008 : 0.015
}

            arcsData={visibleConnections}

            arcStartLat="startLat"

            arcStartLng="startLng"

            arcEndLat="endLat"

            arcEndLng="endLng"

            arcColor={
  isRadar
    ? () => ['#4169ff', '#e2efff']
    : 'colors'
}

            arcAltitudeAutoScale={
  isRadar ? 0.55 : 0.45
}

            arcStroke={
  isRadar ? 0.12 : 0.22
}

            arcDashLength={
  paused ? 1 : isRadar ? 0.35 : 0.55
}

            arcDashGap={paused ? 0 : 0.65}

            arcDashInitialGap="initialGap"

            arcDashAnimateTime={
              paused ? 0 : 'speed'
            }

            ringsData={
  paused || isRadar ? [] : activityRings
}

            ringLat="lat"

            ringLng="lng"

            ringColor={() => (t: number) =>
              `rgba(0, 255, 218, ${1 - t})`
            }

            ringMaxRadius={4}

            ringPropagationSpeed={2}

            ringRepeatPeriod={2200}

          />

        )}

        <div className="globe-coordinate-label">

          GEOSPATIAL VIEW

          <span>LOCAL SOC ENVIRONMENT</span>

        </div>

      </div>


      {/* Simulation telemetry */}

      <div className="cinematic-globe-footer">

        <div className="globe-telemetry">

          <div>

            <span className="globe-status-dot" />

            <span>Simulation active</span>

          </div>

          <div>

            Nodes: <strong>{nodes.length}</strong>

          </div>

          <div>

            Connections: <strong>{visibleConnections.length}</strong>

          </div>

        </div>

        <div className="globe-interaction-hint">

          Drag to rotate · Scroll to zoom

        </div>

      </div>

    </section>

  )

}
