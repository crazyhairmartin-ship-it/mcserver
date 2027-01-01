// Reece's working town: the crew, their work areas and homes, the market and the hiring noble, all from
// kubejs/data/fotf/reece/roster.json (written by tools/reece/crew.py). Ops only:
//   /reece setup     builds the outskirts once (reece_town.js), then spawns and places whatever is missing (safe to run again)
//   /reece status    who is where, and what the stores hold
//   /reece teardown  removes workers, areas, noble, hirelings, pen animals and force-loads; builds and chest contents stay
// Worker and area NBT keys are Villager Workers' / Recruits' own (AbstractWorkAreaEntity, AbstractWorkerEntity,
// AbstractRecruitEntity, WorkersMerchantTrade, CourierRoute).
//
// Globals for the other Reece scripts:
//   REECE_ROSTER()                      the parsed roster
//   REECE_READY(server)                 true once the town's entities are loaded (check before trusting REECE_FIND)
//   REECE_GROUND()                      [[x1, z1], [x2, z2]] of every piece of ground the town keeps loaded
//   REECE_FIND(server, id)              the loaded entity tagged reece.<id>, or null
//   REECE_SPAWN_WORKER(server, entry)   spawns a roster worker at its home and returns its UUID string
//   REECE_WORK_AREAS(entry)             a roster worker's areas (none for a courier)
//   REECE_AREA_BOX(area)                [x1, z1, x2, z2] it covers, whichever way it faces
//   REECE_FIND_AREA(server, type, pos)  the loaded area entity there, or null
//   REECE_PLACE_AREA(server, area)      places a roster area unless it is there; returns its entity
//   REECE_CONTAINERS(server, area)      the loaded chests of a store or work area
//   REECE_STORE(server, stack, store)   puts a stack into a store (its id; the market's if left out); returns what didn't fit
//   REECE_HOME_SPOT(server, home)       [x, y, z] to stand at inside a home
//   REECE_DISCARD_WORKER(server, w)     removes a worker and the chunks they force-load

let $ReeceTagParser = Java.loadClass('net.minecraft.nbt.TagParser')
let $ReeceUUID = Java.loadClass('java.util.UUID')
let $ReeceChunkPos = Java.loadClass('net.minecraft.world.level.ChunkPos')
let $ReeceChunkManager = Java.loadClass('net.minecraftforge.common.world.ForgeChunkManager')

const REECE_FACINGS = { north: 2, south: 3, west: 4, east: 5 }
let $ReeceInventory = Java.loadClass('net.minecraftforge.items.wrapper.InvWrapper')
let $ReeceInsert = Java.loadClass('net.minecraftforge.items.ItemHandlerHelper')

const REECE_HOME_SIZE = [3, 4, 3]
const REECE_ANIMALS = { chicken: 0, cow: 1, sheep: 2, pig: 3 }
const REECE_MAX_ANIMALS = 6 // herders cull a pen down to this many, unless the roster has its own number for it

let reeceRoster = null // read once; a reload reads it again
global.REECE_ROSTER = () => reeceRoster || (reeceRoster = JSON.parse(String(JsonIO.readString('kubejs/data/fotf/reece/roster.json'))))

// ---- small helpers ----

function reeceLevel(server) {
  return server.overworld()
}

// "[I;a,b,c,d]", the way UUIDs are stored in NBT
function reeceUuidNbt(uuid) {
  let hex = String(uuid).replace(/-/g, '')
  return '[I;' + [0, 8, 16, 24].map(i => parseInt(hex.substring(i, i + 8), 16) | 0).join(',') + ']'
}

function reeceMerge(entity, snbt) {
  entity.mergeNbt($ReeceTagParser.parseTag(snbt))
}

function reeceEntities(server, test) {
  let found = []
  reeceLevel(server).getEntities().forEach(e => {
    if (e.isAlive() && test(e)) found.push(e)
  })
  return found
}

function reeceTagged(server, tag) {
  return reeceEntities(server, e => e.tags.contains(tag))
}

global.REECE_FIND = (server, id) => reeceTagged(server, 'reece.' + id)[0] || null

