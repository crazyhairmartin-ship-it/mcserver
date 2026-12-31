// Who lives with whom in Reece: every household has its own house, and each of them their own bed in it.
//
// Residents are known by their first name (reece_town.js hands those out). Whoever has a household here gets its name behind
// it, and once a day their bed at home, if they sleep anywhere else. Someone new, with no household, finds a bed themselves.
// Dylan, 2026-12-31: "do villagers have set homes and by extension families?"
//
// Players may redecorate: when a bed is gone, whoever slept in it takes the nearest free one in the same house, wherever that
// is put, and remembers it (reeceBedsMoved). The same for the workers, whose bed is written in their home area. With no bed
// left in the house they look for one elsewhere, and come back once there is one again. A worker's bed is the worker's: whoever
// of a family was given the same one takes the next bed that is put in that house.
//
// global.REECE_KIN('Agnes', 'Tansy') is what the first is to the second: 'couple', 'siblings', 'parent', 'grandparent',
// 'child', 'grandchild', or ''.

const REECE_HOUSEHOLDS = [ // beds in the order: parents, children
  { name: 'Thatcher', couple: ['Benedict', 'Agnes'], children: ['Tansy'], beds: [[3524, 75, -4152], [3524, 75, -4150], [3524, 75, -4148]] },
  { name: 'Harrow', couple: ['Florian', 'Cecily'], children: ['Wren'], beds: [[3421, 64, -4078], [3423, 64, -4078], [3425, 64, -4078]] },
  { name: 'Alder', couple: ['Doran', 'Sunniva'], children: ['Hazel'], beds: [[3353, 73, -4113], [3355, 73, -4113], [3357, 73, -4113]] },
  { name: 'Fenn', parent: 'Gytha', children: ['Robin', 'Tam'], beds: [[3332, 75, -4084], [3334, 75, -4084], [3336, 75, -4084]] },
  { name: 'Fenn', grandparent: 'Harding', beds: [[3332, 71, -4075]] }, // Gytha's father, next door
  { name: 'Lindley', couple: ['Leofric', 'Aldith'], beds: [[3428, 68, -4159], [3428, 68, -4157]] },
  { name: 'Barrow', couple: ['Radulf', 'Mabel'], beds: [[3445, 69, -4159], [3445, 69, -4157]] },
  { name: 'Moss', couple: ['Halden', 'Ivy'], beds: [[3511, 70, -4147], [3511, 70, -4145]] },
  { name: 'Reed', siblings: ['Ottilie', 'Quenna'], beds: [[3472, 69, -4161], [3472, 69, -4159]] },
  { name: 'Wickham', siblings: ['Wystan', 'Perkin'], beds: [[3469, 68, -4147], [3469, 68, -4145]] },
  { name: 'Marsh', parent: 'Eloise', beds: [[3435, 64, -4129]] },
]
const REECE_HOME_FAR = 130 // villagers forget a bed further than 150 blocks away; reece_days.js still walks them there
const REECE_BED_REACH = [8, 4] // how far from the old spot a moved bed can be: sideways, up or down
const REECE_MOVE_HOURS = [200, 10000]

let $ReeceHomeMemory = Java.loadClass('net.minecraft.world.entity.ai.memory.MemoryModuleType')
let $ReeceGlobalPos = Java.loadClass('net.minecraft.core.GlobalPos')

let reeceKin = {} // 'Agnes Tansy': 'parent'
let reeceBeds = {} // first name: { bed, surname }
let reeceBedsRead = false
let reeceWorkerBeds = {} // per home area: where the bed was
let reeceHomeTicks = 0
let reeceHomeQuiet = 0

function reeceKinPair(a, b, ab, ba) {
  reeceKin[a + ' ' + b] = ab
  reeceKin[b + ' ' + a] = ba
}

REECE_HOUSEHOLDS.forEach(h => {
  let grown = h.couple || h.siblings || [h.parent || h.grandparent]
  let children = h.children || []
  grown.concat(children).forEach((name, n) => { reeceBeds[name] = { bed: h.beds[n], first: h.beds[n].join(' '), surname: h.name } })
  if (h.couple) reeceKinPair(h.couple[0], h.couple[1], 'couple', 'couple')
  if (h.siblings) reeceKinPair(h.siblings[0], h.siblings[1], 'siblings', 'siblings')
  children.forEach((child, n) => {
    grown.forEach(one => reeceKinPair(one, child, 'parent', 'child'))
    children.slice(n + 1).forEach(other => reeceKinPair(child, other, 'siblings', 'siblings'))
  })
})
reeceKinPair('Harding', 'Gytha', 'parent', 'child')
reeceKinPair('Harding', 'Robin', 'grandparent', 'grandchild')
reeceKinPair('Harding', 'Tam', 'grandparent', 'grandchild')

