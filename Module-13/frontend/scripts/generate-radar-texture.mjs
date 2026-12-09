
import {
  readFileSync,
  writeFileSync,
  mkdirSync,
} from 'node:fs'

import {
  geoEquirectangular,
  geoPath,
} from 'd3-geo'

import { feature } from 'topojson-client'


// ================================================
// TEXTURE CONFIGURATION
// ================================================

const WIDTH = 2048
const HEIGHT = 1024

const DOT_SPACING = 8
const DOT_RADIUS = 1.7

const BACKGROUND_COLOR = '#02050d'
const DOT_COLOR = '#619aff'


// ================================================
// LOAD GEOGRAPHICAL LAND DATA
// ================================================

const atlasPath = new URL(
  '../node_modules/world-atlas/land-110m.json',
  import.meta.url
)

const topology = JSON.parse(
  readFileSync(atlasPath, 'utf8')
)

const land = feature(
  topology,
  topology.objects.land
)


// ================================================
// PROJECT LAND BOUNDARIES
// ================================================

const projection = geoEquirectangular()
  .scale(WIDTH / (2 * Math.PI))
  .translate([WIDTH / 2, HEIGHT / 2])
  .precision(0.2)

const pathGenerator = geoPath(projection)

const landPath = pathGenerator(land)

if (!landPath) {
  throw new Error(
    'Unable to generate geographical land boundaries.'
  )
}


// ================================================
// GENERATE PARTICLE-STYLE EARTH TEXTURE
// ================================================

const svg = `
<svg
  xmlns="http://www.w3.org/2000/svg"
  width="${WIDTH}"
  height="${HEIGHT}"
  viewBox="0 0 ${WIDTH} ${HEIGHT}"
>

  <defs>

    <pattern
      id="land-dots"
      width="${DOT_SPACING}"
      height="${DOT_SPACING}"
      patternUnits="userSpaceOnUse"
    >

      <circle
        cx="${DOT_SPACING / 2}"
        cy="${DOT_SPACING / 2}"
        r="${DOT_RADIUS}"
        fill="${DOT_COLOR}"
        opacity="0.92"
      />

    </pattern>

  </defs>

  <rect
    width="${WIDTH}"
    height="${HEIGHT}"
    fill="${BACKGROUND_COLOR}"
  />

  <path
    d="${landPath}"
    fill="url(#land-dots)"
    fill-rule="evenodd"
  />

</svg>
`


// ================================================
// SAVE LOCAL TEXTURE
// ================================================

const outputDirectory = new URL(
  '../public/textures/',
  import.meta.url
)

mkdirSync(outputDirectory, {
  recursive: true,
})

const outputPath = new URL(
  'earth-radar.svg',
  outputDirectory
)

writeFileSync(
  outputPath,
  svg.trim(),
  'utf8'
)

console.log('='.repeat(55))

console.log(
  'SENTINELAI DIGITAL RADAR TEXTURE GENERATOR'
)

console.log('='.repeat(55))

console.log('Geographical data: Natural Earth')

console.log(
  `Texture resolution: ${WIDTH} x ${HEIGHT}`
)

console.log('Particle-style continents: Generated')

console.log('Texture saved: public/textures/earth-radar.svg')

console.log('TEXTURE GENERATION COMPLETED')
