// Reece's safety net. Every 60 s, while the town is set up and its entities are loaded:
//   - removes extra copies of a worker (their belongings go to storage)
//   - replaces a worker missing for 2 checks in a row
//   - sends home a worker that has been away from its work and home for 10 minutes, or a courier that got stuck
//   - gives a meal from their store to a worker who can't get to one
//   - moves the stalls' earnings into the market store
//   - keeps villager_target hirelings (tagged reece_hireling) in the Hunters' Lodge for the noble to hire
//   - tops every store up to its floor: food and emeralds for wages, and the tools, seeds and saplings used there
//   - throws out what a store has far too much of, so it can't fill up with cobblestone
//   - restocks a pen that has nearly died out and opens the next room of a mine (reece_town.js, reece_mines.js)
// Every check also, town or no town, gives the stage fotf_hired_worker (a quest task) to each online player who owns a
// worker loaded in their level.
// Every action is a "[reece]" log line. State is in server.persistentData.reece. Ops only:
//   /reece debug        checks run, misses and away timers
//   /reece debug fast   send workers home after 1 minute instead of 10 (ends by itself; never saved)
//   /reece debug off    back to 10 minutes
//   /reece debug owns <player uuid>   would that owner get the stage, going by the command's level
//
// The only entities it moves or removes are tagged reece_worker or reece_hireling, never a quest character (fq_npc.*).
//
// Globals:
//   REECE_TICK(server)       one check, from now on: it is done bit by bit in the ticks that follow (creature_rounds.js). In one go it
//                            took up to half a second, and everyone on the server felt that
//   REECE_TOPUP(server)      tops up every store, at once; with true after it, a store at a time
//   REECE_VILLAGERS(server)  how many hirelings a hire at Reece's noble could use

const REECE_CHECK_TICKS = 1200
const REECE_MISSES = 2
const REECE_AWAY_TICKS = 12000
const REECE_AWAY_FAST_TICKS = 1200
const REECE_FAST_CHECKS = 10 // debug fast switches itself off after this many checks
const REECE_AWAY_MARGIN = 16
const REECE_AT_HOME = 8 // this close to home a worker is resting, not stuck
const REECE_FOOD_FLOOR = 16 // in bread
const REECE_BREAD_NUTRITION = 5
// Feeds like bread, but isn't a trade good: the merchant would carry bread off to the market and sell it.
const REECE_TOPUP_FOOD = 'minecraft:baked_potato'
const REECE_HUNGRY = 40 // below 50 the mod sends them for a meal; this low they aren't getting one
const REECE_PECKISH = 52
const REECE_SOON = 54 // about to go for a meal
const REECE_AT_TABLE = 2 // so many of one store's people may go at a time; the rest are served where they stand
const REECE_FULL = 90
const REECE_EMERALD_FLOOR = 8
const REECE_STORE_CAP = 256 // of any one item; the rest of a glut goes
const REECE_STORE_CAP_KEPT = 128 // of what a store is kept supplied with anyway: seed, wheat, fodder
const REECE_STORE_CAP_ONE = 8 // of what takes up a slot each: tools, buckets of milk
// A hire uses up an unemployed, grown villager within 32 blocks of the player, who stands by the noble.
const REECE_HIRE_REACH = 30
const REECE_SHORT_REPEAT = 10 // checks before an unchanged "no room" warning is logged again
const REECE_HIRELING_ROAM = 6 // how far they stroll from the roster's noble.centre
const REECE_HIRELING_STRAY = 14 // further than this they were carried off
const REECE_HIRED_STAGE = 'fotf_hired_worker'
// the workers' own list of food they won't eat (FoodBlackList in recruits-server.toml)
let $ReeceStack = Java.loadClass('net.minecraft.world.item.ItemStack')
let $ReeceRecruitsConfig = Java.loadClass('com.talhanation.recruits.config.RecruitsServerConfig')
let $ReeceHirelingParser = Java.loadClass('net.minecraft.nbt.TagParser')

