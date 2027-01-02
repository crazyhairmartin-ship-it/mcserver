// What people in Reece do together: a walk through town, a story by the statue, a round dance, a meal on the lawn, something
// carried from one to another, work in the gardens, fishing from a jetty, the boats (reece_boats.js) and the ferry (reece_ferry.js).
//
// A company is one to six residents with a thing to do. reece_days.js asks for one now and then; what there is more of
// depends on the day of the week (REECE_WEEK there). Everyone in it has a trip like any other, with run: 'REECE_COMPANY_STEP',
// so they are fetched home, kept safe after dark and left alone when they talk or trade as always. What they say to each
// other meanwhile is in reece_company_lines.js.
// Dylan, 2026-12-31: "add more variety to the villagers' activities with people doing things on different days and
// interacting with one another".
//
// `/kubejs custom_command reece_company` writes who is at what to the server log; `reece_company_all` starts one of each,
// `reece_dance` a dance, `reece_inn` the music at the inn.

const REECE_COMPANIES = 4 // at a time
const REECE_COMPANY_CHANCE = 0.06 // that one starts, every two seconds
const REECE_COMPANY_LATE = 2200 // ticks the others wait for whoever is still on the way
const REECE_COMPANY_LONG = 9000 // then everybody goes home whatever happens

// how often (times the weight of the day), between which hours, how many people, how near together they have to be to begin
const REECE_COMPANY_KINDS = {
  stroll: { weight: 3, hours: [1500, 10000], people: [2, 2], reach: 90 },
  parcel: { weight: 2, hours: [2000, 9500], people: [1, 1], reach: 0 },
  tending: { weight: 2, hours: [1500, 10000], people: [1, 2], reach: 80 },
  angling: { weight: 2, hours: [1500, 10500], people: [1, 2], reach: 80 },
  story: { weight: 1, hours: [5800, 11300], people: [4, 6], reach: 80 },
  picnic: { weight: 1, hours: [4500, 8500], people: [2, 4], reach: 80 },
  dance: { weight: 0.5, hours: [7000, 11300], people: [5, 6], reach: 90 },
  row: { weight: 2, hours: [1500, 9500], people: [1, 2], reach: 80, boat: true },
  boatfish: { weight: 2, hours: [1500, 9000], people: [1, 2], reach: 80, boat: true },
  cross: { weight: 1, hours: [2000, 11000], people: [1, 2], reach: 80, boat: true },
  ferry: { weight: 2, hours: [2000, 10500], people: [2, 4], reach: 90, ship: true },
  sail: { weight: 1, hours: [2000, 9500], people: [3, 5], reach: 90, ship: true },
  inn: { weight: 0, hours: [0, 0], people: [1, 1], reach: 0 }, // REECE_INN_DUE
}

