// What people in Reece do all day, besides their work.
//
// Residents (ordinary villagers, tag reece_resident) go to the market now and then: they walk to a stall, stand at it for
// a moment, and carry what they bought home. Five children (tag reece_child, made and kept up here) have lessons in the
// schoolhouse in the morning with one of the residents teaching, play on the picnic lawn or by the fountain afterwards,
// and go home for the evening, or when it rains. Towards nightfall everybody walks home.
//
// It works by setting the place a villager wants to walk to in its own memory, so they walk, open doors and flee as they
// always do. Two things a villager can't do by itself: plan a way further than about 48 blocks, and use a ladder. Most of
// Reece sleeps upstairs, so whoever is steered here sees further while they are on their way, and climbs (REECE_LADDERS). Whoever is trading, asleep or frightened is left alone. Quest characters (fq_npc.*) are never touched.
// Dylan, 2026-12-30: "make villagers do things around the village like go to the market or have baby villagers go to school".
//
// global.REECE_DAYS_DEBUG() returns who is doing what (for tests).

const REECE_STALLS = [ // where a customer stands, where they look, and what they come away with
  { name: 'produce', at: [3367, 66, -4147], see: [3367, 67, -4151], goods: ['minecraft:carrot', 'minecraft:apple', 'minecraft:potato', 'farmersdelight:cabbage'] },
  { name: 'bakery', at: [3375, 67, -4147], see: [3375, 68, -4151], goods: ['minecraft:bread', 'minecraft:cookie', 'minecraft:pumpkin_pie'] },
  { name: 'butcher', at: [3388, 67, -4147], see: [3388, 68, -4151], goods: ['minecraft:beef', 'minecraft:porkchop', 'minecraft:mutton'] },
  { name: 'dairy', at: [3397, 67, -4147], see: [3397, 68, -4151], goods: ['minecraft:egg', 'minecraft:milk_bucket', 'meadow:piece_of_cheese'] },
  { name: 'fish', at: [3367, 66, -4145], see: [3367, 67, -4141], goods: ['minecraft:cod', 'minecraft:salmon'] },
  { name: 'wool', at: [3375, 67, -4145], see: [3375, 68, -4141], goods: ['minecraft:white_wool', 'minecraft:string'] },
  { name: 'timber', at: [3388, 67, -4145], see: [3388, 68, -4141], goods: ['minecraft:stick', 'minecraft:oak_planks'] },
  { name: 'stone', at: [3397, 67, -4145], see: [3397, 68, -4141], goods: ['minecraft:coal'] },
]
const REECE_MARKET = [3382, -4146]
const REECE_MARKET_REACH = 100 // residents who live further out get by on their own
const REECE_SHOP_HOURS = [1500, 10500]
const REECE_SHOPPERS = 5 // at a time
const REECE_SHOP_CHANCE = 0.02 // per resident, every two seconds
const REECE_AT_STALL = 160 // ticks
const REECE_TRIP_TICKS = 2400 // then they give up, or put away what they carry

const REECE_CHILDREN = [ // the resident home each sleeps at, and their place in class
  { name: 'Wren', home: 2, desk: [3403, 64, -4132] },
  { name: 'Tansy', home: 11, desk: [3401, 64, -4131] },
  { name: 'Robin', home: 14, desk: [3399, 64, -4132] },
  { name: 'Hazel', home: 12, desk: [3403, 64, -4131] },
  { name: 'Teddy', home: 17, desk: [3399, 64, -4131] },
]
const REECE_LESSONS = [2000, 5600]
const REECE_PLAYTIME = [5600, 10800]
const REECE_BLACKBOARD = [3408, 65, -4132]
const REECE_TEACHER = { at: [3407, 64, -4131], see: [3401, 65, -4131] }
const REECE_PLAY = [[3403, 63, -4073], [3379, 67, -4129]] // the picnic lawn, the fountain
const REECE_PLAY_REACH = 10
const REECE_HOMEWARD = [10800, 12600]

// The ladders to the bedrooms: x, z, the floor below, the floor above.
const REECE_LADDERS = [
  [3373, -4182, 70, 74], [3394, -4135, 64, 69], [3479, -4118, 65, 70], [3419, -4190, 69, 74],
  [3435, -4190, 68, 72], [3435, -4212, 70, 75], [3496, -4114, 65, 70],
]
const REECE_UPSTAIRS_REACH = 10 // from the ladder to the furthest corner of its upstairs
const REECE_CLIMB = 0.12 // blocks per tick
const REECE_FARSIGHT = 160 // how far they plan a way, instead of 48

