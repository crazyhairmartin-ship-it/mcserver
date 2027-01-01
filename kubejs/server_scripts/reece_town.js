// Reece's outskirts: building them once, moving quest characters to the places made for them, stocking the pens, posting
// guards, and helping anyone of the crew who is stuck. The blocks are in the functions fotf:reece/build_<n> and crops_<n>
// (tools/reece/town.py), run one at a time with their ground loaded.
//
// Globals:
//   REECE_BUILD(server, then)   builds what isn't built yet, then calls then()
//   REECE_POPULATE(server)      pen animals, guards and residents, and the characters' places (safe to call again)
//   REECE_UPKEEP(server)        one round of looking after pens, guards and everyone's names (reece_safety.js calls it every minute)
//
// server.persistentData: reeceTown (built), reeceTownPart (how many steps are done, so a restart half way carries on).

const REECE_PEN_START = 4 // animals a new pen gets, or two under its roster number
const REECE_PEN_OVER = 3 // herders cull a pen, but breeding can outrun them: this many over its number and the rest go
const REECE_CROWD = 3 // this many of a kind within two blocks of each other spread out
const REECE_GUARD_REACH = 40 // a guard further than this from their tower is put back
const REECE_PEN_LOW = 2 // fewer grown ones than this can't breed: bring in more at once
const REECE_EMPTY_ROUNDS = 3 // rounds without a resident before a newcomer moves in
const REECE_PEN_THIN = 0.6 // a herd smaller than this share of its number gets one more each round

let $ReeceTownUUID = Java.loadClass('java.util.UUID')
let $ReeceTownPathTypes = Java.loadClass('net.minecraft.world.level.pathfinder.BlockPathTypes')
let $ReeceTownParser = Java.loadClass('net.minecraft.nbt.TagParser')

global.REECE_BUILD = (server, then) => {
  let data = server.persistentData
  if (data.getBoolean('reeceTown')) return then()
  let build = global.REECE_ROSTER().build
  let level = server.overworld()
  let steps = []
  build.parts.forEach(part => steps.push({ run: `reece/build_${part.n}`, load: part.load }))
  // a second round: crops need light, which has only settled once the ground is cleared
  build.parts.filter(part => part.crops).forEach(part => steps.push({ run: `reece/crops_${part.n}`, load: part.load }))
  build.things.forEach(thing => steps.push(thing)) // boats and minecarts

  let drops = level.gameRules.getBoolean(Java.loadClass('net.minecraft.world.level.GameRules').RULE_DOBLOCKDROPS)
  let finish = () => {
    server.runCommandSilent(`gamerule doTileDrops ${drops}`)
    data.putBoolean('reeceTown', true)
    console.info('[reece] town built')
    then()
  }
  let step = n => {
    if (n >= steps.length) return finish()
    let { run, load } = steps[n]
    let [[x1, z1], [x2, z2]] = load
    let ground = `${x1} ${z1} ${x2} ${z2}`
    server.runCommandSilent(`forceload add ${ground}`)
    let wait = tries => {
      let there = true
      for (let cx = x1 >> 4; cx <= x2 >> 4; cx++) {
        for (let cz = z1 >> 4; cz <= z2 >> 4; cz++) if (!level.hasChunk(cx, cz)) there = false
      }
      if (!there && tries > 0) return server.scheduleInTicks(20, () => wait(tries - 1))
      if (!there) {
        server.runCommandSilent(`forceload remove ${ground}`)
        server.runCommandSilent(`gamerule doTileDrops ${drops}`)
        return console.error(`[reece] building stopped at ${run}: its ground never loaded. /reece setup carries on from there.`)
      }
      server.scheduleInTicks(60, () => { // time for light and neighbours
        server.runCommandSilent(`function fotf:${run}`)
        console.info(`[reece] built ${run} (${n + 1} of ${steps.length})`)
        data.putInt('reeceTownPart', n + 1)
        server.runCommandSilent(`forceload remove ${ground}`)
        server.scheduleInTicks(5, () => step(n + 1))
      })
    }
    wait(60)
  }
  server.runCommandSilent('gamerule doTileDrops false')
  step(data.getInt('reeceTownPart'))
}