const REECE_PARCELS = [ // where it is fetched, and what it is
  { at: [3378, 69, -4173], goods: ['minecraft:iron_ingot', 'minecraft:lantern', 'minecraft:horseshoe', 'minecraft:bucket'] },
  { at: [3427, 67, -4187], goods: ['minecraft:white_wool', 'minecraft:leather', 'minecraft:string', 'minecraft:blue_wool'] },
  { at: [3343, 69, -4164], goods: ['minecraft:oak_planks', 'minecraft:stick', 'minecraft:bowl'] },
  { at: [3375, 67, -4147], goods: ['minecraft:bread', 'minecraft:pumpkin_pie', 'minecraft:cake'] },
  { at: [3405, 63, -4125], goods: ['minecraft:book', 'minecraft:map', 'minecraft:paper'] },
  { at: [3301, 70, -4144], goods: ['minecraft:apple', 'minecraft:honey_bottle', 'minecraft:poppy'] },
].map(p => ({ at: p.at, goods: p.goods.filter(id => Item.exists(id)) }))
const REECE_GARDENS = [ // where, how far around, what they carry, what is seen when they bend down
  { at: [3301, 70, -4144], around: 6, tool: 'minecraft:water_bucket', dust: 'minecraft:splash' },
  { at: [3459, 68, -4197], around: 5, tool: 'minecraft:shears', dust: 'minecraft:happy_villager' },
  { at: [3470, 69, -4189], around: 5, tool: 'minecraft:iron_hoe', dust: 'minecraft:composter' },
  { at: [3379, 67, -4129], around: 7, tool: 'minecraft:water_bucket', dust: 'minecraft:splash' },
  { at: [3403, 63, -4080], around: 7, tool: 'minecraft:bone_meal', dust: 'minecraft:happy_villager' },
  { at: [3409, 63, -4106], around: 6, tool: 'minecraft:poppy', dust: 'minecraft:happy_villager' },
]
const REECE_ANGLING = [ // where they stand, and where the float is
  { at: [3427, 63, -4060], float: [3423.5, -4057.5] }, { at: [3435, 63, -4060], float: [3432.5, -4056.5] },
  { at: [3416, 63, -4046], float: [3420.5, -4043.5] }, { at: [3416, 63, -4047], float: [3421.5, -4046.5] },
  { at: [3470, 63, -4099], float: [3466.5, -4096.5] }, { at: [3472, 63, -4099], float: [3476.5, -4096.5] },
]
const REECE_MEETING = { // open ground, flat enough to stand or dance round in
  story: [[3409, 63, -4106], [3379, 67, -4129], [3403, 63, -4080]],
  dance: [[3403, 63, -4080], [3409, 63, -4104], [3379, 67, -4129], [3409, 63, -4115]],
  picnic: [[3403, 63, -4080], [3409, 63, -4115], [3301, 70, -4144]],
}
const REECE_STROLLS = [ // past which they may walk
  [3379, 67, -4129], [3409, 63, -4106], [3403, 63, -4080], [3424, 65, -4070], [3407, 64, -4054], [3301, 70, -4144], [3459, 68, -4197], [3470, 69, -4189], [3438, 65, -4146],
  [3285, 70, -4116], [3361, 75, -4206], [3505, 68, -4124], [3349, 68, -4100], [3328, 67, -4087], [3440, 67, -4167], [3530, 71, -4160],
]
const REECE_PICNIC = ['minecraft:bread', 'minecraft:apple', 'minecraft:pumpkin_pie', 'minecraft:cookie', 'minecraft:baked_potato', 'farmersdelight:apple_cider', 'farmersdelight:fruit_salad'].filter(id => Item.exists(id))
const REECE_DANCE = { radius: 2.3, pace: 0.13, turn: 110, long: 900 } // blocks a tick; ticks before they go round the other way
// What is played for it, and at the inn of an evening (Immersive Melodies: whoever holds an instrument with a melody in it is
// heard). Only the old folk dances of that mod, none of its film and game tunes.
const REECE_INSTRUMENTS = ['lute', 'flute', 'vielle', 'bagpipe'].map(id => `immersive_melodies:${id}`).filter(id => Item.exists(id))
const REECE_TUNES = ['1st_turks_march', 'a_hunting_we_will_go', 'allewander', 'ally_croker', 'branda_schottisch', 'chinder_vo_jaun', 'chuchirast', 'clog_waltz',
  'cooleys', 'drunken_sailor', 'elise_polka', 'en_alte_plaffeyer', 'gallopede', 'hopser_walzer', 'le_colosse', 'les_180_pucelles']
const $ReeceTune = Java.loadClass('net.minecraft.resources.ResourceLocation')
const $ReeceTunes = REECE_INSTRUMENTS.length ? Java.loadClass('immersive_melodies.resources.ServerMelodyManager') : null
// At the inn (Dylan, 2027-01-01: "have someone play at the inn in the evenings"): one of three who take turns, each with an
// instrument of their own, by the fire.
const REECE_INN = { spots: [[3478, 65, -4113], [3478, 65, -4116], [3475, 65, -4117]], see: [3469, 65, -4115], players: 3, from: [10300, 12600], until: 13500, rest: [160, 400] }

let reeceCompanies = [] // { kind, members: [{ who, id, trip, spot, seat }], phase, since, begun, done, ... }
let reeceCompanyTicks = 0
let reeceCompanyQuiet = 0
let reeceInn = { day: -1, tried: [] } // the evening it is about, and who was asked to play

function reeceCompanyAny(list) {
  return list[Math.floor(Math.random() * list.length)]
}

// Only ground that is alive now: some of the edge of town stands still while no player is near.
function reeceCompanyAlive(level, at) {
  return level.isPositionEntityTicking(new BlockPos(at[0], at[1], at[2]))
}

function reeceCompanyDust(who, what, x, y, z, n) {
  who.level.sendParticles(what, x, y, z, n, 0.25, 0.1, 0.25, 0)
}

// This many spots to stand on in a ring around the middle, none more than `steep` higher or lower; or null.
function reeceCompanyRound(level, mid, count, radius, steep) {
  let out = []
  for (let i = 0; i < count; i++) {
    let spot = global.REECE_OPEN_SPOT(level, Math.floor(mid[0] + 0.5 + Math.cos(i * 2 * REECE_PI / count) * radius), mid[1], Math.floor(mid[2] + 0.5 + Math.sin(i * 2 * REECE_PI / count) * radius))
    if (!spot || Math.abs(spot[1] - mid[1]) > steep) return null
    out.push(spot)
  }
  return out
}

