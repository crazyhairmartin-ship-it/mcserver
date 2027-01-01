// Reece's mines. Each of the six grows room by room through real rock: when a room is dug out, the next one is opened off
// it. Half of them work the hill; the other half go down a lift to just above the bedrock, where the diamonds are.
// The rooms are planned in tools/reece/town.py (roster: workers[].rooms). When a mine has had all of its rooms, it starts
// again at the first, filled up with rock and ore, so work never ends.
//
// Globals:
//   REECE_MINE_AREA(entry)       the mining area a miner is on now (their first, before setup)
//   REECE_MINE_GROUND(roster)    the ground under those, as forceload corners
//   REECE_MINES_START(server)    opens the first rooms (setup)
//   REECE_RIDE(player)           takes a player who sneaks in a lift's cage to its other end
//   REECE_MINES(server)          one round: opens the next room of every mine that is dug out, sends the deep mines' goods up
//
// server.persistentData.reeceMines: {miner_1: how many rooms have been opened}

// what a room is filled with the second time round: [ore, blocks, blocks in a cluster]
const REECE_VEINS = {
  hill: { rock: 'stone', ores: [['coal_ore', 45, 5], ['copper_ore', 30, 5], ['iron_ore', 18, 5]] },
  deep: {
    rock: 'deepslate', ores: [['deepslate_iron_ore', 14, 5], ['deepslate_redstone_ore', 15, 5], ['deepslate_gold_ore', 9, 5],
      ['deepslate_lapis_ore', 6, 3], ['deepslate_diamond_ore', 3, 3]]
  }
}
const REECE_LIFT_SNAG = 8 // seconds without a step before a miner on the way is put down at the next point of it
const REECE_LIFT_WAIT = 15 // seconds a miner gets to reach the cage on foot before the lift takes them anyway

let $ReeceMinesUUID = Java.loadClass('java.util.UUID')
let $ReeceVec3 = Java.loadClass('net.minecraft.world.phys.Vec3')
let $ReeceMinesOptional = Java.loadClass('java.util.Optional')
let reeceOpening = {} // mines whose next room is waiting for its ground to load
let reeceLiftWaits = {}
let reeceLiftAt = {} // where a miner on the way to the lift was last seen moving: [x, z, seconds since]

function reeceMineCount(server, id) {
  return server.persistentData.getCompound('reeceMines').getInt(id)
}

global.REECE_MINE_AREA = entry => {
  let opened = Utils.server ? reeceMineCount(Utils.server, entry.id) : 0
  return entry.rooms[Math.max(opened - 1, 0) % entry.rooms.length]
}

function reeceMineGround(area) {
  let [x1, , z1, x2, , z2] = area.room
  return [[x1 - 6, z1 - 6], [x2 + 6, z2 + 6]]
}

function reeceMiners(roster) {
  return roster.workers.filter(w => w.rooms)
}

global.REECE_MINE_GROUND = roster => reeceMiners(roster).map(entry => reeceMineGround(global.REECE_MINE_AREA(entry)))

// ---- rooms ----