// ---- who lives there ----

function reeceTownFlat(entity, x, z) {
  return Math.sqrt(Math.pow(entity.x - x, 2) + Math.pow(entity.z - z, 2))
}

function reeceTownQuest(entity) {
  let quest = false
  entity.tags.forEach(tag => { if (String(tag).startsWith('fq_npc.')) quest = true })
  return quest
}

function reeceTownSpawn(server, type, spot, nbt) {
  let entity = server.overworld().createEntity(type)
  entity.mergeNbt($ReeceTownParser.parseTag(nbt))
  entity.setPosition(spot[0] + 0.5, spot[1], spot[2] + 0.5)
  entity.spawn()
}

function reecePens(roster) {
  let pens = []
  roster.workers.forEach(w => global.REECE_WORK_AREAS(w).forEach(area => {
    if (area.type === 'workers:animalpenarea') pens.push(area)
  }))
  return pens
}

// the pens follow the land, so each has rows of [z, from x, to x]
function reeceInPen(pen, e) {
  let x = Math.floor(e.x)
  let z = Math.floor(e.z)
  return pen.rows.some(row => row[0] === z && x >= row[1] && x <= row[2])
}

global.REECE_PENS = () => reecePens(global.REECE_ROSTER())

// animals of its kind inside a pen
function reecePenned(server, pen) {
  return global.CREATURES_OF(server.overworld(), pen.entity).filter(e => e.isAlive() && reeceInPen(pen, e))
}

function reeceStockPen(server, pen, upTo) {
  let missing = upTo - reecePenned(server, pen).filter(e => !e.isBaby()).length // only grown ones can breed
  for (let n = 0; n < missing; n++) {
    reeceTownSpawn(server, pen.entity, pen.spots[n % pen.spots.length], '{PersistenceRequired:1b,Tags:["reece_animal"]}')
  }
  return Math.max(missing, 0)
}

global.REECE_POPULATE = server => {
  let roster = global.REECE_ROSTER()
  // Only their place changes; they stay who and what they are.
  Object.keys(roster.npc_moves).forEach(who => {
    let { pos, yaw } = roster.npc_moves[who]
    server.runCommandSilent(`tp @e[tag=fq_npc.${who},limit=1] ${pos.join(' ')} ${yaw} 0`)
  })

  let brought = 0
  reecePens(roster).forEach(pen => { brought += reeceStockPen(server, pen, Math.max(REECE_PEN_START, (pen.most || 0) - 2)) })
  if (brought) console.info(`[reece] animals +${brought}`)
  reeceGuards(server, roster)

  // ordinary villagers for the houses nobody of the crew lives in: they find their own work at the shops
  if (server.persistentData.getBoolean('reeceResidents')) return
  roster.residents.forEach(home => {
    let spot = global.REECE_HOME_SPOT(server, home)
    reeceTownSpawn(server, 'minecraft:villager', [Math.floor(spot[0]), spot[1], Math.floor(spot[2])], '{PersistenceRequired:1b,Tags:["reece_resident"]}')
  })
  server.persistentData.putBoolean('reeceResidents', true)
  console.info(`[reece] residents +${roster.residents.length}`)
}

// ---- upkeep ----

// Residents can die in the night like any villager. One who is gone for a few rounds is followed by a newcomer.
let reeceEmptyHouse = 0
function reeceNewcomer(server, roster) {
  let level = server.overworld()
  if (!server.persistentData.getBoolean('reeceResidents')) return
  if (roster.residents.some(home => !level.isLoaded(new BlockPos(home[0], home[1], home[2])))) return
  let here = 0
  global.REECE_FOLK(level).forEach(e => { if (e.isAlive() && e.tags.contains('reece_resident')) here++ })
  if (here >= roster.residents.length) {
    reeceEmptyHouse = 0
    return
  }
  if (++reeceEmptyHouse < REECE_EMPTY_ROUNDS) return
  reeceEmptyHouse = 0
  let spot = global.REECE_HOME_SPOT(server, roster.residents[Math.floor(Math.random() * roster.residents.length)])
  reeceTownSpawn(server, 'minecraft:villager', [Math.floor(spot[0]), spot[1], Math.floor(spot[2])], '{PersistenceRequired:1b,Tags:["reece_resident"]}')
  console.info(`[reece] newcomer, residents ${here + 1}`)
}