// Flat open ground by one of these places: { at, spots }, with this many spots in a ring around it; or null.
function reeceCompanyRing(level, lead, places, n, radius, dance) {
  let order = places.filter(p => !reeceCompanies.some(c => !c.done && c.at && Math.hypot(c.at[0] - p[0], c.at[2] - p[2]) < 12)) // not where others are at it
    .map(p => [global.REECE_DAYS_FAR(lead, p) + Math.random() * 50, p]).filter(p => p[0] < 120).sort((a, b) => a[0] - b[0]).map(p => p[1])
  for (let p = 0; p < order.length; p++) for (let t = 0; t < 14; t++) {
    let reach = t < 2 ? 2 : 7
    let x = order[p][0] + Math.floor((Math.random() * 2 - 1) * reach)
    let z = order[p][2] + Math.floor((Math.random() * 2 - 1) * reach)
    let mid = global.REECE_OPEN_SPOT(level, x, order[p][1], z)
    if (!mid) continue
    let spots = reeceCompanyRound(level, mid, n, radius, dance ? 0 : 1)
    if (spots && (!dance || reeceCompanyRound(level, mid, 16, radius, 0))) return { at: mid, spots: spots }
  }
  return null
}

// ---- who, and where ----

// What each kind needs before it can begin. Returns the company, or null when it can't be done now.
const REECE_COMPANY_PLANS = {
  stroll: (level, folk) => {
    let way = []
    let from = folk[0]
    for (let n = 0; n < 3; n++) {
      let near = REECE_STROLLS.filter(s => way.indexOf(s) < 0 && reeceCompanyAlive(level, s) && global.REECE_DAYS_FAR(from, s) > 15 && global.REECE_DAYS_FAR(from, s) < 110)
      if (!near.length) break
      let next = reeceCompanyAny(near)
      way.push(next)
      from = { x: next[0], y: next[1], z: next[2] }
    }
    return way.length ? { way: way } : null
  },
  parcel: (level, folk) => {
    let near = REECE_PARCELS.filter(p => p.goods.length && global.REECE_DAYS_FAR(folk[0], p.at) < 100)
    let from = near.length ? reeceCompanyAny(near) : null
    return from ? { from: from.at, goods: reeceCompanyAny(from.goods) } : null
  },
  tending: (level, folk) => {
    let gardens = REECE_GARDENS.filter(g => reeceCompanyAlive(level, g.at) && global.REECE_DAYS_FAR(folk[0], g.at) < 100)
    return gardens.length ? { garden: reeceCompanyAny(gardens), turns: 4 + Math.floor(Math.random() * 3) } : null
  },
  angling: (level, folk) => {
    let taken = []
    reeceCompanies.forEach(c => { if (c.kind === 'angling') c.members.forEach(m => taken.push(m.place)) })
    let free = REECE_ANGLING.filter(s => taken.indexOf(s) < 0 && global.REECE_DAYS_FAR(folk[0], s.at) < 110)
    if (!free.length) return null
    let first = reeceCompanyAny(free)
    let beside = free.filter(s => s !== first).sort((a, b) => Math.abs(a.at[0] - first.at[0]) + Math.abs(a.at[2] - first.at[2]) - Math.abs(b.at[0] - first.at[0]) - Math.abs(b.at[2] - first.at[2]))[0]
    return { places: [first, beside || first], long: 900 + Math.floor(Math.random() * 1200) }
  },
  story: (level, folk) => {
    let ring = reeceCompanyRing(level, folk[0], REECE_MEETING.story, folk.length - 1, 2.8)
    return ring ? { at: ring.at, spots: [ring.at].concat(ring.spots), story: reeceCompanyAny(global.REECE_STORIES), line: 0, next: 0 } : null
  },
  picnic: (level, folk) => {
    let ring = reeceCompanyRing(level, folk[0], REECE_MEETING.picnic, folk.length, 1.7)
    return ring ? { at: ring.at, spots: ring.spots, seats: true, long: 1400 + Math.floor(Math.random() * 800) } : null
  },
  dance: (level, folk) => {
    let ring = reeceCompanyRing(level, folk[0], REECE_MEETING.dance, folk.length - 1, REECE_DANCE.radius, true)
    return ring ? { at: ring.at, spots: [ring.at].concat(ring.spots), long: REECE_DANCE.long } : null
  },
  inn: (level, folk) => {
    let spot = REECE_INN.spots.filter(at => reeceCompanyAlive(level, at)).map(at => global.REECE_OPEN_SPOT(level, at[0], at[1], at[2])).filter(at => at)[0]
    return spot && REECE_INSTRUMENTS.length ? { at: spot, spots: [spot], indoor: true } : null
  },
}

