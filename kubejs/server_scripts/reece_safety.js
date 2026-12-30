// Reece's safety net. Every 60 s, while the town is set up and its entities are loaded:
//   - removes extra copies of a worker (their belongings go to storage)
//   - replaces a worker missing for 2 checks in a row
//   - sends home a worker that has been away from its work and home for 10 minutes
//   - moves market earnings into town storage
//   - brings the villagers the hiring noble can use back up to the roster's villager_target
//   - tops storage up to a floor of food, emeralds and empty buckets
// Every action is a "[reece]" log line. State is in server.persistentData.reece. Ops only:
//   /reece debug        checks run, misses and away timers
//   /reece debug fast   send workers home after 1 minute instead of 10 (ends by itself; never saved)
//   /reece debug off    back to 10 minutes
//
// The only entities it moves or removes are tagged reece_worker, and never a quest character (fq_npc.*).
//
// Globals:
//   REECE_TICK(server)       one check, now
//   REECE_VILLAGERS(server)  how many villagers a hire at Reece's noble could use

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
const REECE_EMERALD_FLOOR = 8
const REECE_BUCKET_FLOOR = 4 // milk sales take buckets out of town
// A hire uses up an unemployed, grown villager within 32 blocks of the player, who stands by the noble.
const REECE_HIRE_REACH = 30
const REECE_VILLAGER_CAP = 3 // times villager_target: no more are added once the town has this many, jobs or not
const REECE_SHORT_REPEAT = 10 // checks before an unchanged "no room" warning is logged again
// the workers' own list of food they won't eat (FoodBlackList in recruits-server.toml)
let $ReeceRecruitsConfig = Java.loadClass('com.talhanation.recruits.config.RecruitsServerConfig')

let reeceTicks = 0
let reeceShort = '' // the last "no room" warning, and the check it was logged at
let reeceShortAt = 0
let reeceFastLeft = 0 // checks left in debug fast mode; in memory only, so a restart clears it

