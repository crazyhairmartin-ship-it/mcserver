// The ferry of Reece: a cog (Small Ships) that lies at the landing. Now and then a few people sail over to the tavern, spend a
// while there and sail home, or go round the lake for the pleasure of it (the kinds ferry and sail of reece_company.js).
//
// One of them takes the helm. The ship goes along a way planned beforehand (boats.json, drawn by tools/reece/waterways.py):
// over the lake under its own sail, the last few blocks to a jetty by hand, since a ship can't be steered that finely.
//
// Players may come along: right-click it while somebody is at the helm, and they get a seat. Nobody but the people of Reece
// steers it, and nothing can damage it, lead it away or fit it with cannons. Left without a helmsman it sets its passengers
// ashore and goes back to its berth as soon as nobody sees.
// Dylan, 2027-01-01: "are they able to use the larger ships when ferrying", "can we make it so players can't steal the ferry".

const REECE_FERRY_KIND = 'smallships:cog'
const REECE_FERRY_SPEED = 0.18 // blocks a tick; from 0.22 on it hurts whoever swims into it
const REECE_FERRY_TURN = 1.6 // degrees a tick
const REECE_FERRY_SLIDE = 0.05 // blocks a tick, along the jetty
const REECE_FERRY_WAIT = 2200 // ticks for whoever is still on the way
const REECE_FERRY_CAST_OFF = [60, 300] // ticks between boarding and leaving; the longer one while a player is near
const REECE_FERRY_ASHORE = { tavern: ['tavern', 'quay'] } // the first that is open
const REECE_FERRY_STAY = [1200, 2600]

let $ReeceShip = null // the steering of Small Ships
try {
  $ReeceShip = Java.loadClass('com.talhanation.smallships.api.ShipBridge')
} catch (e) {
  console.error(`[reece] no ferry: ${e}`)
}

// Only who is on this list can take a helm. In the world's own settings too (serverconfig/smallships-server.toml). When the
// server starts, the scripts are read before the world's settings are, so this waits for the first trip.
let reeceFerryHelm = false
function reeceFerryHelmsmen() {
  if (reeceFerryHelm) return
  let drivers = Java.loadClass('com.talhanation.smallships.config.SmallShipsConfig$Server').driverEntities
  let list = Utils.newList()
  drivers.get().forEach(id => list.add(String(id)))
  if (!list.contains('minecraft:villager')) {
    list.add('minecraft:villager')
    drivers.set(list)
  }
  reeceFerryHelm = true
}

let reeceFerryTicks = 0
let reeceFerryQuiet = 0
let reeceFerryTrip = null // the company that has it now

function reeceFerryBerth(name) {
  return reeceBoats().ship.berths[name]
}

function reeceFerryFind(level) {
  return global.CREATURES_OF(level, REECE_FERRY_KIND).filter(s => s.isAlive() && s.tags.contains('reece_ferry'))
}

function reeceFerryPut(ship, berth) {
  ship.setMotion(0, 0, 0)
  ship.setPositionAndRotation(berth.at[0], 62.1, berth.at[1], reeceFerryHeading(berth.at[2]), 0)
}

// The ferry, a new one if it is gone; null while it can't be had.
function reeceFerryShip(level) {
  let ship = reeceFerryFind(level)[0]
  if (ship) return ship
  let berth = reeceFerryBerth('landing')
  if (!level.isPositionEntityTicking(new BlockPos(berth.at[0], 62, berth.at[1]))) return null
  ship = level.createEntity(REECE_FERRY_KIND)
  ship.addTag('reece_ferry')
  ship.mergeNbt(NBT.compoundTag({ Type: 'dark_oak' }))
  ship.setInvulnerable(true)
  ship.setCustomName(Text.of('Reece Ferry'))
  reeceFerryPut(ship, berth)
  ship.spawn()
  console.info('[reece] a ferry at the landing')
  return ship
}

function reeceFerrySails(ship, up) {
  if (up !== $ReeceShip.getSailState(ship) > 0 && $ReeceShip.getSailCooldown(ship) <= 0) $ReeceShip.pressSailKey(ship)
}

