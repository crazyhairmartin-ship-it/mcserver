// Chairs, benches and sofas in Reece that people sit on (reece_days.js decides who sits where, and for how long).
//
// The town is looked over a bit at a time, so whatever is placed there later counts too: a new one at once, the rest within
// some ten minutes. Villagers can't sit by themselves: they ride an empty block display (tag reece_seat) standing in the chair.
// Dylan, 2026-12-31: "fionah and i have been placing chairs and benches around, it would be nice if villagers used them".
//
// REECE_SEAT_NEAR(who, at, reach, box, not) a free seat and the spot to step up from: { seat, stand }, or null
// REECE_SIT(who, seat, stand)               sits them down; false if the seat is gone or taken
// REECE_STAND(uuid), REECE_SEATED(uuid)

const REECE_SEAT_AREA = [3248, -4240, 3647, -4032] // x, z to x, z; from the beggars' camp to the last farm
const REECE_SEAT_HEIGHTS = [3, 5] // sections, y 48 to 95
const REECE_SEAT_IS = /[:_](chair|armchair|stool|bench|sofa|couch|loveseat|pew|swing|spring_horse)(_|$)/
const REECE_SEAT_ISNT = /work|craft|potting|saw/
const REECE_SEAT_PLAY = /^village_playground:\w+_(swing|spring_horse)$/ // for children only; the mod has seats of its own for these
const REECE_SEAT_LOW = 0.59 // how far a grown-up's feet are below the seat (thighs on it, legs bent: villager.jem)
const REECE_SEAT_LOW_CHILD = 0.27

let $ReeceSeatBox = Java.loadClass('net.minecraft.world.phys.AABB')
let $ReecePlaySeat = null
if (Platform.isLoaded('village_playground')) $ReecePlaySeat = Java.loadClass('villageplayground.PlaySeat')

let reeceSeatList = {} // 'x y z': { x, y, z, yaw, top }
let reeceSeatKnown = {} // block id: is it one
let reeceSeated = {} // uuid: { who, thing, key, at, from, yaw }
let reeceSeatNext = 0
let reeceSeatRounds = 0 // times the whole town has been looked over
let reeceSeatTotals = {} // 'cx sy cz': seat blocks there, the last time
let reeceSeatScans = [] // sections to go through block by block: { section, cx, sy, cz, y, found }
let reeceSeatTicks = 0
let reeceSeatQuiet = 0

function reeceSeatKind(id) {
  if (reeceSeatKnown[id] == null) reeceSeatKnown[id] = REECE_SEAT_IS.test(id) && !REECE_SEAT_ISNT.test(id)
  return reeceSeatKnown[id]
}

function reeceSeatShape(level, x, y, z) {
  let pos = new BlockPos(x, y, z)
  return level.getBlockState(pos).getCollisionShape(level, pos)
}

function reeceSeatOpen(level, x, y, z) { // nothing in the way but a carpet
  let shape = reeceSeatShape(level, x, y, z)
  if (shape.isEmpty()) return true
  let low = true
  shape.toAabbs().forEach(box => { if (Number(box.maxY) > 0.2) low = false })
  return low
}

// a seat at this spot, or null
function reeceSeatAt(level, x, y, z) {
  let block = level.getBlock(x, y, z)
  if (!reeceSeatKind(String(block.id))) return null
  let state = String(block.blockState)
  if (/half=upper|part=head/.test(state) || !reeceSeatOpen(level, x, y + 1, z) && !/half=lower/.test(state)) return null
  let top = 0
  block.blockState.getShape(level, new BlockPos(x, y, z)).toAabbs().forEach(box => {
    if (box.minX <= 0.5 && box.maxX >= 0.5 && box.minZ <= 0.5 && box.maxZ >= 0.5) top = Math.max(top, Number(box.maxY))
  })
  let facing = /facing=(\w+)/.exec(state)
  let yaw = facing ? { south: 0, west: 90, north: 180, east: -90 }[facing[1]] : null
  return { x: x, y: y, z: z, yaw: yaw == null ? null : yaw, top: top > 0.8 || top < 0.1 ? 0.5 : top, play: REECE_SEAT_PLAY.test(String(block.id)) }
}

