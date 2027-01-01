// The rowing boats of Reece. People row out on the lake for an hour, fish from the boat, or cross to another jetty, spend a
// while there and row back (the kinds row, boatfish and cross of reece_company.js).
//
// The boats are the ones moored at the jetties (tag reece_town). A villager can't steer, so the boat is moved along a way
// planned beforehand (kubejs/data/fotf/reece/boats.json, drawn by tools/reece/waterways.py); rowers only sit in it. When it is
// not in use it is brought back to its berth, as soon as no player is near enough to see or sits in it.
// Dylan, 2026-12-31: "can you make the villagers use boats".

const REECE_BOAT_SPEED = 0.16 // blocks a tick
const REECE_BOAT_TURN = 3.5 // degrees a tick
const REECE_BOAT_ASHORE = { // where those go who land here, with how long they stay (ticks); places of reece_days.js
  dock: ['dock', 'lawn'],
  landing: ['landing', 'lawn'],
}
const REECE_BOAT_STAY = [900, 2200]
const REECE_BOAT_FISHING = [900, 1800]
const REECE_BOAT_FOLK = ['reece_resident', 'reece_child', 'reece_worker', 'reece_guard', 'reece_beggar', 'fq_npc'] // a moored boat takes along whoever brushes against it
const REECE_BOAT_WAIT = 2000 // ticks the boat waits for the second one

let reeceBoatMap = null
let reeceBoatTicks = 0
let reeceBoatQuiet = 0
let reeceVoyages = [] // the companies with a boat
let reeceAfloat = {} // uuid: true, of everyone rowing now

// for reece_days.js and reece_talk.js: in one of the boats, by our doing
global.REECE_AFLOAT = id => reeceAfloat[id] === true

// for reece_days.js: the nearest place to climb out of the lake
global.REECE_JETTY = who => reeceBoats().berths.slice().sort((a, b) => global.REECE_DAYS_FAR(who, a.stand) - global.REECE_DAYS_FAR(who, b.stand))[0].stand

function reeceBoats() {
  return reeceBoatMap || (reeceBoatMap = JSON.parse(String(JsonIO.readString('kubejs/data/fotf/reece/boats.json'))))
}

function reeceBoatBerth(name) {
  return reeceBoats().berths.filter(b => b.name === name)[0]
}

// the points to row past from one berth or spot to another, the last one included
function reeceBoatWay(from, to) {
  let { ways, spots } = reeceBoats()
  let between = ways[`${from} > ${to}`] || (ways[`${to} > ${from}`] || []).slice().reverse()
  let end = spots[to] || reeceBoatBerth(to).at
  return between.concat([[end[0], end[1]]])
}

function reeceBoatAll(level) {
  return global.CREATURES_OF(level, 'minecraft:boat').filter(b => b.isAlive() && b.tags.contains('reece_town'))
}

function reeceBoatUsed(boat) {
  return reeceVoyages.some(c => c.boatIs && String(c.boatIs.uuid) === String(boat.uuid))
}

function reeceBoatPut(boat, at) {
  boat.setMotion(0, 0, 0)
  boat.setPositionAndRotation(at[0], 62.45, at[1], at[2], 0)
}

// The boat for this berth: the one that lies there, or an idle one from anywhere, or a new one.
function reeceBoatAt(level, berth) {
  let far = b => Math.hypot(b.x - berth.at[0], b.z - berth.at[1])
  let idle = reeceBoatAll(level).filter(b => !reeceBoatUsed(b) && !b.getPassengers().some(p => p.isPlayer())).sort((a, b) => far(a) - far(b))
  let boat = idle.filter(b => far(b) < 5)[0] || idle.filter(b => !reeceBoats().berths.some(o => o !== berth && Math.hypot(b.x - o.at[0], b.z - o.at[1]) < 5) && !level.getPlayers().some(p => p.distanceToEntity(b) < 24))[0]
  if (boat) return boat
  boat = level.createEntity('minecraft:boat')
  boat.addTag('reece_town')
  boat.mergeNbt(NBT.compoundTag({ Type: ['oak', 'spruce', 'dark_oak'][Math.floor(Math.random() * 3)] }))
  reeceBoatPut(boat, berth.at)
  boat.spawn()
  return boat
}