// closes whatever caves, water or lava a room would break into, and cuts the way in
function reeceCutRoom(server, area, vein, first, again) {
  let run = command => server.runCommandSilent(command)
  let [x1, y1, z1, x2, y2, z2] = area.room
  let rock = REECE_VEINS[vein].rock
  let wall = vein === 'deep' ? 'cobbled_deepslate' : 'cobblestone'
  if (!again) {
    let shell = [[x1 - 1, y1 - 1, z1 - 1, x2 + 1, y1 - 1, z2 + 1], [x1 - 1, y2 + 1, z1 - 1, x2 + 1, y2 + 1, z2 + 1],
      [x1 - 1, y1, z1 - 1, x1 - 1, y2, z2 + 1], [x2 + 1, y1, z1 - 1, x2 + 1, y2, z2 + 1],
      [x1, y1, z1 - 1, x2, y2, z1 - 1], [x1, y1, z2 + 1, x2, y2, z2 + 1]]
    shell.forEach(side => run(`fill ${side.join(' ')} ${wall} replace #minecraft:replaceable`))
    // caves inside it too: the mod sends a miner to any block that touches air, and they would wait for a way to it for ever
    // (and ash and the like, which their tools don't take)
    ;['#minecraft:replaceable', 'magma_block', 'basalt', 'regions_unexplored:volcanic_ash', 'regions_unexplored:ash_vent'].forEach(old => run(`fill ${x1} ${y1} ${z1} ${x2} ${y2} ${z2} ${rock} replace ${old}`))
  } else {
    run(`fill ${x1} ${y1 - 1} ${z1} ${x2} ${y1 - 1} ${z2} ${wall} replace #minecraft:replaceable`)
    run(`fill ${x1} ${y1} ${z1} ${x2} ${y2} ${z2} ${rock}`)
    let within = (low, high) => low + Math.floor(Math.random() * (high - low + 1))
    REECE_VEINS[vein].ores.forEach(([ore, blocks, cluster]) => {
      for (let left = blocks; left > 0; left -= cluster) {
        let x = within(x1, x2 - 1), y = within(y1, y2 - 1), z = within(z1, z2 - 1)
        if (cluster > 3) run(`fill ${x} ${y} ${z} ${x + 1} ${y + within(0, 1)} ${z + 1} ${ore}`)
        else run(`fill ${x} ${y} ${z} ${x + within(0, 1)} ${y + 1} ${z} ${ore}`)
      }
    })
  }
  // magma would burn whoever works on it
  run(`fill ${x1} ${y1 - 1} ${z1} ${x2} ${y1 - 1} ${z2} ${wall} replace magma_block`)
  // the way in: solid round it first, where it crosses the rock between two rooms
  let [a1, c1, a2, c2] = area.door
  if (!again && !(first && vein === 'hill')) {
    let low = [Math.max(a1, x1 - 4), Math.max(c1, z1 - 4)], high = [Math.min(a2, x2 + 4), Math.min(c2, z2 + 4)]
    let sides = high[0] > x2 || low[0] < x1
      ? [c1 - 1, c2 + 1].map(z => [low[0] < x1 ? low[0] : x2 + 1, z, low[0] < x1 ? x1 - 1 : high[0], z])
      : [a1 - 1, a2 + 1].map(x => [x, low[1] < z1 ? low[1] : z2 + 1, x, low[1] < z1 ? z1 - 1 : high[1]])
    sides.forEach(([p, q, r, s]) => run(`fill ${p} ${y1} ${q} ${r} ${y1 + 2} ${s} ${wall} replace #minecraft:replaceable`))
  }
  run(`fill ${a1} ${y1 - 1} ${c1} ${a2} ${y1 - 1} ${c2} ${wall} replace #minecraft:replaceable`)
  run(`fill ${a1} ${y1 + 3} ${c1} ${a2} ${y1 + 3} ${c2} ${wall} replace #minecraft:replaceable`)
  run(`fill ${a1} ${y1} ${c1} ${a2} ${y1 + 2} ${c2} air`)
}

// posts in the corners and a few lanterns: nothing lives in a room that's finished
function reeceFinishRoom(server, area) {
  let run = command => server.runCommandSilent(command)
  let [x1, y1, z1, x2, y2, z2] = area.room
  let [a1, c1, a2, c2] = area.door
  ;[[x1, z1], [x1, z2], [x2, z1], [x2, z2]].forEach(([x, z]) => {
    if (x < a1 || x > a2 || z < c1 || z > c2) run(`fill ${x} ${y1} ${z} ${x} ${y2} ${z} spruce_log replace #minecraft:replaceable`)
  })
  ;[[x1 + 4, z1 + 4], [x1 + 4, z2 - 4], [x2 - 4, z1 + 4], [x2 - 4, z2 - 4]].forEach(([x, z]) =>
    run(`execute unless block ${x} ${y2 + 1} ${z} #minecraft:replaceable if block ${x} ${y2} ${z} #minecraft:replaceable run setblock ${x} ${y2} ${z} lantern[hanging=true]`))
}

// chunks of a room left behind that nothing else needs any more
function reeceLetGo(server, roster, area) {
  let covers = (corners, cx, cz) => corners.some(([low, high]) => cx >= low[0] >> 4 && cx <= high[0] >> 4 && cz >= low[1] >> 4 && cz <= high[1] >> 4)
  let needed = roster.forceloads.concat(global.REECE_MINE_GROUND(roster))
  let [low, high] = reeceMineGround(area)
  for (let cx = low[0] >> 4; cx <= high[0] >> 4; cx++) {
    for (let cz = low[1] >> 4; cz <= high[1] >> 4; cz++) {
      if (!covers(needed, cx, cz)) server.runCommandSilent(`forceload remove ${cx << 4} ${cz << 4}`)
    }
  }
}