let reeceTicks = 0
let reeceShort = {} // per store: the last "no room" warning, and the check it was logged at
let reeceStops = {} // per courier: where they were at the last check
let reeceNoRoomAt = 0 // the check the last "no room for a hireling" warning was logged at
let reeceFastLeft = 0 // checks left in debug fast mode; in memory only, so a restart clears it

// {id: [workers tagged reece.<id>]}, quest characters excluded
function reeceSafetyWorkers(server, roster) {
  let found = {}
  roster.workers.forEach(entry => { found[entry.id] = [] })
  global.REECE_FOLK(server.overworld()).forEach(e => {
    if (!e.isAlive() || !e.tags.contains('reece_worker')) return
    let tags = []
    e.tags.forEach(tag => tags.push(String(tag)))
    if (tags.some(tag => tag.startsWith('fq_npc.'))) return
    roster.workers.forEach(entry => {
      if (tags.indexOf('reece.' + entry.id) >= 0) found[entry.id].push(e)
    })
  })
  return found
}

// setup has run and teardown hasn't: the town's storage area is there
function reeceSetUp(server, roster) {
  let area = global.REECE_FIND_AREA(server, 'workers:storagearea', roster.stores.filter(s => s.id === 'market')[0].pos)
  return area != null && area.tags.contains('reece_area')
}

function reeceFlat(entity, x, z) {
  let dx = entity.x - x
  let dz = entity.z - z
  return Math.sqrt(dx * dx + dz * dz)
}

// away from every one of their areas, and not at home
function reeceAway(worker, entry) {
  if (reeceFlat(worker, entry.home[0] + 0.5, entry.home[2] + 0.5) <= REECE_AT_HOME) return false
  if (entry.route) { // always on the road, so away means not getting anywhere
    let last = reeceStops[entry.id]
    let stuck = last && reeceFlat(worker, last[0], last[1]) < 3
    reeceStops[entry.id] = [worker.x, worker.z]
    return Boolean(stuck)
  }
  return global.REECE_DISTANCE(worker, entry) > REECE_AWAY_MARGIN
}

// keeps the copy nearest home; the others hand their belongings to storage and go
function reeceDedupe(server, entry, copies) {
  let near = e => reeceFlat(e, entry.home[0] + 0.5, entry.home[2] + 0.5)
  copies.sort((a, b) => near(a) - near(b))
  let kept = copies[0]
  copies.slice(1).forEach(extra => {
    let carried = extra.getInventory()
    for (let slot = 0; slot < carried.getContainerSize(); slot++) {
      let stack = carried.getItem(slot)
      if (stack.isEmpty()) continue
      let left = global.REECE_STORE(server, stack, entry.store)
      if (!left.isEmpty()) extra.spawnAtLocation(left) // storage is full: leave it on the ground
      carried.setItem(slot, Item.empty)
    }
    // otherwise the storage area or market stall stays claimed by someone who no longer exists
    if (entry.entity === 'workers:storekeeper') extra.releaseStorage()
    if (entry.entity === 'workers:merchant' && extra.currentMarketArea) {
      extra.currentMarketArea.assignMerchant(kept.uuid, kept.getName().getString())
    }
    global.REECE_DISCARD_WORKER(server, extra)
  })
  // a copy that was spawned later took the bed
  let bed = global.REECE_FIND_AREA(server, 'workers:homearea', entry.home)
  if (bed && bed.tags.contains('reece_area')) bed.setResident(kept.uuid, kept.getName().getString())
  console.info(`[reece] dedupe ${entry.id} ${copies.length - 1}`)
  return kept
}

function reeceSendHome(server, entry, worker) {
  let [x, y, z] = global.REECE_HOME_SPOT(server, entry.home)
  worker.getNavigation().stop()
  worker.teleportTo(x, y, z)
  console.info(`[reece] sent home ${entry.id}`)
}