// the family bed of this villager, or null
global.REECE_BED_OF = who => {
  let own = reeceBeds[String(who.getName().getString()).split(' ')[0]]
  return own && !own.gone ? own.bed : null
}

global.REECE_KIN = (a, b) => reeceKin[a + ' ' + b] || ''

function reeceHomeOf(who) {
  let home = who.getBrain().getMemory($ReeceHomeMemory.HOME)
  return home.isPresent() ? home.get().pos() : null
}

function reeceHomeRelease(who) {
  if (!reeceHomeOf(who)) return
  who.releasePoi($ReeceHomeMemory.HOME)
  who.getBrain().eraseMemory($ReeceHomeMemory.HOME)
}

function reeceIsBed(level, at) {
  let pos = new BlockPos(at[0], at[1], at[2])
  let state = level.getBlockState(pos)
  return state.isBed(level, pos, null) && !/part=foot/.test(String(state))
}

// A bed can stay marked as taken when whoever slept there vanished (a restart, a script): then nobody ever lies down in it again.
// True if it is free, or was made so.
let $ReeceBedBlock = Java.loadClass('net.minecraft.world.level.block.BedBlock')
global.REECE_BED_FREE = (level, at) => {
  let pos = new BlockPos(at[0], at[1], at[2])
  let state = level.getBlockState(pos)
  if (!/occupied=true/.test(String(state))) return true
  let other = pos.relative($ReeceBedBlock.getConnectedDirection(state))
  let sleeper = false
  level.getEntitiesWithin(AABB.of(at[0] - 2, at[1] - 1, at[2] - 2, at[0] + 3, at[1] + 3, at[2] + 3)).forEach(e => {
    if (!e.isLiving() || !e.getSleepingPos().isPresent()) return
    let there = e.getSleepingPos().get() // the bed beside this one is not this one
    if (there.equals(pos) || there.equals(other)) sleeper = true
  })
  if (sleeper) return false
  ;[pos, other].forEach(where => { // both halves, or the one would mark the other again
    let props = {}
    let text = String(level.getBlockState(where))
    if (!/occupied=true/.test(text)) return
    text.substring(text.indexOf('[') + 1, text.lastIndexOf(']')).split(',').forEach(part => { props[part.split('=')[0]] = part.split('=')[1] })
    props.occupied = 'false'
    let block = level.getBlock(where)
    block.set(block.id, props, 18)
  })
  return true
}

// free beds around a spot, the nearest first
function reeceBedsAround(level, at) {
  let [wide, high] = REECE_BED_REACH
  let taken = {}
  Object.keys(reeceBeds).forEach(name => { if (!reeceBeds[name].gone) taken[reeceBeds[name].bed.join(' ')] = true })
  Object.keys(reeceWorkerBeds).forEach(id => { taken[reeceWorkerBeds[id].join(' ')] = true })
  let found = []
  for (let x = at[0] - wide; x <= at[0] + wide; x++) for (let z = at[2] - wide; z <= at[2] + wide; z++) for (let y = at[1] - high; y <= at[1] + high; y++) {
    if (!taken[`${x} ${y} ${z}`] && /_bed$/.test(String(level.getBlock(x, y, z).id)) && reeceIsBed(level, [x, y, z]) && !/occupied=true/.test(String(level.getBlock(x, y, z).blockState))) found.push([x, y, z])
  }
  let far = b => Math.abs(b[0] - at[0]) + Math.abs(b[2] - at[2]) + 2 * Math.abs(b[1] - at[1])
  return found.sort((a, b) => far(a) - far(b))
}