// the town, and the lodge where the noble is
function reeceForceloads() {
  let roster = global.REECE_ROSTER()
  return roster.forceloads.concat([roster.noble.forceload], global.REECE_MINE_GROUND(roster))
}

global.REECE_GROUND = reeceForceloads

global.REECE_READY = server => {
  let level = reeceLevel(server)
  return reeceForceloads().every(([low, high]) => {
    for (let cx = low[0] >> 4; cx <= high[0] >> 4; cx++) {
      for (let cz = low[1] >> 4; cz <= high[1] >> 4; cz++) {
        if (!level.areEntitiesLoaded($ReeceChunkPos.asLong(cx, cz))) return false
      }
    }
    return true
  })
}

// ---- areas ----

global.REECE_WORK_AREAS = entry => entry.rooms ? [global.REECE_MINE_AREA(entry)] : (entry.area ? [entry.area] : []).concat(entry.extra_areas || [])

global.REECE_AREA_BOX = area => {
  let [x, , z] = area.pos
  let [width, , depth] = area.size
  let facing = area.facing || 'south'
  if (facing === 'south') return [x - width + 1, z, x, z + depth - 1]
  if (facing === 'north') return [x, z - depth + 1, x + width - 1, z]
  if (facing === 'west') return [x - depth + 1, z - width + 1, x, z]
  return [x, z, x + depth - 1, z + width - 1]
}

// every area in the roster, stores and homes included
function reeceAreaList(roster) {
  let list = roster.stores.map(s => ({ type: 'workers:storagearea', pos: s.pos, size: s.size }))
  roster.workers.forEach(w => {
    list = list.concat(global.REECE_WORK_AREAS(w))
    list.push({ type: 'workers:homearea', pos: w.home, size: REECE_HOME_SIZE })
  })
  return list
}

global.REECE_FIND_AREA = (server, type, pos) => global.CREATURES_OF(reeceLevel(server), type).filter(e => e.isAlive() && Math.abs(e.x - pos[0] - 0.5) < 0.6 &&
    Math.abs(e.y - pos[1]) < 0.6 && Math.abs(e.z - pos[2] - 0.5) < 0.6)[0] || null

// {type|x,y,z: entity} of every area there is, so that setup needn't search the world for each one
function reeceAreaIndex(server) {
  let index = {}
  reeceEntities(server, e => String(e.type).indexOf('workers:') === 0 && String(e.type).endsWith('area')).forEach(e => {
    index[`${e.type}|${Math.floor(e.x)},${Math.round(e.y)},${Math.floor(e.z)}`] = e
  })
  return index
}

function reeceMakeArea(server, roster, area) {
  let [width, height, depth] = area.size
  let nbt = ['playerName:"Reece"', `width:${width}`, `height:${height}`, `depth:${depth}`,
    `facing:${REECE_FACINGS[area.facing || 'south']}`, 'teamAccess:0b', 'Tags:["reece_area"]']
  // a missing boolean reads as false and a missing number as 0, so write out every setting
  if (area.type === 'workers:croparea') nbt.push(`seedItem:{id:"${area.seed}",Count:1b}`, 'fieldType:0')
  if (area.type === 'workers:animalpenarea') {
    // gather would lure any animal within 32 blocks, players' own included: the pens are stocked by reece_town.js instead
    nbt.push(`animalType:${REECE_ANIMALS[area.animal]}`, 'special:1b', 'breed:1b', 'slaughter:1b', 'gather:0b',
      `maxAnimals:${area.most || REECE_MAX_ANIMALS}`)
  }
  if (area.type === 'workers:lumberarea') {
    nbt.push(`saplingItem:{id:"${area.sapling}",Count:1b}`, 'replantTrees:1b', 'stripLogs:0b', 'shearLeaves:0b')
  }
  if (area.type === 'workers:miningarea') {
    nbt.push('closeFloor:1b', 'closeFluids:1b', 'mineWallOres:0b', 'fillItem:{id:"minecraft:cobblestone",Count:1b}', 'miningMode:0', 'keepOn:0b')
  }
  if (area.type === 'workers:marketarea') nbt.push('isOpen:1b', 'useStorage:1b', `marketName:"${area.name}"`)
  if (area.type === 'workers:homearea') nbt.push('aboveFloor:1b')
  if (area.type === 'workers:kitchenarea') nbt.push('feedVillagers:0b')

  let entity = reeceLevel(server).createEntity(area.type)
  // Workers names every area, even if with nothing: its menu crashes the game of anyone who opens an unnamed one
  entity.setCustomName(Text.of(''))
  // the mod can't save an area without an owner, so set that before touching its NBT
  entity.setPlayerUUID($ReeceUUID.fromString(roster.owner))
  reeceMerge(entity, `{${nbt.join(',')}}`)
  entity.setPosition(area.pos[0] + 0.5, area.pos[1], area.pos[2] + 0.5)
  entity.spawn()
  console.info(`[reece] area ${area.type} at ${area.pos.join(' ')}`)
  return entity
}

