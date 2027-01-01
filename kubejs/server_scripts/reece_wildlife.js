// Wild hamsters and raccoons above ground in Reece.
//
// By themselves they hardly come: the hamster mod has a spawner of its own that only looks in caves, and up in the town the
// livestock fills the room there is for animals. So there are always a few about, near the houses. A hamster from the caves
// under the town comes up when there is room; else a new one is set down somewhere nobody is looking. New ones no longer stay
// in the caves under Reece. They are wild: a player may tame them, and then another turns up some time later.
// Whatever they would do to the town they leave alone here: chests, pockets, crops, hollowed trees.
// Dylan, 2026-12-31: "add some as family pets and around town and make sure they spawn above ground in reece", "raccoons too", "families should not have pet raccoons"
//
// global.REECE_MANNERS(animal) takes those habits from one (the families' hamsters too, reece_pets.js).
// `/kubejs custom_command reece_wildlife` writes to the server log where they are.

const REECE_WILD = {
  'adorablehamsterpets:hamster': { want: 10, not: /SnackOnCrop|SnackOnItem|RedstoneFever/, pet: /Wander|Tag|HideAndSeek|SitGoal/, caves: true },
  'raccoons:raccoon': { want: 4, not: /StealFood|Pickpocket|DenGoal|DigGoal|Stash|TrashCan|OpenDoor/ },
}
const REECE_WILD_TAG = 'reece_wild'
const REECE_WILD_GROUND = /^minecraft:(grass_block|podzol|dirt|coarse_dirt|rooted_dirt|moss_block|dirt_path)$/
const REECE_WILD_UNSEEN = 20 // no player nearer than this when one comes
const REECE_WILD_DEEP = 12 // this far under the open air is a cave, not a house
const REECE_WILD_NEW = 800 // ticks: younger than this has only just spawned

let $ReeceWildMap = Java.loadClass('net.minecraft.world.level.levelgen.Heightmap$Types')
let reeceWildTicks = 0
let reeceWildQuiet = 0
let reeceWildTaught = {} // by uuid: the number it had then (another one each time it is loaded)
let reeceWildSeen = {} // by kind: { town: [], caves: [] }

global.REECE_MANNERS = animal => {
  let kind = REECE_WILD[String(animal.type)]
  let id = String(animal.uuid)
  if (!kind || reeceWildTaught[id] === animal.getId()) return
  reeceWildTaught[id] = animal.getId()
  let pet = kind.pet != null && animal.tags.contains('reece_pet') // stays in its room; and by itself it sits down for good when its owner is no player
  animal.goalSelector.removeAllGoals(goal => kind.not.test(String(goal)) || pet && kind.pet.test(String(goal)))
}

function reeceWildIn(x, z, more) {
  let [x0, z0, x1, z1] = REECE_SEAT_AREA
  return x >= x0 - more && x <= x1 + more && z >= z0 - more && z <= z1 + more
}

function reeceWildTop(level, x, z) {
  return level.getHeight($ReeceWildMap.MOTION_BLOCKING_NO_LEAVES, x, z)
}

function reeceWildAlone(level, x, y, z) {
  return !level.getPlayers().some(p => Math.hypot(p.x - x, p.y - y, p.z - z) < REECE_WILD_UNSEEN)
}

// Open ground not far from one of the houses.
function reeceWildSpot(level) {
  let homes = global.REECE_ROSTER().residents
  for (let n = 0; n < 12; n++) {
    let home = homes[Math.floor(Math.random() * homes.length)]
    let turn = Math.random() * 6.283
    let far = 7 + Math.random() * 15
    let x = Math.floor(home[0] + Math.cos(turn) * far)
    let z = Math.floor(home[2] + Math.sin(turn) * far)
    if (!level.isLoaded(new BlockPos(x, home[1], z))) continue
    let y = reeceWildTop(level, x, z)
    if (!REECE_WILD_GROUND.test(String(level.getBlock(x, y - 1, z).id))) continue
    let spot = global.REECE_OPEN_SPOT(level, x, y, z)
    if (spot && spot[1] === y && reeceWildAlone(level, x, y, z)) return spot
  }
  return null
}