// Starts one of this kind with whoever is free. Returns whether it did.
function reeceCompanyStart(server, kind, free, now) {
  let level = server.overworld()
  let k = REECE_COMPANY_KINDS[kind]
  free = free.filter(who => !global.REECE_KEEPER(who) && level.isPositionEntityTicking(who.blockPosition()))
  let count = k.people[0] + Math.floor(Math.random() * (k.people[1] - k.people[0] + 1))
  for (let t = 0; t < 6; t++) {
    let lead = reeceCompanyAny(free)
    if (!lead) return false
    let name = who => String(who.getName().getString()).split(' ')[0]
    // their own kin first, then whoever is nearest
    let others = free.filter(who => who !== lead && lead.distanceToEntity(who) < k.reach)
      .map(who => [lead.distanceToEntity(who) * (global.REECE_KIN(name(lead), name(who)) ? 0.3 : 1) * (0.5 + Math.random()), who]).sort((a, b) => a[0] - b[0]).map(o => o[1])
    if (others.length < k.people[0] - 1) continue
    let folk = [lead].concat(others.slice(0, count - 1))
    let c = k.ship ? global.REECE_FERRY_PLAN(level, folk, kind) : k.boat ? global.REECE_BOAT_PLAN(level, folk, kind) : REECE_COMPANY_PLANS[kind](level, folk)
    if (!c) continue
    c.kind = kind
    c.phase = 'gather'
    c.begun = c.since = now
    c.members = folk.map((who, n) => ({ who: who, id: String(who.uuid), spot: c.spots ? c.spots[n] : null, place: c.places ? c.places[n] : null }))
    c.members.forEach((m, n) => {
      m.trip = { company: c, run: 'REECE_COMPANY_STEP', doing: kind, lead: n === 0, member: m, step: 'company', since: now, at: m.spot || reeceCompanyPos(lead) }
      global.REECE_DAYS_TRIP(m.who, m.trip)
    })
    reeceCompanies.push(c)
    return true
  }
  return false
}

function reeceCompanyPos(who) {
  return [Math.floor(who.x), Math.floor(who.y + 0.2), Math.floor(who.z)]
}

// For reece_days.js, every two seconds: a company sets out now and then. Returns how many people that took.
global.REECE_COMPANY_DUE = (server, free, hour, dry, now) => {
  reeceCompanies = reeceCompanies.filter(c => !c.done)
  if (!dry || reeceCompanies.length >= REECE_COMPANIES || Math.random() >= REECE_COMPANY_CHANCE) return
  let all = Object.keys(REECE_COMPANY_KINDS).filter(kind => {
    let k = REECE_COMPANY_KINDS[kind]
    return hour >= k.hours[0] && hour < k.hours[1] && !(kind !== 'parcel' && reeceCompanies.some(c => c.kind === kind))
  }).map(kind => [REECE_COMPANY_KINDS[kind].weight * global.REECE_DAYS_WEIGHT(kind), kind])
  let at = Math.random() * all.reduce((sum, a) => sum + a[0], 0)
  for (let i = 0; i < all.length; i++) {
    at -= all[i][0]
    if (at < 0) return reeceCompanyStart(server, all[i][1], free, now)
  }
}

// For reece_days.js, every two seconds: towards evening someone goes to the inn to play. The same three all along, in turn; if
// none of them can, whoever is next.
global.REECE_INN_DUE = (server, people, day, hour, now) => {
  if (hour < REECE_INN.from[0] || hour >= REECE_INN.from[1] || reeceCompanies.some(c => c.kind === 'inn' && !c.done)) return
  if (reeceInn.day !== day) reeceInn = { day: day, tried: [] }
  if (reeceInn.played) return
  let order = people.map(who => [global.REECE_CHANCE(String(who.uuid), 0), who]).sort((a, b) => a[0] - b[0]).map(o => o[1])
  let players = order.slice(0, REECE_INN.players)
  let first = players[day % REECE_INN.players]
  let who = [first].concat(players.filter(o => o !== first), order.slice(REECE_INN.players))
    .filter(o => o && reeceInn.tried.indexOf(String(o.uuid)) < 0 && global.REECE_DAYS_IS_FREE(o))[0]
  if (!who) return
  if (reeceCompanyStart(server, 'inn', [who], now)) reeceInn.tried.push(String(who.uuid))
}

// ---- what they do ----

// There, or on the way. Nobody is waited for for ever: whoever has no way there drops out.
function reeceCompanyGo(c, m, at, near, speed) {
  m.still = 0
  if (global.REECE_DAYS_FAR(m.who, at) <= near) return true
  if (!global.REECE_DAYS_WALK(m.who, at, speed || 0.5, near > 2 ? 2 : 0)) m.out = true
  return false
}