// For reece_company.js: a voyage for these people, or null.
global.REECE_BOAT_PLAN = (level, folk, kind) => {
  let { berths, spots } = reeceBoats()
  let taken = []
  reeceVoyages.forEach(c => taken.push(c.home.name, c.goal ? c.goal.name : ''))
  let homes = berths.filter(b => !b.guest && taken.indexOf(b.name) < 0 && global.REECE_DAYS_FAR(folk[0], b.stand) < 130 && level.isLoaded(new BlockPos(b.stand[0], b.stand[1], b.stand[2])))
  if (!homes.length) return null
  let nearest = Math.min.apply(null, homes.map(b => global.REECE_DAYS_FAR(folk[0], b.stand)))
  homes = homes.filter(b => global.REECE_DAYS_FAR(folk[0], b.stand) < nearest + 12)
  let home = homes[Math.floor(Math.random() * homes.length)]
  let c = { boat: true, home: home, legs: [], goal: null }
  let out = Object.keys(spots).filter(s => level.isPositionEntityTicking(new BlockPos(spots[s][0], 62, spots[s][1]))).sort(() => Math.random() - 0.5)
  if (kind === 'cross') {
    let hour = Number(level.getDayTime()) % 24000
    let goals = berths.filter(b => b.guest && b.jetty !== home.jetty && taken.indexOf(b.name) < 0 && global.REECE_DAYS_OPEN_NOW(REECE_BOAT_ASHORE[b.jetty], hour).length)
    if (!goals.length) return null
    c.goal = goals[Math.floor(Math.random() * goals.length)]
    c.ashore = global.REECE_DAYS_OPEN_NOW(REECE_BOAT_ASHORE[c.goal.jetty], hour)
    c.ashore = c.ashore[Math.floor(Math.random() * c.ashore.length)]
    c.stops = [c.goal.name]
  } else {
    if (out.length < 2) return null
    c.stops = kind === 'boatfish' ? out.slice(0, 1) : out.slice(0, 2 + Math.floor(Math.random() * 2))
  }
  reeceVoyages.push(c)
  return c
}

function reeceBoatSail(c, stops) {
  let from = c.lies
  c.way = []
  stops.forEach(to => {
    c.way = c.way.concat(reeceBoatWay(from, to))
    from = to
  })
  c.heads = from
  c.stuck = { x: c.boatIs.x, z: c.boatIs.z, at: reeceBoatTicks }
}

function reeceBoatIn(c) {
  let berth = reeceBoatBerth(c.lies)
  c.boatIs.getPassengers().forEach(p => { // a hen, as like as not
    p.stopRiding()
    p.setPosition(berth.stand[0] + 0.5, berth.stand[1], berth.stand[2] + 0.5)
  })
  reeceBoatPut(c.boatIs, berth.at)
  c.members.filter(m => !m.out).forEach(m => {
    m.who.getNavigation().stop()
    m.who.getBrain().eraseMemory($ReeceMemory.WALK_TARGET)
    global.REECE_DAYS_REST(m.who)
    reeceAfloat[m.id] = true // first: startup_scripts/otter_boats.js lets nobody else aboard
    if (m.who.startRiding(c.boatIs, true)) return
    delete reeceAfloat[m.id]
    m.out = true
  })
}

function reeceBoatOut(c, berth) { // everybody up onto the jetty
  c.members.forEach((m, n) => {
    if (!reeceAfloat[m.id]) return
    delete reeceAfloat[m.id]
    if (!m.who.isAlive() || m.who.isRemoved()) return
    m.who.stopRiding()
    m.who.setPosition(berth.stand[0] + 0.5, berth.stand[1], berth.stand[2] + 0.35 + 0.3 * n)
    m.still = global.REECE_COMPANY_NOW() + 50 // what they had in mind on the way would take them into the water
  })
  c.boatIs.setPaddleState(false, false)
}