// For reece_company.js: a voyage for these people, or null.
global.REECE_FERRY_PLAN = (level, folk, kind) => {
  if (!$ReeceShip || reeceFerryTrip && !reeceFerryTrip.done) return null
  let home = reeceFerryBerth('landing')
  if (global.REECE_DAYS_FAR(folk[0], home.stand) > 130) return null
  let ship = reeceFerryShip(level)
  if (!ship || ship.getPassengers().length || Math.hypot(ship.x - home.at[0], ship.z - home.at[1]) > 2) return null
  let c = { ship: true, legs: [], stops: [] }
  if (kind === 'ferry') {
    c.ashore = global.REECE_DAYS_OPEN_NOW(REECE_FERRY_ASHORE.tavern, Number(level.getDayTime()) % 24000)[0]
    if (!c.ashore) return null
    c.stops = ['tavern']
  } else {
    let { spots } = reeceBoats().ship
    let out = Object.keys(spots).filter(s => level.isPositionEntityTicking(new BlockPos(spots[s][0], 62, spots[s][1]))).sort(() => Math.random() - 0.5)
    if (out.length < 3) return null
    c.stops = out.slice(0, 3).concat('landing')
  }
  reeceFerryTrip = c
  return c
}

// From where it lies past these stops: away from the jetty, over the water, and alongside the last one.
function reeceFerrySail(c, stops) {
  let { berths, spots, ways } = reeceBoats().ship
  let from = c.lies
  let berth = berths[from]
  c.way = [{ x: berth.off[0], z: berth.off[1], slide: true }]
  stops.forEach((to, n) => {
    let line = ways[`${from} > ${to}`] || (ways[`${to} > ${from}`] || []).slice().reverse()
    line.forEach(p => c.way.push({ x: p[0], z: p[1] }))
    let end = berths[to] ? berths[to].off : spots[to]
    c.way.push({ x: end[0], z: end[1], last: n === stops.length - 1 })
    from = to
  })
  let goal = berths[from]
  c.way.push({ x: goal.at[0], z: goal.at[1], yaw: goal.at[2], slide: true })
  c.heads = from
}

// where each of them stands on the jetty: two abreast
function reeceFerryStand(berth, n) {
  if (berth.places) return [berth.places[n % berth.places.length][0], berth.stand[1], berth.places[n % berth.places.length][1]]
  return [berth.stand[0] + (n % 2 ? 1.1 : -0.1), berth.stand[1], berth.stand[2] + 0.5 - Math.floor(n / 2) % 2]
}

function reeceFerryAboard(c) {
  let ship = c.boatIs
  c.members.filter(m => !m.out).forEach((m, n) => {
    m.who.getNavigation().stop()
    m.who.getBrain().eraseMemory($ReeceMemory.WALK_TARGET)
    global.REECE_DAYS_REST(m.who)
    reeceAfloat[m.id] = true // first: startup_scripts/otter_boats.js lets nobody else aboard
    if (m.who.startRiding(ship, true)) return
    delete reeceAfloat[m.id]
    m.out = true
  })
}

// everybody up onto the jetty, the players too
function reeceFerryOut(ship, berth, members) {
  let n = 0
  ship.getPassengers().forEach(p => {
    let to = reeceFerryStand(berth, n++)
    p.stopRiding()
    if (p.isPlayer()) return p.teleportTo(to[0], to[1], to[2])
    p.setPosition(to[0], to[1], to[2])
  })
  members.forEach(m => {
    if (!reeceAfloat[m.id]) return
    delete reeceAfloat[m.id]
    m.still = global.REECE_COMPANY_NOW() + 50
  })
}