function reeceSomeoneIn(server, [x1, y1, z1, x2, y2, z2]) {
  return server.overworld().getEntitiesWithin(AABB.of(x1 - 1, y1 - 2, z1 - 1, x2 + 2, y2 + 2, z2 + 2)).some(e => e.isLiving())
}

function reeceNextRoom(server, roster, entry) {
  let level = server.overworld()
  let opened = reeceMineCount(server, entry.id)
  let old = global.REECE_MINE_AREA(entry)
  let next = entry.rooms[opened % entry.rooms.length]
  let again = opened >= entry.rooms.length
  let [low, high] = reeceMineGround(next)
  server.runCommandSilent(`forceload add ${low[0]} ${low[1]} ${high[0]} ${high[1]}`)
  let ready = () => {
    for (let cx = low[0] >> 4; cx <= high[0] >> 4; cx++) {
      for (let cz = low[1] >> 4; cz <= high[1] >> 4; cz++) if (!level.hasChunk(cx, cz)) return false
    }
    return true
  }
  let wait = tries => {
    try {
      if (!ready()) {
        if (tries > 0) return server.scheduleInTicks(20, () => wait(tries - 1))
        reeceOpening[entry.id] = false
        return console.error(`[reece] mine ${entry.id}: the ground of its next room never loaded`)
      }
      reeceOpening[entry.id] = false
      if (again && reeceSomeoneIn(server, next.room)) return // not on top of anyone: the next check tries again
      if (opened) reeceFinishRoom(server, old)
      reeceCutRoom(server, next, entry.vein, !opened, again)
      let counts = server.persistentData.getCompound('reeceMines')
      counts.putInt(entry.id, opened + 1)
      server.persistentData.put('reeceMines', counts)
      let area = global.REECE_PLACE_AREA(server, next)
      let miner = global.REECE_FIND(server, entry.id)
      if (miner) miner.setAssignedWorkArea(area.uuid)
      if (opened) reeceLetGo(server, roster, old)
      console.info(`[reece] mine ${entry.id} room ${opened % entry.rooms.length + 1} of ${entry.rooms.length}${again ? ' again' : ''}`)
    } catch (e) {
      reeceOpening[entry.id] = false
      console.error(`[reece] mine ${entry.id} failed: ${e}`)
    }
  }
  reeceOpening[entry.id] = true
  wait(30)
}

// a deep store's goods go up to the store at the surface, all but what is kept down there to work with
function reeceHoist(server, store) {
  let keep = { 'minecraft:baked_potato': 64, 'minecraft:emerald': 64 }
  Object.keys(store.floors).forEach(id => { keep[id] = store.floors[id] })
  let moved = 0
  global.REECE_CONTAINERS(server, store).forEach(chest => {
    for (let slot = 0; slot < chest.getContainerSize(); slot++) {
      let stack = chest.getItem(slot)
      if (stack.isEmpty()) continue
      let id = String(stack.id)
      let stay = Math.min(keep[id] || 0, stack.count)
      if (stay) keep[id] -= stay
      if (stay >= stack.count) continue
      let load = stack.copy()
      load.setCount(stack.count - stay)
      let left = global.REECE_STORE(server, load, store.hoist).count
      if (left >= load.count) continue
      moved += load.count - left
      stack.setCount(stay + left)
      chest.setItem(slot, stack.isEmpty() ? Item.empty : stack)
      chest.setChanged()
    }
  })
  if (moved) console.info(`[reece] lift ${store.id} brought up ${moved}`)
}

// opens the first room of every mine that has none yet. (After a teardown the areas are gone, but the rooms go on where they were.)
global.REECE_MINES_START = server => {
  let roster = global.REECE_ROSTER()
  reeceMiners(roster).filter(entry => !reeceMineCount(server, entry.id)).forEach(entry => reeceNextRoom(server, roster, entry))
}

