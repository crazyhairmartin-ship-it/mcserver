// The named characters of Reece move about a little: they shift around their own spot, turn to whoever comes near, and most of
// them go somewhere for a while once or twice a day. Most of the day they are at their post, where players know to find them.
// Dylan, 2026-12-31: "id also liek to add a bit of movement and routines to quest npcs".
//
// They stay what they are (tags fq_npc, fq_npc.<id>; quest_npcs.js): invulnerable, silent, same trade, and a right-click talks to
// them wherever they are. They have no mind of their own (NoAI) except while they walk; then it is switched on, and off again on
// arrival. Their post is remembered on them (reecePost); placing one anew with /questnpc gives it a new post.
// Only villagers walk; the others only turn their heads.
//
// `/kubejs custom_command reece_characters` writes where they are to the server log; `reece_characters_home` sends all of
// them back to their posts at once.

const REECE_ROUNDS = { // from, to (of the day), where, what they look at; seats: they sit down there if they can
  maren: [[4200, 5600, [3381, 67, -4131], [3379, 68, -4129]], [8800, 9900, [3407, 63, -4107], [3409, 64, -4106]], [11200, 13000, 'tavern']],
  corvin: [[6800, 8000, [3382, 67, -4146], [3388, 68, -4151]], [11400, 13400, 'tavern']],
  rue: [[3000, 4100, [3286, 70, -4117], [3282, 70, -4116]], [8000, 9400, [3303, 70, -4143], [3301, 71, -4146]]],
  wren: [[5000, 6200, [3377, 67, -4127], [3379, 68, -4129]], [9200, 10300, [3411, 63, -4105], [3409, 64, -4106]]],
  edda: [[4600, 5900, [3407, 63, -4105], [3409, 64, -4106]], [9000, 10000, [3400, 63, -4082], [3403, 64, -4080]]],
  bram: [[2200, 3500, [3377, 67, -4147], [3375, 68, -4151]], [11300, 13000, 'tavern']],
  odile: [[4000, 5400, [3389, 67, -4144], [3388, 68, -4141]], [9000, 10100, [3405, 63, -4079], [3403, 64, -4080]]],
  olsen: [[3000, 4400, [3387, 67, -4144], [3388, 68, -4141]], [11200, 13100, 'tavern']],
  vesna: [[6400, 7600, [3396, 67, -4144], [3397, 68, -4141]], [11000, 13200, 'guild']],
  juniper: [[2400, 3700, [3383, 67, -4145], [3375, 68, -4141]], [7200, 8300, [3423, 65, -4071], [3427, 65, -4062]]],
  dagna: [[5000, 6100, [3380, 69, -4173], [3378, 70, -4177]]],
  orrin: [[6000, 7900, 'library']],
  hesk: [[3200, 4400, [3376, 67, -4147], [3375, 68, -4151]], [8400, 9500, [3406, 64, -4055], [3408, 63, -4045]], [11400, 13300, 'tavern']],
  gil: [[4800, 6200, [3425, 65, -4071], [3427, 65, -4062]], [11200, 13200, 'tavern']],
  halloway: [[5000, 6300, [3407, 64, -4055], [3408, 63, -4045]]],
  nell: [[3000, 4300, [3376, 67, -4144], [3375, 68, -4141]], [8000, 9100, [3440, 68, -4196], [3444, 69, -4199]]],
  bess: [[2000, 3400, [3368, 66, -4147], [3367, 67, -4151]]],
  ilse: [[5000, 6200, [3608, 76, -4143], [3610, 76, -4144]]],
  marta: [[7400, 8600, [3606, 76, -4144], [3610, 76, -4144]]],
  fern: [[11400, 13400, 'observatory']],
}
const REECE_ROUND_HALLS = {
  tavern: { at: [3471, 65, -4118], box: [3461, -4121, 21, 12] },
  guild: { at: [3413, 69, -4191], box: [3406, -4194, 15, 13] },
  observatory: { at: [3590, 78, -4161], box: [3583, -4173, 15, 15] },
  library: { at: [3404, 64, -4131], box: [3385, -4136, 25, 12] },
}
const REECE_ROUND_CHANCE = 75 // percent of the days, for each of these
const REECE_STEP_CHANCE = 0.012 // per second at their post: a few steps aside
const REECE_STEP_REACH = 4
const REECE_HEED = 5 // they turn to a player this near, and don't walk off
const REECE_HEED_TICKS = 400 // but not for ever
const REECE_WALK_TICKS = 3600 // then they are put where they were going, once nobody is looking

