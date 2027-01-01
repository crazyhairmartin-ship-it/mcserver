// priority: 100
// Shared by every script that looks creatures over or has a lot to do at once, so that the server never does more than it
// has to in one tick. Measured 2026-12-31 with about 1100 creatures loaded: going through level.getEntities() in a script
// takes 1 to 3 ms (a tick has 50), asking the game for one kind 0.01 to 0.03, a small box 0.01.
//
// So, when writing a script:
//   CREATURES_OF(level, id)      the loaded creatures of one kind, as an array. Cheap: use this if the kind is known
//   level.getEntitiesWithin(box) those in a place. Cheap too
//   REECE_FOLK(level)            everyone of Reece (any tag reece_... but the livestock's reece_animal) and every quest character,
//                                whatever their kind. Looked up at most once a second, however many scripts ask; so check isAlive()
//   IN_TURN(name, job)           runs job() when it is its turn: a few each tick, 2 ms at most unless one job alone takes longer.
//                                Jobs handed in by a job come right after it, before the ones that were waiting already
//   IN_TURN_WAITING(name)        whether jobs by that name are still waiting
//
// Which Reece script does what, and when: docs/reece-scripts.md

const ROUNDS_FOLK = /reece_(?!animal)|fq_npc/
const ROUNDS_FOLK_AGE = 20 // ticks
const ROUNDS_TURN = 2000000 // ns

let $RoundsTypes = Java.loadClass('net.minecraft.core.registries.BuiltInRegistries').ENTITY_TYPE
let $RoundsUtil = Java.loadClass('net.minecraft.Util')

let roundsKinds = {} // id: the game's EntityType
let roundsFolk = { at: -1, list: [] }
let roundsJobs = []
let roundsAdded = null // while a job runs: the ones it hands in

global.CREATURES_OF = (level, id) => {
  let kind = roundsKinds[id] || (roundsKinds[id] = $RoundsTypes.get(new ResourceLocation(id)))
  let found = []
  level.getEntities(kind, e => true).forEach(e => { found.push(e) })
  return found
}

global.REECE_FOLK = level => {
  let now = level.server.tickCount
  if (roundsFolk.at < 0 || now < roundsFolk.at || now - roundsFolk.at >= ROUNDS_FOLK_AGE) {
    let list = []
    level.getEntities().forEach(e => { if (ROUNDS_FOLK.test(String(e.tags))) list.push(e) })
    roundsFolk = { at: now, list: list }
  }
  return roundsFolk.list.filter(e => !e.isRemoved())
}

global.IN_TURN = (name, job) => { (roundsAdded || roundsJobs).push({ name: name, job: job }) }
global.IN_TURN_WAITING = name => roundsJobs.some(j => j.name === name)

ServerEvents.tick(event => {
  if (!roundsJobs.length) return
  let end = $RoundsUtil.getNanos() + ROUNDS_TURN
  while (roundsJobs.length) {
    let next = roundsJobs.shift()
    roundsAdded = []
    try {
      next.job()
    } catch (e) {
      console.error(`[${next.name}] failed: ${e}`)
    }
    roundsJobs = roundsAdded.concat(roundsJobs)
    roundsAdded = null
    if ($RoundsUtil.getNanos() > end) return
  }
})