let $ReeceMemory = Java.loadClass('net.minecraft.world.entity.ai.memory.MemoryModuleType')
let $ReeceWalk = Java.loadClass('net.minecraft.world.entity.ai.memory.WalkTarget')['(net.minecraft.core.BlockPos,float,int)'] // scripts can't tell its constructors apart
let $ReeceLook = Java.loadClass('net.minecraft.world.entity.ai.behavior.BlockPosTracker')['(net.minecraft.core.BlockPos)']
let $ReeceActivity = Java.loadClass('net.minecraft.world.entity.schedule.Activity')
let $ReecePathTypes = Java.loadClass('net.minecraft.world.level.pathfinder.BlockPathTypes')
let $ReeceDaysParser = Java.loadClass('net.minecraft.nbt.TagParser')

let reeceDaysPeople = { residents: [], children: {} }
let reeceTrips = {} // per resident: { stall, step: 'going' | 'buying' | 'home', since }
let reeceTeacher = ''
let reeceChildless = 0
let reeceDayTicks = 0
let reeceDaysQuiet = 0
let reeceRoutes = {} // per person: { to, leg: [x, y, z], near, climb: ladder, up, until }
let reeceClimbs = {} // per person on a ladder: { who, ladder, up }

function reeceDaysPos(at) {
  return new BlockPos(at[0], at[1], at[2])
}

function reeceDaysFar(who, at) {
  return Math.sqrt(Math.pow(who.x - at[0] - 0.5, 2) + Math.pow(who.z - at[2] - 0.5, 2)) + Math.max(0, Math.abs(who.y - at[1]) - 1.5)
}

function reeceDaysBusy(who) {
  let brain = who.getBrain()
  return reeceClimbs[String(who.uuid)] != null || who.isSleeping() || who.getTradingPlayer() != null || who.isPassenger() || who.isLeashed() ||
    brain.isActive($ReeceActivity.PANIC) || brain.isActive($ReeceActivity.HIDE) || brain.isActive($ReeceActivity.RAID)
}

function reeceDaysSight(who, far) {
  who.setAttributeBaseValue('minecraft:generic.follow_range', far ? REECE_FARSIGHT : 48)
  who.getNavigation().setMaxVisitedNodesMultiplier(far ? 8 : 1)
  who.setPathfindingMalus($ReecePathTypes.TRAPDOOR, far ? -1 : 0) // the flower boxes: they think they fit through
}

function reeceDaysReaches(who, at, near) {
  let path = who.getNavigation().createPath(at[0] + 0.5, at[1], at[2] + 0.5, near)
  return path != null && path.canReach()
}

function reeceDaysUpstairs(at, ladder) {
  return Math.abs(at[0] - ladder[0]) <= REECE_UPSTAIRS_REACH && Math.abs(at[2] - ladder[1]) <= REECE_UPSTAIRS_REACH && Math.abs(at[1] - ladder[3]) <= 1.5
}

// The way to a place, or null: straight there, or to the ladder they need first.
function reeceDaysRoute(who, at, near) {
  reeceDaysSight(who, true)
  if (reeceDaysReaches(who, at, near)) return { leg: at, near: near }
  let me = [who.x, who.y, who.z]
  let up = REECE_LADDERS.filter(l => reeceDaysUpstairs(at, l) && reeceDaysReaches(who, [l[0], l[2], l[1]], 0))[0]
  if (up) return { leg: [up[0], up[2], up[1]], near: 0, climb: up, up: true }
  let down = REECE_LADDERS.filter(l => reeceDaysUpstairs(me, l) && reeceDaysReaches(who, [l[0], l[3], l[1]], 1))[0]
  if (down) return { leg: [down[0], down[3], down[1]], near: 1, climb: down, up: false }
  return null
}

