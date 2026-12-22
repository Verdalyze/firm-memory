import test from 'node:test'
import assert from 'node:assert/strict'
import { stairs, bridge, gap } from '../scripts/exhibit_geometry.mjs'

test('stairs holds the previous value until the next event', () => {
  assert.deepEqual(stairs([[0,4],[2,1],[9,7]]), [[0,4],[2,4],[2,1],[9,1],[9,7]])
})

test('bridge preserves decreases, zero movement and crossings of zero', () => {
  assert.deepEqual(bridge(-3, [5,0,-7]), [[-3,2],[2,2],[2,-5]])
  assert.deepEqual(bridge(9, []), [])
  assert.throws(() => bridge(Infinity, []))
  assert.throws(() => bridge(0, ['5']))
  assert.throws(() => bridge(Number.MAX_VALUE, [Number.MAX_VALUE]))
})

test('gap omits shared endpoints without mutating inputs', () => {
  const a = [[1,0],[3,4],[4,0]]
  const b = Object.freeze([[1,0],[3,1],[4,0]])
  assert.deepEqual(gap(a,b), [[1,0],[3,4],[4,0],[3,1]])
})

test('polygon area equals trapezoidal integral across spacing, order and scale', () => {
  for (let n = 2; n <= 50; n++) {
    const a = Array.from({length:n}, (_,i) => [i*i, (i*7)%13-8])
    const b = a.map(([x,y],i) => [x, y + (i+1)*n])
    const expected = a.slice(1).reduce((total,[x],i) => total + (x-a[i][0])*(2*i+3)*n, 0)
    for (const p of [gap(a,b), gap(b,a)]) {
      const twiceArea = p.reduce((area,[x,y],i) => {
        const [u,v] = p[(i+1)%p.length]
        return area + x*v - y*u
      }, 0)
      assert.equal(Math.abs(twiceArea), expected)
    }
  }
})

test('invalid geometry never reaches the renderer', () => {
  const a = [[1,0],[2,0],[3,0]]
  for (const bad of [[], [[0,1]], [[0,1],[0,2]], [[1,0],[0,1]], [[0,1],[1,NaN]]]) {
    assert.throws(() => stairs(bad))
    assert.throws(() => gap(a,bad))
  }
  assert.throws(() => gap(a, [[1,1],[2,-1],[3,-2]]))
  assert.throws(() => gap(a, [[1,1],[2,0],[3,-1]]))
  assert.throws(() => gap(a, [[1,1],[2,1],[4,1]]))
  assert.throws(() => gap(a, a))
})