function reeceSeatLook(level, number) { // one chunk
  let wide = (REECE_SEAT_AREA[2] >> 4) - (REECE_SEAT_AREA[0] >> 4) + 1
  let cx = (REECE_SEAT_AREA[0] >> 4) + number % wide
  let cz = (REECE_SEAT_AREA[1] >> 4) + Math.floor(number / wide)
  if (cz > REECE_SEAT_AREA[3] >> 4) return false
  if (!level.isLoaded(new BlockPos(cx * 16, 64, cz * 16))) return true
  let sections = level.getChunk(cx, cz).getSections()
  for (let sy = REECE_SEAT_HEIGHTS[0]; sy <= REECE_SEAT_HEIGHTS[1]; sy++) {
    let section = sections[sy + 4]
    let total = 0
    if (!section.hasOnlyAir() && section.maybeHas(state => reeceSeatKind(String(state.block.id)))) {
      section.getStates().count((state, n) => { if (reeceSeatKind(String(state.block.id))) total += n })
    }
    let key = `${cx} ${sy} ${cz}`
    // As many as last time: nothing new. Now and then look all the same, for one that was moved or had something put over it.
    if (reeceSeatTotals[key] === total && (!total || (reeceSeatRounds + number) % 5)) continue
    reeceSeatTotals[key] = total
    if (total) reeceSeatScans.push({ section: section, cx: cx, sy: sy, cz: cz, y: 0, found: {} })
    else reeceSeatKeep(cx, sy, cz, {})
  }
  return true
}

// what was found is all there is in that section
function reeceSeatKeep(cx, sy, cz, found) {
  Object.keys(reeceSeatList).forEach(key => {
    let s = reeceSeatList[key]
    if (s.x >> 4 === cx && s.z >> 4 === cz && s.y >> 4 === sy && !found[key]) delete reeceSeatList[key]
  })
  Object.keys(found).forEach(key => { reeceSeatList[key] = found[key] })
}

function reeceSeatScan(level) { // two layers of a section: all sixteen at once take 25 ms
  let { section, cx, sy, cz, found } = reeceSeatScans[0]
  if (!level.isLoaded(new BlockPos(cx * 16, 64, cz * 16))) {
    delete reeceSeatTotals[`${cx} ${sy} ${cz}`]
    return reeceSeatScans.shift()
  }
  for (let n = 0; n < 2; n++) {
    let y = reeceSeatScans[0].y++
    for (let z = 0; z < 16; z++) for (let x = 0; x < 16; x++) {
      if (!reeceSeatKind(String(section.getBlockState(x, y, z).block.id))) continue
      let seat = reeceSeatAt(level, cx * 16 + x, sy * 16 + y, cz * 16 + z)
      if (seat) found[`${seat.x} ${seat.y} ${seat.z}`] = seat
    }
  }
  if (reeceSeatScans[0].y < 16) return
  reeceSeatKeep(cx, sy, cz, found)
  reeceSeatScans.shift()
}

// where to step up from: in front of it, else beside it, else behind it
function reeceSeatStand(level, seat) {
  let [fx, fz] = { '0': [0, 1], '90': [-1, 0], '180': [0, -1], '-90': [1, 0] }[String(seat.yaw)] || [0, 1]
  let steps = [[fx, fz], [fz, fx], [-fz, -fx], [-fx, -fz], [fx + fz, fz + fx], [fx - fz, fz - fx], [2 * fx, 2 * fz], [2 * fz, 2 * fx], [-2 * fz, -2 * fx]]
  for (let i = 0; i < steps.length; i++) {
    let x = seat.x + steps[i][0]
    let z = seat.z + steps[i][1]
    for (let up = 0; up >= -1; up--) {
      let y = seat.y + up
      if (reeceSeatOpen(level, x, y, z) && reeceSeatOpen(level, x, y + 1, z) && !reeceSeatOpen(level, x, y - 1, z) && level.getBlockState(new BlockPos(x, y, z)).getFluidState().isEmpty()) return [x, y, z]
    }
  }
  return null
}