// every two seconds, for each of them
global.REECE_BOAT_STEP = (server, c, m, hour, dry, now) => {
  let level = server.overworld()
  if (c.phase === 'gather' || c.phase === 'return') {
    let berth = c.phase === 'gather' ? c.home : c.goal
    m.there = global.REECE_DAYS_FAR(m.who, berth.stand) < 2.2
    if (!m.there) {
      if (!global.REECE_DAYS_WALK(m.who, berth.stand, 0.5, 1)) m.out = true
      if (now - c.since < REECE_BOAT_WAIT) return
    } else {
      m.who.getNavigation().stop()
      global.REECE_DAYS_AIM(m.who, berth.stand, 0.3, 1, 60)
    }
    let here = c.members.filter(o => o.there && !o.out)
    if (here.length < c.members.filter(o => !o.out).length && now - c.since < REECE_BOAT_WAIT) return
    if (!here.length || !dry && c.phase === 'gather') return c.done = true // not in the rain
    c.members.forEach(o => { if (!o.there) o.out = true })
    if (c.phase === 'gather') {
      c.lies = c.home.name
      c.boatIs = reeceBoatAt(level, c.home)
    }
    reeceBoatIn(c)
    reeceBoatSail(c, c.phase === 'gather' ? (c.kind === 'row' ? c.stops.concat(c.home.name) : c.stops) : [c.home.name])
    c.phase = c.phase === 'gather' ? 'out' : 'back'
    c.since = now
    return
  }
  if (c.phase === 'fish') {
    if (!m.rod) m.rod = global.REECE_DAYS_HOLD(m.who, 'minecraft:fishing_rod') || true
    if (now > c.until || !dry) {
      c.caught = true
      global.REECE_DAYS_HOLD(m.who, null)
      c.lies = c.heads
      reeceBoatSail(c, [c.home.name])
      c.phase = 'back'
      c.since = now
      return
    }
    let side = (c.boatIs.getYaw() + (m === c.members[0] ? 70 : 110)) * REECE_PI / 180
    m.who.setYHeadRot(c.boatIs.getYaw() + (m === c.members[0] ? -20 : 20))
    if (Math.random() < 0.4) level.sendParticles('minecraft:fishing', c.boatIs.x + Math.cos(side) * 3.5, 63, c.boatIs.z + Math.sin(side) * 3.5, 6, 0.15, 0, 0.15, 0.05)
    return
  }
  if (c.phase === 'ashore') {
    if (now > c.until || hour >= 13700) {
      global.REECE_STAND(m.id)
      m.trip.place = null
      m.trip.step = 'company'
      c.phase = 'return'
      c.since = now
      return
    }
    global.REECE_DAYS_SPEND(m.who, m.trip, c.ashore, now)
  }
}

// It is over for somebody: nobody stays in the boat.
global.REECE_BOAT_OVER = c => {
  if (c.boatIs && c.members.some(m => reeceAfloat[m.id])) reeceBoatOut(c, c.home)
  c.members.forEach(m => { m.trip.place = null })
  reeceVoyages = reeceVoyages.filter(o => o !== c)
}

function reeceBoatArrived(c) {
  let level = c.boatIs.level
  c.lies = c.heads
  if (c.phase === 'out' && c.kind === 'boatfish') {
    c.phase = 'fish'
    c.until = global.REECE_DAYS_NOW() + REECE_BOAT_FISHING[0] + Math.floor(Math.random() * (REECE_BOAT_FISHING[1] - REECE_BOAT_FISHING[0]))
    c.boatIs.setPaddleState(false, false)
    return
  }
  let berth = reeceBoatBerth(c.lies)
  reeceBoatOut(c, berth)
  reeceBoatPut(c.boatIs, berth.at)
  if (c.phase === 'out' && c.kind === 'cross') {
    c.phase = 'ashore'
    c.since = global.REECE_DAYS_NOW()
    c.until = c.since + REECE_BOAT_STAY[0] + Math.floor(Math.random() * (REECE_BOAT_STAY[1] - REECE_BOAT_STAY[0]))
  } else c.done = true
}

// one tick of rowing
function reeceBoatRow(c) {
  let boat = c.boatIs
  if (!boat.isAlive() || boat.isRemoved() || c.members.every(m => !reeceAfloat[m.id] || !m.who.isPassenger())) {
    c.members.forEach(m => { delete reeceAfloat[m.id] })
    return c.done = true
  }
  if (c.phase === 'fish') return
  let last = c.way.length === 1
  let [dx, dz] = [c.way[0][0] - boat.x, c.way[0][1] - boat.z]
  let far = Math.hypot(dx, dz)
  if (far < (last ? 0.9 : 1.6)) {
    c.way.shift()
    if (!c.way.length) reeceBoatArrived(c)
    return
  }
  let yaw = boat.getYaw()
  let off = ((Math.atan2(-dx, dz) * 180 / REECE_PI - yaw) % 360 + 540) % 360 - 180
  let turn = Math.max(-REECE_BOAT_TURN, Math.min(REECE_BOAT_TURN, off))
  yaw += turn
  boat.setYaw(yaw)
  // slower in a turn and on the way in; close to a jetty straight for it, whichever way the bow points
  let pace = REECE_BOAT_SPEED * (Math.abs(off) > 60 ? 0.25 : Math.abs(off) > 25 ? 0.55 : 1) * (last && far < 5 ? 0.35 + far * 0.13 : 1)
  let a = (last && far < 3 ? Math.atan2(-dx, dz) * 180 / REECE_PI : yaw) * REECE_PI / 180
  boat.setMotion(-Math.sin(a) * pace, boat.getDeltaMovement().y(), Math.cos(a) * pace)
  let stroke = reeceBoatTicks % 30 < 24
  boat.setPaddleState(stroke && turn > -2, stroke && turn < 2)
  if (reeceBoatTicks % 10 === 0) c.members.forEach(m => {
    if (!reeceAfloat[m.id] || global.REECE_TALKING(m.id)) return
    m.who.setYaw(yaw)
    m.who.setYBodyRot(yaw)
    m.who.setYHeadRot(yaw)
  })
  if (Math.hypot(boat.x - c.stuck.x, boat.z - c.stuck.z) > 1.5) c.stuck = { x: boat.x, z: boat.z, at: reeceBoatTicks }
  else if (reeceBoatTicks - c.stuck.at > 160) { // caught on something: past it
    let step = Math.min(3, far) / far
    boat.setPosition(boat.x + dx * step, boat.y, boat.z + dz * step)
    c.stuck.at = reeceBoatTicks
  }
}

