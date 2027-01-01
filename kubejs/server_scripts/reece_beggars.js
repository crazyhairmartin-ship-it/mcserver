// Two beggars who live in the camp above Reece's west end.
//
// By day they walk into town and sit on a bench or chair where people pass: one place in the morning, another in the afternoon;
// where every seat is taken they stand with their back to a wall. Towards evening, or when it rains, they go back to the seats by
// their fire. At night each sleeps in one of the beds or sleeping bags of the camp. They never sit on the bare ground: that looks
// wrong on a villager (Dylan: "only 2 beggars they also look really weird when sitting and arent using the actual seats").
// Hand them something to eat, or an emerald, with a right-click, and they thank you. They have no trade and nothing hurts them.
// Dylan, 2026-12-31: "can you add some beggar villagers and make their home where im standing".
//
// `/kubejs custom_command reece_beggars` writes where they are to the server log.

const REECE_CAMP = [3259, 78, -4185]
const REECE_CAMP_REACH = 12 // their beds are this near
const REECE_BEGGARS = ['Corby', 'Maud']
const REECE_BEG_SPOTS = [ // about where; they look for a seat near there
  [3370, 66, -4146], [3394, 67, -4146], [3380, 67, -4125], [3404, 63, -4106], [3471, 65, -4124], [3413, 69, -4197], [3439, 65, -4148], [3420, 65, -4070],
]
const REECE_BEG_HOURS = [[1300, 6200], [6200, 10800]]
const REECE_BEGGAR_BED = [12800, 23400]
const REECE_BEGGAR_GIFTS = /^minecraft:(emerald|gold_ingot|gold_nugget|iron_ingot|iron_nugget)$/

let $ReeceBegMemory = Java.loadClass('net.minecraft.world.entity.ai.memory.MemoryModuleType')
let $ReeceBegPos = Java.loadClass('net.minecraft.core.GlobalPos')
let $ReeceBegSchedule = Java.loadClass('net.minecraft.world.entity.schedule.Schedule')
let $ReeceBegPaths = Java.loadClass('net.minecraft.world.level.pathfinder.BlockPathTypes')
let $ReeceBegParser = Java.loadClass('net.minecraft.nbt.TagParser')

let reeceBeggars = {} // name: { who, doing, spot, yaw, bed, lost, asked }
let reeceBegTicks = 0
let reeceBegMissing = 0
let reeceBegQuiet = 0

function reeceBegLoaded(level, at) {
  return level.isLoaded(new BlockPos(at[0], at[1], at[2]))
}

function reeceBegRoll(server) {
  let level = server.overworld()
  let there = {}
  global.REECE_FOLK(level).forEach(e => {
    if (!e.isAlive() || !e.tags.contains('reece_beggar')) return
    if (!REECE_BEGGARS.some(name => e.tags.contains('reece_beggar.' + name))) return e.discard() // there were four once
    REECE_BEGGARS.forEach(name => {
      if (!e.tags.contains('reece_beggar.' + name)) return
      if (there[name]) return e.discard() // one of each
      there[name] = reeceBeggars[name] && String(reeceBeggars[name].who.uuid) === String(e.uuid) ? reeceBeggars[name] : { who: e, doing: '' }
      there[name].who = e
      e.setPathfindingMalus($ReeceBegPaths.TRAPDOOR, -1)
      e.getBrain().setSchedule($ReeceBegSchedule.EMPTY) // or they would look for a bed in town at night
    })
  })
  reeceBeggars = there
  if (!reeceBegLoaded(level, REECE_CAMP)) return server.runCommandSilent(`forceload add ${REECE_CAMP[0] - 11} ${REECE_CAMP[2] - 7} ${REECE_CAMP[0] + 21} ${REECE_CAMP[2] + 9}`)
  let missing = REECE_BEGGARS.filter(name => !there[name])
  if (!missing.length || REECE_BEG_SPOTS.some(at => !reeceBegLoaded(level, at))) return reeceBegMissing = 0
  if (++reeceBegMissing < 3) return
  reeceBegMissing = 0
  missing.forEach((name, n) => {
    let spot = reeceBegFire(level, REECE_BEGGARS.indexOf(name)) || REECE_CAMP
    let e = level.createEntity('minecraft:villager')
    e.mergeNbt($ReeceBegParser.parseTag(`{PersistenceRequired:1b,Invulnerable:1b,VillagerData:{profession:"minecraft:nitwit",level:1,type:"minecraft:swamp"},Tags:["reece_beggar","reece_beggar.${name}"]}`))
    e.setPosition(spot[0] + 0.5, spot[1], spot[2] + 0.5)
    e.setCustomName(Text.of(name))
    e.spawn()
  })
  console.info(`[reece] beggars +${missing.length}`)
}