function reeceCompanyStill(m, see) {
  m.who.getNavigation().stop()
  global.REECE_DAYS_REST(m.who) // not reminded of where they went before
  m.still = reeceCompanyTicks + 45 // reeceCompanyHold: or they stroll off
  if (see) global.REECE_DAYS_LOOK(m.who, { x: see[0], y: see[1] + 1, z: see[2], getEyeHeight: () => 0 })
}

// Who is to stand still does, whatever else comes into their head.
function reeceCompanyHold() {
  reeceCompanies.forEach(c => { if (!c.done) c.members.forEach(m => {
    if (!(m.still > reeceCompanyTicks) || m.out || !m.who.isAlive()) return
    m.who.getNavigation().stop()
    m.who.getBrain().eraseMemory($ReeceMemory.WALK_TARGET)
  }) })
}

// Everyone at their spot, or late enough: on to the next phase.
function reeceCompanyGather(c, m, now, phase, least) {
  if (m.seat == null && c.seats) {
    let found = global.REECE_SEAT_NEAR(m.who, c.at, 7, null)
    m.seat = found && !c.members.some(o => o !== m && o.seat && o.seat.join() === found.seat.join()) ? found.seat : false
    if (m.seat) m.spot = found.stand
  }
  let late = now - c.begun > REECE_COMPANY_LATE
  m.there = reeceCompanyGo(c, m, m.spot, 1.4) || late && global.REECE_DAYS_FAR(m.who, c.at) < 6 // near enough by now
  if (m.there && !late) {
    if (m.seat && !global.REECE_SEATED(m.id) && !global.REECE_SIT(m.who, m.seat, m.spot)) m.seat = false
    if (!global.REECE_SEATED(m.id)) reeceCompanyStill(m, c.at)
  }
  let here = c.members.filter(o => o.there && !o.out).length
  if (here < c.members.filter(o => !o.out).length && now - c.begun < REECE_COMPANY_LATE + 80) return
  if (here < least) return c.done = true
  c.members.forEach(o => { if (!o.there) o.out = true })
  c.phase = phase
  c.since = now
}

