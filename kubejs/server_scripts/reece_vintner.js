// The grape harvest in the vineyard behind the wine house.
//
// Once a day, on a dry morning, one of the townsfolk goes along the vines, picks what is ripe (as a player would: the vine stays
// and bears again) and carries the grapes to the Farm store. It is a trip like the others in reece_days.js, which asks here who
// goes and what they do next; they stop to talk on the way like anyone else. If rain or the evening comes, they take what they
// have. A basket that was still on its way when the server stopped goes along with the next harvest. The few vines in the wine house's own front garden are left alone.
// Dylan, 2026-12-31: "yes have a villager pick the grapes".
//
// `/kubejs custom_command reece_grapes` writes to the server log how the harvest stands.

const REECE_VINTNERS = ['Radulf', 'Mabel', 'Leofric', 'Aldith'] // the first of them who is there and free
const REECE_VINES = { from: [3456, 68, -4208], to: [3466, 71, -4189] }
const REECE_VINE_HOURS = [2300, 9600] // when they may set out
const REECE_VINE_EVENING = 10600
const REECE_VINE_RIPE = 4
const REECE_VINE_PICKED = 2 // what a vine goes back to when a player picks it
const REECE_VINE_LEAST = 8 // not worth the walk for fewer
const REECE_VINE_REACH = 1.8
const REECE_VINE_TICKS = 25 // for one vine
const REECE_VINE_TRIP = 9000
const REECE_VINE_STORE = 'farm'
const REECE_VINE_FRUIT = { red: 'vinery:red_grape', white: 'vinery:white_grape' }

// The rows run north to south with an aisle between each two, on two terraces: [from z, to z, y, the free strips at the ends].
// The game takes a vine for something one can walk through (from the next restart on, for a fence: see the tag below), so they
// are led: along the aisle, over at its end, down the next.
const REECE_VINE_TERRACES = [{ rows: [-4206, -4201], y: 69, ends: [-4207, -4200] }, { rows: [-4196, -4191], y: 68, ends: [-4197, -4190] }]
const REECE_VINE_STEPS = 3461 // where the steps between the terraces are

let reeceVineDay = { day: -1, tries: 0 }

// the ripe vines: [x, y, z, kind]
let reeceVinesSeen = null // they ripen slowly: a look every 20 seconds will do
function reeceVinesRipe(level) {
  let ripe = []
  let { from, to } = REECE_VINES
  if (!level.isLoaded(new BlockPos(from[0], from[1], from[2])) || !level.isLoaded(new BlockPos(to[0], to[1], to[2]))) return ripe
  for (let x = from[0]; x <= to[0]; x++) for (let z = from[2]; z <= to[2]; z++) for (let y = from[1]; y <= to[1]; y++) {
    let block = level.getBlock(x, y, z)
    if (String(block.id) !== 'vinery:grapevine_stem' || Number(block.properties.get('age')) < REECE_VINE_RIPE) continue
    let kind = String(block.properties.get('grape'))
    if (REECE_VINE_FRUIT[kind]) ripe.push([x, y, z, kind])
  }
  return ripe
}

function reeceVineTerrace(z) {
  return z <= -4199 ? 0 : 1
}

// caught between two vines of a row: half a step aside, into the aisle
function reeceVineFree(who) {
  let [x, z] = [Math.floor(who.x), Math.floor(who.z)]
  if (x < 3458 || x > 3464 || x % 2 !== 0 || !REECE_VINE_TERRACES.some(t => z >= t.rows[0] && z <= t.rows[1])) return
  who.getNavigation().stop()
  who.setPosition(x === 3464 || who.x - x < 0.5 ? x - 0.5 : x + 1.5, REECE_VINE_TERRACES[reeceVineTerrace(z)].y, z + 0.5)
}

