// The named characters of Reece go about their own place: here and there, a seat near by, back again, and they turn to whoever
// comes close. They go no further than REECE_CAST_REACH from their post, so players always find them where the quests say they
// are; Elder Maren stays right by the spawn. They walk all the way, home too, and are only put back when they are lost.
// Dylan, 2026-12-31: "id also liek to add a bit of movement and routines to quest npcs"; then, after they had been going to the
// market and the tavern: "some moved too far away from where they need to be like elder maren who should stay at spawn". 2027-01-01: "able to walk around
// their areas without immediately being teleported back": the street map (reece_days.js) had sent them round by the road, out of
// their own reach; now they find their way by themselves.
//
// They stay what they are (tags fq_npc, fq_npc.<id>; quest_npcs.js): invulnerable, silent, same trade, and a right-click talks to
// them wherever they are. They have no mind of their own (NoAI) except while they walk; then it is switched on, and off again on
// arrival. Their post is remembered on them (reecePost); placing one anew with /questnpc gives it a new post.
//
// `/kubejs custom_command reece_characters` writes where they are to the server log; `reece_characters_home` sends all of
// them back to their posts at once.

const REECE_CAST_REACH = 12 // blocks from their post, either way
const REECE_CAST_NEARER = { maren: 4, orla: 4, tobiah: 4 }
const REECE_CAST_STILL = /ender_mailman/ // these would teleport: they only turn their heads
const REECE_CAST_STEPS = 28 // no longer way round than this
const REECE_STEP_CHANCE = 0.06 // per second at their post
const REECE_STEP_CHANCE_NIGHT = 0.02
const REECE_SEAT_SHARE = 0.25 // of the times they go somewhere, to a seat if there is one
const REECE_HEED = 3 // they turn to a player this near, and don't walk off
const REECE_HEED_TICKS = 300 // but not for ever
const REECE_WALK_TICKS = 700 // then they give it up
const REECE_CAST_ON = 0.7 // of the times they have stood somewhere, they go on to the next place instead of home
const REECE_CAST_LOST = [40, 12] // this far from their post, across and up or down, something has carried them off: put back
const REECE_CAST_PATIENCE = [8, 40] // seconds without a way home before they are put back, when nobody is near and when somebody is
const REECE_CAST_GLIDE = 0.06 // blocks a tick, for the last step to the very spot

let $ReeceCharMemory = Java.loadClass('net.minecraft.world.entity.ai.memory.MemoryModuleType')
let $ReeceCharSchedule = Java.loadClass('net.minecraft.world.entity.schedule.Schedule')
let $ReeceCharPos = Java.loadClass('net.minecraft.core.GlobalPos')
let $ReeceCharPaths = Java.loadClass('net.minecraft.world.level.pathfinder.BlockPathTypes')

let reeceCast = {} // id: { who, id, post: [x, y, z, yaw], step: 'post' | 'going' | 'there' | 'back', to, seat, since, until, heeded }
let reeceCastTicks = 0
let reeceCastQuiet = 0

function reeceCastBlock(post) {
  return [Math.floor(post[0]), Math.floor(post[1] + 0.2), Math.floor(post[2])]
}

function reeceCastRoll(level) {
  let cast = {}
  global.REECE_FOLK(level).forEach(e => {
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
    if (!post || !away && !e.isPassenger() && Math.abs(post[0] - e.x) + Math.abs(post[1] - e.y) + Math.abs(post[2] - e.z) > 0.5) { // new here, or moved by hand (not carried off by a boat)
      post = [Number(e.x), Number(e.y), Number(e.z), Number(e.yaw)]
      data.putString('reecePost', JSON.stringify(post))
    }
    cast[id] = { who: e, id: id, post: post, step: away ? 'back' : 'post', since: reeceCastTicks, heeded: 0, villager: String(e.type) === 'minecraft:villager' }
    if (!cast[id].villager && !REECE_CAST_STILL.test(String(e.type))) { // a guard would go after monsters, a priest after its own ends
      e.goalSelector.removeAllGoals(goal => true)
      e.targetSelector.removeAllGoals(goal => true)
    }
  })
  reeceCast = cast
}

function reeceCastWake(c) {
  c.who.persistentData.putBoolean('reeceAway', true)
  if (c.villager && c.trade == null) c.trade = String(c.who.nbt.getCompound('VillagerData').getString('profession'))
  c.who.setPathfindingMalus($ReeceCharPaths.TRAPDOOR, -1)
  if (c.villager) c.who.getBrain().setSchedule($ReeceCharSchedule.EMPTY) // at night they would look for a bed, wherever we send them
  c.who.setNoAi(false)
}