// the n-th place round the campfire, two steps away from it; or null
function reeceBegFire(level, n) {
  let fire = reeceBegFireAt(level)
  let around = [[2, 0], [-1, -2], [1, 2], [-2, 1], [2, -1], [-2, -1], [0, -2], [0, 2], [2, 1], [1, -2]]
  let free = around.map(d => global.REECE_OPEN_SPOT(level, fire[0] + d[0], fire[1], fire[2] + d[1])).filter(at => at && !/_bag|bed$/.test(String(level.getBlock(at[0], at[1], at[2]).id)))
  return free[n] || null
}

function reeceBegFireAt(level) { // wherever it stands in the camp
  if (reeceBegFireSpot && /campfire$/.test(String(level.getBlock(reeceBegFireSpot[0], reeceBegFireSpot[1], reeceBegFireSpot[2]).id))) return reeceBegFireSpot
  reeceBegFireSpot = reeceBegFind(level, (id, state) => /campfire$/.test(id))[0] || null
  return reeceBegFireSpot || REECE_CAMP
}
let reeceBegFireSpot = null

function reeceBegFind(level, test) {
  let found = []
  for (let d = 0; d <= REECE_CAMP_REACH; d++) for (let x = -d; x <= d; x++) for (let z = -d; z <= d; z++) {
    if (Math.max(Math.abs(x), Math.abs(z)) !== d) continue
    for (let y = -2; y <= 4; y++) {
      let block = level.getBlock(REECE_CAMP[0] + x, REECE_CAMP[1] + y, REECE_CAMP[2] + z)
      if (test(String(block.id), String(block.blockState))) found.push([block.x, block.y, block.z])
    }
  }
  return found
}

// a spot near there with something to lean on: [x, y, z, yaw]
function reeceBegSpot(level, near, name, day) {
  let found = []
  for (let x = -5; x <= 5; x++) for (let z = -5; z <= 5; z++) {
    let at = global.REECE_OPEN_SPOT(level, near[0] + x, near[1], near[2] + z)
    if (!at || !level.getBlockState(new BlockPos(at[0], at[1] - 1, at[2])).isCollisionShapeFullBlock(level, new BlockPos(at[0], at[1] - 1, at[2]))) continue
    let back = [[0, -1, 0], [0, 1, 180], [-1, 0, -90], [1, 0, 90]].filter(d => { // the wall behind, and room in front
      let wall = new BlockPos(at[0] + d[0], at[1], at[2] + d[1])
      let id = String(level.getBlock(wall).id)
      if (/door|gate|stairs|slab|chest|barrel/.test(id) || !level.getBlockState(wall).isCollisionShapeFullBlock(level, wall)) return false
      let front = global.REECE_OPEN_SPOT(level, at[0] - d[0], at[1], at[2] - d[1])
      return front && front[1] === at[1] && global.REECE_OPEN_SPOT(level, at[0] - 2 * d[0], at[1], at[2] - 2 * d[1])
    })[0]
    if (back) found.push([at[0], at[1], at[2], back[2]])
  }
  return found.length ? found[global.REECE_CHANCE(name, day) % found.length] : null
}

// what each should be doing now
function reeceBegPlan(name, n, day, hour, dry) {
  if (hour >= REECE_BEGGAR_BED[0] && hour < REECE_BEGGAR_BED[1]) return 'night'
  let part = REECE_BEG_HOURS.findIndex(h => hour >= h[0] && hour < h[1])
  if (!dry || part < 0) return 'fire'
  // two different spots, others in the afternoon, and others tomorrow
  return 'beg ' + (n * 2 + part + day * 3) % REECE_BEG_SPOTS.length
}