function reecePlaceArea(server, roster, area, index) {
  let key = `${area.type}|${area.pos.join(',')}`
  let there = index[key]
  if (!there) return index[key] = reeceMakeArea(server, roster, area)
  if (!there.hasCustomName()) there.setCustomName(Text.of('')) // see above
  // the cook would otherwise walk town food out to villagers, quest characters included
  if (area.type === 'workers:kitchenarea') there.setFeedVillagers(false)
  return there
}

global.REECE_PLACE_AREA = (server, area) => reecePlaceArea(server, global.REECE_ROSTER(), area, reeceAreaIndex(server))

// A work spot or store somebody removed (in creative a sneaking hit takes one away) comes back at the second check that misses
// it. Not the mines, whose rooms change (reece_mines.js), and not the homes, which move along with a bed (reece_families.js).
let reeceAreasMissed = {}
global.REECE_AREAS_BACK = server => {
  let roster = global.REECE_ROSTER()
  let there = {}
  let asked = {}
  let missed = {}
  let areas = roster.stores.map(s => ({ type: 'workers:storagearea', pos: s.pos, size: s.size }))
  roster.workers.forEach(w => { if (!w.rooms) areas = areas.concat(global.REECE_WORK_AREAS(w)) })
  areas.forEach(area => {
    if (!asked[area.type]) {
      asked[area.type] = true
      global.CREATURES_OF(reeceLevel(server), area.type).forEach(e => { if (e.isAlive()) there[`${area.type}|${Math.floor(e.x)},${Math.floor(e.z)}`] = true })
    }
    let key = `${area.type}|${area.pos[0]},${area.pos[2]}` // two of the market's stand lower than the roster says
    if (there[key]) return
    if (!reeceAreasMissed[key]) return missed[key] = true
    there[key] = true
    reeceMakeArea(server, roster, area)
  })
  reeceAreasMissed = missed
}

// ---- workers ----

// a block inside the home with room to stand, so nobody appears inside the bed or chest
function reeceStandingSpot(level, home) {
  let [x, y, z] = home
  let columns = [[-1, 1], [-1, 2], [0, 1], [-2, 1], [-1, 0], [0, 2], [-2, 2], [0, 0], [-2, 0]]
  for (let i = 0; i < columns.length; i++) {
    let sx = x + columns[i][0], sz = z + columns[i][1]
    if (level.getBlock(sx, y, sz).id === 'minecraft:air' && level.getBlock(sx, y + 1, sz).id === 'minecraft:air') {
      return [sx + 0.5, y, sz + 0.5]
    }
  }
  return [x + 0.5, y, z + 0.5]
}

function reeceTradeNbt(trade) {
  let stack = s => `{id:"${s.item}",Count:${s.count}b}`
  return `{uuid:${reeceUuidNbt($ReeceUUID.randomUUID())},currencyItem:${stack(trade.cost)},` +
    `tradeItem:${stack(trade.give)},maxTrades:${trade.limit},currentTrades:0,allowDamagedCurrency:0b,enabled:1b,` +
    'isVillagerTrade:0b,villagerMode:"SELL",useStorage:1b,storageAmount:0}'
}

