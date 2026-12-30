// Reece's working town: the crew, their work areas and homes, the market and the hiring noble, all from
// kubejs/data/fotf/reece/roster.json. Ops only:
//   /reece setup     spawns whatever is missing and places whatever is absent (safe to run again)
//   /reece status    who is where, and what the storage and market hold
//   /reece teardown  removes workers, areas, noble, hirelings and force-loads; builds and chest contents stay
// Worker and area NBT keys are Villager Workers' / Recruits' own (AbstractWorkAreaEntity, AbstractWorkerEntity,
// AbstractRecruitEntity, WorkersMerchantTrade).
//
// Globals for the other Reece scripts:
//   REECE_ROSTER()                      the parsed roster
//   REECE_READY(server)                 true once the town's entities are loaded (check before trusting REECE_FIND)
//   REECE_FIND(server, id)              the loaded entity tagged reece.<id>, or null
//   REECE_SPAWN_WORKER(server, entry)   spawns a roster worker at its home and returns its UUID string
//   REECE_SUPPLIES                      what setup put into town storage, once
//   REECE_CONTAINERS(server, area)      the loaded chests of a roster work area
//   REECE_STORE(server, stack)          puts a stack into town storage; returns what didn't fit
//   REECE_HOME_SPOT(server, home)       [x, y, z] to stand at inside a home
//   REECE_DISCARD_WORKER(server, w)     removes a worker and the chunks they force-load

let $ReeceTagParser = Java.loadClass('net.minecraft.nbt.TagParser')
let $ReeceUUID = Java.loadClass('java.util.UUID')
let $ReeceChunkPos = Java.loadClass('net.minecraft.world.level.ChunkPos')
let $ReeceChunkManager = Java.loadClass('net.minecraftforge.common.world.ForgeChunkManager')

const REECE_FACING_SOUTH = 3
const REECE_HOME_SIZE = [3, 4, 3]
const REECE_ANIMALS = { chicken: 0, cow: 1, sheep: 2 }
const REECE_MAX_ANIMALS = 8 // the animal farmer culls a pen down to this many
// Tools and materials the crew takes from storage. Buckets leave town with each milk sale; coal fires the stoves.
global.REECE_SUPPLIES = [
  ['minecraft:stone_hoe', 1], ['minecraft:stone_hoe', 1], ['minecraft:fishing_rod', 1], ['minecraft:stone_axe', 1],
  ['minecraft:shears', 1], ['minecraft:wheat', 32], ['minecraft:wheat_seeds', 32], ['minecraft:carrot', 16],
  ['minecraft:coal', 16], ['minecraft:bucket', 16]
]

global.REECE_ROSTER = () => JSON.parse(String(JsonIO.readString('kubejs/data/fotf/reece/roster.json')))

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
  return [roster.forceload, roster.noble.forceload]
}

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

// every work area in the roster, homes and storage included: {type, pos, size, spec}
function reeceAreaList(roster) {
  let list = []
  roster.workers.forEach(w => {
    let own = [w.area].concat(w.extra_areas || [])
    own.forEach(a => list.push({ type: a.type, pos: a.pos, size: a.size, spec: a }))
    list.push({ type: 'workers:homearea', pos: w.home, size: REECE_HOME_SIZE, spec: {} })
  })
  return list
}

function reeceFindArea(server, type, pos) {
  return reeceEntities(server, e => String(e.type) === type && Math.abs(e.x - pos[0] - 0.5) < 0.6 &&
    Math.abs(e.y - pos[1]) < 0.6 && Math.abs(e.z - pos[2] - 0.5) < 0.6)[0] || null
}