function reeceSeatTaken(level, seat) {
  let key = `${seat.x} ${seat.y} ${seat.z}`
  if (Object.keys(reeceSeated).some(id => reeceSeated[id].key === key)) return true
  let taken = false // a player, or anything else, is on it or in it
  level.getEntitiesWithin(new $ReeceSeatBox(seat.x + 0.1, seat.y, seat.z + 0.1, seat.x + 0.9, seat.y + 1.4, seat.z + 0.9)).forEach(e => {
    if (String(e.type) !== 'minecraft:item' && String(e.type) !== 'minecraft:text_display') taken = true
  })
  return taken
}

global.REECE_SEAT_NEAR = (who, at, reach, box, not) => {
  let inside = (s, b) => s.x >= b[0] && s.x < b[0] + b[2] && s.z >= b[1] && s.z < b[1] + b[3]
  let near = Object.keys(reeceSeatList).map(key => reeceSeatList[key]).filter(s => (!s.play || who.isBaby()) && Math.abs(s.y - at[1]) < (box ? 3 : 12) && Math.abs(s.x - at[0]) <= reach && Math.abs(s.z - at[2]) <= reach &&
    (!box || inside(s, box)) && !(not || []).some(b => inside(s, b)))
  while (near.length) {
    let seat = near.splice(Math.floor(Math.random() * near.length), 1)[0]
    let stand = reeceSeatTaken(who.level, seat) ? null : reeceSeatStand(who.level, seat)
    if (stand) return { seat: [seat.x, seat.y, seat.z], stand: stand }
  }
  return null
}

// a free spot with a floor at about this height, or null
global.REECE_OPEN_SPOT = (level, x, y, z) => {
  let up = [0, -1, 1].filter(d => reeceSeatOpen(level, x, y + d, z) && reeceSeatOpen(level, x, y + d + 1, z) && !reeceSeatOpen(level, x, y + d - 1, z) &&
    level.getBlockState(new BlockPos(x, y + d, z)).getFluidState().isEmpty())[0]
  return up == null ? null : [x, y + up, z]
}

global.REECE_SIT = (who, at, stand) => {
  let level = who.level
  let seat = reeceSeatAt(level, at[0], at[1], at[2])
  if (!seat || who.isPassenger() || reeceSeatTaken(level, seat)) return false
  let yaw = seat.yaw
  if (yaw == null) yaw = Math.abs(stand[0] - seat.x) > Math.abs(stand[2] - seat.z) ? (stand[0] > seat.x ? -90 : 90) : (stand[2] > seat.z ? 0 : 180)
  return reeceSeatPut(who, at, stand, yaw, seat.top - (who.isBaby() ? REECE_SEAT_LOW_CHILD : REECE_SEAT_LOW))
}

function reeceSeatPut(who, at, stand, yaw, up) {
  let level = who.level
  let from = [who.x, who.y, who.z] // they got there on foot, so they can leave from there
  let play = REECE_SEAT_PLAY.test(String(level.getBlock(at[0], at[1], at[2]).id))
  let moving = play && $ReecePlaySeat ? $ReecePlaySeat.take(level, new BlockPos(at[0], at[1], at[2]), 0) : null // a swing swings
  if (play && !moving) return false
  who.getNavigation().stop()
  who.setMotion(0, 0, 0)
  who.setYaw(yaw)
  who.setYBodyRot(yaw)
  who.setYHeadRot(yaw)
  let thing = moving || level.createEntity('minecraft:block_display')
  if (!moving) {
    thing.addTag('reece_seat')
    thing.persistentData.putString('from', from.join(' '))
    thing.setPositionAndRotation(at[0] + 0.5, at[1] + up, at[2] + 0.5, yaw, 0)
    thing.spawn()
  }
  if (!who.startRiding(thing, true)) {
    thing.discard()
    return false
  }
  reeceSeated[String(who.uuid)] = { who: who, thing: thing, key: at.join(' '), at: at, from: from, yaw: yaw }
  return true
}

global.REECE_SEATED = id => reeceSeated[id] != null