// "{RouteId..}": the way round for a courier. At a store they take up to 8 kinds of goods; at the market they leave everything.
function reeceRouteNbt(route, index) {
  let roster = global.REECE_ROSTER()
  let points = route.map((stop, n) => {
    let actions = []
    if (stop.store) {
      let store = roster.stores.filter(s => s.id === stop.store)[0]
      let area = index[`workers:storagearea|${store.pos.join(',')}`]
      let target = `SourceType:"STORAGE",WaitSeconds:0` + (area ? `,TargetId:${reeceUuidNbt(area.uuid)},TargetName:"${store.name}"` : '')
      if (stop.put) actions.push(`{ActionType:"PUT_ANY",${target}}`)
      ;(stop.take || []).forEach(([id, count]) =>
        actions.push(`{ActionType:"TAKE",Item:{id:"${id}",Count:1b},Amount:${count},${target}}`))
    }
    let [x, y, z] = stop.pos
    return `{X:${x},Y:${y},Z:${z},DisplayName:"${stop.store || 'way ' + n}",Actions:[${actions.join(',')}]}`
  })
  return `{RouteId:${reeceUuidNbt($ReeceUUID.randomUUID())},Waypoints:[${points.join(',')}]}`
}

global.REECE_SPAWN_WORKER = (server, entry) => reeceSpawnWorker(server, entry, reeceAreaIndex(server))

function reeceSpawnWorker(server, entry, index) {
  let roster = global.REECE_ROSTER()
  let level = reeceLevel(server)
  let worker = level.createEntity(entry.entity)
  // Place them before initSpawn: it tells the merchant, cook and storekeeper to hold the position they are at, and
  // an unplaced entity is at 0,0,0, which they would walk off towards.
  let [x, y, z] = reeceStandingSpot(level, entry.home)
  worker.setPosition(x, y, z)
  // createEntity skips finalizeSpawn, so ask the mod for the name, cost and equipment a new worker gets
  worker.initSpawn()

  // FollowState 0 = free to work, 6 = at work, which a courier has to be to set out (merchant, cook and storekeeper start out holding position)
  let nbt = [`OwnerUUID:${reeceUuidNbt(roster.owner)}`, 'isOwned:1b', `FollowState:${entry.route ? 6 : 0}`, 'ShouldHoldPos:0b',
    'PersistenceRequired:1b',
    `Tags:["reece_worker","reece.${entry.id}"]`]
  let storage = index[`workers:storagearea|${roster.stores.filter(s => s.id === entry.store)[0].pos.join(',')}`]
  if (storage) nbt.push(`UpkeepUUID:${reeceUuidNbt(storage.uuid)}`)
  let place = global.REECE_WORK_AREAS(entry)[0]
  let area = place && index[`${place.type}|${place.pos.join(',')}`]
  if (area) {
    area.setBeingWorkedOn(false)
    // someone with several areas (pens, fields, woods) picks among them; everyone else is tied to their own
    if (!entry.extra_areas) nbt.push(`assignedWorkArea:${reeceUuidNbt(area.uuid)}`)
    if (entry.entity === 'workers:storekeeper') {
      let [x, y, z] = entry.area.pos
      nbt.push(`StorageUUID:${reeceUuidNbt(area.uuid)}`, `StoragePos:{X:${x},Y:${y},Z:${z}}`)
    }
    if (entry.entity === 'workers:merchant') {
      area.clearAssignedMerchant() // a vanished merchant would otherwise keep the stall
      nbt.push(`marketAreaUUID:${reeceUuidNbt(area.uuid)}`)
    }
  }
  if (entry.entity === 'workers:merchant') {
    // trader level 4 allows 12 trades; level 1 only 3
    nbt.push('TraderLevel:4', `Trades:{Trades:[${entry.trades.map(reeceTradeNbt).join(',')}]}`)
  }
  if (entry.route) {
    nbt.push(`CourierRoute:${reeceRouteNbt(entry.route, index)}`, 'currentWaypointIndex:0', 'returning:0b', 'shouldCycle:1b',
      'pendingShouldCycle:1b', 'useVehicleInventory:0b')
  }
  let home = index[`workers:homearea|${entry.home.join(',')}`]
  if (home) nbt.push(`homeAreaUUID:${reeceUuidNbt(home.uuid)}`)
  reeceMerge(worker, `{${nbt.join(',')}}`)

  worker.setHealth(worker.getMaxHealth())
  worker.spawn()
  if (home) {
    home.setResident(worker.uuid, worker.getName().getString())
    home.setPlayerHome(true) // nobody else claims it
  }
  console.info(`[reece] spawn ${entry.id} ${worker.uuid} at ${x} ${y} ${z}` +
    ((area || !entry.area) && home && storage ? '' : ' (missing: ' + [entry.area && !area && 'work area', !home && 'home', !storage && 'storage']
      .filter(m => m).join(', ') + ')'))
  return String(worker.uuid)
}