// Boats that drifted off or were left somewhere go back to an empty berth, and whoever the server stopped with halfway over
// the lake is put ashore.
function reeceBoatTidy(level) {
  let { berths } = reeceBoats()
  let all = reeceBoatAll(level)
  let seen = at => level.getPlayers().some(p => Math.hypot(p.x - at[0], p.z - at[1]) < 32)
  // Out of any boat, whoever it belongs to and whatever wood it is of, unless a player is taking them somewhere.
  global.REECE_FOLK(level).forEach(p => {
    let boat = p.isAlive() && p.isPassenger() ? p.getVehicle() : null
    if (!boat || !/boat/.test(String(boat.type)) || boat.tags.contains('reece_ferry') || reeceAfloat[String(p.uuid)]) return
    if (!REECE_BOAT_FOLK.some(tag => p.tags.contains(tag)) || boat.getPassengers().some(o => o.isPlayer())) return
    let berth = berths.slice().sort((a, b) => Math.hypot(a.at[0] - boat.x, a.at[1] - boat.z) - Math.hypot(b.at[0] - boat.x, b.at[1] - boat.z))[0]
    if (Math.hypot(berth.at[0] - boat.x, berth.at[1] - boat.z) > 100) return
    let to = berth.stand
    p.stopRiding()
    p.setPosition(to[0] + 0.5, to[1], to[2] + 0.5)
    console.info(`[reece] ${p.getName().getString()} put ashore at ${to.join(' ')}`)
  })
  all.filter(b => !reeceBoatUsed(b)).forEach(boat => {
    if (boat.getPassengers().length || seen([boat.x, boat.z])) return
    let near = berths.filter(b => Math.hypot(b.at[0] - boat.x, b.at[1] - boat.z) < 1.5)[0]
    if (near && !near.guest) return
    let free = berths.filter(b => !b.guest && !all.some(o => o !== boat && Math.hypot(b.at[0] - o.x, b.at[1] - o.z) < 2.5) && !reeceVoyages.some(c => c.home === b) && !seen(b.at))
      .sort((a, b) => Math.hypot(a.at[0] - boat.x, a.at[1] - boat.z) - Math.hypot(b.at[0] - boat.x, b.at[1] - boat.z))[0]
    if (free) reeceBoatPut(boat, free.at)
  })
}

ServerEvents.tick(event => {
  reeceBoatTicks++
  if (!reeceVoyages.length && reeceBoatTicks % 400) return
  if (!event.server.persistentData.getBoolean('reeceTown')) return
  try {
    reeceVoyages.forEach(c => { if (c.boatIs && !c.done && /^(out|back|fish)$/.test(c.phase)) reeceBoatRow(c) })
    if (reeceBoatTicks % 20 === 0) reeceVoyages.forEach(c => { // someone wants to come along
      if (c.boatIs && !c.boatIs.isRemoved()) c.boatIs.getPassengers().forEach(p => { if (!reeceAfloat[String(p.uuid)]) p.stopRiding() })
    })
    if (reeceBoatTicks % 400 === 0) reeceBoatTidy(event.server.overworld())
  } catch (e) {
    if (reeceBoatTicks > reeceBoatQuiet) {
      console.error(`[reece] boats failed: ${e}`)
      reeceBoatQuiet = reeceBoatTicks + 1200
    }
  }
})