// {id: [workers tagged reece.<id>]}, quest characters excluded
function reeceSafetyWorkers(server, roster) {
  let found = {}
  roster.workers.forEach(entry => { found[entry.id] = [] })
  server.overworld().getEntities().forEach(e => {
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
  let [x, y, z] = roster.storage.pos
  let there = false
  server.overworld().getEntities().forEach(e => {
    if (e.tags.contains('reece_area') && String(e.type) === 'workers:storagearea' &&
      Math.abs(e.x - x - 0.5) < 0.6 && Math.abs(e.y - y) < 0.6 && Math.abs(e.z - z - 0.5) < 0.6) there = true
  })
  return there
}

function reeceFlat(entity, x, z) {
  let dx = entity.x - x
  let dz = entity.z - z
  return Math.sqrt(dx * dx + dz * dz)
}

// away from every one of their areas, and not at home
function reeceAway(worker, entry) {
  if (reeceFlat(worker, entry.home[0] + 0.5, entry.home[2] + 0.5) <= REECE_AT_HOME) return false
  return [entry.area].concat(entry.extra_areas || []).every(a =>
    // areas face south: west of pos and south of it
    reeceFlat(worker, a.pos[0] + 1 - a.size[0] / 2, a.pos[2] + a.size[2] / 2) >
      Math.max(a.size[0], a.size[2]) + REECE_AWAY_MARGIN)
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
      let left = global.REECE_STORE(server, stack)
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
  let [x, y, z] = entry.home
  server.overworld().getEntities().forEach(e => {
    if (String(e.type) === 'workers:homearea' && e.tags.contains('reece_area') &&
      Math.abs(e.x - x - 0.5) < 0.6 && Math.abs(e.y - y) < 0.6 && Math.abs(e.z - z - 0.5) < 0.6) {
      e.setResident(kept.uuid, kept.getName().getString())
    }
  })
  console.info(`[reece] dedupe ${entry.id} ${copies.length - 1}`)
  return kept
}

function reeceSendHome(server, entry, worker) {
  let [x, y, z] = global.REECE_HOME_SPOT(server, entry.home)
  worker.getNavigation().stop()
  worker.teleportTo(x, y, z)
  console.info(`[reece] sent home ${entry.id}`)
}

function reeceWorkers(server, roster, state) {
  let level = server.overworld()
  let found = reeceSafetyWorkers(server, roster)
  let missing = state.getCompound('missing')
  let away = state.getCompound('away')
  let uuids = state.getCompound('uuid')
  let limit = reeceFastLeft > 0 ? REECE_AWAY_FAST_TICKS : REECE_AWAY_TICKS

  roster.workers.forEach(entry => {
    let id = entry.id
    try {
      let copies = found[id]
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
  })

  state.put('missing', missing)
  state.put('away', away)
  state.put('uuid', uuids)
}

function reeceMarketToStorage(server, roster) {
  let market = roster.workers.filter(w => w.area.type === 'workers:marketarea')[0].area
  let moved = 0
  global.REECE_CONTAINERS(server, market).forEach(chest => {
    for (let slot = 0; slot < chest.getContainerSize(); slot++) {
      let stack = chest.getItem(slot)
      if (stack.isEmpty() || String(stack.id) !== 'minecraft:emerald') continue
      let left = global.REECE_STORE(server, stack)
      moved += stack.count - left.count
      chest.setItem(slot, left.isEmpty() ? Item.empty : left)
      chest.setChanged()
    }
  })
  if (moved) console.info(`[reece] market→storage ${moved}`)
}

function reeceTopUp(server, roster, state) {
  let nutrition = 0, emeralds = 0, buckets = 0
  let refused = []
  $ReeceRecruitsConfig.FoodBlackList.get().forEach(id => refused.push(String(id)))
  global.REECE_CONTAINERS(server, roster.storage).forEach(chest => {
    for (let slot = 0; slot < chest.getContainerSize(); slot++) {
      let stack = chest.getItem(slot)
      if (stack.isEmpty()) continue
      if (stack.isEdible() && refused.indexOf(String(stack.id)) < 0) nutrition += stack.getItem().getFoodProperties().getNutrition() * stack.count
      if (String(stack.id) === 'minecraft:emerald') emeralds += stack.count
      if (String(stack.id) === 'minecraft:bucket') buckets += stack.count
    }
  })

  // puts in `count` of an item and says how many fitted
  let add = (id, count) => count > 0 ? count - global.REECE_STORE(server, Item.of(id, count)).count : 0
  let food = Math.ceil((REECE_FOOD_FLOOR * REECE_BREAD_NUTRITION - nutrition) / REECE_BREAD_NUTRITION)
  let wanted = [Math.max(food, 0), Math.max(REECE_EMERALD_FLOOR - emeralds, 0), Math.max(REECE_BUCKET_FLOOR - buckets, 0)]
  if (!wanted.some(n => n > 0)) return
  let added = [add(REECE_TOPUP_FOOD, wanted[0]), add('minecraft:emerald', wanted[1]), add('minecraft:bucket', wanted[2])]
  let short = added.map((n, i) => wanted[i] - n)
  if (short.some(n => n > 0)) {
    let check = state.getInt('checks')
    if (String(short) !== reeceShort || check - reeceShortAt >= REECE_SHORT_REPEAT) {
      console.warn(`[reece] topup short: no room in town storage for food=${short[0]} emeralds=${short[1]} buckets=${short[2]}`)
      reeceShort = String(short)
      reeceShortAt = check
    }
  } else reeceShort = ''
  if (!added.some(n => n > 0)) return
  state.putInt('topups', state.getInt('topups') + 1)
  // a baked potato is one bread's worth, so food= reads in bread
  console.info(`[reece] topup food=${added[0]} emeralds=${added[1]} buckets=${added[2]}`)
}

// The town's ordinary villagers (not quest characters or anyone of Reece's crew): how many there are within the
// radius, and how many of those a hire could use.
function reeceVillagers(server, roster) {
  let [cx, , cz] = roster.centre
  let [nx, , nz] = roster.noble.pos
  let total = 0, hireable = 0
  server.overworld().getEntities().forEach(e => {
    if (!e.isAlive() || String(e.type) !== 'minecraft:villager' || reeceFlat(e, cx, cz) > roster.radius) return
    if (e.tags.contains('reece_worker') || e.tags.contains('reece_noble')) return
    let quest = false
    e.tags.forEach(tag => { if (String(tag).startsWith('fq_npc.')) quest = true })
    if (quest) return
    total++
    let nbt = e.nbt
    if (nbt.getInt('Age') >= 0 && String(nbt.getCompound('VillagerData').getString('profession')) === 'minecraft:none' &&
      Math.abs(e.x - nx - 0.5) <= REECE_HIRE_REACH && Math.abs(e.z - nz - 0.5) <= REECE_HIRE_REACH) hireable++
  })
  return { total: total, hireable: hireable }
}

global.REECE_VILLAGERS = server => reeceVillagers(server, global.REECE_ROSTER()).hireable

// Recruits uses up a villager for every hire, so hiring at Reece would slowly empty it (and the hire button needs
// more than two around). New ones arrive at the hiring hall.
function reeceRefill(server, roster) {
  let level = server.overworld()
  let [x, y, z] = roster.noble.pos
  if (!level.isLoaded(new BlockPos(x, y, z))) return
  let villagers = reeceVillagers(server, roster)
  let room = roster.villager_target * REECE_VILLAGER_CAP - villagers.total
  for (let n = Math.min(roster.villager_target - villagers.hireable, room); n > 0; n--) {
    let villager = level.createEntity('minecraft:villager')
    villager.setPosition(x + 0.5, y, z + 0.5)
    villager.spawn()
    console.info('[reece] villager +1')
  }
}

function reeceState(server) {
  return server.persistentData.getCompound('reece')
}

global.REECE_TICK = server => {
  let roster = global.REECE_ROSTER()
  let state = reeceState(server)
  state.putInt('checks', state.getInt('checks') + 1)
  server.persistentData.put('reece', state)

  // misses only count in a row: one seen before the town unloaded says nothing about now
  if (!global.REECE_READY(server)) state.remove('missing')
  else {
    if (!reeceSetUp(server, roster)) {
      // never set up, or torn down: start counting afresh next time
      state.remove('missing')
      state.remove('away')
      state.remove('uuid')
    } else {
      reeceWorkers(server, roster, state)
      reeceMarketToStorage(server, roster)
      reeceTopUp(server, roster, state)
      reeceRefill(server, roster)
    }
  }

  if (reeceFastLeft > 0 && --reeceFastLeft === 0) console.info('[reece] debug fast off')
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
  let { commands: Commands } = event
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
      .then(Commands.literal('off').executes(ctx => fast(ctx, 0)))))
})