// every two seconds, for each of them
global.REECE_FERRY_STEP = (server, c, m, hour, dry, now) => {
  let level = server.overworld()
  if (c.phase === 'gather' || c.phase === 'return') {
    let berth = reeceFerryBerth(c.phase === 'gather' ? 'landing' : 'tavern')
    m.there = global.REECE_DAYS_FAR(m.who, berth.stand) < 3.4
    if (!m.there) {
      m.still = 0
      if (!global.REECE_DAYS_WALK(m.who, berth.stand, 0.5, 2)) m.out = true
    } else {
      global.REECE_DAYS_REST(m.who)
      m.still = now + 45
      global.REECE_DAYS_LOOK(m.who, { x: berth.at[0], y: 64, z: berth.at[1], getEyeHeight: () => 0 })
    }
    let here = c.members.filter(o => o.there && !o.out)
    if (here.length < c.members.filter(o => !o.out).length && now - c.since < REECE_FERRY_WAIT) return
    if (!here.length || c.phase === 'gather' && (!dry || here.length < 2)) return c.done = true
    c.members.forEach(o => { if (!o.there) o.out = true })
    if (c.phase === 'gather') c.boatIs = reeceFerryShip(level)
    if (!c.boatIs || c.boatIs.isRemoved()) return c.done = true
    c.lies = c.phase === 'gather' ? 'landing' : 'tavern'
    c.after = c.phase === 'gather' ? 'out' : 'back'
    c.phase = 'boarding'
    c.since = now
    reeceFerryAboard(c)
    return
  }
  if (c.phase === 'boarding') {
    let waiting = level.getPlayers().some(p => p.distanceToEntity(c.boatIs) < 24 && !p.isPassenger())
    if (now - c.since < REECE_FERRY_CAST_OFF[waiting ? 1 : 0]) return
    reeceFerrySail(c, c.after === 'out' ? c.stops : ['landing'])
    c.phase = c.after
    c.since = now
    return
  }
  if (c.phase === 'ashore') {
    if (now > c.until || hour >= 13700) {
      global.REECE_STAND(m.id)
      c.members.forEach(o => {
        global.REECE_STAND(o.id)
        o.trip.place = null
        o.trip.step = 'company'
        o.there = false
      })
      c.phase = 'return'
      c.since = now
      return
    }
    global.REECE_DAYS_SPEND(m.who, m.trip, c.ashore, now)
  }
}

// It is over: nobody stays aboard.
global.REECE_FERRY_OVER = c => {
  if (c.boatIs && !c.boatIs.isRemoved() && c.members.some(m => reeceAfloat[m.id])) reeceFerryOut(c.boatIs, reeceFerryBerth(c.lies || 'landing'), c.members)
  c.members.forEach(m => {
    m.trip.place = null
    delete reeceAfloat[m.id]
  })
  if (reeceFerryTrip === c) reeceFerryTrip = null
}

function reeceFerryArrived(c) {
  c.lies = c.heads
  reeceFerryOut(c.boatIs, reeceFerryBerth(c.lies), c.members)
  if (c.phase !== 'out' || c.kind !== 'ferry') return c.done = true
  c.phase = 'ashore'
  c.since = global.REECE_DAYS_NOW()
  c.until = c.since + REECE_FERRY_STAY[0] + Math.floor(Math.random() * (REECE_FERRY_STAY[1] - REECE_FERRY_STAY[0]))
}

// -180 to 180. Small Ships has the players' games hold a ship that lies still at its exact heading, and Minecraft cuts headings
// to one turn: a ship at 900 degrees was seen spinning at its mooring.
function reeceFerryHeading(yaw) {
  let off = ((yaw % 360) + 540) % 360 - 180
  return off === -180 ? 180 : off
}

function reeceFerryOff(from, to) {
  return ((to - from) % 360 + 540) % 360 - 180
}

function reeceFerryTurn(from, to, most) {
  return reeceFerryHeading(from + Math.max(-most, Math.min(most, reeceFerryOff(from, to))))
}

// one tick of sailing
function reeceFerryGo(c) {
  let ship = c.boatIs
  if (!ship.isAlive() || ship.isRemoved() || c.members.every(m => !reeceAfloat[m.id] || !m.who.isPassenger())) return c.done = true
  let leg = c.way[0]
  let dx = leg.x - ship.x
  let dz = leg.z - ship.z
  let far = Math.hypot(dx, dz)
  if (leg.slide) { // by hand, off the jetty or up to it
    reeceFerrySails(ship, false)
    ship.setSpeed(0)
    ship.setRotSpeed(0)
    let pace = Math.min(far, REECE_FERRY_SLIDE)
    if (leg.yaw != null) ship.setYaw(reeceFerryTurn(ship.getYaw(), leg.yaw, far < 4 ? REECE_FERRY_TURN : 0.8))
    let off = leg.yaw == null ? 0 : Math.abs(reeceFerryOff(ship.getYaw(), leg.yaw))
    if (leg.yaw != null && off > 12) pace = 0 // it turns before it comes near the planks
    if (far > 0.02 && pace) ship.setPosition(ship.x + dx / far * pace, ship.y, ship.z + dz / far * pace)
    if (far > 0.06 || off > 1) return
    c.way.shift()
    if (!c.way.length) reeceFerryArrived(c)
    return
  }
  if (far < (leg.last ? 1 : 4)) return c.way.shift()
  reeceFerrySails(ship, true)
  let to = Math.atan2(-dx, dz) * 180 / REECE_PI
  let yaw = reeceFerryTurn(ship.getYaw(), to, REECE_FERRY_TURN)
  let off = Math.abs(reeceFerryOff(yaw, to))
  ship.setRotSpeed(0)
  ship.setYaw(yaw)
  ship.setSpeed(REECE_FERRY_SPEED * (off > 50 ? 0.1 : off > 15 ? 0.5 : 1) * (leg.last && far < 9 ? 0.3 + far * 0.078 : 1))
  if (!c.stuck || Math.hypot(ship.x - c.stuck.x, ship.z - c.stuck.z) > 1) c.stuck = { x: ship.x, z: ship.z, at: reeceFerryTicks }
  else if (reeceFerryTicks - c.stuck.at > 300) { // caught on something: past it
    ship.setPosition(ship.x + dx / far * Math.min(3, far), ship.y, ship.z + dz / far * Math.min(3, far))
    c.stuck = null
  }
}

