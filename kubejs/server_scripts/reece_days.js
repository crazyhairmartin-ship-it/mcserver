// What people in Reece do all day, besides their work.
//
// Residents (ordinary villagers, tag reece_resident) go to the market now and then: they walk to a stall, stand at it for
// a moment, and carry what they bought home. Five children (tag reece_child, made and kept up here) have lessons in the
// schoolhouse in the morning with one of the residents teaching, play on the picnic lawn or by the fountain afterwards,
// and go home for the evening, or when it rains.
//
// It works by setting the place a villager wants to walk to in its own memory, so they walk, open doors and flee as they
// always do. Whoever is trading, asleep or frightened is left alone. Quest characters (fq_npc.*) are never touched.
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

let $ReeceMemory = Java.loadClass('net.minecraft.world.entity.ai.memory.MemoryModuleType')
let $ReeceWalk = Java.loadClass('net.minecraft.world.entity.ai.memory.WalkTarget')
let $ReeceLook = Java.loadClass('net.minecraft.world.entity.ai.behavior.BlockPosTracker')
let $ReeceActivity = Java.loadClass('net.minecraft.world.entity.schedule.Activity')
let $ReeceDaysParser = Java.loadClass('net.minecraft.nbt.TagParser')

let reeceDaysPeople = { residents: [], children: {} }
let reeceTrips = {} // per resident: { stall, step: 'going' | 'buying' | 'home', since }
let reeceTeacher = ''
let reeceChildless = 0
let reeceDayTicks = 0

function reeceDaysPos(at) {
  return new BlockPos(at[0], at[1], at[2])
}

function reeceDaysFar(who, at) {
  return Math.sqrt(Math.pow(who.x - at[0] - 0.5, 2) + Math.pow(who.z - at[2] - 0.5, 2)) + Math.max(0, Math.abs(who.y - at[1]) - 1.5)
}

function reeceDaysBusy(who) {
  let brain = who.getBrain()
  return who.isSleeping() || who.getTradingPlayer() != null || who.isPassenger() || who.isLeashed() ||
    brain.isActive($ReeceActivity.PANIC) || brain.isActive($ReeceActivity.HIDE) || brain.isActive($ReeceActivity.RAID)
}

function reeceDaysWalk(who, at, speed) {
  who.getBrain().setMemoryWithExpiry($ReeceMemory.WALK_TARGET, new $ReeceWalk(reeceDaysPos(at), speed, 0), 100)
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
      return
    }
    if (reeceDaysBusy(who)) return
    let stall = REECE_STALLS.filter(s => s.name === trip.stall)[0]
    if (trip.step === 'going') {
      if (reeceDaysFar(who, stall.at) > 1.6) return reeceDaysWalk(who, stall.at, 0.5)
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
    if (reeceDaysFar(who, trip.home) > 3) return reeceDaysWalk(who, trip.home, 0.5)
    reeceDaysHold(who, null)
    delete reeceTrips[id]
  })
  Object.keys(reeceTrips).forEach(id => { if (!there[id]) delete reeceTrips[id] }) // gone, or out of sight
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
      reeceDaysPeople.residents.forEach(who => { if (String(who.uuid) === reeceTeacher) reeceDaysHold(who, null) })
      reeceTeacher = ''
    }
    return
  }
  if (reeceTeacher && reeceDaysPeople.residents.some(who => String(who.uuid) === reeceTeacher && who.isAlive())) return
  let near = reeceDaysPeople.residents.filter(who => who.isAlive() && !who.isBaby() && !reeceTrips[String(who.uuid)] && reeceDaysFar(who, REECE_TEACHER.at) < REECE_MARKET_REACH)
  if (!near.length) return
  reeceTeacher = String(near.sort((a, b) => String(a.uuid) < String(b.uuid) ? -1 : 1)[day % near.length].uuid)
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
    let home = roster.residents[c.home]
    if (reeceDaysFar(child, home) > 5) reeceDaysWalk(child, home, 0.6)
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
  let say = who => `${who.getName().getString()} ${Math.floor(who.x)} ${Math.floor(who.y)} ${Math.floor(who.z)}`
  let lines = Object.keys(reeceDaysPeople.children).map(name => 'child ' + say(reeceDaysPeople.children[name]))
  reeceDaysPeople.residents.forEach(who => {
    let trip = reeceTrips[String(who.uuid)]
    if (trip) lines.push(`${trip.step} ${trip.stall}: ${say(who)}`)
    if (String(who.uuid) === reeceTeacher) lines.push('teacher ' + say(who))
  })
  return lines
}

ServerEvents.tick(event => {
  if (++reeceDayTicks % 20) return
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
    reeceDaysChildren(server, day, hour, dry)
  } catch (e) {
    if (reeceDayTicks % 1200 === 0) console.error(`[reece] days failed: ${e}`)
  }
})