function reeceWildPut(animal, spot) {
  animal.getNavigation().stop()
  animal.setPosition(spot[0] + 0.5, spot[1], spot[2] + 0.5)
}

function reeceWildRound(level) {
  let seen = {}
  Object.keys(REECE_WILD).forEach(id => { seen[id] = { town: [], caves: [] } })
  Object.keys(REECE_WILD).forEach(id => global.CREATURES_OF(level, id).forEach(e => {
    let here = seen[id]
    if (!e.isAlive() || e.tags.contains('reece_pet') || e.isTame()) return // a player's own: as it was
    let mine = e.tags.contains(REECE_WILD_TAG)
    if (!reeceWildIn(e.x, e.z, 0)) {
      if (!mine) return
      here.town.push(e)
      if (reeceWildIn(e.x, e.z, 16) || e.isLeashed() || e.isPassenger() || e.hasCustomName() || !reeceWildAlone(level, e.x, e.y, e.z)) return
      let back = reeceWildSpot(level)
      if (back) reeceWildPut(e, back)
      return
    }
    global.REECE_MANNERS(e)
    let deep = reeceWildTop(level, Math.floor(e.x), Math.floor(e.z)) - e.y > REECE_WILD_DEEP
    ;(deep ? here.caves : here.town).push(e)
  }))
  reeceWildSeen = seen
  Object.keys(REECE_WILD).forEach(id => {
    let kind = REECE_WILD[id]
    let here = seen[id]
    let free = here.caves.filter(e => !e.isLeashed() && !e.isPassenger() && !e.hasCustomName() && reeceWildAlone(level, e.x, e.y, e.z))
    if (here.town.length >= kind.want) {
      if (kind.caves) free.forEach(e => { if (e.nbt.getLong('TotalAgeTicks') < REECE_WILD_NEW) e.discard() })
      return
    }
    let spot = reeceWildSpot(level)
    if (!spot) return
    let one = free[0]
    if (one) reeceWildPut(one, spot)
    else {
      one = level.createEntity(id)
      one.setPositionAndRotation(spot[0] + 0.5, spot[1], spot[2] + 0.5, Math.random() * 360, 0)
      one.finalizeSpawn(level, level.getCurrentDifficultyAt(one.blockPosition()), 'conversion', null, null)
      one.spawn()
    }
    one.addTag(REECE_WILD_TAG)
    global.REECE_MANNERS(one)
    here.town.push(one)
    console.info(`[reece] a ${id.split(':')[1]} ${free[0] ? 'came up from the caves' : 'turned up'} at ${spot.join(' ')}`)
  })
}

ServerEvents.customCommand('reece_wildlife', event => {
  Object.keys(reeceWildSeen).forEach(id => {
    let here = reeceWildSeen[id]
    console.info(`[reece] ${id.split(':')[1]}: ${here.town.length} in town (${here.town.map(e => `${Math.floor(e.x)} ${Math.floor(e.y)} ${Math.floor(e.z)}`).join(', ')}), ${here.caves.length} in the caves below`)
  })
})

ServerEvents.tick(event => {
  if (++reeceWildTicks % 200 !== 113) return
  let server = event.server
  if (!server.persistentData.getBoolean('reeceTown')) return
  try {
    let level = server.overworld()
    // None are missing while part of the town isn't loaded.
    if (global.REECE_ROSTER().residents.some(home => !level.isLoaded(new BlockPos(home[0], home[1], home[2])))) return
    reeceWildRound(level)
  } catch (e) {
    if (reeceWildTicks > reeceWildQuiet) {
      console.error(`[reece] wildlife failed: ${e}`)
      reeceWildQuiet = reeceWildTicks + 1200
    }
  }
})