// One guard for each tower. They walk between it and the streets near it, a new leg every minute, and go after monsters
// by themselves (Guard Villagers); a tower without one gets a new one.
let reeceBeat = 0
function reeceGuards(server, roster) {
  let level = server.overworld()
  let there = {}
  global.REECE_FOLK(level).forEach(e => {
    if (!e.isAlive() || !e.tags.contains('reece_guard') || reeceTownQuest(e)) return
    e.setPathfindingMalus($ReeceTownPathTypes.TRAPDOOR, -1) // see reece_days.js: or they walk into the wells
    e.tags.forEach(tag => { if (String(tag).startsWith('reece_guard.')) there[String(tag)] = e })
  })
  reeceBeat++
  let posted = 0
  roster.guards.forEach((entry, n) => {
    let [x, y, z] = entry.post
    if (!level.isLoaded(new BlockPos(x, y, z))) return
    let guard = there[`reece_guard.${n}`]
    if (!guard) {
      guard = level.createEntity('guardvillagers:guard')
      guard.setPosition(x + 0.5, y, z + 0.5)
      guard.mergeNbt($ReeceTownParser.parseTag('{PersistenceRequired:1b,Tags:["reece_guard","reece_guard.' + n + '"],' +
        'HandItems:[{id:"minecraft:iron_sword",Count:1b},{id:"minecraft:shield",Count:1b}],' +
        'ArmorItems:[{id:"minecraft:iron_boots",Count:1b},{id:"minecraft:iron_leggings",Count:1b},{id:"minecraft:iron_chestplate",Count:1b},{}]}'))
      guard.setCustomName(Text.of(entry.name))
      guard.setHealth(guard.getMaxHealth())
      guard.spawn()
      posted++
    } else if (reeceTownFlat(guard, x + 0.5, z + 0.5) > REECE_GUARD_REACH && !guard.getTarget()) guard.teleportTo(x + 0.5, y, z + 0.5)
    let stops = [entry.post].concat(entry.beat)
    let [a, b, c] = stops[(reeceBeat + n) % stops.length]
    guard.setPatrolPos(new BlockPos(a, b, c))
    guard.setPatrolling(true)
  })
  if (posted) console.info(`[reece] guards +${posted}`)
}

// Animals that bunch up push each other over the fence. Those in a crowd walk off to the emptiest spot of the pen.
function reeceSpread(server, pen) {
  let herd = reecePenned(server, pen)
  let near = (x, z, reach) => herd.filter(e => reeceTownFlat(e, x, z) < reach).length
  let walked = 0
  herd.forEach((e, n) => {
    if (n % 2 || near(e.x, e.z, 2) < REECE_CROWD || e.isLeashed()) return
    let spots = pen.spots.slice().sort((a, b) => near(a[0], a[2], 5) - near(b[0], b[2], 5))
    let [x, y, z] = spots[walked++ % Math.min(2, spots.length)]
    e.getNavigation().moveTo(x + 0.5, y, z + 0.5, 1)
  })
}

// Pen animals that got out go back into the nearest pen of their kind. Only the ones brought here, and never a named or
// leashed one.
function reeceStrays(server, pens) {
  let back = 0
  let kinds = {}
  pens.forEach(pen => { (kinds[pen.entity] || (kinds[pen.entity] = [])).push(pen) })
  Object.keys(kinds).forEach(kind => global.CREATURES_OF(server.overworld(), kind).forEach(e => {
    if (!e.isAlive() || !e.tags.contains('reece_animal') || e.hasCustomName() || e.isLeashed() || e.isPassenger()) return
    let own = kinds[kind].slice()
    if (own.some(pen => reeceInPen(pen, e))) return
    let far = pen => Math.pow(pen.pos[0] - e.x, 2) + Math.pow(pen.pos[2] - e.z, 2)
    let [x, y, z] = own.sort((a, b) => far(a) - far(b))[0].spots[back % 3]
    e.teleportTo(x + 0.5, y, z + 0.5)
    back++
  }))
  if (back) console.info(`[reece] strays back ${back}`)
}