// their mind is on where they are going, not on an empty bed in town
function reeceBegMind(who, to) {
  let brain = who.getBrain()
  let home = brain.getMemory($ReeceBegMemory.HOME)
  if (home.isPresent()) {
    let pos = home.get().pos()
    if (pos.x === to[0] && pos.y === to[1] && pos.z === to[2]) return
    who.releasePoi($ReeceBegMemory.HOME)
  }
  brain.setMemory($ReeceBegMemory.HOME, $ReeceBegPos.of(who.level.dimensionKey, new BlockPos(to[0], to[1], to[2])))
}

function reeceBegUp(b) {
  if (!b.bed) return
  if (b.who.isSleeping()) b.who.stopSleeping()
  b.who.setNoAi(false)
  b.bed = null
}

function reeceBegByFire(b, level, n) {
  let fire = reeceBegFireAt(level)
  if (reeceBegSeat(b, fire, 5)) return
  b.seat = null
  b.spot = reeceBegFire(level, n) || REECE_CAMP
  b.yaw = Math.atan2(-(fire[0] - b.spot[0]), fire[2] - b.spot[2]) * 57.29578
}

// a free seat near there: b.seat and b.spot; false if there is none
function reeceBegSeat(b, near, reach) {
  let found = global.REECE_SEAT_NEAR(b.who, near, reach, [near[0] - reach, near[2] - reach, 2 * reach + 1, 2 * reach + 1])
  if (!found) return false
  b.seat = found.seat
  b.spot = found.stand
  return true
}

function reeceBegOne(name, n, level, day, hour, dry, players) {
  let b = reeceBeggars[name]
  let who = b.who
  let id = String(who.uuid)
  let plan = reeceBegPlan(name, n, day, hour, dry)
  if (plan !== b.doing) {
    reeceBegUp(b)
    if (who.isNoAi()) who.setNoAi(false) // the server stopped while they slept
    global.REECE_STAND(id)
    b.doing = plan
    b.spot = null
    b.seat = null
    b.settled = false
    b.lost = 0
    if (plan === 'night') {
      let beds = reeceBegFind(level, (block, state) => /(_bed|sleeping_bag\w*)$/.test(block) && /part=head/.test(state))
      if (beds[n]) {
        b.pillow = beds[n]
        b.spot = [0, 1, 2, 3, 4, 5, 6, 7].map(i => [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]][i])
          .map(d => global.REECE_OPEN_SPOT(level, b.pillow[0] + d[0], b.pillow[1], b.pillow[2] + d[1])).filter(at => at && at[1] === b.pillow[1])[0] || b.pillow
      } else b.pillow = null
    } else b.pillow = null
    if (plan.startsWith('beg')) {
      let near = REECE_BEG_SPOTS[Number(plan.split(' ')[1])]
      if (!reeceBegSeat(b, near, 9)) {
        let at = reeceBegSpot(level, near, name, day)
        b.spot = at ? [at[0], at[1], at[2]] : near
        b.yaw = at ? at[3] : 0
      }
    }
    if (!b.spot) reeceBegByFire(b, level, n)
  }
  if (b.bed) {
    if (!who.isSleeping()) reeceBegUp(b) // someone took the bed away
    else return
  }
  if (global.REECE_SEATED(id)) return reeceBegMind(who, b.spot)
  if (who.isPassenger() || global.REECE_DAYS_AWAY(who) || global.REECE_TALKING(id)) return
  reeceBegMind(who, b.spot)
  if (global.REECE_DAYS_FAR(who, b.spot) < 1.3) {
    global.REECE_DAYS_REST(who)
    if (b.pillow) {
      let pos = new BlockPos(b.pillow[0], b.pillow[1], b.pillow[2])
      if (global.REECE_BED_FREE(level, b.pillow)) {
        who.getNavigation().stop()
        who.setNoAi(true) // awake, their mind would get them up again
        who.startSleeping(pos)
        who.setPosition(b.pillow[0] + 0.5, b.pillow[1] + (/_bed$/.test(String(level.getBlock(pos).id)) ? 0.6875 : 0.3), b.pillow[2] + 0.5)
        b.bed = b.pillow
        return
      }
      b.pillow = null // a player lies there: they sit by the fire
      return reeceBegByFire(b, level, n)
    }
    if (b.seat) {
      if (global.REECE_SIT(who, b.seat, b.spot)) return
      if (plan.startsWith('beg')) b.doing = '' // someone was quicker: another seat
      else reeceBegByFire(b, level, n)
      return
    }
    if (!b.settled) {
      who.setYaw(b.yaw)
      who.setYBodyRot(b.yaw)
      who.setYHeadRot(b.yaw)
      b.settled = true
    }
    return
  }
  if (global.REECE_DAYS_WALK(who, b.spot, 0.45, 0)) return b.lost = 0
  if (b.seat && plan.startsWith('beg') && b.lost > 8) return b.doing = '' // no way to that seat: another
  if (++b.lost < 60 || players.some(p => p.distanceToEntity(who) < 24)) return
  who.setPosition(b.spot[0] + 0.5, b.spot[1], b.spot[2] + 0.5) // no way there for a minute, and nobody to see it
  console.info(`[reece] ${name} had no way to ${b.spot.join(' ')}`)
  b.lost = 0
}