const REECE_COMPANY_DOES = {
  stroll: (c, m, now) => {
    let [lead, mate] = c.members
    if (c.phase === 'gather') { // the one goes to fetch the other
      if (m === lead) {
        if (now - c.begun > REECE_COMPANY_LATE) return c.done = true
        if (!c.meet || global.REECE_DAYS_FAR(mate.who, c.meet) > 6) c.meet = reeceCompanyPos(mate.who)
        if (m.who.distanceToEntity(mate.who) < 4 || reeceCompanyGo(c, m, c.meet, 3)) {
          c.phase = 'walk'
          c.since = now
          global.REECE_CONVERSE(lead.who, mate.who, global.REECE_COMPANY_LINES.meet)
        }
      } else reeceCompanyStill(m)
      return
    }
    let apart = lead.who.distanceToEntity(mate.who)
    if (m === mate) {
      if (apart > 2.5) reeceCompanyGo(c, m, reeceCompanyPos(lead.who), 2.5, apart > 6 ? 0.6 : 0.5)
      return
    }
    if (c.pause) {
      reeceCompanyStill(m, reeceCompanyPos(mate.who))
      if (now < c.pause) return
      c.pause = 0
      c.way.shift()
      if (!c.way.length) c.done = true
      return
    }
    if (apart > 7) return reeceCompanyStill(m, reeceCompanyPos(mate.who)) // not so fast
    if (reeceCompanyGo(c, m, c.way[0], 3, 0.42)) c.pause = now + 200 + Math.floor(Math.random() * 300)
  },

  parcel: (c, m, now) => {
    if (c.phase === 'gather') {
      if (!reeceCompanyGo(c, m, c.from, 1.8)) return
      reeceCompanyStill(m)
      if (!c.wait) c.wait = now + 120
      if (now < c.wait) return
      // for whoever is free and nearest now; they set out to meet it
      let to = global.REECE_DAYS_IDLE().filter(who => who !== m.who && !global.REECE_KEEPER(who) && who.distanceToEntity(m.who) < 110 && reeceCompanyAlive(who.level, reeceCompanyPos(who)))
        .sort((a, b) => a.distanceToEntity(m.who) - b.distanceToEntity(m.who)).slice(0, 4)
      if (!to.length) return now - c.wait > 600 ? c.done = true : null
      let other = { who: reeceCompanyAny(to) }
      other.id = String(other.who.uuid)
      other.trip = { company: c, run: 'REECE_COMPANY_STEP', doing: 'parcel', member: other, step: 'company', since: now, at: reeceCompanyPos(other.who) }
      global.REECE_DAYS_TRIP(other.who, other.trip)
      c.members.push(other)
      global.REECE_DAYS_HOLD(m.who, c.goods)
      c.phase = 'carry'
      c.since = now
      return
    }
    if (c.phase === 'carry') {
      let [carrier, other] = c.members
      let apart = carrier.who.distanceToEntity(other.who)
      if (now - c.since > REECE_COMPANY_LATE) return c.done = true
      if (apart < 3.5) {
        c.phase = 'give'
        c.since = now
        global.REECE_CONVERSE(carrier.who, other.who, global.REECE_COMPANY_LINES.parcel)
        return
      }
      let goal = m === carrier ? other : carrier
      if (m === other && apart < 12) return reeceCompanyStill(m, reeceCompanyPos(carrier.who))
      if (!m.goal || global.REECE_DAYS_FAR(goal.who, m.goal) > (apart > 30 ? 12 : 4)) m.goal = reeceCompanyPos(goal.who)
      reeceCompanyGo(c, m, m.goal, 2.6)
      return
    }
    let other = c.members[c.members[0] === m ? 1 : 0]
    reeceCompanyStill(m, reeceCompanyPos(other.who))
    if (c.phase === 'give' && now - c.since > 100) {
      global.REECE_DAYS_HOLD(c.members[0].who, null)
      global.REECE_DAYS_HOLD(c.members[1].who, c.goods)
      c.phase = 'given'
    }
    if (now - c.since > 320) c.done = true
  },

  tending: (c, m, now) => {
    if (!m.tool) m.tool = global.REECE_DAYS_HOLD(m.who, c.garden.tool) || true
    if (!m.spot) {
      let g = c.garden
      for (let t = 0; t < 10 && !m.spot; t++) m.spot = global.REECE_OPEN_SPOT(m.who.level, g.at[0] + Math.floor((Math.random() * 2 - 1) * g.around), g.at[1], g.at[2] + Math.floor((Math.random() * 2 - 1) * g.around))
      if (!m.spot) m.spot = g.at
      m.until = 0
    }
    if (!reeceCompanyGo(c, m, m.spot, 1.4)) {
      if (m.out) { // not that corner, then
        m.out = false
        m.spot = null
        m.lost = (m.lost || 0) + 1
        if (m.lost > 6) m.out = true
      }
      return
    }
    c.phase = 'on'
    if (!m.until) m.until = now + 120 + Math.floor(Math.random() * 160)
    let a = (m.who.getYaw() + 90) * REECE_PI / 180
    let [x, z] = [m.who.x + Math.cos(a), m.who.z + Math.sin(a)]
    reeceCompanyStill(m, [x, m.who.y - 1, z])
    reeceCompanyDust(m.who, c.garden.dust, x, m.who.y + 0.4, z, 5)
    if (now < m.until) return
    m.spot = null
    m.turns = (m.turns || 0) + 1
    if (m.turns >= c.turns) c.done = true
  },

  angling: (c, m, now) => {
    if (!m.rod) m.rod = global.REECE_DAYS_HOLD(m.who, 'minecraft:fishing_rod') || true
    if (!reeceCompanyGo(c, m, m.place.at, 1)) return
    if (c.phase === 'gather') {
      c.phase = 'on'
      c.since = now
    }
    let [x, z] = m.place.float
    reeceCompanyStill(m, [x, 61, z])
    if (Math.random() < 0.4) m.who.level.sendParticles('minecraft:fishing', x, 63, z, 6, 0.15, 0, 0.15, 0.05)
    if (now - c.since > c.long) c.done = true
  },

  story: (c, m, now) => {
    if (c.phase === 'gather') return reeceCompanyGather(c, m, now, 'on', 3)
    let teller = c.members[0]
    if (m !== teller) return reeceCompanyGo(c, m, m.spot, 1.6) && reeceCompanyStill(m, reeceCompanyPos(teller.who))
    reeceCompanyStill(m, reeceCompanyPos(reeceCompanyAny(c.members.slice(1)).who))
    if (now < c.next) return
    if (c.line >= c.story.length) {
      if (c.line++ === c.story.length) { // somebody has something to say to that
        c.next = now + 160
        return global.REECE_TELL(reeceCompanyAny(c.members.slice(1)).who, reeceCompanyAny(global.REECE_COMPANY_LINES.heard))
      }
      return c.done = true
    }
    c.next = now + 60 + Math.floor(c.story[c.line].length * 1.6)
    global.REECE_TELL(m.who, c.story[c.line++])
  },

  picnic: (c, m, now) => {
    if (!m.food) m.food = global.REECE_DAYS_HOLD(m.who, reeceCompanyAny(REECE_PICNIC)) || true
    if (c.phase === 'gather') return reeceCompanyGather(c, m, now, 'on', 2)
    if (!global.REECE_SEATED(m.id) && reeceCompanyGo(c, m, m.spot, 1.6)) reeceCompanyStill(m, c.at)
    if (Math.random() < 0.2) { // a bite
      let a = (m.who.getYaw() + 90) * REECE_PI / 180
      m.who.server.runCommandSilent(`particle minecraft:item ${m.who.getMainHandItem().id} ${(m.who.x + Math.cos(a) * 0.35).toFixed(2)} ${(m.who.y + 1.35).toFixed(2)} ${(m.who.z + Math.sin(a) * 0.35).toFixed(2)} 0.05 0.05 0.05 0.03 5`)
    }
    if (now - c.since > c.long) c.done = true
  },

  dance: (c, m, now) => { // the steps: reeceCompanyDance, every tick
    if (c.phase === 'gather') return reeceCompanyGather(c, m, now, 'on', 4)
    if (m === c.members[0]) {
      reeceCompanyStill(m, reeceCompanyPos(c.members[1].who))
      if (m.nextTune > reeceCompanyTicks) return
      if (now - c.since > c.long) c.done = true // never in the middle of a tune
      else reeceCompanyTune(m, 0)
    }
  },

  inn: (c, m, now, hour) => {
    if (c.phase === 'gather') {
      if (!reeceCompanyGo(c, m, m.spot, 1.2)) return
      c.phase = 'on'
      c.since = now
      reeceInn.played = true
    }
    if (!reeceCompanyGo(c, m, m.spot, 1.6, 0.4)) return // pushed aside
    reeceCompanyStill(m, REECE_INN.see)
    if (m.nextTune > reeceCompanyTicks) return
    if (hour >= REECE_INN.until) return c.done = true
    if (!m.plays) m.plays = REECE_INSTRUMENTS[global.REECE_CHANCE(m.id, 0) % REECE_INSTRUMENTS.length] // always the same one
    reeceCompanyTune(m, REECE_INN.rest[0] + Math.floor(Math.random() * (REECE_INN.rest[1] - REECE_INN.rest[0])))
  },
}