// No bed, no job: those belong to the town. Without a bed they would head for the nearest free one, so on the way they think
// they live where they are going (bed: true).
function reeceCastForget(c, bed) {
  if (!c.villager) return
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
  if (c.villager) c.who.getBrain().eraseMemory($ReeceCharMemory.WALK_TARGET)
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
  c.was = null
}

// The last step to the very spot, still on their feet.
function reeceCastSettle(c) {
  reeceCastStill(c)
  c.step = 'settling'
  c.since = reeceCastTicks
}

function reeceCastGlide(c) {
  let who = c.who
  let [x, y, z] = [c.post[0] - who.x, c.post[1] - who.y, c.post[2] - who.z]
  let far = Math.sqrt(x * x + y * y + z * z)
  if (far <= REECE_CAST_GLIDE || reeceCastTicks - c.since > 80) return reeceCastHome(c)
  let part = REECE_CAST_GLIDE / far
  if (x * x + z * z > 0.01) reeceCastTurn(who, reeceCastYaw(who, c.post[0], c.post[2]))
  who.setPosition(who.x + x * part, who.y + y * part, who.z + z * part)
}

// One more second of walking there. False when they get no further.
function reeceCastWalk(c) {
  let who = c.who
  if (!c.was || Math.abs(who.x - c.was[0]) + Math.abs(who.z - c.was[1]) > 0.6) {
    c.was = [who.x, who.z]
    c.stuck = 0
  } else if (++c.stuck > 5) return false
  if (c.villager) global.REECE_DAYS_AIM(who, c.to, 0.45, 0, 60)
  else who.getNavigation().moveTo(c.to[0] + 0.5, c.to[1], c.to[2] + 0.5, 0.6)
  return true
}

function reeceCastHome(c) { // exactly where they belong
  reeceCastStill(c)
  c.who.stopRiding() // a moored boat takes along whoever brushes against it
  c.who.setPositionAndRotation(c.post[0], c.post[1], c.post[2], c.post[3], 0)
  reeceCastTurn(c.who, c.post[3])
  c.who.persistentData.remove('reeceAway')
  c.step = 'post'
  c.since = reeceCastTicks
}

function reeceCastFetch(c) {
  console.info(`[reece] put ${c.id} back from ${Math.floor(c.who.x)} ${Math.floor(c.who.y)} ${Math.floor(c.who.z)}`)
  reeceCastHome(c)
}

// somewhere to go round their post; false if there is nothing this time
function reeceCastStroll(c, level) {
  let who = c.who
  let post = reeceCastBlock(c.post)
  let reach = REECE_CAST_NEARER[c.id] || REECE_CAST_REACH
  let to = null
  c.seat = null
  if (c.villager && Math.random() < REECE_SEAT_SHARE) {
    let found = global.REECE_SEAT_NEAR(who, post, reach, [post[0] - reach, post[2] - reach, 2 * reach + 1, 2 * reach + 1])
    if (found) {
      c.seat = found.seat
      to = found.stand
    }
  }
  if (!to) {
    let side = () => Math.floor(Math.random() * (2 * reach + 1)) - reach
    let [x, z] = [post[0] + side(), post[2] + side()]
    to = global.REECE_OPEN_SPOT(level, x, post[1], z) || global.REECE_OPEN_SPOT(level, x, post[1] + 2, z) || global.REECE_OPEN_SPOT(level, x, post[1] - 2, z)
  }
  if (!to || Math.abs(to[1] - post[1]) > 3 || global.REECE_DAYS_FAR(who, to) < 2) return false
  global.REECE_STAND(String(who.uuid))
  reeceCastWake(c)
  who.setOnGround(true) // without a mind they never touched it, and nobody finds a way from the air
  let path = who.getNavigation().createPath(to[0] + 0.5, to[1], to[2] + 0.5, 0)
  if (!path || !path.canReach() || path.getNodeCount() > REECE_CAST_STEPS) {
    reeceCastStill(c)
    if (c.step === 'post') who.persistentData.remove('reeceAway')
    return false
  }
  reeceCastGo(c, 'going', to)
  return true
}

