// The children on Dylan's playground by the school: swings, spring horses, the seesaw two at a time, and up the tree and down the slides.
//
// reece_days.js sends them there when school is out. Here each of them takes a turn at something that is free, then at something
// else. Swings, horses and seesaws are looked for, so what is added or moved counts within half a minute. A slide needs a way up,
// which a villager can't find by itself (ropes and railings): those are listed in REECE_SLIDES. When one is rebuilt, and the way
// no longer leads up there, they leave that slide alone; then the points here need to be changed.
// Players go first: whatever one sits on is taken.
// Dylan, 2027-01-01: "set up the children playing in the playground i built".
//
// `/kubejs custom_command reece_playground` writes to the server log who is doing what.

const REECE_PLAYGROUND = [3399, 63, -4121] // where they gather
const REECE_PLAYGROUND_AREA = [3388, 62, -4126, 3404, 66, -4111] // what is in it is part of it
const REECE_SLIDES = [ // the piece they sit down on; where they come from (the first stair is closed on the other side); where the way up begins; and the way (x, z), its height is that of the floor; the same for the way down, used only while the mod has no seats for slides
  { name: 'short', seat: [3397, 65, -4116], by: [3399, 63, -4119], foot: [3399, 63, -4116], way: [[3401.5, -4115.5], [3401.5, -4117.5], [3398.5, -4117.5], [3398.5, -4115.5], [3398.1, -4115.5]], down: [[3393.4, -4115.5]] },
  { name: 'long', seat: [3400, 71, -4115], by: [3399, 63, -4119], foot: [3399, 63, -4116], way: [[3401.5, -4115.5], [3401.5, -4117.5], [3399.5, -4117.5], [3399.5, -4115.5], [3402.5, -4115.5], [3402.5, -4114.5], [3400.3, -4114.5], [3399.6, -4115.3], [3399.9, -4115.5], [3402.5, -4115.5], [3402.5, -4114.5], [3401.2, -4114.5]], down: [[3397.5, -4114.5], [3397.5, -4118.5], [3402.6, -4118.5]] },
]
const REECE_PLAY_CLIMB = 0.11 // blocks a tick
const REECE_PLAY_SLIDE = 0.34
const REECE_PLAY_TURN = { swing: [400, 900], horse: [300, 600], seesaw: [500, 900], idle: [80, 240] } // ticks
const REECE_PLAY_LIKE = { swing: 2, horse: 1.3, seesaw: 1, slide: 3, idle: 1.5 }
const REECE_PLAY_PATIENCE = 900 // ticks to get there
const REECE_PLAY_LINES = {
  swing: ['Higher! Higher!', 'I can see over the chimneys!', 'Look at me, I\'m a hawk!', 'One more go and I\'ll touch the clouds!', 'Don\'t stand so near, I\'ll knock your hat off!'],
  horse: ['Ride on, brave steed!', 'Over the hills, and home by supper!', 'Swiftest horse in all the valley!', 'Whoa there! Easy now!', 'Make way for the king\'s rider!'],
  seesaw: ['Up I go!', 'You\'re as heavy as a millstone!', 'Don\'t you dare jump off!', 'I\'m up! I\'m down! I\'m up again!', 'Hold on tight!'],
  slide: ['Make way below!', 'Down the mountain!', 'Look out, here comes a boulder!', 'Faster than a fox!', 'I\'m going again after this!'],
}
const REECE_PLAY_SAYS = 0.3

let $ReecePlayVec = Java.loadClass('net.minecraft.world.phys.Vec3')
let $ReecePlayClip = Java.loadClass('net.minecraft.world.level.ClipContext')
let $ReecePlaySolid = Java.loadClass('net.minecraft.world.level.ClipContext$Block')
let $ReecePlayFluid = Java.loadClass('net.minecraft.world.level.ClipContext$Fluid')
let $ReeceSlideSeat = null
try { // since 1.8.0 of the playground mod
  $ReeceSlideSeat = Java.loadClass('villageplayground.SlideSeat')
} catch (e) {}

let reecePlayTicks = 0
let reecePlayQuiet = 0
let reecePlayOpen = -1000 // the last time it was playtime here
let reecePlayTurns = {} // by uuid: { who, kind, at, end, stand, slide, step: 'going' | 'on' | 'up' | 'top' | 'down', since, until }
let reecePlayThings = { at: -1000, list: [] } // { kind, at: [x, y, z], facing }
let reecePlayShut = {} // by slide: until when nobody tries it