global.REECE_STAND = id => {
  let s = reeceSeated[id]
  if (!s) return
  delete reeceSeated[id]
  if (s.who.isAlive() && !s.who.isRemoved()) {
    s.who.stopRiding()
    s.who.setPosition(s.from[0], s.from[1], s.from[2])
  }
  s.thing.discard()
}

global.REECE_SEATS_DEBUG = () => `${Object.keys(reeceSeatList).length} seats known, ${Object.keys(reeceSeated).length} in use`

// Up when something frightens them or the chair is taken away; and they keep facing forward.
function reeceSeatRound(level) {
  Object.keys(reeceSeated).forEach(id => {
    let s = reeceSeated[id]
    if (!s.who.isAlive() || s.who.isRemoved() || !s.who.isPassenger() || s.who.isSleeping() || global.REECE_DAYS_AWAY(s.who) || !reeceSeatKind(String(level.getBlock(s.at[0], s.at[1], s.at[2]).id))) return global.REECE_STAND(id)
    s.who.setYBodyRot(s.yaw)
  })
}

// Seats from before a restart: whoever is on one gets up.
function reeceSeatOld(level) {
  let mine = {}
  Object.keys(reeceSeated).forEach(id => { mine[String(reeceSeated[id].thing.uuid)] = true })
  let old = []
  global.CREATURES_OF(level, 'minecraft:block_display').forEach(e => { if (String(e.type) === 'minecraft:block_display' && e.tags.contains('reece_seat') && !mine[String(e.uuid)]) old.push(e) })
  old.forEach(e => {
    let seat = { x: Math.floor(e.x), y: Math.floor(e.y + 0.45), z: Math.floor(e.z), yaw: null }
    let from = String(e.persistentData.getString('from')).split(' ').map(Number)
    let stand = from.length === 3 ? null : reeceSeatStand(level, seat)
    e.getPassengers().forEach(who => {
      who.stopRiding()
      if (from.length === 3) who.setPosition(from[0], from[1], from[2])
      else if (stand) who.setPosition(stand[0] + 0.5, stand[1], stand[2] + 0.5)
      else who.setPosition(seat.x + 0.5, seat.y + 1, seat.z + 0.5)
    })
    e.discard()
  })
}

BlockEvents.placed(event => {
  let block = event.block
  if (!reeceSeatKind(String(block.id)) || String(block.level.dimension) !== 'minecraft:overworld') return
  if (block.x < REECE_SEAT_AREA[0] || block.x > REECE_SEAT_AREA[2] || block.z < REECE_SEAT_AREA[1] || block.z > REECE_SEAT_AREA[3]) return
  let seat = reeceSeatAt(block.level, block.x, block.y, block.z)
  if (seat) reeceSeatList[`${block.x} ${block.y} ${block.z}`] = seat
})

// They look about only as far as a neck turns. Seated, nothing in the game stops a villager's head (Dylan, 2027-01-01: "turning their head 360").
function reeceSeatNeck(who) {
  let body = who.yBodyRot
  let off = ((who.getYHeadRot() - body) % 360 + 540) % 360 - 180
  if (Math.abs(off) > 65) who.setYHeadRot(body + (off > 0 ? 65 : -65))
}

ServerEvents.tick(event => {
  if (++reeceSeatTicks % 2) for (let id in reeceSeated) reeceSeatNeck(reeceSeated[id].who)
  if (reeceSeatTicks % 5) return
  if (!event.server.persistentData.getBoolean('reeceTown')) return
  try {
    let level = event.server.overworld()
    if (reeceSeatTicks % 200 === 0) reeceSeatOld(level)
    else if (reeceSeatTicks % 20 === 0) reeceSeatRound(level)
    else if (reeceSeatScans.length) reeceSeatScan(level)
    else if ((!reeceSeatRounds || reeceSeatTicks % 20 === 5) && !reeceSeatLook(level, reeceSeatNext++)) {
      reeceSeatNext = 0
      reeceSeatRounds++
    }
  } catch (e) {
    if (reeceSeatTicks > reeceSeatQuiet) {
      console.error(`[reece] seats failed: ${e}`)
      reeceSeatQuiet = reeceSeatTicks + 1200
    }
  }
})