function reeceCastOne(c, level, players, hour) {
  let who = c.who
  let id = String(who.uuid)
  let near = players.filter(p => p.distanceToEntity(who) < REECE_HEED && Math.abs(p.y - who.y) < 3)[0] || global.REECE_TALKING_TO(id) // or their own kin, come to see them
  let post = reeceCastBlock(c.post)
  if (near) c.heeded++
  else if (c.heeded > 0) c.heeded = Math.max(0, c.heeded - 3)
  let heeds = near && c.heeded * 20 < REECE_HEED_TICKS
  if (c.step === 'settling') return
  if (Math.abs(who.x - c.post[0]) > REECE_CAST_LOST[0] || Math.abs(who.z - c.post[2]) > REECE_CAST_LOST[0] || Math.abs(who.y - c.post[1]) > REECE_CAST_LOST[1]) {
    global.REECE_STAND(id)
    return reeceCastFetch(c)
  }

  if (c.step === 'post' || c.step === 'there') { // standing or sitting somewhere
    if (near) {
      let yaw = reeceCastYaw(who, near.x, near.z)
      if (global.REECE_SEATED(id)) who.setYHeadRot(yaw)
      else reeceCastTurn(who, yaw)
    } else if (c.step === 'post') reeceCastTurn(who, c.post[3])
    if (heeds || REECE_CAST_STILL.test(String(who.type))) return
    if (c.step === 'there') {
      if (reeceCastTicks < c.until) return
      if (Math.random() < REECE_CAST_ON && reeceCastStroll(c, level)) return
      return reeceCastGo(c, 'back', post)
    }
    if (Math.random() < (hour > 13000 && hour < 23000 ? REECE_STEP_CHANCE_NIGHT : REECE_STEP_CHANCE)) {
      for (let n = 0; n < 4; n++) if (reeceCastStroll(c, level)) return
    }
    return
  }

  // on their way
  reeceCastForget(c, true)
  if (heeds) {
    who.getNavigation().stop()
    if (c.villager) who.getBrain().eraseMemory($ReeceCharMemory.WALK_TARGET)
    global.REECE_DAYS_REST(who)
    if (c.villager) global.REECE_DAYS_LOOK(who, near)
    else reeceCastTurn(who, reeceCastYaw(who, near.x, near.z))
    c.since += 20
    return
  }
  if (global.REECE_DAYS_FAR(who, c.to) < (c.step === 'back' ? 1.8 : 1.3)) {
    if (c.step === 'back') return reeceCastSettle(c)
    reeceCastStill(c)
    c.step = 'there'
    c.until = reeceCastTicks + 160 + Math.floor(Math.random() * 400) + (c.seat ? 800 : 0)
    if (c.seat) global.REECE_SIT(who, c.seat, c.to)
    return
  }
  who.setNoAi(false)
  if (reeceCastWalk(c) && reeceCastTicks - c.since < REECE_WALK_TICKS) return c.lost = 0
  if (c.step === 'back') {
    c.lost = (c.lost || 0) + 1
    if (c.lost % 8 === 4) c.stuck = 0 // another try
    if (c.lost > REECE_CAST_PATIENCE[players.some(p => p.distanceToEntity(who) < 24) ? 1 : 0]) reeceCastFetch(c)
    return
  }
  reeceCastGo(c, 'back', post)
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
    reeceCastHome(c)
  })
})

ServerEvents.tick(event => {
  reeceCastTicks++
  for (let id in reeceCast) if (reeceCast[id].step === 'settling' && reeceCast[id].who.isAlive() && !reeceCast[id].who.isRemoved()) reeceCastGlide(reeceCast[id])
  if (reeceCastTicks % 20 !== 10) return
  if (!event.server.persistentData.getBoolean('reeceTown')) return
  let level = event.server.overworld()
  if (reeceCastTicks % 200 === 10) reeceCastRoll(level)
  let time = Number(level.getDayTime())
  let players = level.getPlayers().filter(p => !p.isSpectator())
  Object.keys(reeceCast).forEach(id => {
    let c = reeceCast[id]
    if (!c.who.isAlive() || c.who.isRemoved()) return
    try {
      if (c.step === 'back' && !c.to) reeceCastGo(c, 'back', reeceCastBlock(c.post)) // the server stopped half way
      reeceCastOne(c, level, players, time % 24000)
    } catch (e) {
      if (reeceCastTicks > reeceCastQuiet) console.error(`[reece] ${id} failed: ${e}`)
      if (reeceCastTicks > reeceCastQuiet) reeceCastQuiet = reeceCastTicks + 1200
    }
  })
})