// Couriers with their bags full of goods, and anyone whose store is out of their reach, can't fetch a meal themselves.
// Neither can those in a crowd: people who ate together get hungry together, and would all push through one door.
function reeceFeed(server, roster, entry, worker, crowded) {
  // at bedtime sooner: hungry, they would walk to and fro between the store and their bed all night
  if (worker.getHunger() > (crowded ? REECE_SOON : worker.needsToSleep() ? REECE_PECKISH : REECE_HUNGRY)) return
  let refused = []
  $ReeceRecruitsConfig.FoodBlackList.get().forEach(id => refused.push(String(id)))
  let store = roster.stores.filter(s => s.id === entry.store)[0]
  let hunger = worker.getHunger()
  let eaten = 0
  global.REECE_CONTAINERS(server, store).forEach(chest => {
    for (let slot = 0; slot < chest.getContainerSize() && hunger < REECE_FULL; slot++) {
      let stack = chest.getItem(slot)
      while (!stack.isEmpty() && stack.isEdible() && refused.indexOf(String(stack.id)) < 0 && hunger < REECE_FULL) {
        hunger += stack.getItem().getFoodProperties().getNutrition() * 3
        stack.shrink(1)
        eaten++
        chest.setChanged()
      }
    }
  })
  if (!eaten) return
  worker.setHunger(Math.min(hunger, 100))
  console.info(`[reece] fed ${entry.id} ${eaten}`)
}

// The mod puts a worker out of their home when nobody has been seen asleep in it for an hour of play, as when the nights are
// skipped; and then no home is good enough for them, and at dusk they all stop wherever they are and stay there till morning.
// So their home stays theirs, asleep or not.
function reeceKeepHome(server, entry, worker) {
  let home = global.REECE_FIND_AREA(server, 'workers:homearea', entry.home)
  if (!home) return
  if (!home.isResidentOf(worker.uuid)) {
    home.setResident(worker.uuid, worker.getName().getString())
    home.setPlayerHome(true)
    console.info(`[reece] ${entry.id} has their home back`)
  } else home.updateResidentSeen()
  if (worker.homeAreaUUID == null || String(worker.homeAreaUUID) !== String(home.uuid)) worker.homeAreaUUID = home.uuid
}

function reeceWorkers(server, roster, state) {
  let level = server.overworld()
  let found = reeceSafetyWorkers(server, roster)
  let missing = state.getCompound('missing')
  let away = state.getCompound('away')
  let uuids = state.getCompound('uuid')
  let peckish = {} // per store
  let limit = reeceFastLeft > 0 ? REECE_AWAY_FAST_TICKS : REECE_AWAY_TICKS

  roster.workers.forEach(entry => global.IN_TURN('reece', () => {
    let id = entry.id
    try {
      let copies = found[id].filter(e => e.isAlive() && !e.isRemoved())
      if (!copies.length) {
        away.remove(id)
        // nobody can be called missing while their home isn't loaded
        if (!level.isLoaded(new BlockPos(entry.home[0], entry.home[1], entry.home[2]))) return
        let misses = missing.getInt(id) + 1
        if (misses < REECE_MISSES) {
          missing.putInt(id, misses)
          return
        }
        uuids.putString(id, global.REECE_SPAWN_WORKER(server, entry))
        missing.remove(id)
        console.info(`[reece] replaced ${id}`)
        return
      }

      missing.remove(id)
      let worker = copies.length > 1 ? reeceDedupe(server, entry, copies) : copies[0]
      uuids.putString(id, String(worker.uuid))
      reeceKeepHome(server, entry, worker)
      if (worker.getHunger() <= REECE_SOON) peckish[entry.store] = (peckish[entry.store] || 0) + 1
      reeceFeed(server, roster, entry, worker, (peckish[entry.store] || 0) > REECE_AT_TABLE)

      if (!reeceAway(worker, entry)) {
        away.remove(id)
        return
      }
      let ticks = away.getInt(id) + REECE_CHECK_TICKS
      if (ticks >= limit) {
        reeceSendHome(server, entry, worker)
        away.remove(id)
      } else away.putInt(id, ticks)
    } catch (e) {
      console.error(`[reece] safety ${id} failed: ${e}`)
    }
  }))

  global.IN_TURN('reece', () => {
    state.put('missing', missing)
    state.put('away', away)
    state.put('uuid', uuids)
  })
}