// The mod also gives a room up when nothing in it could be got at for a while, however much is left; the way on to the
// next room leads through it. Hand it back a few times, then clear what's left.
const REECE_ROOM_LEFT = 0.12 // of the room may still stand
const REECE_ROOM_TRIES = 3
function reeceRoomDone(server, entry) {
  let area = global.REECE_MINE_AREA(entry)
  let level = server.overworld()
  let [x1, y1, z1, x2, y2, z2] = area.room
  if (!level.isLoaded(new BlockPos(x1, y1, z1)) || !level.isLoaded(new BlockPos(x2, y2, z2))) return true
  let left = 0
  for (let x = x1; x <= x2; x++) {
    for (let z = z1; z <= z2; z++) {
      for (let y = y1; y <= y2; y++) {
        let pos = new BlockPos(x, y, z)
        if (level.getBlockState(pos).isSolidRender(level, pos)) left++
      }
    }
  }
  let share = left / ((x2 - x1 + 1) * (y2 - y1 + 1) * (z2 - z1 + 1))
  let tries = server.persistentData.getCompound('reeceMineTries')
  if (share <= REECE_ROOM_LEFT) {
    tries.remove(entry.id)
    server.persistentData.put('reeceMineTries', tries)
    return true
  }
  let tried = tries.getInt(entry.id)
  tries.putInt(entry.id, tried + 1)
  server.persistentData.put('reeceMineTries', tries)
  if (tried >= REECE_ROOM_TRIES) {
    server.runCommandSilent(`fill ${x1} ${y1} ${z1} ${x2} ${y2} ${z2} air`)
    tries.remove(entry.id)
    server.persistentData.put('reeceMineTries', tries)
    console.info(`[reece] mine ${entry.id}: cleared the last ${left} blocks of its room`)
    return true
  }
  let again = global.REECE_PLACE_AREA(server, area)
  let miner = global.REECE_FIND(server, entry.id)
  if (miner) miner.setAssignedWorkArea(again.uuid)
  console.info(`[reece] mine ${entry.id}: ${Math.round(share * 100)}% of its room is left, back to it`)
  return false
}

global.REECE_MINES = server => {
  let roster = global.REECE_ROSTER()
  reeceMiners(roster).forEach(entry => global.IN_TURN('reece', () => { // creature_rounds.js: one thing at a time
    if (reeceOpening[entry.id]) return
    // the mod removes a mining area once everything in it is dug
    if (reeceMineCount(server, entry.id) && global.REECE_FIND_AREA(server, 'workers:miningarea', global.REECE_MINE_AREA(entry).pos)) return
    if (reeceMineCount(server, entry.id) && !reeceRoomDone(server, entry)) return
    reeceNextRoom(server, roster, entry)
  }))
  roster.stores.filter(s => s.hoist).forEach(store => global.IN_TURN('reece', () => reeceHoist(server, store)))
}

// ---- the lifts ----