// Walks them there, over a ladder if need be. False when there is no way.
function reeceDaysWalk(who, at, speed, near) {
  let id = String(who.uuid)
  let to = at.join(' ')
  let route = reeceRoutes[id]
  if (!route || route.to !== to || reeceDayTicks > route.until) {
    let found = who.onGround() ? reeceDaysRoute(who, at, near || 0) : null
    if (!found && !who.onGround()) return true // ask again when they have landed
    route = found || { leg: null }
    route.to = to
    if (reeceRoutes[id]) { // how long they have been where they are
      route.at = reeceRoutes[id].at
      route.since = reeceRoutes[id].since
    }
    route.until = reeceDayTicks + (found ? 100 : 600) + Math.floor(Math.random() * 60)
    reeceRoutes[id] = route
  }
  if (!route.leg) return false
  if (route.climb && Math.abs(who.y - route.leg[1]) < 0.8 && Math.abs(who.x - route.leg[0] - 0.5) < 1.6 && Math.abs(who.z - route.leg[2] - 0.5) < 1.6) {
    reeceClimbs[id] = { who: who, ladder: route.climb, up: route.up }
    delete reeceRoutes[id]
    who.getNavigation().stop()
    who.getBrain().eraseMemory($ReeceMemory.WALK_TARGET)
    return true
  }
  route.who = who
  route.speed = speed
  route.asked = reeceDayTicks
  reeceDaysHelp(who, route)
  reeceDaysAim(route)
  return true
}

function reeceDaysAim(route) {
  route.who.getBrain().setMemoryWithExpiry($ReeceMemory.WALK_TARGET, new $ReeceWalk(reeceDaysPos(route.leg), route.speed, route.near), 100)
}

// Their own habits take over whenever they pause, and would turn them round; so say it again until they are there.
function reeceDaysRemind() {
  Object.keys(reeceRoutes).forEach(id => {
    let route = reeceRoutes[id]
    if (!route.leg || !route.who || reeceDayTicks - route.asked > 45) return
    if (route.who.isAlive() && !route.who.isRemoved() && !reeceDaysBusy(route.who)) reeceDaysAim(route)
  })
}

// Caught on a corner for a while: a step further along their path.
function reeceDaysHelp(who, route) {
  if (reeceDaysFar(who, route.leg) < 2 || !route.at || Math.abs(who.x - route.at[0]) + Math.abs(who.z - route.at[1]) > 0.7) {
    route.at = [who.x, who.z]
    route.since = reeceDayTicks
    return
  }
  if (reeceDayTicks - route.since < 100) return
  route.since = reeceDayTicks
  let path = who.getNavigation().getPath()
  if (!path || path.isDone()) return
  let step = path.getNodePos(Math.min(path.getNextNodeIndex() + 1, path.getNodeCount() - 1))
  if (Math.abs(step.x - who.x) + Math.abs(step.z - who.z) < 5) who.setPosition(step.x + 0.5, step.y, step.z + 0.5)
}

// Home. A bed they can't get to is no use: they give it up, and will look for another.
function reeceDaysGoHome(who, home, speed) {
  if (reeceDaysWalk(who, home, speed, 1)) return true
  if (who.getBrain().getMemory($ReeceMemory.HOME).isPresent()) {
    who.releasePoi($ReeceMemory.HOME)
    who.getBrain().eraseMemory($ReeceMemory.HOME)
    delete reeceRoutes[String(who.uuid)]
  }
  return false
}

// Back to a villager's own eyes, once they are free to do as they like.
function reeceDaysRest(who) {
  delete reeceRoutes[String(who.uuid)]
  reeceDaysSight(who, false)
}

// Where to step off at the top: a free spot with a floor next to the ladder.
function reeceDaysLanding(level, l) {
  let clear = (x, y, z) => String(level.getBlock(x, y, z).id) === 'minecraft:air'
  let side = [[1, 0], [-1, 0], [0, 1], [0, -1]].filter(d => clear(l[0] + d[0], l[3], l[1] + d[1]) && clear(l[0] + d[0], l[3] + 1, l[1] + d[1]) &&
    !clear(l[0] + d[0], l[3] - 1, l[1] + d[1]))[0]
  return side ? [l[0] + side[0] + 0.5, l[3], l[1] + side[1] + 0.5] : null
}

function reeceDaysClimb(level) { // every tick
  Object.keys(reeceClimbs).forEach(id => {
    let c = reeceClimbs[id]
    let who = c.who
    let l = c.ladder
    if (!who.isAlive() || who.isRemoved() || who.isSleeping() || !/ladder$/.test(String(level.getBlock(l[0], l[2], l[1]).id))) {
      delete reeceClimbs[id]
      return
    }
    let y = who.y + (c.up ? REECE_CLIMB : -REECE_CLIMB)
    who.fallDistance = 0
    who.setMotion(0, 0, 0)
    if (c.up && y >= l[3]) {
      let top = reeceDaysLanding(level, l)
      if (top) who.setPosition(top[0], top[1], top[2])
      delete reeceClimbs[id]
    } else if (!c.up && y <= l[2]) {
      who.setPosition(l[0] + 0.5, l[2], l[1] + 0.5)
      delete reeceClimbs[id]
    } else who.setPosition(l[0] + 0.5, y, l[1] + 0.5)
  })
}

