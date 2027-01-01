// The street map of Reece: how people find their way across town (reece_days.js walks them).
//
// The game plans a way step by step and gives up after a few hundred steps, so it misses any way that leads round a large
// building, and a long one is costly. So they go by a map instead: spots along the streets and outside the doors, and which
// of them are next to each other (kubejs/data/fotf/reece/streets.json, drawn by tools/reece/streetmap.py). The game then only
// has to plan as far as the next corner. Where something has been built across a way since, that way is shut for a while
// and they go round.
// Dylan, 2026-12-31: "Better villager walking: a street map they follow, so they get stuck less".
//
// REECE_STREET(who, at, near)  the next spot to walk to on the way to `at`: [x, y, z]; null if the map is no help
// `/kubejs custom_command reece_streets` tries every way on the map and writes those that are shut to the server log

const REECE_STREET_LEG = 24 // blocks: how far ahead they look for the next spot
const REECE_STREET_NEAR = 30 // blocks from a place to the spots that may lead to it
const REECE_STREET_TRIES = 5 // spots tried near a place
const REECE_STREET_SHUT = 12000 // ticks
const REECE_STREET_KNOWN = 6000 // ticks the way from the street to a place is taken for granted
const REECE_STREET_UNKNOWN = 1200 // and that there is none

let $ReeceStreetPathTypes = Java.loadClass('net.minecraft.world.level.pathfinder.BlockPathTypes')

let reeceStreetMap = null // { spots: [[x, y, z]], ways: per spot [[other, cost]] }
let reeceStreetShut = {} // 'a b': until
let reeceStreetEnds = {} // per place: { spot, until }
let reeceStreetTrees = {} // per spot: { left: the cost from every other spot to it, next: where to go from there }
let reeceStreetProbe = null // a villager who isn't in the world: to ask the game for a way from anywhere
let reeceStreetTicks = 0

function reeceStreets() {
  if (reeceStreetMap) return reeceStreetMap
  let read = JSON.parse(String(JsonIO.readString('kubejs/data/fotf/reece/streets.json')))
  let ways = read.spots.map(() => [])
  read.ways.forEach(([a, b, cost]) => {
    ways[a].push([b, cost])
    ways[b].push([a, cost])
  })
  return reeceStreetMap = { spots: read.spots, ways: ways }
}

function reeceStreetWay(a, b) {
  return Math.min(a, b) + ' ' + Math.max(a, b)
}

function reeceStreetFlat(who, spot) {
  return Math.sqrt(Math.pow(who.x - spot[0] - 0.5, 2) + Math.pow(who.z - spot[2] - 0.5, 2))
}

// does the game find a way for them
function reeceStreetGoes(who, at, near) {
  let path = who.getNavigation().createPath(at[0] + 0.5, at[1], at[2] + 0.5, near)
  return path != null && path.canReach()
}

// does the game find a way from one place to another
function reeceStreetBetween(level, from, at, near) {
  if (!reeceStreetProbe) {
    reeceStreetProbe = level.createEntity('minecraft:villager')
    reeceStreetProbe.setPathfindingMalus($ReeceStreetPathTypes.TRAPDOOR, -1) // as in reece_days.js
  }
  reeceStreetProbe.setPosition(from[0] + 0.5, from[1], from[2] + 0.5)
  reeceStreetProbe.setOnGround(true)
  return reeceStreetGoes(reeceStreetProbe, at, near)
}

// the spot from which one gets to this place, or -1
function reeceStreetEnd(level, at, near) {
  let key = at.join(' ')
  let known = reeceStreetEnds[key]
  if (known && reeceStreetTicks < known.until) return known.spot
  let spots = reeceStreets().spots
  let here = { x: at[0] + 0.5, z: at[2] + 0.5 }
  let ladder = global.REECE_DAYS_LADDER(at)
  let to = ladder || at
  let close = []
  spots.forEach((s, n) => {
    let far = reeceStreetFlat(here, s) + 2 * Math.abs(s[1] - to[1])
    if (far < REECE_STREET_NEAR) close.push([far, n])
  })
  close.sort((a, b) => a[0] - b[0])
  let found = close.slice(0, REECE_STREET_TRIES).filter(c => reeceStreetBetween(level, spots[c[1]], to, ladder ? 0 : near))[0]
  let spot = found ? found[1] : -1
  reeceStreetEnds[key] = { spot: spot, until: reeceStreetTicks + (found ? REECE_STREET_KNOWN : REECE_STREET_UNKNOWN) + Math.floor(Math.random() * 600) }
  return spot
}