function reeceMarketToStorage(server, roster) {
  let moved = 0
  roster.workers.filter(w => w.trades).forEach(w => global.REECE_CONTAINERS(server, w.area).forEach(chest => {
    for (let slot = 0; slot < chest.getContainerSize(); slot++) {
      let stack = chest.getItem(slot)
      if (stack.isEmpty() || String(stack.id) !== 'minecraft:emerald') continue
      let left = global.REECE_STORE(server, stack, 'market')
      moved += stack.count - left.count
      chest.setItem(slot, left.isEmpty() ? Item.empty : left)
      chest.setChanged()
    }
  }))
  if (moved) console.info(`[reece] market→storage ${moved}`)
}

// how much of this a store may hold
function reeceStoreCap(stack, id) {
  let roster = global.REECE_ROSTER()
  if (roster.caps[id]) return roster.caps[id]
  let floor = 0
  roster.stores.forEach(store => { floor = Math.max(floor, store.floors[id] || 0) })
  if (stack.getMaxStackSize() === 1) return Math.max(floor, REECE_STORE_CAP_ONE)
  return floor ? Math.max(2 * floor, REECE_STORE_CAP_KEPT) : REECE_STORE_CAP
}

// One store: count, throw out the glut, put broken stacks together, then fill up to its floors. Returns whether anything
// was added.
function reeceTopUpStore(server, store, refused, check) {
  let caps = {}
  let open = {} // per item: the stack there is still room on, and its chest
  let nutrition = 0
  let counts = {}
  let dropped = 0
  global.REECE_CONTAINERS(server, store).forEach(chest => {
    for (let slot = 0; slot < chest.getContainerSize(); slot++) {
      let stack = chest.getItem(slot)
      if (stack.isEmpty()) continue
      let id = String(stack.id)
      if (caps[id] == null) caps[id] = reeceStoreCap(stack, id)
      let spare = (counts[id] || 0) + stack.count - caps[id]
      if (spare > 0 && id !== 'minecraft:emerald' && !(stack.getMaxStackSize() === 1 && (stack.isEnchanted() || stack.hasCustomHoverName()))) { // one of a kind stays
        let gone = Math.min(spare, stack.count)
        stack.shrink(gone)
        chest.setChanged()
        dropped += gone
      }
      counts[id] = (counts[id] || 0) + stack.count
      if (!stack.isEmpty() && stack.isEdible() && refused.indexOf(id) < 0) nutrition += stack.getItem().getFoodProperties().getNutrition() * stack.count
      if (stack.isEmpty() || stack.count >= stack.getMaxStackSize()) continue
      let part = open[id]
      if (part && $ReeceStack.isSameItemSameTags(part.stack, stack)) {
        let moved = Math.min(stack.count, part.stack.getMaxStackSize() - part.stack.count)
        part.stack.grow(moved)
        stack.shrink(moved)
        part.chest.setChanged()
        chest.setChanged()
      }
      if (!stack.isEmpty()) open[id] = { stack: stack, chest: chest }
    }
  })
  if (dropped) console.info(`[reece] ${store.id} cleared out ${dropped}`)

  let wanted = [[REECE_TOPUP_FOOD, Math.ceil((REECE_FOOD_FLOOR * REECE_BREAD_NUTRITION - nutrition) / REECE_BREAD_NUTRITION)],
    ['minecraft:emerald', REECE_EMERALD_FLOOR - (counts['minecraft:emerald'] || 0)]]
  Object.keys(store.floors).forEach(id => wanted.push([id, store.floors[id] - (counts[id] || 0)]))
  let added = []
  let short = []
  wanted.filter(w => w[1] > 0).forEach(([id, count]) => {
    let left = count
    while (left > 0) { // tools don't stack
      let stack = Item.of(id, 1)
      stack.setCount(Math.min(left, stack.getMaxStackSize()))
      let put = stack.count - global.REECE_STORE(server, stack, store.id).count
      left -= put
      if (put < stack.count) break
    }
    let name = id.replace('minecraft:', '')
    if (count > left) added.push(`${count - left} ${name}`)
    if (left > 0) short.push(`${left} ${name}`)
  })
  if (short.length) {
    let last = reeceShort[store.id]
    if (!last || last.text !== short.join(', ') || check - last.at >= REECE_SHORT_REPEAT) {
      console.warn(`[reece] topup short: no room in ${store.id} for ${short.join(', ')}`)
      reeceShort[store.id] = { text: short.join(', '), at: check }
    }
  } else delete reeceShort[store.id]
  // a baked potato is one bread's worth of food
  if (added.length) console.info(`[reece] topup ${store.id}: ${added.join(', ')}`)
  return added.length > 0
}