ItemEvents.entityInteracted(event => {
  let who = event.target
  if (!who.tags.contains('reece_beggar')) return
  let player = event.player
  if (player.level.clientSide || String(event.hand) !== 'MAIN_HAND') return
  let item = event.item
  let food = !item.isEmpty() && item.isEdible()
  if (food || REECE_BEGGAR_GIFTS.test(String(item.id))) {
    let given = String(item.id)
    if (!player.creative) item.shrink(1)
    if (food) {
      who.setItemSlot('mainhand', Item.of(given))
      who.setDropChance('mainhand', 0)
      event.server.scheduleInTicks(160, () => { if (who.isAlive()) who.setItemSlot('mainhand', Item.empty) })
    }
    global.REECE_DAYS_LOOK(who, player)
    global.REECE_SAY(who, food ? 'beggarFood' : 'beggarCoin')
    event.server.runCommandSilent(`execute positioned ${who.x} ${who.y + 1.6} ${who.z} run particle minecraft:heart ~ ~ ~ 0.3 0.2 0.3 0 4`)
    event.server.runCommandSilent(`execute positioned ${who.x} ${who.y + 1} ${who.z} run playsound minecraft:entity.villager.yes neutral @a[distance=..16] ~ ~ ~ 0.8 0.95`)
  } else global.REECE_SAY(who, 'beggarAsk')
  event.cancel()
})

ServerEvents.customCommand('reece_beggars', event => {
  REECE_BEGGARS.forEach(name => {
    let b = reeceBeggars[name]
    if (!b) return console.info(`[reece] ${name} is not here`)
    console.info(`[reece] ${name} ${b.doing}${b.bed ? ' (asleep)' : global.REECE_SEATED(String(b.who.uuid)) ? ' (seated)' : ''} ${Math.floor(b.who.x)} ${Math.floor(b.who.y)} ${Math.floor(b.who.z)} to ${b.spot ? b.spot.join(' ') : '?'}`)
  })
})

ServerEvents.tick(event => {
  if (++reeceBegTicks % 20 !== 5) return
  let server = event.server
  if (!server.persistentData.getBoolean('reeceTown')) return
  try {
    if (reeceBegTicks % 200 === 5) reeceBegRoll(server)
    let level = server.overworld()
    let time = Number(level.getDayTime())
    let players = level.getPlayers()
    let dry = !level.isRaining()
    REECE_BEGGARS.forEach((name, n) => {
      let b = reeceBeggars[name]
      if (b && b.who.isAlive() && !b.who.isRemoved()) reeceBegOne(name, n, level, Math.floor(time / 24000), time % 24000, dry, players)
    })
  } catch (e) {
    if (reeceBegTicks > reeceBegQuiet) console.error(`[reece] beggars failed: ${e}`)
    if (reeceBegTicks > reeceBegQuiet) reeceBegQuiet = reeceBegTicks + 1200
  }
})