function reecePlayBetween(range) {
  return range[0] + Math.floor(Math.random() * (range[1] - range[0]))
}

// for reece_days.js: is this child busy here (then leave them to it), and is it somewhere on the way up or on a slide
global.REECE_ON_TURN = id => reecePlayTurns[id] != null
function reecePlayAloft(id) {
  let turn = reecePlayTurns[id]
  return turn != null && /^(up|top|down)$/.test(turn.step)
}

function reecePlayLook(level) {
  if (reecePlayTicks - reecePlayThings.at < 600) return reecePlayThings.list
  let [x0, y0, z0, x1, y1, z1] = REECE_PLAYGROUND_AREA
  let list = []
  for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) for (let z = z0; z <= z1; z++) {
    let state = level.getBlockState(new BlockPos(x, y, z))
    if (state.isAir()) continue
    let found = /^village_playground:\w+?_(swing|seesaw|spring_horse)$/.exec(String(state.block.id))
    if (found) list.push({ kind: found[1] === 'spring_horse' ? 'horse' : found[1], at: [x, y, z], facing: (/facing=(\w+)/.exec(String(state)) || [])[1] })
  }
  reecePlayThings = { at: reecePlayTicks, list: list }
  return list
}

// where one stands to get on that end of a seesaw
function reecePlayEnd(level, thing, end) {
  let [x, z] = { north: [0, -1], south: [0, 1], east: [1, 0], west: [-1, 0] }[thing.facing] || [0, 1]
  return global.REECE_OPEN_SPOT(level, thing.at[0] + 2 * x * end, thing.at[1], thing.at[2] + 2 * z * end) || global.REECE_OPEN_SPOT(level, thing.at[0] + x * end + z, thing.at[1], thing.at[2] + z * end + x)
}

// for reece_days.js, every two seconds at playtime: it is; and for each child it sends here that isn't on something
global.REECE_PLAYGROUND_OPEN = () => { reecePlayOpen = reecePlayTicks }
global.REECE_PLAYGROUND_TURN = child => {
  let id = String(child.uuid)
  if (reecePlayTurns[id]) return
  if (child.y > REECE_PLAYGROUND[1] + 1.5 && Math.hypot(child.x - REECE_PLAYGROUND[0], child.z - REECE_PLAYGROUND[2]) < 9) reecePlayLand(child) // left in the tree by a restart
  if (reeceDaysFar(child, REECE_PLAYGROUND) > 14) return reeceDaysWalk(child, REECE_PLAYGROUND, 0.6, 2)
  let level = child.level
  let others = Object.keys(reecePlayTurns).map(key => reecePlayTurns[key])
  let last = child.persistentData.getString('reecePlayed')
  let can = [{ kind: 'idle', like: REECE_PLAY_LIKE.idle }]
  reecePlayLook(level).forEach(thing => {
    let key = thing.at.join(' ')
    if (thing.kind === 'seesaw') {
      [1, -1].forEach(end => {
        if (others.some(t => t.key === key && t.end === end)) return
        let stand = reecePlayEnd(level, thing, end)
        // somebody waiting on the other side is a good reason; alone it isn't much
        if (stand) can.push({ kind: 'seesaw', at: thing.at, key: key, end: end, stand: stand, like: others.some(t => t.key === key) ? 9 : REECE_PLAY_LIKE.seesaw })
      })
      return
    }
    if (others.some(t => t.key === key)) return
    let seat = reeceSeatAt(level, thing.at[0], thing.at[1], thing.at[2])
    let stand = seat && !reeceSeatTaken(level, seat) ? reeceSeatStand(level, seat) : null
    if (stand) can.push({ kind: thing.kind, at: thing.at, key: key, stand: stand, like: REECE_PLAY_LIKE[thing.kind] })
  })
  if (level.isPositionEntityTicking(child.blockPosition())) REECE_SLIDES.forEach(slide => {
    if (reecePlayTicks < (reecePlayShut[slide.name] || 0) || others.filter(t => t.slide === slide).length > 1) return
    can.push({ kind: 'slide', slide: slide, stand: slide.by, like: REECE_PLAY_LIKE.slide })
  })
  can.forEach(c => { if (c.kind === last) c.like *= c.kind === 'slide' ? 1 : 0.3 })
  let n = Math.random() * can.reduce((sum, c) => sum + c.like, 0)
  let turn = can.filter(c => (n -= c.like) < 0)[0] || can[0]
  child.persistentData.putString('reecePlayed', turn.kind)
  turn.who = child
  turn.step = 'going'
  turn.since = reecePlayTicks
  if (turn.kind === 'idle') {
    turn.step = 'on'
    turn.until = reecePlayTicks + reecePlayBetween(REECE_PLAY_TURN.idle)
  }
  reeceDaysRest(child)
  reecePlayTurns[id] = turn
}

