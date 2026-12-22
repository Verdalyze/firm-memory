// Coordinates may use either data units or drawing units.
function checkSeries(points) {
  if (!Array.isArray(points) || points.length < 2) throw new TypeError('Expected two or more points')
  let previous = -Infinity
  for (const point of points) {
    if (!Array.isArray(point) || point.length !== 2 ||
        !Number.isFinite(point[0]) || !Number.isFinite(point[1]) || point[0] <= previous) {
      throw new RangeError('Expected finite [x,y] points with strictly increasing x')
    }
    previous = point[0]
  }
}

export function stairs(points) {
  checkSeries(points)
  const path = [points[0]]
  for (let i = 1; i < points.length; i++) {
    path.push([points[i][0], points[i-1][1]], points[i])
  }
  return path
}

// Each pair is directed, so decreases retain their sign.
export function bridge(start, deltas) {
  if (!Number.isFinite(start) || !Array.isArray(deltas)) throw new TypeError('Expected a start and deltas')
  const bars = []
  for (const delta of deltas) {
    if (!Number.isFinite(delta) || !Number.isFinite(start + delta)) throw new RangeError('Invalid bridge amount')
    bars.push([start, start + delta])
    start += delta
  }
  return bars
}

// Polygon closes implicitly. A crossing requires separate shaded regions.
export function gap(a, b) {
  checkSeries(a)
  checkSeries(b)
  if (a.length !== b.length) throw new RangeError('Unequal series lengths')
  let side = 0
  for (let i = 0; i < a.length; i++) {
    if (a[i][0] !== b[i][0]) throw new RangeError('Mismatched x coordinates')
    const sign = Math.sign(a[i][1] - b[i][1])
    if (sign && side && side !== sign) throw new RangeError('Series cross')
    if (sign) side = sign
  }
  if (!side) throw new RangeError('No area between identical series')
  const first = a[0][1] === b[0][1] ? 1 : 0
  const end = a.at(-1)[1] === b.at(-1)[1] ? -1 : b.length
  return a.concat(b.slice(first, end).reverse())
}