function reeceDaysLook(who, at) {
  who.getBrain().setMemoryWithExpiry($ReeceMemory.LOOK_TARGET, new $ReeceLook(reeceDaysPos(at)), 40)
}

function reeceDaysHold(who, item) {
  who.setItemSlot('mainhand', item ? Item.of(item) : Item.empty)
  who.setDropChance('mainhand', 0)
  if (item) who.addTag('reece_shopping')
  else who.removeTag('reece_shopping')
}

function reeceDaysLoaded(level, at) {
  return level.isLoaded(reeceDaysPos(at))
}

// everyone this script steers, looked up afresh now and then
function reeceDaysRoll(level) {
  let people = { residents: [], children: {} }
  level.getEntities().forEach(e => {
    if (!e.isAlive() || String(e.type) !== 'minecraft:villager') return
    let child = e.tags.contains('reece_child')
    if (!child && !e.tags.contains('reece_resident')) return
    let quest = false
    e.tags.forEach(tag => { if (String(tag).startsWith('fq_npc.')) quest = true })
    if (quest) return
    if (!child) return people.residents.push(e)
    REECE_CHILDREN.forEach(c => {
      if (!e.tags.contains('reece_child.' + c.name)) return
      if (people.children[c.name]) e.discard() // one of each
      else people.children[c.name] = e
    })
  })
  reeceDaysPeople = people
}

// ---- to market ----

function reeceDaysHome(server, who) {
  // the bed they chose, or else the nearest of the residents' houses
  let bed = who.getBrain().getMemory($ReeceMemory.HOME)
  if (bed.isPresent()) {
    let pos = bed.get().pos()
    return [pos.x, pos.y, pos.z]
  }
  return global.REECE_ROSTER().residents.slice().sort((a, b) => reeceDaysFar(who, a) - reeceDaysFar(who, b))[0]
}

function reeceDaysMarket(server, now, hour, dry) {
  let level = server.overworld()
  let open = dry && hour >= REECE_SHOP_HOURS[0] && hour < REECE_SHOP_HOURS[1]
  let out = Object.keys(reeceTrips).length
  let there = {}
  reeceDaysPeople.residents.forEach(who => {
    let id = String(who.uuid)
    there[id] = true
    if (!who.isAlive()) return
    let trip = reeceTrips[id]
    if (!trip) {
      if (who.tags.contains('reece_shopping')) reeceDaysHold(who, null) // the server stopped half way
      if (!open || out >= REECE_SHOPPERS || id === reeceTeacher || Math.random() >= REECE_SHOP_CHANCE || who.isBaby() || reeceDaysBusy(who)) return
      if (Math.abs(who.x - REECE_MARKET[0]) > REECE_MARKET_REACH || Math.abs(who.z - REECE_MARKET[1]) > REECE_MARKET_REACH) return
      let taken = Object.keys(reeceTrips).map(key => reeceTrips[key].stall)
      let free = REECE_STALLS.filter(s => taken.indexOf(s.name) < 0 && reeceDaysLoaded(level, s.at))
      if (!free.length) return
      reeceTrips[id] = { stall: free[Math.floor(Math.random() * free.length)].name, step: 'going', since: now }
      out++
      return
    }
    if (now - trip.since > REECE_TRIP_TICKS || trip.step !== 'home' && !open) {
      if (trip.step !== 'going') reeceDaysHold(who, null)
      delete reeceTrips[id]
      reeceDaysRest(who)
      return
    }
    if (reeceDaysBusy(who)) return
    let stall = REECE_STALLS.filter(s => s.name === trip.stall)[0]
    if (trip.step === 'going') {
      if (reeceDaysFar(who, stall.at) > 1.6) {
        if (reeceDaysWalk(who, stall.at, 0.5)) return
        delete reeceTrips[id] // no way there
        return reeceDaysRest(who)
      }
      trip.step = 'buying'
      trip.since = now
    }
    if (trip.step === 'buying') {
      reeceDaysLook(who, stall.see)
      reeceDaysWalk(who, stall.at, 0.4) // stays put
      if (now - trip.since < REECE_AT_STALL) return
      reeceDaysHold(who, stall.goods[Math.floor(Math.random() * stall.goods.length)])
      trip.step = 'home'
      trip.since = now
      trip.home = reeceDaysHome(server, who)
      return
    }
    if (reeceDaysFar(who, trip.home) > 3 && reeceDaysGoHome(who, trip.home, 0.5)) return
    reeceDaysHold(who, null)
    delete reeceTrips[id]
    reeceDaysRest(who)
  })
  Object.keys(reeceTrips).forEach(id => { if (!there[id]) delete reeceTrips[id] }) // gone, or out of sight
}