global.REECE_TOPUP = (server, inTurn) => {
  let state = reeceState(server)
  let refused = []
  $ReeceRecruitsConfig.FoodBlackList.get().forEach(id => refused.push(String(id)))
  let added = false
  let turn = job => inTurn ? global.IN_TURN('reece', job) : job()
  global.REECE_ROSTER().stores.forEach(store => turn(() => {
    if (reeceTopUpStore(server, store, refused, state.getInt('checks'))) added = true
  }))
  turn(() => {
    if (added) state.putInt('topups', state.getInt('topups') + 1)
    server.persistentData.put('reece', state)
  })
}

function reeceQuest(entity) {
  let quest = false
  entity.tags.forEach(tag => { if (String(tag).startsWith('fq_npc.')) quest = true })
  return quest
}

// The owners (UUID strings) of the workers loaded in a level. Soldiers are another mod's namespace and don't count,
// and Reece's own crew belong to roster.owner, which is no player.
function reeceWorkerOwners(level) {
  let owners = {}
  level.getEntities().forEach(e => {
    if (!e.isAlive() || String(e.type).indexOf('workers:') !== 0) return
    let nbt = e.nbt
    if (nbt.getBoolean('isOwned') && nbt.hasUUID('OwnerUUID')) owners[String(nbt.getUUID('OwnerUUID'))] = true
  })
  return owners
}

// The stage stays on the player, so someone who hires before taking the quest completes it on accepting.
function reeceHiredStage(server) {
  let owners = {} // per level, so each is searched once
  server.players.forEach(player => {
    if (player.stages.has(REECE_HIRED_STAGE)) return
    let dimension = String(player.level.dimension)
    if (!owners[dimension]) owners[dimension] = reeceWorkerOwners(player.level)
    if (!owners[dimension][String(player.uuid)]) return
    player.stages.add(REECE_HIRED_STAGE)
    console.info(`[reece] hired stage ${player.username}`)
  })
}

// The loaded villagers this feature spawned for hiring. A hire replaces one with a new entity, without the tag.
function reeceHirelings(server) {
  return global.CREATURES_OF(server.overworld(), 'minecraft:villager').filter(e => e.isAlive() && e.tags.contains('reece_hireling') && !reeceQuest(e))
}

// hirelings the hire screen would count for a player at the noble: grown, without a job, within reach
global.REECE_VILLAGERS = server => {
  let [x, , z] = global.REECE_ROSTER().noble.pos
  return reeceHirelings(server).filter(e => {
    let nbt = e.nbt
    return nbt.getInt('Age') >= 0 &&
      String(nbt.getCompound('VillagerData').getString('profession')) === 'minecraft:none' &&
      Math.abs(e.x - x - 0.5) <= REECE_HIRE_REACH && Math.abs(e.z - z - 0.5) <= REECE_HIRE_REACH
  }).length
}