// ---- every second: gates, fishermen, anyone stuck ----

// Herders leave gates open behind them. Shut any that nobody stands by.
function reeceGates(server, roster) {
  let level = server.overworld()
  reecePens(roster).forEach(pen => {
    let [x, y, z] = pen.gate
    if (!level.isLoaded(new BlockPos(x, y, z))) return
    let gate = level.getBlock(x, y, z)
    if (String(gate.properties.get('open')) !== 'true') return
    let by = level.getEntitiesWithin(AABB.of(x - 1, y - 1, z - 1, x + 2, y + 2, z + 2)).filter(e => e.isLiving())
    if (by.length) return
    gate.set(gate.id, { facing: String(gate.properties.get('facing')), in_wall: 'false', open: 'false', powered: 'false' })
  })
}

// The mod lets a fisherman cast from anywhere within 20 blocks; walk them on to their place at the edge of the landing.
function reeceFishers(server, roster) {
  let uuids = server.persistentData.getCompound('reece').getCompound('uuid')
  roster.workers.filter(w => w.spot).forEach(entry => {
    if (!uuids.contains(entry.id)) return
    let fisher = server.overworld().getEntity($ReeceTownUUID.fromString(uuids.getString(entry.id)))
    if (!fisher || !fisher.isAlive() || fisher.getFollowState() !== 6 || fisher.needsToSleep() || fisher.needsToGetToChest()) return
    let [x, y, z] = entry.spot
    let away = Math.sqrt(Math.pow(fisher.x - x - 0.5, 2) + Math.pow(fisher.z - z - 0.5, 2))
    if (away > 1 && away < 32) fisher.getNavigation().moveTo(x + 0.5, y, z + 0.5, 0.8)
  })
}

// Someone who wants to be elsewhere but hasn't moved for a while is helped on: two steps further along their path (caught on
// a small tree, a fence corner), or, where there is no path at all (fallen into the well, up on a hedge), to a spot by
// the place they were heading for.
const REECE_PATIENCE = 6 // seconds
let reeceStuck = {}
let reeceFreed = {}

// the steps to every spot around one, nearest first
let reeceAround = []
for (let i = -3; i <= 3; i++) for (let k = -3; k <= 3; k++) for (let j = 3; j >= -12; j--) reeceAround.push([i, j, k, Math.abs(i) + Math.abs(k) + Math.abs(j)])
reeceAround.sort((a, b) => a[3] - b[3])

// the nearest place to stand by [x, y, z]
function reeceFooting(level, x, y, z) {
  let clear = pos => {
    let state = level.getBlockState(pos)
    return state.getFluidState().isEmpty() && state.getCollisionShape(level, pos).isEmpty()
  }
  for (let n = 0; n < reeceAround.length; n++) {
    let [i, j, k, cost] = reeceAround[n]
    let floor = new BlockPos(x + i, y + j - 1, z + k)
    if (!level.getBlockState(floor).isFaceSturdy(level, floor, 'up') || /leaves|log|fence|wall/.test(String(level.getBlock(floor).id))) continue
    if (clear(floor.above()) && clear(floor.above().above())) return { x: x + i, y: y + j, z: z + k, cost: cost }
  }
  return null
}

// Whoever is in a well is lifted out beside it. The bucket hangs so low over the water that they can't climb out.
const REECE_WELLS = [ // the north-west corner, the y of the ground around it, and the way out
  { box: [3280, 69, -4118], out: [3285, -4116] }, { box: [3359, 74, -4211], out: [3361, -4206] },
  { box: [3433, 64, -4148], out: [3438, -4146] }, { box: [3503, 67, -4129], out: [3505, -4124] }, { box: [3411, 62, -4075], out: [3413, -4070] },
]
const REECE_FOLK = ['reece_worker', 'reece_resident', 'reece_child', 'reece_guard', 'reece_beggar']
function reeceWells(server) {
  let level = server.overworld()
  REECE_WELLS.forEach(well => {
    let [x, y, z] = well.box
    if (!level.isLoaded(new BlockPos(x, y, z))) return
    level.getEntitiesWithin(AABB.of(x, y - 3, z, x + 5, y + 2, z + 5)).forEach(e => {
      if (!e.isInWater() || !REECE_FOLK.some(tag => e.tags.contains(tag))) return
      let to = reeceFooting(level, well.out[0], y + 1, well.out[1])
      if (!to) return
      e.getNavigation().stop()
      e.teleportTo(to.x + 0.5, to.y, to.z + 0.5)
      console.info(`[reece] ${e.getName().getString()} out of the well at ${x} ${z}, to ${to.x} ${to.y} ${to.z}`)
    })
  })
}