// The next tune, on the instrument they brought, and how many ticks of quiet after it.
function reeceCompanyTune(m, rest) {
  m.tune = reeceCompanyAny(REECE_TUNES.filter(name => name !== m.tune))
  m.tuneEnds = m.nextTune = reeceCompanyTicks + 600
  if (!REECE_INSTRUMENTS.length) return
  if (!m.plays) m.plays = reeceCompanyAny(REECE_INSTRUMENTS)
  let tune = new $ReeceTune('immersive_melodies', `melodies/${m.tune}.midi`) // the mod's own names have the folder and ending
  m.tuneEnds = reeceCompanyTicks + Math.max(40, Math.floor($ReeceTunes.getMelody(tune).getLength() / 50) - 2) // milliseconds; then it would begin again
  m.nextTune = m.tuneEnds + rest
  m.sounds = true
  let instrument = Item.of(m.plays)
  instrument.getItem().play(instrument, tune, m.who.level, m.who)
  global.REECE_DAYS_HOLD(m.who, instrument)
}

// Every tick: quiet after the last note.
function reeceCompanyHush(m) {
  if (!m.sounds || reeceCompanyTicks < m.tuneEnds) return
  m.sounds = false
  let held = m.who.getMainHandItem()
  if (String(held.id) === m.plays) held.getItem().pause(held, m.who.level)
}

// A right-click would hand the instrument to the player (the mod's own way with creatures that play). The player's own game
// has already taken it out of their hands by now, so it is sent again.
ItemEvents.entityInteracted(event => {
  let m = reeceCompanies.filter(c => (c.kind === 'dance' || c.kind === 'inn') && !c.done).map(c => c.members[0]).filter(o => o.plays && o.id === String(event.target.uuid))[0]
  if (!m) return
  let held = m.who.getMainHandItem()
  if (String(held.id) === m.plays) held.getOrCreateTag().putInt('again', held.getOrCreateTag().getInt('again') + 1)
  event.cancel()
})

function reeceCompanyDance(c) {
  let [x, y, z] = c.at
  let t = reeceCompanyTicks
  let way = Math.floor(t / REECE_DANCE.turn) % 2 ? 1 : -1
  let ring = c.members.slice(1).filter(m => !m.out)
  c.angle = (c.angle || 0) + way * REECE_DANCE.pace / REECE_DANCE.radius
  ring.forEach((m, n) => {
    let who = m.who
    if (!who.isAlive() || who.isRemoved() || who.isSleeping()) return
    let a = c.angle + n * 2 * REECE_PI / ring.length
    let [dx, dz] = [x + 0.5 + Math.cos(a) * REECE_DANCE.radius - who.x, z + 0.5 + Math.sin(a) * REECE_DANCE.radius - who.z]
    let far = Math.hypot(dx, dz)
    let pace = Math.min(far, 0.2) / (far || 1)
    who.getNavigation().stop()
    who.getBrain().eraseMemory($ReeceMemory.WALK_TARGET)
    let up = who.onGround() && (t + n * 5) % 20 === 0 ? 0.24 : who.getDeltaMovement().y()
    who.setMotion(dx * pace, up, dz * pace)
    who.hurtMarked = true
    let yaw = Math.atan2(-(x + 0.5 - who.x), z + 0.5 - who.z) * 180 / REECE_PI // faces to the middle
    who.setYaw(yaw)
    who.setYBodyRot(yaw)
    who.setYHeadRot(yaw)
  })
}