// Gives a hireling something to do. A villager's own brain would find a job, a bed or a partner, so it is emptied and
// replaced with plain goals: stroll around the lodge, look at players and each other. The game rebuilds the brain
// whenever it loads a villager, so this runs each time one joins the world.
function reeceEnliven(villager) {
  let load = name => Java.loadClass('net.minecraft.world.entity.' + name)
  let $Stroll = load('ai.goal.WaterAvoidingRandomStrollGoal')
  let $Return = load('ai.goal.MoveTowardsRestrictionGoal')
  let $Float = load('ai.goal.FloatGoal')
  let $LookAt = load('ai.goal.LookAtPlayerGoal')
  let $LookAround = load('ai.goal.RandomLookAroundGoal')
  let [x, y, z] = global.REECE_ROSTER().noble.centre
  villager.getBrain().removeAllBehaviors()
  villager.restrictTo(new BlockPos(x, y, z), REECE_HIRELING_ROAM)
  let goals = villager.goalSelector
  goals.addGoal(0, new $Float(villager))
  goals.addGoal(1, new $Return(villager, 0.5))
  goals.addGoal(2, new $LookAt(villager, load('player.Player'), 5))
  goals.addGoal(3, new $Stroll(villager, 0.45))
  goals.addGoal(4, new $LookAt(villager, load('npc.Villager'), 5))
  goals.addGoal(5, new $LookAround(villager))
}

EntityEvents.spawned('minecraft:villager', event => {
  let villager = event.entity
  if (villager.level.clientSide || !villager.tags.contains('reece_hireling') || reeceQuest(villager)) return
  try {
    reeceEnliven(villager)
  } catch (e) {
    console.error(`[reece] hireling goals failed: ${e}`)
  }
})

// Recruits uses up a villager for every hire, and the hire button needs more than two unemployed ones around. The
// roster's spots are where new ones appear; one that ends up well away from the lodge is put back, which keeps their
// number at the target.
function reeceRefill(server, roster, state) {
  let level = server.overworld()
  let on = (e, spot) => Math.abs(e.y - spot[1]) < 1 && reeceFlat(e, spot[0] + 0.5, spot[2] + 0.5) < 0.6
  let hirelings = reeceHirelings(server)
  hirelings.filter(e => e.goalSelector.getAvailableGoals().isEmpty()).forEach(e => reeceEnliven(e)) // or they only stand there
  let free = roster.noble.spots.filter(([x, y, z]) =>
    level.getBlock(x, y - 1, z).id !== 'minecraft:air' && level.getBlock(x, y, z).id === 'minecraft:air' &&
    level.getBlock(x, y + 1, z).id === 'minecraft:air' && !hirelings.some(e => on(e, [x, y, z])))

  // a zombie would otherwise make one a motionless zombie villager that has lost its tag
  hirelings.filter(e => !e.nbt.getBoolean('Invulnerable')).forEach(e => {
    e.setInvulnerable(true)
    console.info('[reece] villager protected')
  })

  let [hallX, hallY, hallZ] = roster.noble.centre
  hirelings.filter(e => e.isPassenger() || Math.abs(e.y - hallY) > 6 ||
    reeceFlat(e, hallX + 0.5, hallZ + 0.5) > REECE_HIRELING_STRAY).forEach(stray => {
    if (!free.length) return
    let [x, y, z] = free.shift()
    stray.stopRiding()
    stray.teleportTo(x + 0.5, y, z + 0.5)
    console.info('[reece] villager back')
  })

  let missing = roster.villager_target - hirelings.length
  while (missing > 0 && free.length) {
    let [x, y, z] = free.shift()
    let villager = level.createEntity('minecraft:villager')
    villager.mergeNbt($ReeceHirelingParser.parseTag('{PersistenceRequired:1b,Invulnerable:1b,Tags:["reece_hireling"]}'))
    villager.setPosition(x + 0.5, y, z + 0.5)
    villager.spawn()
    console.info('[reece] villager +1')
    missing--
  }
  let check = state.getInt('checks')
  if (missing > 0 && (!reeceNoRoomAt || check - reeceNoRoomAt >= REECE_SHORT_REPEAT)) {
    console.warn(`[reece] villager short: no free spot in the lodge for ${missing}`)
    reeceNoRoomAt = check
  }
}