// Those with several fields or pens pick the next one from whatever of their trade lies within 64 blocks of them, a
// neighbour's as well as their own. Back from a far store that can be none at all, and they would stand there until
// bedtime: walk them towards the nearest of their own.
const REECE_SIGHT = 60
function reeceBackToWork(entry, worker, roster) {
  if (!entry.extra_areas || !worker.getNavigation().isDone() || worker.needsToSleep() || worker.needsToGetToChest()) return
  let off = area => Math.max(Math.abs(area.pos[0] - worker.x), Math.abs(area.pos[2] - worker.z))
  let nearest = [entry.area].concat(entry.extra_areas).sort((a, b) => off(a) - off(b))[0]
  if (off(nearest) <= REECE_SIGHT) return
  if (roster.workers.some(other => other.area && [other.area].concat(other.extra_areas || []).some(area => area.type === entry.area.type && off(area) <= REECE_SIGHT))) return
  let [x, y, z] = nearest.gate || nearest.pos
  worker.getNavigation().moveTo(x + 0.5, y, z + 0.5, 0.8)
  if (!reeceStuck[entry.id] || !reeceStuck[entry.id][2]) console.info(`[reece] ${entry.id} back to work`)
}

// Animals crowd round a herder who holds their food. The one meant to be fed can end up behind the others, a hand's breadth
// out of reach (2.4 blocks), and then the herder and the whole herd stand there for good: the herder has stopped and waits
// for it, they have arrived and wait for the food. So elbow through towards it, and if that won't do, on to the next one.
const REECE_ELBOW = 5 // seconds without getting at the same animal
let reeceHerding = {} // id: [the animal, seconds standing there, x, z]
function reeceHerdUnstick(level, id, worker) {
  let goal = null
  worker.goalSelector.getRunningGoals().forEach(running => {
    if (String(running.getGoal().getClass().getSimpleName()) === 'AnimalFarmerWorkGoal') goal = running.getGoal()
  })
  let animal = goal && /^(BREED|SPECIAL_TASK|SLAUGHTER)$/.test(String(goal.state)) ? goal.animal : null
  if (!animal) {
    delete reeceHerding[id]
    return
  }
  let before = reeceHerding[id]
  if (!before || before[0] !== String(animal.uuid) || Math.abs(worker.x - before[2]) + Math.abs(worker.z - before[3]) > 0.7) {
    reeceHerding[id] = [String(animal.uuid), 0, worker.x, worker.z]
    return
  }
  if (++before[1] < REECE_ELBOW) return
  let [dx, dz] = [animal.x - worker.x, animal.z - worker.z]
  let off = Math.sqrt(dx * dx + dz * dz)
  if (before[1] < REECE_ELBOW + 3 && off < 5) {
    let step = Math.min(1, off - 1.8) / off
    let rise = step <= 0 ? null : [0, 0.5, 1, -0.5, -1].filter(up => level.noCollision(worker, worker.getBoundingBox().move(dx * step, up, dz * step)))[0]
    if (rise != null) worker.teleportTo(worker.x + dx * step, worker.y + rise, worker.z + dz * step)
    before[2] = worker.x
    before[3] = worker.z
    return
  }
  goal.animal = null
  delete reeceHerding[id]
  console.info(`[reece] ${id} couldn't get at a ${animal.type}, on to the next`)
}