// Nobody but the people of Reece at the helm, and nobody left aboard without one; back to its berth when nobody sees.
function reeceFerryWatch(level) {
  let ships = reeceFerryFind(level)
  ships.slice(1).forEach(s => s.discard()) // there is one
  let ship = ships[0]
  let trip = reeceFerryTrip && !reeceFerryTrip.done && reeceFerryTrip.boatIs ? reeceFerryTrip : null
  let sailing = trip && /^(boarding|out|back)$/.test(trip.phase)
  let home = reeceFerryBerth('landing')
  let tavern = reeceFerryBerth('tavern')
  if (!ship) {
    if (reeceFerryTicks % 400 === 0 && !level.getPlayers().some(p => Math.hypot(p.x - home.at[0], p.z - home.at[1]) < 32)) reeceFerryShip(level)
    return
  }
  ship.getPassengers().forEach(p => { // whoever brushed against it, and those the server stopped with halfway over the lake
    if (sailing && (p.isPlayer() || reeceAfloat[String(p.uuid)])) return
    let near = Math.hypot(ship.x - home.at[0], ship.z - home.at[1]) < Math.hypot(ship.x - tavern.at[0], ship.z - tavern.at[1]) ? home : tavern
    p.stopRiding()
    if (p.isPlayer()) p.teleportTo(near.stand[0] + 0.5, near.stand[1], near.stand[2] + 0.5)
    else if (ROUNDS_FOLK.test(String(p.tags))) p.setPosition(near.stand[0] + 0.5, near.stand[1], near.stand[2] + 0.5)
  })
  if (trip) return
  if (ship.getYaw() !== reeceFerryHeading(ship.getYaw())) ship.setYaw(reeceFerryHeading(ship.getYaw()))
  if ($ReeceShip.getSailState(ship) > 0) reeceFerrySails(ship, false)
  if (Math.hypot(ship.x - home.at[0], ship.z - home.at[1]) > 0.5 && !level.getPlayers().some(p => p.distanceToEntity(ship) < 48 || Math.hypot(p.x - home.at[0], p.z - home.at[1]) < 48)) reeceFerryPut(ship, home)
}

// A right-click is a seat, if there is somebody at the helm, and nothing else: no lead, no name, no cannons, no banner.
ItemEvents.entityInteracted(event => {
  let ship = event.target
  if (!ship || !ship.tags.contains('reece_ferry')) return
  let player = event.player
  if (!player.isPassenger()) {
    let trip = reeceFerryTrip && !reeceFerryTrip.done && reeceFerryTrip.boatIs ? reeceFerryTrip : null
    if (trip && /^(boarding|out|back)$/.test(trip.phase)) player.startRiding(ship, true)
    else player.displayClientMessage(Text.of('The ferry lies at its mooring. Come back when there\'s somebody at the helm.'), true)
  }
  event.cancel()
})

ServerEvents.tick(event => {
  reeceFerryTicks++
  if (!$ReeceShip || !event.server.persistentData.getBoolean('reeceTown')) return
  try {
    reeceFerryHelmsmen()
    let c = reeceFerryTrip
    if (c && !c.done && c.boatIs && (c.phase === 'out' || c.phase === 'back')) reeceFerryGo(c)
    if (reeceFerryTicks % 20 === 0) reeceFerryWatch(event.server.overworld())
  } catch (e) {
    if (reeceFerryTicks > reeceFerryQuiet) {
      console.error(`[reece] ferry failed: ${e}`)
      reeceFerryQuiet = reeceFerryTicks + 1200
    }
  }
})