// spawns the hiring noble if it's missing, and gives it its offers either way
function reeceSpawnNoble(server, roster) {
  let there = reeceTagged(server, 'reece_noble')
  if (there.length) {
    there.forEach(noble => global.REECE_NOBLE_OFFERS(noble))
    return
  }
  let [x, y, z] = roster.noble.pos
  let noble = reeceLevel(server).createEntity('recruits:villager_noble')
  noble.initSpawn()
  // NoAI keeps them at their spot in the lodge; players can still trade with them
  reeceMerge(noble, '{Tags:["reece_noble"],PersistenceRequired:1b,NoAI:1b,Invulnerable:1b}')
  noble.setPosition(x + 0.5, y, z + 0.5)
  noble.setHealth(noble.getMaxHealth())
  noble.spawn()
  global.REECE_NOBLE_OFFERS(noble)
  console.info(`[reece] spawn noble ${noble.uuid} at ${roster.noble.pos.join(' ')}`)
}

// Workers force-load the 3x3 chunks around them and only let go when they die (AbstractChunkLoaderEntity), so a
// plain discard() would leave those chunks loaded for good.
global.REECE_DISCARD_WORKER = (server, worker) => {
  // forceChunk is overloaded on the owner's type (BlockPos, UUID, Entity), which Rhino can't tell apart by itself
  let release = $ReeceChunkManager['forceChunk(net.minecraft.server.level.ServerLevel,java.lang.String,' +
    'net.minecraft.world.entity.Entity,int,int,boolean,boolean)']
  let nbt = worker.nbt
  let centres = [[Math.floor(worker.x) >> 4, Math.floor(worker.z) >> 4]]
  if (nbt.contains('chunkX')) centres.push([nbt.getInt('chunkX'), nbt.getInt('chunkZ')])
  centres.forEach(centre => {
    for (let dx = -1; dx <= 1; dx++) {
      for (let dz = -1; dz <= 1; dz++) {
        release(reeceLevel(server), 'recruits', worker, centre[0] + dx, centre[1] + dz, false, false)
      }
    }
  })
  worker.discard()
}

// ---- containers ----

// the roster containers inside an area's footprint
function reeceContainers(roster, area) {
  let [x1, z1, x2, z2] = global.REECE_AREA_BOX(area)
  return roster.containers.filter(c => c[0] >= x1 && c[0] <= x2 && c[2] >= z1 && c[2] <= z2)
}

function reeceChest(server, pos) {
  return reeceLevel(server).getBlock(pos[0], pos[1], pos[2]).entity
}

// puts a stack into a store, into the containers that have some of it first; returns what didn't fit
// (Forge's own inserting: going through the slots here took 1 ms a stack, and a day's digging is hundreds of them.)
function reeceStore(server, roster, stack, id) {
  let store = roster.stores.filter(s => s.id === (id || 'market'))[0]
  let chests = reeceContainers(roster, store).map(pos => reeceChest(server, pos)).filter(chest => chest)
  let left = stack.copy()
  let item = stack.getItem()
  let put = chest => { if (!left.isEmpty()) left = $ReeceInsert.insertItemStacked(new $ReeceInventory(chest), left, false) }
  chests.filter(chest => chest.countItem(item) > 0).forEach(put)
  chests.forEach(put)
  return left
}

global.REECE_STORE = (server, stack, id) => reeceStore(server, global.REECE_ROSTER(), stack, id)
global.REECE_CONTAINERS = (server, area) => reeceContainers(global.REECE_ROSTER(), area)
  .map(pos => reeceChest(server, pos)).filter(chest => chest)