function reeceUnstick(server, roster) {
  let level = server.overworld()
  let uuids = server.persistentData.getCompound('reece').getCompound('uuid')
  roster.workers.forEach(entry => {
    if (!uuids.contains(entry.id) || entry.trades || entry.spot || entry.entity === 'workers:storekeeper') return
    let worker = level.getEntity($ReeceTownUUID.fromString(uuids.getString(entry.id)))
    if (!worker || !worker.isAlive()) return
    if (worker.isPassenger()) { // an empty boat takes along whoever brushes against it
      worker.stopRiding()
      console.info(`[reece] ${entry.id} out of a vehicle`)
    }
    if (entry.entity === 'workers:animal_farmer') reeceHerdUnstick(level, entry.id, worker)
    reeceBackToWork(entry, worker, roster)
    let last = reeceStuck[entry.id]
    if (!last || Math.abs(worker.x - last[0]) + Math.abs(worker.z - last[1]) > 0.7) {
      reeceStuck[entry.id] = [worker.x, worker.z, 0]
      return
    }
    // goals keep starting their path afresh, so a second without one doesn't clear the count: only getting somewhere does
    let way = worker.getNavigation().getPath()
    if (!way) return
    let left = way.getNodeCount() - way.getNextNodeIndex()
    let to = way.getTarget()
    let going = left > 2 && !worker.getNavigation().isDone()
    // miners and woodcutters work standing still, on blocks up to ten away
    let far = Math.sqrt(Math.pow(to.x + 0.5 - worker.x, 2) + Math.pow(to.y + 0.5 - worker.y, 2) + Math.pow(to.z + 0.5 - worker.z, 2))
    let working = (entry.rooms || entry.entity === 'workers:lumberjack') && !worker.isInWater() && !worker.needsToGetToChest()
    let cut = left <= 2 && !way.canReach() && far > (working ? 10.5 : 4)
    if (!going && !cut || ++last[2] < REECE_PATIENCE) return
    delete reeceStuck[entry.id]
    let on = null
    if (cut && working && entry.rooms) {
      // the block a miner picked can't be got at yet: have them look over the room again, nearest first
      let looked = false
      worker.goalSelector.getRunningGoals().forEach(running => {
        let goal = running.getGoal()
        if (String(goal.getClass().getSimpleName()) !== 'MinerWorkGoal' || String(goal.state) !== 'MINING' || !goal.stackToBreak) return
        goal.stackToBreak.clear()
        goal.blockPos = null
        looked = true
      })
      if (looked) return
    }
    if (going) {
      // caught again close by: further along this time
      let before = reeceFreed[entry.id]
      let again = before && Math.abs(before.x - worker.x) + Math.abs(before.z - worker.z) < 5 ? before.again + 1 : 0
      on = way.getNodePos(Math.min(way.getNextNodeIndex() + 2 + again * 3, way.getNodeCount() - 1))
      reeceFreed[entry.id] = { x: on.x, z: on.z, again: again }
    } else on = reeceFooting(level, to.x, to.y, to.z)
    if (!on) return
    worker.teleportTo(on.x + 0.5, on.y, on.z + 0.5)
    console.info(`[reece] freed ${entry.id} at ${on.x} ${on.y} ${on.z}${cut ? ' (no way there)' : ''}`)
  })
}