let $ReeceCharMemory = Java.loadClass('net.minecraft.world.entity.ai.memory.MemoryModuleType')
let $ReeceCharSchedule = Java.loadClass('net.minecraft.world.entity.schedule.Schedule')
let $ReeceCharPos = Java.loadClass('net.minecraft.core.GlobalPos')
let $ReeceCharPaths = Java.loadClass('net.minecraft.world.level.pathfinder.BlockPathTypes')

let reeceCast = {} // id: { who, id, post: [x, y, z, yaw], step: 'post' | 'going' | 'there' | 'aside' | 'back', round, to, since, heeded }
let reeceCastTicks = 0
let reeceCastQuiet = 0

function reeceCastBlock(post) {
  return [Math.floor(post[0]), Math.floor(post[1] + 0.2), Math.floor(post[2])]
}

function reeceCastRoll(level) {
  let cast = {}
  level.getEntities().forEach(e => {
    if (!e.isAlive() || !e.tags.contains('fq_npc') || e.tags.contains('fq_enc')) return
    let id = ''
    e.tags.forEach(tag => { if (String(tag).startsWith('fq_npc.')) id = String(tag).substring(7) })
    if (!id || cast[id]) return
    let old = reeceCast[id]
    if (old && String(old.who.uuid) === String(e.uuid)) {
      old.who = e
      cast[id] = old
      return
    }
    let data = e.persistentData
    let away = data.getBoolean('reeceAway')
    let post = data.contains('reecePost') ? JSON.parse(String(data.getString('reecePost'))) : null
    if (!post || !away && Math.abs(post[0] - e.x) + Math.abs(post[1] - e.y) + Math.abs(post[2] - e.z) > 0.5) { // new here, or moved by hand
      post = [Number(e.x), Number(e.y), Number(e.z), Number(e.yaw)]
      data.putString('reecePost', JSON.stringify(post))
    }
    cast[id] = { who: e, id: id, post: post, step: away ? 'back' : 'post', since: reeceCastTicks, heeded: 0, villager: String(e.type) === 'minecraft:villager' }
  })
  reeceCast = cast
}

function reeceCastWake(c) {
  c.who.persistentData.putBoolean('reeceAway', true)
  if (c.trade == null) c.trade = String(c.who.nbt.getCompound('VillagerData').getString('profession'))
  c.who.setPathfindingMalus($ReeceCharPaths.TRAPDOOR, -1)
  c.who.getBrain().setSchedule($ReeceCharSchedule.EMPTY) // at night they would look for a bed, wherever we send them
  c.who.setNoAi(false)
}

// No bed, no job: those belong to the town. Without a bed they would head for the nearest free one, so on the way they think
// they live where they are going (bed: true).
function reeceCastForget(c, bed) {
  let brain = c.who.getBrain()
  let home = brain.getMemory($ReeceCharMemory.HOME)
  if (bed && home.isPresent() && home.get().pos().x === c.to[0] && home.get().pos().y === c.to[1] && home.get().pos().z === c.to[2]) return
  ;[$ReeceCharMemory.HOME, $ReeceCharMemory.JOB_SITE, $ReeceCharMemory.POTENTIAL_JOB_SITE, $ReeceCharMemory.MEETING_POINT].forEach(memory => {
    if (!brain.getMemory(memory).isPresent()) return
    c.who.releasePoi(memory)
    brain.eraseMemory(memory)
  })
  if (bed) brain.setMemory($ReeceCharMemory.HOME, $ReeceCharPos.of(c.who.level.dimensionKey, new BlockPos(c.to[0], c.to[1], c.to[2])))
}

function reeceCastStill(c) {
  c.who.getNavigation().stop()
  c.who.getBrain().eraseMemory($ReeceCharMemory.WALK_TARGET)
  reeceCastForget(c)
  global.REECE_DAYS_REST(c.who)
  c.who.setMotion(0, 0, 0)
  c.who.setNoAi(true)
  if (c.trade != null && String(c.who.nbt.getCompound('VillagerData').getString('profession')) !== c.trade) {
    c.who.server.runCommandSilent(`data merge entity ${c.who.uuid} {VillagerData:{profession:"${c.trade}",level:5}}`)
  }
}

