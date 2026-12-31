// Who lives with whom in Reece: every household has its own house, and each of them their own bed in it.
//
// Residents are known by their first name (reece_town.js hands those out). Whoever has a household here gets its name behind
// it, and once a day their bed at home, if they sleep anywhere else. Someone new, with no household, finds a bed themselves.
// Dylan, 2026-12-31: "do villagers have set homes and by extension families?"
//
// global.REECE_KIN('Agnes', 'Tansy') is what the first is to the second: 'couple', 'siblings', 'parent', 'grandparent',
// 'child', 'grandchild', or ''.

const REECE_HOUSEHOLDS = [ // beds in the order: parents, children
  { name: 'Thatcher', couple: ['Benedict', 'Agnes'], children: ['Tansy'], beds: [[3524, 75, -4152], [3524, 75, -4150], [3524, 75, -4148]] },
  { name: 'Harrow', couple: ['Florian', 'Cecily'], children: ['Wren'], beds: [[3421, 64, -4078], [3423, 64, -4078], [3425, 64, -4078]] },
  { name: 'Alder', couple: ['Dorian', 'Saffron'], children: ['Hazel'], beds: [[3353, 73, -4113], [3355, 73, -4113], [3357, 73, -4113]] },
  { name: 'Fenn', parent: 'Greta', children: ['Robin', 'Teddy'], beds: [[3332, 75, -4084], [3334, 75, -4084], [3336, 75, -4084]] },
  { name: 'Fenn', grandparent: 'Horace', beds: [[3332, 71, -4075]] }, // Greta's father, next door
  { name: 'Lindley', couple: ['Leopold', 'Katrin'], beds: [[3428, 68, -4159], [3428, 68, -4157]] },
  { name: 'Barrow', couple: ['Rupert', 'Mabel'], beds: [[3445, 69, -4159], [3445, 69, -4157]] },
  { name: 'Moss', couple: ['Jasper', 'Ivy'], beds: [[3511, 70, -4147], [3511, 70, -4145]] },
  { name: 'Reed', siblings: ['Ottilie', 'Quilla'], beds: [[3472, 69, -4161], [3472, 69, -4159]] },
  { name: 'Wickham', siblings: ['Nigel', 'Percy'], beds: [[3469, 68, -4147], [3469, 68, -4145]] },
  { name: 'Marsh', parent: 'Eloise', beds: [[3435, 64, -4129]] },
]
const REECE_HOME_FAR = 130 // villagers forget a bed further than 150 blocks away; reece_days.js still walks them there
const REECE_MOVE_HOURS = [200, 10000]

let $ReeceHomeMemory = Java.loadClass('net.minecraft.world.entity.ai.memory.MemoryModuleType')
let $ReeceGlobalPos = Java.loadClass('net.minecraft.core.GlobalPos')

let reeceKin = {} // 'Agnes Tansy': 'parent'
let reeceBeds = {} // first name: { bed, surname }
let reeceHomeTicks = 0
let reeceHomeQuiet = 0

function reeceKinPair(a, b, ab, ba) {
  reeceKin[a + ' ' + b] = ab
  reeceKin[b + ' ' + a] = ba
}

REECE_HOUSEHOLDS.forEach(h => {
  let grown = h.couple || h.siblings || [h.parent || h.grandparent]
  let children = h.children || []
  grown.concat(children).forEach((name, n) => { reeceBeds[name] = { bed: h.beds[n], surname: h.name } })
  if (h.couple) reeceKinPair(h.couple[0], h.couple[1], 'couple', 'couple')
  if (h.siblings) reeceKinPair(h.siblings[0], h.siblings[1], 'siblings', 'siblings')
  children.forEach((child, n) => {
    grown.forEach(one => reeceKinPair(one, child, 'parent', 'child'))
    children.slice(n + 1).forEach(other => reeceKinPair(child, other, 'siblings', 'siblings'))
  })
})
reeceKinPair('Horace', 'Greta', 'parent', 'child')
reeceKinPair('Horace', 'Robin', 'grandparent', 'grandchild')
reeceKinPair('Horace', 'Teddy', 'grandparent', 'grandchild')

// the family bed of this villager, or null
global.REECE_BED_OF = who => {
  let own = reeceBeds[String(who.getName().getString()).split(' ')[0]]
  return own ? own.bed : null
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
    if (!near || !moving && reeceHomeOf(who) || who.isSleeping() || same(reeceHomeOf(who), bed)) return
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
    let hour = Number(event.server.overworld().getDayTime()) % 24000
    reeceHomeRound(event.server, hour >= REECE_MOVE_HOURS[0] && hour < REECE_MOVE_HOURS[1])
  } catch (e) {
    if (reeceHomeTicks > reeceHomeQuiet) console.error(`[reece] families failed: ${e}`)
    if (reeceHomeTicks > reeceHomeQuiet) reeceHomeQuiet = reeceHomeTicks + 6000
  }
})