global.REECE_HOME_SPOT = (server, home) => reeceStandingSpot(reeceLevel(server), home)

// Where someone may be working: whoever has several areas picks among all of that kind in reach, not only their own.
function reeceReach(entry) {
  if (!entry.extra_areas) return global.REECE_WORK_AREAS(entry)
  let all = []
  global.REECE_ROSTER().workers.forEach(w => { if (w.entity === entry.entity) all = all.concat(global.REECE_WORK_AREAS(w)) })
  return all
}

// how far someone is from the edge of the nearest place they may work; 0 when inside one
global.REECE_DISTANCE = (worker, entry) => Math.min.apply(null, reeceReach(entry).map(area => {
  let [x1, z1, x2, z2] = global.REECE_AREA_BOX(area)
  let dx = Math.max(x1 - worker.x, 0, worker.x - x2 - 1)
  let dz = Math.max(z1 - worker.z, 0, worker.z - z2 - 1)
  return Math.sqrt(dx * dx + dz * dz)
}))

// "12 wheat, 3 bread" for the containers of a work area
function reeceTotals(server, roster, area) {
  let totals = {}
  reeceContainers(roster, area).forEach(pos => {
    let chest = reeceChest(server, pos)
    if (!chest) return
    for (let slot = 0; slot < chest.getContainerSize(); slot++) {
      let stack = chest.getItem(slot)
      if (!stack.isEmpty()) totals[stack.id] = (totals[stack.id] || 0) + stack.count
    }
  })
  return Object.keys(totals).sort().map(id => `${totals[id]} ${id.replace('minecraft:', '')}`).join(', ') || 'empty'
}

// ---- the commands ----

// force-loads the town, then runs action once its entities are there
function reeceWhenReady(server, label, action) {
  reeceForceloads().forEach(([low, high]) =>
    server.runCommandSilent(`forceload add ${low[0]} ${low[1]} ${high[0]} ${high[1]}`))
  let attempt = tries => {
    try {
      if (global.REECE_READY(server)) {
        action()
        console.info(`[reece] ${label} done`)
      } else if (tries > 0) {
        server.scheduleInTicks(20, () => attempt(tries - 1))
      } else {
        console.error(`[reece] ${label} gave up: the town's chunks never loaded`)
      }
    } catch (e) {
      console.error(`[reece] ${label} failed: ${e}`)
    }
  }
  attempt(60)
}

function reeceSetup(server) {
  let roster = global.REECE_ROSTER()
  global.REECE_MINES_START(server)
  let index = reeceAreaIndex(server)
  reeceAreaList(roster).forEach(area => reecePlaceArea(server, roster, area, index))

  if (!server.persistentData.getBoolean('reeceTownSeeded')) {
    let stored = 0
    roster.opening.forEach(([id, count]) => {
      if (reeceStore(server, roster, Item.of(id, count)).isEmpty()) stored++
      else console.warn(`[reece] seed failed, no room for ${id}`)
    })
    console.info(`[reece] seeded ${stored} goods`)
    // nothing stored (no chests, or all full): try again on the next setup
    if (stored > 0) server.persistentData.putBoolean('reeceTownSeeded', true)
  }
  global.REECE_TOPUP(server) // tools and wages before anyone turns up for work

  roster.workers.forEach(entry => {
    if (!global.REECE_FIND(server, entry.id)) reeceSpawnWorker(server, entry, index)
  })
  global.REECE_POPULATE(server)
  reeceSpawnNoble(server, roster)
}