function reeceCastYaw(who, x, z) {
  return Math.atan2(-(x - who.x), z - who.z) * 57.29578
}

function reeceCastTurn(who, yaw) {
  who.setYaw(yaw)
  who.setYBodyRot(yaw)
  who.setYHeadRot(yaw)
}

function reeceCastGo(c, step, to) {
  global.REECE_STAND(String(c.who.uuid))
  reeceCastWake(c)
  c.step = step
  c.to = to
  reeceCastForget(c, true)
  c.since = reeceCastTicks
}

function reeceCastHome(c) { // exactly where they belong
  reeceCastStill(c)
  c.who.setPositionAndRotation(c.post[0], c.post[1], c.post[2], c.post[3], 0)
  reeceCastTurn(c.who, c.post[3])
  c.who.persistentData.remove('reeceAway')
  c.step = 'post'
  c.since = reeceCastTicks
}

// the round they should be on now, or null; the same all day
function reeceCastRound(c, day, hour, dry) {
  let rounds = REECE_ROUNDS[c.id] || []
  for (let n = 0; n < rounds.length; n++) {
    let r = rounds[n]
    if (hour < r[0] || hour >= r[1] || !dry && typeof r[2] !== 'string') continue
    if (global.REECE_CHANCE(c.id + n, day) % 100 < REECE_ROUND_CHANCE) return r
  }
  return null
}

function reeceCastSeat(c) {
  c.seat = null
  while (c.tries-- > 0 && !c.seat) {
    let found = global.REECE_SEAT_NEAR(c.who, c.hall.at, 12, c.hall.box)
    if (!found) return
    if (!global.REECE_DAYS_CAN(c.who, found.stand)) continue
    c.seat = found.seat
    c.to = found.stand
  }
}

function reeceCastOne(c, level, players, day, hour, dry) {
  let who = c.who
  let id = String(who.uuid)
  let near = players.filter(p => p.distanceToEntity(who) < REECE_HEED && Math.abs(p.y - who.y) < 3)[0]
  let post = reeceCastBlock(c.post)
  if (near) c.heeded++
  else if (c.heeded > 0) c.heeded = Math.max(0, c.heeded - 3)
  let heeds = near && c.heeded * 20 < REECE_HEED_TICKS

  if (c.step === 'post' || c.step === 'there') { // standing or sitting somewhere
    if (near) {
      let yaw = reeceCastYaw(who, near.x, near.z)
      if (global.REECE_SEATED(id)) who.setYHeadRot(yaw)
      else reeceCastTurn(who, yaw)
    } else if (!global.REECE_SEATED(id)) {
      let rest = c.step === 'post' ? c.post[3] : c.rest
      if (rest != null) reeceCastTurn(who, rest)
    }
    if (!c.villager || heeds) return
    let round = reeceCastRound(c, day, hour, dry)
    if (c.step === 'there') {
      if (round !== c.round) reeceCastGo(c, 'back', post)
      return
    }
    if (round && round !== c.skip) {
      let hall = typeof round[2] === 'string' ? REECE_ROUND_HALLS[round[2]] : null
      c.round = round
      c.hall = hall
      c.seat = null
      c.tries = hall ? 5 : 0 // first to the door, then to a chair they can get to
      return reeceCastGo(c, 'going', hall ? hall.at : round[2])
    }
    if (Math.random() < REECE_STEP_CHANCE) {
      let x = post[0] - REECE_STEP_REACH + Math.floor(Math.random() * (2 * REECE_STEP_REACH + 1))
      let z = post[2] - REECE_STEP_REACH + Math.floor(Math.random() * (2 * REECE_STEP_REACH + 1))
      let spot = global.REECE_OPEN_SPOT(level, x, post[1], z)
      if (!spot || spot[1] !== post[1]) return
      reeceCastGo(c, 'aside', spot)
      let path = who.getNavigation().createPath(x + 0.5, spot[1], z + 0.5, 0)
      if (!path || !path.canReach() || path.getNodeCount() > 9) reeceCastHome(c) // only just round the corner
    }
    return
  }

  // on their way
  reeceCastForget(c, !c.who.isNoAi())
  if (c.step === 'aside' && c.arrived) {
    if (near || reeceCastTicks < c.arrived) return
    c.arrived = 0
    return reeceCastGo(c, 'back', post)
  }
  if (heeds) {
    who.getNavigation().stop()
    who.getBrain().eraseMemory($ReeceCharMemory.WALK_TARGET)
    global.REECE_DAYS_REST(who)
    global.REECE_DAYS_LOOK(who, near)
    return
  }
  let far = global.REECE_DAYS_FAR(who, c.to)
  if (far < (c.step === 'back' ? 1.8 : 1.3)) {
    if (c.step === 'back') return reeceCastHome(c)
    if (c.step === 'aside') {
      reeceCastStill(c)
      c.arrived = reeceCastTicks + 100 + Math.floor(Math.random() * 300)
      return
    }
    if (!c.seat && c.tries > 0) {
      reeceCastSeat(c)
      if (c.seat) return
    }
    reeceCastStill(c)
    c.step = 'there'
    c.since = reeceCastTicks
    c.rest = c.round[3] ? reeceCastYaw(who, c.round[3][0] + 0.5, c.round[3][2] + 0.5) : null
    if (c.seat) global.REECE_SIT(who, c.seat, c.to)
    return
  }
  who.setNoAi(false)
  let going = global.REECE_DAYS_WALK(who, c.to, 0.45, c.step === 'back' ? 1 : 0)
  let late = reeceCastTicks - c.since > REECE_WALK_TICKS
  if (going && !late) return c.lost = 0
  if (c.seat) { // no way to that chair: another, or none
    reeceCastSeat(c)
    if (!c.seat) c.to = c.hall.at
    return
  }
  if (c.step !== 'back') { // no way there: not today
    c.skip = c.round
    return reeceCastGo(c, 'back', post)
  }
  who.getNavigation().stop() // they wait there, and don't wander off
  who.setNoAi(true)
  c.lost = (c.lost || 0) + 1
  if (c.lost > 10 && !players.some(p => p.distanceToEntity(who) < 24)) reeceCastHome(c)
}