// the next stretch of the way to a spot between the vines
function reeceVineLeg(who, spot) {
  let [x, z] = [Math.floor(who.x), Math.floor(who.z)]
  let inside = x >= 3457 && x <= 3464 && z >= -4207 && z <= -4190
  let to = REECE_VINE_TERRACES[reeceVineTerrace(spot[2])]
  if (!inside) return [3459, 68, -4197]
  let here = REECE_VINE_TERRACES[reeceVineTerrace(z)]
  let between = z >= here.rows[0] && z <= here.rows[1]
  if (here === to && x === spot[0]) return spot
  if (between) return [x, here.y, here !== to ? here.ends[here === REECE_VINE_TERRACES[0] ? 1 : 0] : Math.abs(z - here.ends[0]) < Math.abs(z - here.ends[1]) ? here.ends[0] : here.ends[1]]
  if (here === to) return [spot[0], here.y, z]
  // to the other terrace, by the steps
  let near = here === REECE_VINE_TERRACES[0] ? -4200 : -4197
  if (z !== near && z !== -4198 && z !== -4199) return [x, here.y, near]
  return [REECE_VINE_STEPS, to.y, near === -4200 ? -4197 : -4200]
}

// the way out with the basket: down an aisle and over the low hedge at the south end; null once they are outside
function reeceVineOut(who) {
  let [x, z] = [Math.floor(who.x), Math.floor(who.z)]
  if (x < 3456 || x > 3465 || z < -4207 || z > -4189) return null
  if (reeceVineTerrace(z) === 0) return z <= -4201 ? [x, 69, -4200] : [REECE_VINE_STEPS, 68, -4197]
  return z === -4190 || x % 2 !== 0 ? [x, 68, -4188] : [REECE_VINE_STEPS, 68, -4197]
}

function reeceVinePick(level, vine) {
  let block = level.getBlock(vine[0], vine[1], vine[2])
  if (String(block.id) !== 'vinery:grapevine_stem' || Number(block.properties.get('age')) < REECE_VINE_RIPE) return 0 // a player was first
  block.set(block.id, {
    age: String(REECE_VINE_PICKED), grape: String(block.properties.get('grape')),
    leaves_done: String(block.properties.get('leaves_done')), leaves_pending: String(block.properties.get('leaves_pending')),
  })
  level.server.runCommandSilent(`playsound minecraft:block.sweet_berry_bush.pick_berries block @a[x=${vine[0]},y=${vine[1]},z=${vine[2]},distance=..16] ${vine[0]} ${vine[1]} ${vine[2]} 0.8 0.9`)
  return 3 + Math.floor(Math.random() * 2)
}

function reeceVineStore(server, trip) {
  let brought = []
  Object.keys(trip.basket).forEach(kind => {
    let count = trip.basket[kind]
    while (count > 0) {
      let some = Math.min(count, 64)
      global.REECE_STORE(server, Item.of(REECE_VINE_FRUIT[kind], some), REECE_VINE_STORE)
      count -= some
    }
    if (trip.basket[kind]) brought.push(`${trip.basket[kind]} ${kind}`)
    trip.basket[kind] = 0
  })
  server.persistentData.remove('reeceGrapesHeld')
  if (brought.length) {
    server.persistentData.putInt('reeceGrapesDay', trip.day)
    console.info(`[reece] ${trip.name} brought in the grapes: ${brought.join(', ')}`)
  }
}

// A trip to the vines for this one, or null. (free: they are nobody's teacher and not held up)
global.REECE_GRAPES_TRIP = (server, folk, day, hour, dry, now) => {
  if (!dry || hour < REECE_VINE_HOURS[0] || hour >= REECE_VINE_HOURS[1] || now % 100 >= 20) return null
  if (server.persistentData.getInt('reeceGrapesDay') === day) return null
  if (reeceVineDay.day !== day) reeceVineDay = { day: day, tries: 0 }
  let held = server.persistentData.contains('reeceGrapesHeld') ? JSON.parse(String(server.persistentData.getString('reeceGrapesHeld'))) : null
  if (reeceVineDay.tries >= 2) return null
  let who = null
  let name = REECE_VINTNERS.filter(one => {
    let found = folk.filter(e => String(e.getName().getString()).split(' ')[0] === one)[0]
    if (found && !who) who = found
    return found != null
  })[0]
  if (!who) return null
  if (!reeceVinesSeen || server.tickCount < reeceVinesSeen.at || server.tickCount - reeceVinesSeen.at > 400) reeceVinesSeen = { at: server.tickCount, ripe: reeceVinesRipe(server.overworld()).length }
  if (reeceVinesSeen.ripe < REECE_VINE_LEAST) return null
  reeceVineDay.tries++
  return { who: who, trip: { grapes: true, name: name, day: day, basket: held || { red: 0, white: 0 }, at: REECE_VINES.from, step: 'picking', since: now, next: 0, skip: {} } }
}