function reecePlaceArea(server, roster, area) {
  let there = reeceFindArea(server, area.type, area.pos)
  if (there) {
    if (!there.hasCustomName()) there.setCustomName(Text.of('')) // see below
    // the cook would otherwise walk town food out to villagers, quest characters included
    if (area.type === 'workers:kitchenarea') there.setFeedVillagers(false)
    return
  }
  let [width, height, depth] = area.size
  let nbt = ['playerName:"Reece"', `width:${width}`,
    `height:${height}`, `depth:${depth}`, `facing:${REECE_FACING_SOUTH}`, 'teamAccess:0b', 'Tags:["reece_area"]']
  if (area.type === 'workers:croparea') nbt.push(`seedItem:{id:"${area.spec.seed}",Count:1b}`, 'fieldType:0')
  if (area.type === 'workers:animalpenarea') {
    // a missing boolean reads as false and a missing maxAnimals as 0 (cull everything), so write them all
    nbt.push(`animalType:${REECE_ANIMALS[area.spec.animal]}`, `special:${area.spec.special === false ? 0 : 1}b`,
      'breed:1b', 'slaughter:1b', 'gather:1b', `maxAnimals:${REECE_MAX_ANIMALS}`)
  }
  if (area.type === 'workers:marketarea') nbt.push('isOpen:1b', 'useStorage:1b', 'marketName:"Reece Market"')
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

global.REECE_SPAWN_WORKER = (server, entry) => {
  let roster = global.REECE_ROSTER()
  let level = reeceLevel(server)
  let worker = level.createEntity(entry.entity)
  // Place them before initSpawn: it tells the merchant, cook and storekeeper to hold the position they are at, and
  // an unplaced entity is at 0,0,0, which they would walk off towards.
  let [x, y, z] = reeceStandingSpot(level, entry.home)
  worker.setPosition(x, y, z)
  // createEntity skips finalizeSpawn, so ask the mod for the name, cost and equipment a new worker gets
  worker.initSpawn()

  // FollowState 0 = free to work (merchant, cook and storekeeper start out holding position)
  let nbt = [`OwnerUUID:${reeceUuidNbt(roster.owner)}`, 'isOwned:1b', 'FollowState:0', 'ShouldHoldPos:0b',
    'PersistenceRequired:1b',
    `Tags:["reece_worker","reece.${entry.id}"]`]
  let storage = reeceFindArea(server, 'workers:storagearea', roster.storage.pos)
  if (storage) nbt.push(`UpkeepUUID:${reeceUuidNbt(storage.uuid)}`)
  let area = reeceFindArea(server, entry.area.type, entry.area.pos)
  if (area) {
    area.setBeingWorkedOn(false)
    // someone with several areas (the animal farmer's pens) picks among them; everyone else is tied to their own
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
    nbt.push('TraderLevel:4', `Trades:{Trades:[${roster.trades.map(reeceTradeNbt).join(',')}]}`)
  }
  let home = reeceFindArea(server, 'workers:homearea', entry.home)
  if (home) nbt.push(`homeAreaUUID:${reeceUuidNbt(home.uuid)}`)
  reeceMerge(worker, `{${nbt.join(',')}}`)

  worker.setHealth(worker.getMaxHealth())
  worker.spawn()
  if (home) {
    home.setResident(worker.uuid, worker.getName().getString())
    home.setPlayerHome(true) // nobody else claims it
  }
  console.info(`[reece] spawn ${entry.id} ${worker.uuid} at ${x} ${y} ${z}` +
    (area && home && storage ? '' : ' (missing: ' + [!area && 'work area', !home && 'home', !storage && 'storage']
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

// the roster containers inside a work area's footprint (the area faces south: west of pos and south of it)
function reeceContainers(roster, area) {
  let [x, , z] = area.pos
  let [width, , depth] = area.size
  return roster.containers.filter(c => c[0] <= x && c[0] > x - width && c[2] >= z && c[2] < z + depth)
}

function reeceChest(server, pos) {
  return reeceLevel(server).getBlock(pos[0], pos[1], pos[2]).entity
}

// puts a stack into town storage, topping up matching stacks first; returns what didn't fit
function reeceStore(server, roster, stack) {
  let chests = reeceContainers(roster, roster.storage).map(pos => reeceChest(server, pos)).filter(chest => chest)
  let left = stack.copy()
  let matches = slot => String(slot.id) === String(left.id) && !slot.hasNBT() && !left.hasNBT()
  for (let pass = 0; pass < 2; pass++) {
    for (let i = 0; i < chests.length; i++) {
      let chest = chests[i]
      for (let slot = 0; slot < chest.getContainerSize() && !left.isEmpty(); slot++) {
        let there = chest.getItem(slot)
        if (pass === 0 && !there.isEmpty() && matches(there)) {
          let moved = Math.min(left.count, there.getMaxStackSize() - there.count)
          if (moved <= 0) continue
          there.grow(moved)
          left.shrink(moved)
          chest.setChanged()
        } else if (pass === 1 && there.isEmpty()) {
          chest.setItem(slot, left.copy())
          left.setCount(0)
          chest.setChanged()
        }
      }
    }
  }
  return left
}

global.REECE_STORE = (server, stack) => reeceStore(server, global.REECE_ROSTER(), stack)
global.REECE_CONTAINERS = (server, area) => reeceContainers(global.REECE_ROSTER(), area)
  .map(pos => reeceChest(server, pos)).filter(chest => chest)
global.REECE_HOME_SPOT = (server, home) => reeceStandingSpot(reeceLevel(server), home)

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
  let level = reeceLevel(server)

  // Structures first. Never rebuild one that is there: the commands clear the space, chests and all.
  roster.build.forEach(structure => {
    let [x, y, z, block] = structure.check
    if (level.getBlock(x, y, z).id === block) return
    structure.commands.forEach(command => server.runCommandSilent(command))
    console.info(`[reece] build ${structure.name}`)
  })

  reeceAreaList(roster).forEach(area => reecePlaceArea(server, roster, area))

  if (!server.persistentData.getBoolean('reeceSeeded')) {
    let stored = 0
    global.REECE_SUPPLIES.forEach(([id, count]) => {
      if (reeceStore(server, roster, Item.of(id, count)).isEmpty()) {
        stored++
        console.info(`[reece] seed ${count} ${id}`)
      } else console.warn(`[reece] seed failed, no room for ${id}`)
    })
    // nothing stored (no chests, or all full): try again on the next setup
    if (stored > 0) server.persistentData.putBoolean('reeceSeeded', true)
  }

  roster.workers.forEach(entry => {
    if (!global.REECE_FIND(server, entry.id)) global.REECE_SPAWN_WORKER(server, entry)
  })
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
      let left = reeceStore(server, roster, stack)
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
  reeceTagged(server, 'reece_hireling').forEach(villager => {
    let quest = false
    villager.tags.forEach(tag => { if (String(tag).startsWith('fq_npc.')) quest = true })
    if (!quest) villager.discard()
  })
  reeceForceloads().forEach(([low, high]) =>
    server.runCommandSilent(`forceload remove ${low[0]} ${low[1]} ${high[0]} ${high[1]}`))
}

function reeceStatus(server) {
  let roster = global.REECE_ROSTER()
  let ready = global.REECE_READY(server)
  let lines = roster.workers.map(entry => {
    let worker = global.REECE_FIND(server, entry.id)
    if (!worker) return `${entry.id}: ${ready ? 'missing' : 'unloaded'}`
    // distance from the middle of the nearest of their areas
    let distance = Math.min.apply(null, [entry.area].concat(entry.extra_areas || []).map(a => {
      let dx = worker.x - (a.pos[0] + 1 - a.size[0] / 2)
      let dz = worker.z - (a.pos[2] + a.size[2] / 2)
      return Math.sqrt(dx * dx + dz * dz)
    }))
    return `${entry.id}: present, ${Math.round(distance)} blocks from their area`
  })
  lines.push(`noble: ${reeceTagged(server, 'reece_noble').length ? 'present' : ready ? 'missing' : 'unloaded'}`)
  let market = roster.workers.filter(w => w.area.type === 'workers:marketarea')[0].area
  lines.push(`storage: ${reeceTotals(server, roster, roster.storage)}`)
  lines.push(`market: ${reeceTotals(server, roster, market)}`)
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
    .then(Commands.literal('setup').executes(ctx => run(ctx, 'setup', reeceSetup)))
    .then(Commands.literal('teardown').executes(ctx => run(ctx, 'teardown', reeceTeardown)))
    .then(Commands.literal('status').executes(ctx => {
      reeceStatus(ctx.source.server).forEach(line => say(ctx, line))
      return 1
    })))
})

// So a hurt worker's attacker shows up in the log.
EntityEvents.hurt(event => {
  if (!event.entity.tags.contains('reece_worker')) return
  let attacker = event.source.actual
  console.info(`[reece] hurt ${event.entity.getName().getString()} by ${attacker ? attacker.type : event.source.type}`)
})