// The same for the guards, who are on a beat: caught on something (Ludolf on the ropes of the playground's tree, 2027-01-01) they are
// set three steps further on; standing about for long away from where they should be, they are put there, if nobody is near to see it.
const REECE_GUARD_IDLE = 50 // seconds
let reeceGuardStuck = {} // tag: [x, z, seconds there]
let reeceGuardHelped = {} // tag: { x, z, times } helped on hereabouts
function reeceGuardsUnstick(server) {
  let level = server.overworld()
  global.REECE_FOLK(level).forEach(e => {
    if (!e.isAlive() || !e.tags.contains('reece_guard') || reeceTownQuest(e)) return
    let id = null
    e.tags.forEach(tag => { if (String(tag).startsWith('reece_guard.')) id = String(tag) })
    let last = reeceGuardStuck[id]
    if (!last || e.getTarget() || e.isPassenger() || Math.abs(e.x - last[0]) + Math.abs(e.z - last[1]) > 0.7) {
      reeceGuardStuck[id] = [e.x, e.z, 0]
      return
    }
    last[2]++
    let on = null
    let way = e.getNavigation().getPath()
    let helped = reeceGuardHelped[id]
    if (!helped || reeceTownFlat(e, helped.x, helped.z) > 6) helped = reeceGuardHelped[id] = { x: e.x, z: e.z, times: 0 }
    if (helped.times < 3 && way && !e.getNavigation().isDone() && way.getNodeCount() - way.getNextNodeIndex() > 2) {
      if (last[2] >= REECE_PATIENCE) on = way.getNodePos(Math.min(way.getNextNodeIndex() + 3, way.getNodeCount() - 1))
    } else if (last[2] >= REECE_GUARD_IDLE) {
      let to = e.getPatrolPos()
      if (to && reeceTownFlat(e, to.x + 0.5, to.z + 0.5) > 5 && !level.getPlayers().some(p => Math.hypot(p.x - e.x, p.z - e.z) < 24 || Math.hypot(p.x - to.x, p.z - to.z) < 24)) on = reeceFooting(level, to.x, to.y, to.z)
      last[2] = 0
    }
    if (!on) return
    helped.times++
    delete reeceGuardStuck[id]
    e.teleportTo(on.x + 0.5, on.y, on.z + 0.5)
    console.info(`[reece] freed ${e.getName().getString()} at ${Math.floor(last[0])} ${Math.floor(last[1])}, now ${on.x} ${on.y} ${on.z}`)
  })
}

let reeceTownTicks = 0
ServerEvents.tick(event => {
  if (++reeceTownTicks % 20) return
  if (!event.server.persistentData.getBoolean('reeceTown')) return
  try {
    let roster = global.REECE_ROSTER()
    reeceGates(event.server, roster)
    reeceFishers(event.server, roster)
    reeceUnstick(event.server, roster)
    reeceGuardsUnstick(event.server)
    reeceWells(event.server)
  } catch (e) {
    if (reeceTownTicks % 1200 === 0) console.error(`[reece] town tick failed: ${e}`)
  }
})

// everyone in town has a name; residents get theirs in order of arrival
function reeceNames(server, roster) {
  let names = {}
  roster.workers.forEach(w => { names[`reece.${w.id}`] = w.name })
  let taken = {}
  let nameless = []
  global.REECE_FOLK(server.overworld()).forEach(e => {
    if (!e.isAlive() || !e.isLiving()) return
    if (e.tags.contains('reece_worker')) {
      e.tags.forEach(tag => {
        let name = names[String(tag)]
        if (name && e.getName().getString() !== name) e.setCustomName(Text.of(name))
      })
    } else if (e.tags.contains('reece_resident')) {
      if (e.hasCustomName()) taken[String(e.getName().getString()).split(' ')[0]] = true // families have a surname too
      else nameless.push(e)
    }
  })
  let free = roster.resident_names.filter(name => !taken[name])
  nameless.forEach((e, n) => { if (n < free.length) e.setCustomName(Text.of(free[n])) })
}

global.REECE_UPKEEP = server => {
  let roster = global.REECE_ROSTER()
  let turn = job => global.IN_TURN('reece', job) // creature_rounds.js: one thing at a time
  turn(() => reeceNames(server, roster))
  let brought = 0
  turn(() => reeceStrays(server, reecePens(roster)))
  reecePens(roster).forEach(pen => turn(() => {
    // young born in a pen belong to it, and are fetched back like the rest
    reecePenned(server, pen).forEach(e => { if (e.isBaby() && !e.tags.contains('reece_animal')) e.addTag('reece_animal') })
    // only the town's own, never a named or leashed one
    let own = reecePenned(server, pen).filter(e => e.tags.contains('reece_animal') && !e.hasCustomName() && !e.isLeashed())
    let over = own.length - (pen.most || REECE_PEN_START) - REECE_PEN_OVER
    if (over > 0) {
      own.sort((a, b) => Number(a.isBaby()) - Number(b.isBaby())).slice(-over).forEach(e => e.discard())
      console.info(`[reece] ${pen.entity} ${over} too many`)
    }
    // a poultry herder also throws eggs, and out of those come plain chickens, whatever the pen is for
    if (pen.animal === 'chicken' && pen.entity !== 'minecraft:chicken') {
      let hatched = reecePenned(server, { entity: 'minecraft:chicken', rows: pen.rows }).filter(e => !e.hasCustomName() && !e.isLeashed())
      hatched.forEach(e => e.discard())
      if (hatched.length) console.info(`[reece] ${hatched.length} hatched chickens out of the ${pen.entity} pen`)
    }
    brought += reeceStockPen(server, pen, REECE_PEN_LOW)
    let herd = reecePenned(server, pen)
    if (herd.length < Math.ceil((pen.most || REECE_PEN_START) * REECE_PEN_THIN)) brought += reeceStockPen(server, pen, herd.filter(e => !e.isBaby()).length + 1)
    turn(() => reeceSpread(server, pen))
  }))
  turn(() => reeceGuards(server, roster))
  turn(() => {
    reeceNewcomer(server, roster)
    if (brought) console.info(`[reece] animals +${brought}`)
  })
}