// ---- home for the night ----

function reeceDaysHomeward(server, hour) {
  let evening = hour >= REECE_HOMEWARD[0] && hour < REECE_HOMEWARD[1]
  reeceDaysPeople.residents.forEach(who => {
    let id = String(who.uuid)
    if (!who.isAlive() || reeceTrips[id] || id === reeceTeacher) return
    let home = evening && !reeceDaysBusy(who) ? reeceDaysHome(server, who) : null
    if (home && reeceDaysFar(who, home) > 3 && reeceDaysGoHome(who, home, 0.5)) return
    if (!evening && reeceRoutes[id]) reeceDaysRest(who)
  })
}

// ---- school ----

function reeceDaysSchool(hour) {
  if (hour < REECE_LESSONS[0] || hour >= REECE_LESSONS[1]) return
  REECE_CHILDREN.forEach(c => {
    let child = reeceDaysPeople.children[c.name]
    if (!child || !child.isAlive() || reeceDaysBusy(child)) return
    reeceDaysWalk(child, c.desk, 0.6)
    if (reeceDaysFar(child, c.desk) < 1.5) reeceDaysLook(child, REECE_BLACKBOARD)
  })
  let teacher = reeceDaysPeople.residents.filter(who => String(who.uuid) === reeceTeacher)[0]
  if (!teacher || !teacher.isAlive() || reeceDaysBusy(teacher)) return
  reeceDaysWalk(teacher, REECE_TEACHER.at, 0.5)
  if (reeceDaysFar(teacher, REECE_TEACHER.at) < 1.5) {
    reeceDaysLook(teacher, REECE_TEACHER.see)
    if (!teacher.tags.contains('reece_shopping')) reeceDaysHold(teacher, 'minecraft:book')
  }
}

// a different resident each day, of those who live near enough
function reeceDaysChooseTeacher(day, hour) {
  if (hour < REECE_LESSONS[0] - 200 || hour >= REECE_LESSONS[1]) {
    if (reeceTeacher) {
      reeceDaysPeople.residents.forEach(who => { if (String(who.uuid) === reeceTeacher) { reeceDaysHold(who, null); reeceDaysRest(who) } })
      reeceTeacher = ''
    }
    return
  }
  if (reeceTeacher && reeceDaysPeople.residents.some(who => String(who.uuid) === reeceTeacher && who.isAlive())) return
  let near = reeceDaysPeople.residents.filter(who => who.isAlive() && !who.isBaby() && !reeceTrips[String(who.uuid)] && !reeceDaysBusy(who) && reeceDaysFar(who, REECE_TEACHER.at) < REECE_MARKET_REACH)
  if (!near.length) return
  near.sort((a, b) => String(a.uuid) < String(b.uuid) ? -1 : 1)
  for (let i = 0; i < near.length; i++) {
    let who = near[(day + i) % near.length]
    if (reeceDaysRoute(who, REECE_TEACHER.at, 0)) {
      reeceTeacher = String(who.uuid)
      return
    }
    reeceDaysRest(who)
  }
}