function reeceState(server) {
  return server.persistentData.getCompound('reece')
}

global.REECE_TICK = server => {
  if (global.IN_TURN_WAITING('reece')) return // still at the last one
  let roster = global.REECE_ROSTER()
  let state = reeceState(server)
  let turn = job => global.IN_TURN('reece', job)
  state.putInt('checks', state.getInt('checks') + 1)
  server.persistentData.put('reece', state)

  // before the town's guards: a hired worker counts wherever it is
  turn(() => reeceHiredStage(server))

  turn(() => {
    // misses only count in a row: one seen before the town unloaded says nothing about now
    if (!global.REECE_READY(server)) return state.remove('missing')
    if (!reeceSetUp(server, roster)) {
      // never set up, or torn down: start counting afresh next time
      state.remove('missing')
      state.remove('away')
      state.remove('uuid')
      return
    }
    turn(() => reeceWorkers(server, roster, state))
    turn(() => global.REECE_AREAS_BACK(server))
    turn(() => reeceMarketToStorage(server, roster))
    turn(() => global.REECE_MINES(server)) // first: what comes up by the lift counts for the stores
    turn(() => global.REECE_TOPUP(server, true))
    turn(() => global.REECE_UPKEEP(server))
    turn(() => reeceRefill(server, roster, state))
  })

  turn(() => { if (reeceFastLeft > 0 && --reeceFastLeft === 0) console.info('[reece] debug fast off') })
}

// nor does one from before a restart
ServerEvents.loaded(event => {
  reeceState(event.server).remove('missing')
})

ServerEvents.tick(event => {
  if (++reeceTicks < REECE_CHECK_TICKS) return
  reeceTicks = 0
  try {
    global.REECE_TICK(event.server)
  } catch (e) {
    console.error(`[reece] safety check failed: ${e}`)
  }
})

ServerEvents.commandRegistry(event => {
  let { commands: Commands, arguments: Arguments } = event
  let say = (ctx, text) => ctx.source.sendSuccess(Text.of(text), false)
  let report = ctx => {
    let state = reeceState(ctx.source.server)
    let list = key => {
      let compound = state.getCompound(key)
      let parts = []
      global.REECE_ROSTER().workers.forEach(w => {
        if (compound.contains(w.id)) parts.push(`${w.id}:${compound.getInt(w.id)}`)
      })
      return parts.join(',') || 'none'
    }
    let roster = global.REECE_ROSTER()
    say(ctx, `safety: checks=${state.getInt('checks')} topups=${state.getInt('topups')} ` +
      `villagers=${global.REECE_VILLAGERS(ctx.source.server)}/${roster.villager_target} ` +
      `fast=${reeceFastLeft > 0 ? 'on' : 'off'} missing=${list('missing')} away=${list('away')}`)
    return 1
  }
  let fast = (ctx, checks) => {
    reeceFastLeft = checks
    console.info(`[reece] debug fast ${checks ? 'on' : 'off'}`)
    return report(ctx)
  }
  // Brigadier merges this with the /reece in reece_setup.js
  event.register(Commands.literal('reece').requires(src => src.hasPermission(2))
    .then(Commands.literal('debug').requires(src => src.hasPermission(2)).executes(report)
      .then(Commands.literal('fast').executes(ctx => fast(ctx, REECE_FAST_CHECKS)))
      .then(Commands.literal('off').executes(ctx => fast(ctx, 0)))
      .then(Commands.literal('owns').then(Commands.argument('uuid', Arguments.STRING.create(event)).executes(ctx => {
        let uuid = String(Arguments.STRING.getResult(ctx, 'uuid'))
        say(ctx, `owns a worker: ${reeceWorkerOwners(ctx.source.level)[uuid] ? 'yes' : 'no'}`)
        return 1
      })))))
})