// Their next move, once a second or so. False when they are done and may go home.
global.REECE_GRAPES_STEP = (server, who, trip, hour, dry, now) => {
  let level = server.overworld()
  if (now - trip.since > REECE_VINE_TRIP) { // something kept them: the grapes aren't lost
    reeceVineStore(server, trip)
    return false
  }
  reeceVineFree(who)
  if (trip.step === 'picking') {
    let ripe = dry && hour < REECE_VINE_EVENING ? reeceVinesRipe(level).filter(v => !trip.skip[v.join(' ')]) : []
    if (ripe.length) {
      if (trip.spot && global.REECE_DAYS_FAR(who, trip.spot) < 1.1) {
        let near = ripe.filter(v => Math.hypot(v[0] + 0.5 - who.x, v[2] + 0.5 - who.z) < REECE_VINE_REACH && Math.abs(v[1] - who.y) < 2.5)[0]
        if (near) {
          global.REECE_DAYS_WALK(who, trip.spot, 0.4) // stays put
          global.REECE_DAYS_LOOK(who, { x: near[0], y: near[1], z: near[2], getEyeHeight: () => 0 })
          if (now < trip.next) return true
          trip.next = now + REECE_VINE_TICKS
          let got = reeceVinePick(level, near)
          if (got) trip.basket[near[3]] += got
          server.persistentData.putString('reeceGrapesHeld', JSON.stringify(trip.basket)) // they would be lost in a restart
          if (got) global.REECE_DAYS_HOLD(who, REECE_VINE_FRUIT[near[3]])
          return true
        }
        trip.spot = null
      }
      if (!trip.spot) {
        let [x, z] = [Math.floor(who.x), Math.floor(who.z)]
        let best = null
        ripe.forEach(v => [v[0] - 1, v[0] + 1].forEach(side => { // this aisle first, then the next one
          let cost = (side === x ? 0 : 10 + 2 * Math.abs(side - x)) + Math.abs(v[2] - z) + (reeceVineTerrace(v[2]) === reeceVineTerrace(z) ? 0 : 40)
          if (best && cost >= best.cost) return
          let at = global.REECE_OPEN_SPOT(level, side, v[1] - 1, v[2])
          if (at && at[1] === v[1] - 1) best = { cost: cost, spot: at, vine: v }
        }))
        trip.spot = best ? best.spot : null
        trip.vine = (best ? best.vine : ripe[0]).join(' ')
        trip.spotSince = now
        if (!trip.spot) trip.skip[trip.vine] = true
      }
      if (trip.spot && (!global.REECE_DAYS_WALK(who, reeceVineLeg(who, trip.spot), 0.5) || now - trip.spotSince > 2400)) { // no way there: the next one
        trip.skip[trip.vine] = true
        trip.spot = null
      }
      return true
    }
    if (!trip.basket.red && !trip.basket.white) return false
    trip.step = 'carrying'
  }
  let out = reeceVineOut(who)
  if (out && global.REECE_DAYS_WALK(who, out, 0.5)) return true
  let door = global.REECE_ROSTER().stores.filter(s => s.id === REECE_VINE_STORE)[0].door
  if (global.REECE_DAYS_FAR(who, door) > 2.5 && global.REECE_DAYS_WALK(who, door, 0.5, 1)) return true
  reeceVineStore(server, trip)
  return false
}

ServerEvents.customCommand('reece_grapes', event => {
  let day = event.server.persistentData.getInt('reeceGrapesDay')
  console.info(`[reece] grapes: ${reeceVinesRipe(event.server.overworld()).length} ripe vines, last harvest day ${day}, tries on day ${reeceVineDay.day}: ${reeceVineDay.tries}`)
})

// Nobody plans a way through a vine: it counts as a fence. Tags are read when the server starts.
ServerEvents.tags('block', event => {
  event.add('minecraft:fences', 'vinery:grapevine_stem')
})