// From every spot, which one is next on the way to this one. Worked out once per spot people go to, until a way shuts.
function reeceStreetTree(goal) {
  if (reeceStreetTrees[goal]) return reeceStreetTrees[goal]
  let { spots, ways } = reeceStreets()
  let left = spots.map(() => -1)
  let next = spots.map(() => -1)
  let queue = {} // cost: spots
  let waiting = 1
  queue[0] = [[goal, -1]]
  for (let cost = 0; waiting; cost++) {
    let row = queue[cost]
    if (!row) continue
    for (let i = 0; i < row.length; i++) {
      waiting--
      let [spot, before] = row[i]
      if (left[spot] >= 0) continue
      left[spot] = cost
      next[spot] = before
      ways[spot].forEach(way => {
        if (left[way[0]] >= 0 || reeceStreetShut[reeceStreetWay(spot, way[0])]) return
        let sum = cost + way[1]
        ;(queue[sum] || (queue[sum] = [])).push([way[0], spot])
        waiting++
      })
    }
  }
  return reeceStreetTrees[goal] = { left: left, next: next }
}

function reeceStreetClose(a, b) {
  reeceStreetShut[reeceStreetWay(a, b)] = reeceStreetTicks + REECE_STREET_SHUT
  reeceStreetTrees = {}
  let { spots } = reeceStreets()
  console.info(`[reece] no way through from ${spots[a].join(' ')} to ${spots[b].join(' ')}: they go round`)
}

global.REECE_STREET = (who, at, near) => {
  let spots = reeceStreets().spots
  let goal = reeceStreetEnd(who.level, at, near)
  if (goal < 0) return null
  let tree = reeceStreetTree(goal)
  let from = []
  spots.forEach((s, n) => {
    if (tree.left[n] < 0 || Math.abs(s[1] - who.y) > 8) return
    let far = reeceStreetFlat(who, s)
    if (far < REECE_STREET_NEAR) from.push([far * 1.5 + tree.left[n], n, far])
  })
  from.sort((a, b) => a[0] - b[0])
  for (let i = 0; i < Math.min(3, from.length); i++) {
    let first = from[i][1]
    let leg = first
    while (tree.next[leg] >= 0 && reeceStreetFlat(who, spots[tree.next[leg]]) < REECE_STREET_LEG) leg = tree.next[leg]
    if (reeceStreetFlat(who, spots[leg]) > 2 && reeceStreetGoes(who, spots[leg], 1)) return spots[leg]
    if (from[i][2] > 2.5) {
      if (leg !== first && reeceStreetGoes(who, spots[first], 1)) return spots[first]
      continue
    }
    // they are right there: it must be the way itself
    let then = tree.next[first]
    if (then < 0) continue
    if (then !== leg && reeceStreetGoes(who, spots[then], 1)) return spots[then]
    if (!reeceStreetBetween(who.level, spots[first], spots[then], 1)) {
      reeceStreetClose(first, then)
      return global.REECE_STREET(who, at, near)
    }
  }
  return null
}

ServerEvents.customCommand('reece_streets', event => {
  let { spots, ways } = reeceStreets()
  let level = event.server.overworld()
  let all = []
  ways.forEach((row, a) => row.forEach(way => { if (a < way[0]) all.push([a, way[0]]) }))
  let shut = 0
  let some = () => {
    all.splice(0, 20).forEach(([a, b]) => {
      if (reeceStreetBetween(level, spots[a], spots[b], 1) && reeceStreetBetween(level, spots[b], spots[a], 1)) return
      shut++
      console.info(`[reece] shut: ${a} ${b} (${spots[a].join(' ')} to ${spots[b].join(' ')})`)
    })
    if (all.length) event.server.scheduleInTicks(1, some)
    else console.info(`[reece] streets tried, ${shut} shut`)
  }
  some()
})

ServerEvents.tick(event => {
  if (++reeceStreetTicks % 1200) return
  Object.keys(reeceStreetEnds).forEach(key => { if (reeceStreetTicks > reeceStreetEnds[key].until) delete reeceStreetEnds[key] })
  Object.keys(reeceStreetShut).forEach(key => {
    if (reeceStreetTicks < reeceStreetShut[key]) return
    delete reeceStreetShut[key]
    reeceStreetTrees = {}
  })
})