// Down in the morning, up at night. A miner at the cage (or who can't find it) is moved to the other end. Left to
// themselves they would head for the spot right above their work, so on the way they are under orders: "back to position"
// (FollowState 3, which the mod doesn't count as working), with the cage for a position.
function reeceLift(server, entry, miner) {
  let { top, foot } = entry.lift
  let below = miner.y < (top[1] + foot[1]) / 2
  // the mod forgets where someone eats when that's over 100 blocks away, as it is from the surface
  if (below && !miner.getUpkeepUUID()) {
    let store = global.REECE_ROSTER().stores.filter(s => s.id === entry.store)[0]
    let area = global.REECE_FIND_AREA(server, 'workers:storagearea', store.pos)
    if (area) miner.setUpkeepUUID($ReeceMinesOptional.of(area.uuid))
  }
  let down = !miner.needsToSleep()
  if (below === down || miner.isFleeing) {
    reeceLiftWaits[entry.id] = 0
    if (miner.getFollowState() === 3) miner.setFollowState(0)
    return
  }
  let [x, y, z] = below ? foot : top
  let flat = spot => Math.sqrt(Math.pow(miner.x - spot[0] - 0.5, 2) + Math.pow(miner.z - spot[2] - 0.5, 2))
  let away = flat([x, y, z])
  if (below) reeceLiftWaits[entry.id] = (reeceLiftWaits[entry.id] || 0) + 1
  if (away > 1.6 && !(reeceLiftWaits[entry.id] > REECE_LIFT_WAIT)) {
    let to = [x, y, z]
    if (!below) { // from one point of the way to the next: the one after the nearest
      let way = entry.lift.way
      let near = 0
      way.forEach((spot, n) => { if (flat(spot) + Math.abs(miner.y - spot[1]) < flat(way[near]) + Math.abs(miner.y - way[near][1])) near = n })
      to = way[Math.min(near + (flat(way[near]) < 4 ? 1 : 0), way.length - 1)]
      let last = reeceLiftAt[entry.id]
      if (!last || Math.abs(miner.x - last[0]) + Math.abs(miner.z - last[1]) > 0.7) reeceLiftAt[entry.id] = [miner.x, miner.z, 0]
      else if (++last[2] >= REECE_LIFT_SNAG) {
        delete reeceLiftAt[entry.id]
        miner.getNavigation().stop()
        miner.teleportTo(to[0] + 0.5, to[1], to[2] + 0.5)
      }
    }
    let hold = miner.getHoldPos()
    if (miner.getFollowState() !== 3 || !hold || Math.abs(hold.x() - to[0] - 0.5) + Math.abs(hold.z() - to[2] - 0.5) > 0.1) {
      miner.setHoldPos(new $ReeceVec3(to[0] + 0.5, to[1], to[2] + 0.5))
      miner.setFollowState(3)
    }
    return
  }
  let [a, b, c] = below ? top : foot
  reeceLiftWaits[entry.id] = 0
  miner.getNavigation().stop()
  miner.teleportTo(a + 0.5, b, c + 0.5)
  miner.setFollowState(0)
  ;[[x, y, z], [a, b, c]].forEach(spot => server.runCommandSilent(`playsound minecraft:block.chain.place block @a ${spot.join(' ')} 1 0.6`))
}

let reeceMinesTicks = 0
ServerEvents.tick(event => {
  if (++reeceMinesTicks % 20) return
  let server = event.server
  let uuids = server.persistentData.getCompound('reece').getCompound('uuid')
  try {
    reeceMiners(global.REECE_ROSTER()).filter(w => w.lift && uuids.contains(w.id)).forEach(entry => {
      let miner = server.overworld().getEntity($ReeceMinesUUID.fromString(uuids.getString(entry.id)))
      if (miner && miner.isAlive()) reeceLift(server, entry, miner)
    })
  } catch (e) {
    if (reeceMinesTicks % 1200 === 0) console.error(`[reece] lifts failed: ${e}`)
  }
})

// Players ride along by sneaking in the cage, at either end: one ride each time they press it.
let reeceRiders = {} // uuid: 'in' a cage, or 'rode' and still sneaking
global.REECE_RIDE = player => {
  let id = String(player.uuid)
  let inside = null
  if (!player.isSpectator() && String(player.level.dimension) === 'minecraft:overworld') {
    reeceMiners(global.REECE_ROSTER()).filter(w => w.lift).forEach(entry => {
      let { top, foot } = entry.lift
      ;[[top, foot], [foot, top]].forEach(([here, there]) => {
        if (Math.abs(player.x - here[0] - 0.5) < 1 && Math.abs(player.z - here[2] - 0.5) < 1 && Math.abs(player.y - here[1]) < 1) {
          inside = { here: here, there: there, down: here === top }
        }
      })
    })
  }
  if (!inside) {
    delete reeceRiders[id]
    return false
  }
  if (!player.isCrouching()) {
    if (reeceRiders[id] !== 'in') player.setStatusMessage(Text.yellow(`Sneak to ride the lift ${inside.down ? 'down' : 'up'}`))
    reeceRiders[id] = 'in'
    return false
  }
  if (reeceRiders[id] === 'rode') return false
  reeceRiders[id] = 'rode'
  let [x, y, z] = inside.there
  player.teleportTo(x + 0.5, y, z + 0.5)
  ;[inside.here, inside.there].forEach(spot => player.server.runCommandSilent(`playsound minecraft:block.chain.place block @a ${spot.join(' ')} 1 0.6`))
  return true
}

ServerEvents.tick(event => {
  if (event.server.tickCount % 4 || !event.server.persistentData.getBoolean('reeceTown')) return
  try {
    event.server.players.forEach(player => global.REECE_RIDE(player))
  } catch (e) {
    if (event.server.tickCount % 1200 === 0) console.error(`[reece] lift ride failed: ${e}`)
  }
})