function reecePlayLand(child) { // at the foot of the tree
  let foot = REECE_SLIDES[0].foot
  child.getNavigation().stop()
  child.fallDistance = 0
  child.setPosition(foot[0] + 0.5, foot[1], foot[2] + 0.5)
}

function reecePlayDone(id) {
  let turn = reecePlayTurns[id]
  delete reecePlayTurns[id]
  let who = turn.who
  if (!who.isAlive() || who.isRemoved()) return
  if (turn.kind === 'swing' || turn.kind === 'horse') global.REECE_STAND(id)
  else if (turn.step !== 'going' && who.isPassenger()) who.stopRiding()
  if (turn.step === 'up' || turn.step === 'top') reecePlayLand(who)
  reeceDaysRest(who)
}

function reecePlaySay(turn) {
  if (Math.random() < REECE_PLAY_SAYS) global.REECE_TELL(turn.who, reecePlayPick(REECE_PLAY_LINES[turn.kind]))
}

function reecePlayPick(list) {
  return list[Math.floor(Math.random() * list.length)]
}

function reecePlayGetOn(id, turn) {
  let who = turn.who
  delete reeceRoutes[id]
  who.getBrain().eraseMemory($ReeceMemory.WALK_TARGET)
  who.getNavigation().stop()
  if (turn.kind === 'slide') {
    turn.step = 'up'
    turn.since = reecePlayTicks
    turn.left = turn.slide.way.slice()
    turn.spot = [who.x, who.y, who.z]
    turn.odd = 0
    return
  }
  let on = false
  if (turn.kind === 'seesaw') {
    let seat = $ReecePlaySeat.take(who.level, new BlockPos(turn.at[0], turn.at[1], turn.at[2]), turn.end)
    on = seat != null && who.startRiding(seat, true)
    if (seat && !on) seat.discard()
  } else on = global.REECE_SIT(who, turn.at, turn.stand)
  if (!on) return reecePlayDone(id) // someone was first
  turn.step = 'on'
  turn.until = reecePlayTicks + reecePlayBetween(REECE_PLAY_TURN[turn.kind])
  reecePlaySay(turn)
}

// twice a second
function reecePlayRound(level) {
  let open = reecePlayTicks - reecePlayOpen < 100
  Object.keys(reecePlayTurns).forEach(id => {
    let turn = reecePlayTurns[id]
    let who = turn.who
    if (!who.isAlive() || who.isRemoved() || who.isSleeping()) return reecePlayDone(id)
    if (!open && turn.step !== 'down') return reecePlayDone(id)
    if (turn.step === 'going') {
      if (reecePlayTicks - turn.since > REECE_PLAY_PATIENCE || who.isPassenger()) return reecePlayDone(id)
      if (reeceDaysBusy(who)) return
      if (reeceDaysFar(who, turn.stand) < 1.1) {
        if (!turn.slide || turn.stand === turn.slide.foot) return reecePlayGetOn(id, turn)
        turn.stand = turn.slide.foot
      }
      if (!reeceDaysWalk(who, turn.stand, 0.6)) reecePlayDone(id)
    } else if (turn.step === 'on') {
      if (reecePlayTicks > turn.until || turn.kind !== 'idle' && !who.isPassenger()) reecePlayDone(id)
    } else if (turn.step === 'down') {
      if (!who.isPassenger()) return reecePlayDone(id)
      if (reecePlayTicks - turn.since < 500) return
      reecePlayDone(id)
      reecePlayLand(who)
    }
  })
}

// the height of the floor there, seen from somebody at this height; null if there is none
function reecePlayFloor(who, x, y, z) {
  let hit = who.level.clip(new $ReecePlayClip(new $ReecePlayVec(x, y + 0.95, z), new $ReecePlayVec(x, y - 1.2, z), $ReecePlaySolid.COLLIDER, $ReecePlayFluid.NONE, who))
  return String(hit.getType()) === 'MISS' ? null : Number(hit.getLocation().y())
}