global.REECE_CAST_DEBUG = () => Object.keys(reeceCast).map(id => {
  let c = reeceCast[id]
  return `${id} ${c.step}${global.REECE_SEATED(String(c.who.uuid)) ? ' (seated)' : ''} ${Math.floor(c.who.x)} ${Math.floor(c.who.y)} ${Math.floor(c.who.z)}` +
    (c.step === 'post' ? '' : ` to ${c.to ? c.to.join(' ') : '?'}, post ${reeceCastBlock(c.post).join(' ')}`)
})

ServerEvents.customCommand('reece_characters', event => {
  global.REECE_CAST_DEBUG().forEach(line => console.info(`[reece] ${line}`))
})

ServerEvents.customCommand('reece_characters_home', event => {
  Object.keys(reeceCast).forEach(id => {
    let c = reeceCast[id]
    if (c.step === 'post') return
    global.REECE_STAND(String(c.who.uuid))
    c.skip = c.round
    reeceCastHome(c)
  })
})

ServerEvents.tick(event => {
  if (++reeceCastTicks % 20 !== 10) return
  if (!event.server.persistentData.getBoolean('reeceTown')) return
  let level = event.server.overworld()
  if (reeceCastTicks % 200 === 10) reeceCastRoll(level)
  let time = Number(level.getDayTime())
  let players = level.getPlayers().filter(p => !p.isSpectator())
  let dry = !level.isRaining()
  Object.keys(reeceCast).forEach(id => {
    let c = reeceCast[id]
    if (!c.who.isAlive() || c.who.isRemoved()) return
    try {
      if (c.step === 'back' && !c.to) reeceCastGo(c, 'back', reeceCastBlock(c.post)) // the server stopped half way
      reeceCastOne(c, level, players, Math.floor(time / 24000), time % 24000, dry)
    } catch (e) {
      if (reeceCastTicks > reeceCastQuiet) console.error(`[reece] ${id} failed: ${e}`)
      if (reeceCastTicks > reeceCastQuiet) reeceCastQuiet = reeceCastTicks + 1200
    }
  })
})