function reeceTeardown(server) {
  let roster = global.REECE_ROSTER()
  reeceTagged(server, 'reece_worker').forEach(worker => {
    // what they carry (tools above all) goes back into storage
    let carried = worker.getInventory()
    for (let slot = 0; slot < carried.getContainerSize(); slot++) {
      let stack = carried.getItem(slot)
      if (stack.isEmpty()) continue
      let entry = roster.workers.filter(w => worker.tags.contains('reece.' + w.id))[0]
      let left = reeceStore(server, roster, stack, entry && entry.store)
      carried.setItem(slot, left.isEmpty() ? Item.empty : left)
    }
    console.info(`[reece] remove ${worker.uuid} ${worker.getName().getString()}`)
    global.REECE_DISCARD_WORKER(server, worker)
  })
  reeceTagged(server, 'reece_area').forEach(area => {
    if (String(area.type) === 'workers:homearea') area.clearResident() // frees the bed
    area.discard()
  })
  reeceTagged(server, 'reece_noble').forEach(noble => noble.discard())
  reeceTagged(server, 'reece_animal').forEach(animal => animal.discard())
  reeceTagged(server, 'reece_hireling').concat(reeceTagged(server, 'reece_resident'), reeceTagged(server, 'reece_child'), reeceTagged(server, 'reece_guard')).forEach(villager => {
    let quest = false
    villager.tags.forEach(tag => { if (String(tag).startsWith('fq_npc.')) quest = true })
    if (!quest) villager.discard()
  })
  server.persistentData.putBoolean('reeceResidents', false) // so the next setup brings new ones
  reeceForceloads().forEach(([low, high]) =>
    server.runCommandSilent(`forceload remove ${low[0]} ${low[1]} ${high[0]} ${high[1]}`))
}

function reeceStatus(server) {
  let roster = global.REECE_ROSTER()
  let ready = global.REECE_READY(server)
  let lines = roster.workers.map(entry => {
    let worker = global.REECE_FIND(server, entry.id)
    if (!worker) return `${entry.id}: ${ready ? 'missing' : 'unloaded'}`
    let at = `${entry.id}: present at ${Math.floor(worker.x)} ${Math.floor(worker.y)} ${Math.floor(worker.z)}`
    if (entry.route) return `${at}, stop ${worker.nbt.getInt('currentWaypointIndex')} of ${entry.route.length}`
    return `${at}, ${Math.round(global.REECE_DISTANCE(worker, entry))} blocks from their work`
  })
  lines.push(`noble: ${reeceTagged(server, 'reece_noble').length ? 'present' : ready ? 'missing' : 'unloaded'}`)
  roster.stores.forEach(store => lines.push(`${store.name}: ${reeceTotals(server, roster, store)}`))
  roster.workers.filter(w => w.trades).forEach(w => lines.push(`${w.area.name}: ${reeceTotals(server, roster, w.area)}`))
  return lines
}

ServerEvents.commandRegistry(event => {
  let { commands: Commands } = event
  let say = (ctx, text) => ctx.source.sendSuccess(Text.of(text), false)
  let run = (ctx, label, action) => {
    let server = ctx.source.server
    say(ctx, `Reece ${label}: loading the town; see the log for "[reece] ${label} done".`)
    reeceWhenReady(server, label, () => action(server))
    return 1
  }
  event.register(Commands.literal('reece').requires(src => src.hasPermission(2))
    .then(Commands.literal('setup').executes(ctx => {
      let server = ctx.source.server
      say(ctx, 'Reece setup: see the log for "[reece] setup done". The first time, the outskirts are built, which takes a few minutes.')
      global.REECE_BUILD(server, () => reeceWhenReady(server, 'setup', () => reeceSetup(server)))
      return 1
    }))
    .then(Commands.literal('teardown').executes(ctx => run(ctx, 'teardown', reeceTeardown)))
    .then(Commands.literal('status').executes(ctx => {
      reeceStatus(ctx.source.server).forEach(line => say(ctx, line))
      return 1
    }).then(Commands.literal('stock').executes(ctx => { // the stores and stalls alone: rcon cuts a long answer short
      reeceStatus(ctx.source.server).filter(line => line.indexOf(': present') < 0).forEach(line => say(ctx, line))
      return 1
    }))))
})

// Animals can't hurt the crew (turkeys gang up on whoever slaughters one, and killed a herder). Anyone else who hurts
// a worker shows up in the log.
EntityEvents.hurt(event => {
  if (!event.entity.tags.contains('reece_worker')) return
  let attacker = event.source.actual
  if (attacker && attacker.isAnimal()) return event.cancel()
  console.info(`[reece] hurt ${event.entity.getName().getString()} by ${attacker ? attacker.type : event.source.type}`)
})