function reeceDaysChildren(server, day, hour, dry) {
  let roster = global.REECE_ROSTER()
  REECE_CHILDREN.forEach(c => {
    let child = reeceDaysPeople.children[c.name]
    if (!child || !child.isAlive()) return
    if (child.getAge() > -20000) child.setAge(-24000) // they stay children
    if (reeceDaysBusy(child)) return
    if (hour >= REECE_LESSONS[0] && hour < REECE_LESSONS[1]) return
    if (dry && hour >= REECE_PLAYTIME[0] && hour < REECE_PLAYTIME[1]) {
      let place = REECE_PLAY[(day + (hour > 8200 ? 1 : 0)) % REECE_PLAY.length]
      if (reeceDaysFar(child, place) > REECE_PLAY_REACH) reeceDaysWalk(child, place, 0.6)
      return
    }
    let bed = child.getBrain().getMemory($ReeceMemory.HOME)
    let home = bed.isPresent() ? [bed.get().pos().x, bed.get().pos().y, bed.get().pos().z] : roster.residents[c.home]
    if (reeceDaysFar(child, home) > 4) reeceDaysGoHome(child, home, 0.6)
  })
}

function reeceDaysNewChildren(server) {
  let level = server.overworld()
  if (!server.persistentData.getBoolean('reeceResidents')) return
  let roster = global.REECE_ROSTER()
  let missing = REECE_CHILDREN.filter(c => !reeceDaysPeople.children[c.name])
  // nobody is missing while part of the town isn't there to look in
  if (!missing.length || roster.residents.some(home => !reeceDaysLoaded(level, home)) || REECE_PLAY.some(at => !reeceDaysLoaded(level, at))) {
    reeceChildless = 0
    return
  }
  if (++reeceChildless < 3) return
  reeceChildless = 0
  missing.forEach(c => {
    let spot = global.REECE_HOME_SPOT(server, roster.residents[c.home])
    let child = level.createEntity('minecraft:villager')
    child.mergeNbt($ReeceDaysParser.parseTag(`{PersistenceRequired:1b,Invulnerable:1b,Age:-24000,Tags:["reece_child","reece_child.${c.name}"]}`))
    child.setPosition(spot[0], spot[1], spot[2])
    child.setCustomName(Text.of(c.name))
    child.spawn()
  })
  console.info(`[reece] children +${missing.length}`)
}

global.REECE_DAYS_DEBUG = () => {
  let say = who => {
    let route = reeceRoutes[String(who.uuid)]
    return `${who.getName().getString()} ${Math.floor(who.x)} ${Math.floor(who.y)} ${Math.floor(who.z)}` +
      (route ? ` (to ${route.to}${route.climb ? ' by ladder ' + (route.up ? 'up' : 'down') + ' at' : route.leg ? '' : ': no way'} ${route.climb ? route.leg.join(' ') : ''})` : '')
  }
  let lines = Object.keys(reeceDaysPeople.children).map(name => 'child ' + say(reeceDaysPeople.children[name]))
  reeceDaysPeople.residents.forEach(who => {
    let trip = reeceTrips[String(who.uuid)]
    if (trip) lines.push(`${trip.step} ${trip.stall}: ${say(who)}`)
    else if (String(who.uuid) === reeceTeacher) lines.push('teacher ' + say(who))
    else if (reeceRoutes[String(who.uuid)]) lines.push('resident ' + say(who))
  })
  Object.keys(reeceClimbs).forEach(id => lines.push(`${reeceClimbs[id].up ? 'up' : 'down'} a ladder: ${say(reeceClimbs[id].who)}`))
  return lines
}

ServerEvents.tick(event => {
  reeceDayTicks++
  for (let id in reeceClimbs) { // someone is on a ladder
    reeceDaysClimb(event.server.overworld())
    break
  }
  if (reeceDayTicks % 5 === 0) reeceDaysRemind()
  if (reeceDayTicks % 20) return
  let server = event.server
  if (!server.persistentData.getBoolean('reeceTown')) return
  try {
    let level = server.overworld()
    if (reeceDayTicks % 200 === 0) reeceDaysRoll(level)
    if (reeceDayTicks % 1200 === 0) reeceDaysNewChildren(server)
    let time = Number(level.getDayTime())
    let hour = time % 24000
    let day = Math.floor(time / 24000)
    reeceDaysChooseTeacher(day, hour)
    reeceDaysSchool(hour)
    if (reeceDayTicks % 40) return
    let dry = !level.isRaining()
    reeceDaysMarket(server, reeceDayTicks, hour, dry)
    reeceDaysHomeward(server, hour)
    reeceDaysChildren(server, day, hour, dry)
  } catch (e) {
    if (reeceDayTicks > reeceDaysQuiet) console.error(`[reece] days failed: ${e}`)
    if (reeceDayTicks > reeceDaysQuiet) reeceDaysQuiet = reeceDayTicks + 1200 // once a minute will do
  }
})