function reeceBedsMoved(server) {
  let level = server.overworld()
  let data = server.persistentData
  if (!reeceBedsRead) { // where they were put before
    reeceBedsRead = true
    let moved = data.contains('reeceBedsMoved') ? JSON.parse(String(data.getString('reeceBedsMoved'))) : {}
    Object.keys(moved).forEach(name => { if (reeceBeds[name] && reeceBeds[name].bed.join(' ') === moved[name].from) reeceBeds[name].bed = moved[name].to })
  }
  level.getEntities().forEach(e => {
    if (String(e.type) !== 'workers:homearea' || !e.isAlive()) return
    let old = e.assignedBedPos
    let id = String(e.uuid)
    if (old != null) {
      reeceWorkerBeds[id] = [old.x, old.y, old.z]
      if (reeceIsBed(level, reeceWorkerBeds[id])) return global.REECE_BED_FREE(level, reeceWorkerBeds[id])
    }
    let bed = reeceBedsAround(level, reeceWorkerBeds[id] || [Math.floor(e.x), Math.floor(e.y), Math.floor(e.z)])[0]
    if (!bed) return
    e.assignedBedPos = new BlockPos(bed[0], bed[1], bed[2])
    reeceWorkerBeds[id] = bed
    console.info(`[reece] the bed of ${e.getResidentName()} moved to ${bed.join(' ')}`)
  })
  let workers = {}
  Object.keys(reeceWorkerBeds).forEach(id => { workers[reeceWorkerBeds[id].join(' ')] = true })
  Object.keys(reeceBeds).forEach(name => {
    let own = reeceBeds[name]
    if (!level.isLoaded(new BlockPos(own.bed[0], own.bed[1], own.bed[2]))) return
    if (reeceIsBed(level, own.bed)) global.REECE_BED_FREE(level, own.bed)
    if (reeceIsBed(level, own.bed) && !workers[own.bed.join(' ')]) {
      own.missed = 0
      own.gone = false
      return
    }
    own.missed = (own.missed || 0) + 1
    if (own.missed < 2 && !workers[own.bed.join(' ')]) return // they may still be carrying it
    own.gone = true
    let bed = reeceBedsAround(level, own.bed)[0]
    if (!bed) return
    let moved = data.contains('reeceBedsMoved') ? JSON.parse(String(data.getString('reeceBedsMoved'))) : {}
    moved[name] = { from: own.first, to: bed }
    data.putString('reeceBedsMoved', JSON.stringify(moved))
    console.info(`[reece] the bed of ${name} ${own.surname} moved from ${own.bed.join(' ')} to ${bed.join(' ')}`)
    own.bed = bed
    own.missed = 0
    own.gone = false
  })
}

function reeceHomeRound(server, moving) {
  let level = server.overworld()
  let folk = {}
  let all = []
  let villagers = []
  level.getEntities().forEach(e => {
    if (!e.isAlive() || String(e.type) !== 'minecraft:villager') return
    villagers.push(e)
    if (!e.tags.contains('reece_resident') && !e.tags.contains('reece_child') || !e.hasCustomName()) return
    let first = String(e.getName().getString()).split(' ')[0]
    all.push(e)
    if (reeceBeds[first] && !folk[first]) folk[first] = e
  })
  let same = (pos, bed) => pos != null && pos.x === bed[0] && pos.y === bed[1] && pos.z === bed[2]
  Object.keys(folk).forEach(first => {
    let who = folk[first]
    let { bed, surname } = reeceBeds[first]
    if (String(who.getName().getString()) !== first + ' ' + surname) who.setCustomName(Text.of(first + ' ' + surname))
    let near = Math.abs(who.x - bed[0]) + Math.abs(who.z - bed[2]) < REECE_HOME_FAR
    if (reeceBeds[first].gone && same(reeceHomeOf(who), bed) && !who.isSleeping()) who.getBrain().eraseMemory($ReeceHomeMemory.HOME) // a worker sleeps there
    let old = reeceHomeOf(who)
    let homeless = !old || !reeceIsBed(level, [old.x, old.y, old.z])
    if (reeceBeds[first].gone || !near || !moving && !homeless || who.isSleeping() || same(reeceHomeOf(who), bed)) return
    let pos = new BlockPos(bed[0], bed[1], bed[2])
    if (!level.isLoaded(pos) || !/_bed$/.test(String(level.getBlock(pos).id))) return
    all.filter(other => other !== who && same(reeceHomeOf(other), bed) && !other.isSleeping()).forEach(other => reeceHomeRelease(other))
    let beds = level.getPoiManager()
    let take = () => beds.take(kind => true, (kind, at) => at.x === bed[0] && at.y === bed[1] && at.z === bed[2], pos, 1)
    let got = take()
    if (!got.isPresent() && !villagers.some(other => same(reeceHomeOf(other), bed))) { // kept for someone who is long gone
      beds.release(pos)
      got = take()
    }
    if (!got.isPresent()) return console.warn(`[reece] the bed of ${first} ${surname} at ${bed.join(' ')} is someone else's`)
    reeceHomeRelease(who)
    who.getBrain().setMemory($ReeceHomeMemory.HOME, $ReeceGlobalPos.of(level.dimensionKey, pos))
    console.info(`[reece] ${first} ${surname} lives at ${bed.join(' ')}`)
  })
}

ServerEvents.tick(event => {
  if (++reeceHomeTicks % 600 !== 300) return
  if (!event.server.persistentData.getBoolean('reeceTown')) return
  try {
    reeceBedsMoved(event.server)
    let hour = Number(event.server.overworld().getDayTime()) % 24000
    reeceHomeRound(event.server, hour >= REECE_MOVE_HOURS[0] && hour < REECE_MOVE_HOURS[1])
  } catch (e) {
    if (reeceHomeTicks > reeceHomeQuiet) console.error(`[reece] families failed: ${e}`)
    if (reeceHomeTicks > reeceHomeQuiet) reeceHomeQuiet = reeceHomeTicks + 6000
  }
})