// one tick further up the tree
function reecePlayUp(id, turn) {
  let who = turn.who
  if (!who.isAlive() || who.isRemoved()) return
  who.fallDistance = 0
  who.setMotion(0, 0, 0)
  if (turn.step === 'up') {
    let to = turn.left[0]
    let [x, z] = [to[0] - turn.spot[0], to[1] - turn.spot[2]]
    let far = Math.hypot(x, z)
    let pace = turn.slides ? REECE_PLAY_SLIDE : REECE_PLAY_CLIMB
    let part = far > pace ? pace / far : 1
    let next = [turn.spot[0] + x * part, turn.spot[1], turn.spot[2] + z * part]
    let floor = reecePlayFloor(who, next[0], next[1], next[2])
    if (floor == null || Math.abs(floor - next[1]) > 0.6) turn.odd++ // a railing, or under something: a few steps of that are all right
    else {
      turn.odd = 0
      turn.floor = floor
    }
    if (turn.odd > 12) {
      console.info(`[reece] no way up to the ${turn.slide.name} slide any more at ${next.map(n => n.toFixed(1)).join(' ')}`)
      reecePlayShut[turn.slide.name] = reecePlayTicks + 24000
      return reecePlayDone(id)
    }
    next[1] += Math.max(turn.slides ? -0.5 : -0.14, Math.min(0.14, (turn.floor == null ? next[1] : turn.floor) - next[1]))
    if (far > 0.05) turn.yaw = Math.atan2(-x, z) * 180 / REECE_PI
    turn.spot = next
    if (part === 1) turn.left.shift()
    if (!turn.left.length) {
      if (turn.slides) {
        turn.step = 'on' // they are down
        turn.until = 0
        return
      }
      turn.step = 'top'
      turn.since = reecePlayTicks
    }
  }
  if (turn.yaw != null) {
    who.setYaw(turn.yaw)
    who.setYBodyRot(turn.yaw)
    who.setYHeadRot(turn.yaw)
  }
  who.setPosition(turn.spot[0], turn.spot[1], turn.spot[2])
  if (turn.step !== 'top' || (reecePlayTicks - turn.since) % 10 !== 5) return
  if (!$ReeceSlideSeat) { // on their feet, then
    if (Object.keys(reecePlayTurns).some(key => key !== id && reecePlayTurns[key].slides && reecePlayTurns[key].slide === turn.slide)) return
    turn.step = 'up'
    turn.slides = true
    turn.left = turn.slide.down.slice()
    return reecePlaySay(turn)
  }
  let at = turn.slide.seat
  let seat = $ReeceSlideSeat.take(who.level, new BlockPos(at[0], at[1], at[2]))
  if (!seat) { // somebody has just set off, or it is gone
    if (reecePlayTicks - turn.since > 300) reecePlayDone(id)
    return
  }
  if (!who.startRiding(seat, true)) {
    seat.discard()
    return reecePlayDone(id)
  }
  turn.step = 'down'
  turn.since = reecePlayTicks
  reecePlaySay(turn)
}

global.REECE_PLAYGROUND_DEBUG = () => Object.keys(reecePlayTurns).map(id => {
  let t = reecePlayTurns[id]
  return `${t.who.getName().getString()}: ${t.kind}${t.slide ? ` (${t.slide.name})` : t.at ? ` at ${t.at.join(' ')}` : ''}${t.end ? ` end ${t.end}` : ''}, ${t.step} at ${t.who.x.toFixed(1)} ${t.who.y.toFixed(2)} ${t.who.z.toFixed(1)}`
})

ServerEvents.customCommand('reece_playground', event => {
  console.info(`[reece] playground: ${reecePlayLook(event.server.overworld()).map(t => t.kind).join(', ')}; slides ${$ReeceSlideSeat ? 'too' : 'not before the mod is 1.8.0'}`)
  global.REECE_PLAYGROUND_DEBUG().forEach(line => console.info(`[reece] ${line}`))
})

ServerEvents.tick(event => {
  reecePlayTicks++
  try {
    for (let id in reecePlayTurns) if (/^(up|top)$/.test(reecePlayTurns[id].step)) reecePlayUp(id, reecePlayTurns[id])
    if (reecePlayTicks % 10 === 3) reecePlayRound(event.server.overworld())
  } catch (e) {
    if (reecePlayTicks > reecePlayQuiet) {
      console.error(`[reece] playground failed: ${e}`)
      reecePlayQuiet = reecePlayTicks + 1200
    }
  }
})