// For reece_days.js: what this one does next, every two seconds. False when it is over for them.
global.REECE_COMPANY_STEP = (server, who, trip, hour, dry, now) => {
  let c = trip.company
  let m = trip.member
  if (!c.done && (!dry && !c.boat && !c.ship && !c.indoor || now - c.begun > REECE_COMPANY_LONG || c.members.some(o => !o.who.isAlive() || o.who.isRemoved()))) c.done = true
  if (!c.done && !m.out) {
    if (c.ship) global.REECE_FERRY_STEP(server, c, m, hour, dry, now)
    else if (c.boat) global.REECE_BOAT_STEP(server, c, m, hour, dry, now)
    else REECE_COMPANY_DOES[c.kind](c, m, now, hour)
  }
  if (!c.done && !m.out) return true
  if ((c.boat || c.ship) && (c.done || c.members.every(o => o.out))) { // the others row on without whoever didn't come
    c.done = true
    c.ship ? global.REECE_FERRY_OVER(c) : global.REECE_BOAT_OVER(c)
  }
  if (m.out && c.members.filter(o => !o.out).length < REECE_COMPANY_KINDS[c.kind].people[0]) c.done = true
  // what they fetched goes home with them, what they worked with doesn't count
  let keep = c.kind === 'parcel' && c.phase === 'given' && m === c.members[1]
  let caught = (c.kind === 'angling' && c.phase === 'on' || c.kind === 'boatfish' && c.caught) && Math.random() < 0.6
  if (caught) global.REECE_DAYS_HOLD(who, reeceCompanyAny(['minecraft:cod', 'minecraft:salmon']))
  else if (!keep) global.REECE_DAYS_HOLD(who, null)
  return false
}

global.REECE_COMPANY_NOW = () => reeceCompanyTicks // for reece_boats.js

global.REECE_COMPANY_DEBUG = () => reeceCompanies.filter(c => !c.done).map(c => `${c.kind}, ${c.phase} for ${reeceCompanyTicks - c.since}: ` +
  c.members.map(m => `${m.who.getName().getString()} at ${reeceCompanyPos(m.who).join(' ')}${m.out ? ' (out)' : ''}`).join(', '))

ServerEvents.customCommand('reece_company', event => {
  let lines = global.REECE_COMPANY_DEBUG()
  console.info(`[reece] ${lines.length} companies`)
  lines.forEach(line => console.info(`[reece] ${line}`))
  console.info(`[reece] the children: ${global.REECE_GAME_DEBUG()}`)
})

ServerEvents.customCommand('reece_dance', event => {
  let started = reeceCompanyStart(event.server, 'dance', global.REECE_DAYS_IDLE(), global.REECE_DAYS_NOW())
  console.info(`[reece] dance: ${started ? 'set out' : 'not now'}`)
})

ServerEvents.customCommand('reece_inn', event => {
  let started = reeceCompanyStart(event.server, 'inn', global.REECE_DAYS_IDLE(), global.REECE_DAYS_NOW())
  console.info(`[reece] inn: ${started ? 'on the way' : 'not now'}`)
})

ServerEvents.customCommand('reece_company_all', event => {
  Object.keys(REECE_COMPANY_KINDS).forEach(kind => {
    let started = reeceCompanyStart(event.server, kind, global.REECE_DAYS_IDLE(), global.REECE_DAYS_NOW())
    console.info(`[reece] ${kind}: ${started ? 'set out' : 'not now'}`)
  })
})

ServerEvents.tick(event => {
  reeceCompanyTicks++
  if (!reeceCompanies.length) return
  try {
    reeceCompanyHold()
    reeceCompanies.forEach(c => { if (!c.done) reeceCompanyHush(c.members[0]) })
    reeceCompanies.forEach(c => { if (c.kind === 'dance' && c.phase === 'on' && !c.done) reeceCompanyDance(c) })
  } catch (e) {
    if (reeceCompanyTicks > reeceCompanyQuiet) {
      console.error(`[reece] company failed: ${e}`)
      reeceCompanyQuiet = reeceCompanyTicks + 1200
    }
  }
})