function reeceOverTown(level, x, z, ground) {
  return String(level.dimension) === 'minecraft:overworld' && (ground || global.REECE_GROUND()).some(([low, high]) =>
    x >= low[0] - 16 && x <= high[0] + 17 && z >= low[1] - 16 && z <= high[1] + 17)
}

// Villager Recruits gives every villager the wish to become a noble when seven live close together and there is no noble about.
// Reece has its noble, in the lodge (tag reece_noble); its own people stay who they are, and one who turned anyway goes: their
// house gets a newcomer by the same name. Nobles somebody hired are left alone, and so are those of other villages.
let reeceNobleTicks = 0
ServerEvents.tick(event => {
  if (++reeceNobleTicks % 100 !== 37 || !event.server.persistentData.getBoolean('reeceTown')) return
  let level = event.server.overworld()
  let ground = global.REECE_GROUND()
  global.CREATURES_OF(level, 'minecraft:villager').forEach(e => {
    if (e.goalSelector.getAvailableGoals().isEmpty() || !e.isAlive() || !reeceOverTown(level, e.x, e.z, ground)) return
    let hireling = e.tags.contains('reece_hireling') // the lodge's have goals of their own (reece_safety.js); for the rest it is the only one
    e.goalSelector.removeAllGoals(goal => !hireling || /Noble/.test(String(goal)))
  })
  global.CREATURES_OF(level, 'recruits:villager_noble').forEach(e => {
    if (e.isAlive() && !e.tags.contains('reece_noble') && !e.isOwned() && !reeceTownQuest(e) && reeceOverTown(level, e.x, e.z)) {
      console.info(`[reece] a noble too many at ${Math.floor(e.x)} ${Math.floor(e.y)} ${Math.floor(e.z)}`)
      e.discard()
    }
  })
})

// Creepers don't turn up in the town, and one that walks in and goes off only fizzles: no holes, and nobody hurt.
// Guards leave creepers alone (Guard Villagers' own list), so this is all that stands between them and the houses.
EntityEvents.checkSpawn('minecraft:creeper', event => {
  if (reeceOverTown(event.level, event.x, event.z)) event.cancel()
})

LevelEvents.beforeExplosion(event => {
  let who = event.exploder
  if (!who || String(who.type) !== 'minecraft:creeper' || !reeceOverTown(event.level, event.x, event.z)) return
  console.info(`[reece] creeper fizzled at ${Math.floor(event.x)} ${Math.floor(event.y)} ${Math.floor(event.z)}`)
  event.cancel()
})

// Reece is mostly wood, and big enough now for lightning to find it in most storms with someone around. Over the town it
// only flashes.
EntityEvents.spawned('minecraft:lightning_bolt', event => {
  let bolt = event.entity
  if (bolt.level.clientSide || !reeceOverTown(bolt.level, bolt.x, bolt.z)) return
  bolt.setVisualOnly(true)
  console.info(`[reece] lightning over the town at ${Math.floor(bolt.x)} ${Math.floor(bolt.y)} ${Math.floor(bolt.z)}`)
})
