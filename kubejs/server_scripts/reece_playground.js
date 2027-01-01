// The children on Dylan's playground by the school: swings, spring horses, the seesaw two at a time, up the tree and down the slides,
// through the hollow log to the fort, hand over hand along the monkey bars, and sandcastles in the sandbox (Let's Do Beachparty's):
// one builds them up bit by bit, another day somebody stamps them flat. Only castles of their own, never one a player built.
//
// reece_days.js sends them there when school is out. Here each of them takes a turn at something that is free, then at something
// else. Swings, horses and seesaws are looked for, so what is added or moved counts within half a minute. A slide needs a way up,
// which a villager can't find by itself (ropes and railings): those are listed in REECE_SLIDES. When one is rebuilt, and the way
// no longer leads up there, they leave that slide alone; then the points here need to be changed.
// Players go first: whatever one sits on is taken.
// Dylan, 2027-01-01: "set up the children playing in the playground i built", "go on the monkey bars too and build/destroy
// sandcastles in the sandbox", "walk through the hollow log to the top of the tree fort".
//
// `/kubejs custom_command reece_playground` writes to the server log who is doing what.

const REECE_PLAYGROUND = [3399, 63, -4121] // where they gather
const REECE_PLAYGROUND_AREA = [3388, 62, -4126, 3404, 66, -4111] // what is in it is part of it
const REECE_SLIDES = [ // the piece they sit down on; where they come from (the first stair is closed on the other side); where the way up begins; and the way (x, z), its height is that of the floor; the same for the way down, used only while the mod has no seats for slides
  { name: 'short', seat: [3397, 65, -4116], by: [3399, 63, -4119], foot: [3399, 63, -4116], way: [[3401.5, -4115.5], [3401.5, -4117.5], [3398.5, -4117.5], [3398.5, -4115.5], [3398.1, -4115.5]], down: [[3393.4, -4115.5]] },
  { name: 'long', seat: [3400, 71, -4115], by: [3399, 63, -4119], foot: [3399, 63, -4116], way: [[3401.5, -4115.5], [3401.5, -4117.5], [3399.5, -4117.5], [3399.5, -4115.5], [3402.5, -4115.5], [3402.5, -4114.5], [3400.3, -4114.5], [3399.6, -4115.3], [3399.9, -4115.5], [3402.5, -4115.5], [3402.5, -4114.5], [3401.2, -4114.5]], down: [[3397.5, -4114.5], [3397.5, -4118.5], [3402.6, -4118.5]] },
]
const REECE_FORT = [[3401.5, -4115.5], [3401.5, -4117.5], [3399.5, -4117.5], [3399.5, -4115.5], [3402.5, -4115.5], [3402.5, -4114.5], [3400.3, -4114.5], [3399.6, -4115.3], [3399.9, -4115.5], [3402.5, -4115.5], [3402.5, -4116.5], [3401.5, -4116.5], [3399.5, -4116.5]] // up, and through the hollow trunk
const REECE_FORT_FLOOR = [3398.5, -4121.4, 3399.5, -4117.7] // x, z to x, z
const REECE_FORT_BACK = [[3399.5, -4116.5], [3401.5, -4116.5], [3402.5, -4116.5], [3402.5, -4114.5], [3401.2, -4114.5]] // to the long slide
const REECE_BARS = { stand: [3397, 63, -4117], block: [3397, 65, -4117], // below them; the first is a ladder
  way: [[3396.45, 63, -4116.5], [3396.45, 64, -4116.5], [3399.3, 64, -4116.5]] } // x, y of the feet, z
const REECE_SANDBOX = [3391, 63, -4121, 3394, -4118] // x, y, z to x, z
const REECE_CASTLE = ['', '', ' tall', ' right', ' top', ' left'] // what each step adds: first a heap of sand, then the castle
const REECE_CASTLE_STEP = [50, 110] // ticks
const REECE_PLAY_CLIMB = 0.11 // blocks a tick
const REECE_PLAY_SLIDE = 0.34
const REECE_PLAY_TURN = { swing: [400, 900], horse: [300, 600], seesaw: [500, 900], idle: [80, 240] } // ticks
const REECE_PLAY_LIKE = { swing: 2, horse: 1.3, seesaw: 1, slide: 3, fort: 2, bars: 2, castle: 3, idle: 1.5 }
const REECE_PLAY_PATIENCE = 900 // ticks to get there
const REECE_PLAY_LINES = {
  swing: ['Higher! Higher!', 'I can see over the chimneys!', 'Look at me, I\'m a hawk!', 'One more go and I\'ll touch the clouds!', 'Don\'t stand so near, I\'ll knock your hat off!'],
  horse: ['Ride on, brave steed!', 'Over the hills, and home by supper!', 'Swiftest horse in all the valley!', 'Whoa there! Easy now!', 'Make way for the king\'s rider!'],
  seesaw: ['Up I go!', 'You\'re as heavy as a millstone!', 'Don\'t you dare jump off!', 'I\'m up! I\'m down! I\'m up again!', 'Hold on tight!'],
  fort: ['I\'m king of the castle!', 'I can see the whole lake from up here!', 'Who goes there? Say the password!', 'No grown folk allowed!', 'To the watchtower!'],
  bars: ['Don\'t let go, or the crocodiles get you!', 'Look, I\'m a squirrel!', 'My arms are made of iron!', 'Just one more!'],
  castle: ['This one\'s for the king!', 'It wants a taller tower.', 'Mind where you step, that\'s the moat!', 'Someday I\'ll build a real one.'],
  stamp: ['Here comes the giant!', 'The tide\'s coming in!', 'Down with the towers!', 'Boom! Now we can build a better one!'],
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
  if (child.isPassenger()) child.stopRiding() // still on a seat from before the scripts were loaded again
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
  if (level.isPositionEntityTicking(child.blockPosition())) {
    let long = REECE_SLIDES[1]
    if (reecePlayTicks >= (reecePlayShut.fort || 0) && others.filter(t => t.kind === 'fort').length < 3) can.push({ kind: 'fort', slide: long, stand: long.by, like: REECE_PLAY_LIKE.fort })
    let [x, y, z] = REECE_BARS.block
    if (!others.some(t => t.kind === 'bars') && /monkey_bars|climbing_frame/.test(String(level.getBlock(x, y, z).id))) can.push({ kind: 'bars', stand: REECE_BARS.stand, like: REECE_PLAY_LIKE.bars })
  }
  let castle = reecePlaySand(level, others)
  if (castle) can.push(castle)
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

// A castle to build or to stamp on, or null. Castles of their own are written down in the world's data.
function reecePlaySand(level, others) {
  let [x0, y, z0, x1, z1] = REECE_SANDBOX
  let spots = []
  for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) {
    let key = `${x} ${y} ${z}`
    if (others.some(t => t.key === key) || String(level.getBlock(x, y - 1, z).id) !== 'minecraft:sand') continue
    let id = String(level.getBlock(x, y, z).id)
    let own = reecePlayOwn(level, key)
    if (own && id !== 'beachparty:sandcastle' && id !== 'beachparty:sand_pile') own = reecePlayOwn(level, key, false) // washed away
    if (id !== 'minecraft:air' && !own) continue
    let around = [[1, 0], [-1, 0], [0, 1], [0, -1], [2, 0], [-2, 0], [0, 2], [0, -2], [1, 1], [-1, 1], [1, -1], [-1, -1]].map(d => global.REECE_OPEN_SPOT(level, x + d[0], y, z + d[1])).filter(s => s && s[1] === y && !others.some(t => t.stand && t.stand.join(' ') === s.join(' ')))
    if (around.length) spots.push({ kind: 'castle', at: [x, y, z], key: key, stand: around[Math.floor(Math.random() * Math.min(4, around.length))], stamp: own, like: REECE_PLAY_LIKE.castle })
  }
  return spots.length ? spots[Math.floor(Math.random() * spots.length)] : null
}

function reecePlayOwn(level, key, set) {
  let data = level.server.persistentData
  let own = String(data.getString('reeceCastles')).split(',').filter(k => k)
  if (set != null) {
    own = own.filter(k => k !== key)
    if (set) own.push(key)
    data.putString('reeceCastles', own.join(','))
  }
  return own.indexOf(key) >= 0
}

// the next bit of it. False when there is nothing more to do.
function reecePlayDig(turn) {
  let level = turn.who.level
  let [x, y, z] = turn.at
  let block = level.getBlock(x, y, z)
  let id = String(block.id)
  let run = command => level.server.runCommandSilent(command)
  let dust = (n, sound) => {
    run(`particle minecraft:block minecraft:sand ${x + 0.5} ${y + 0.3} ${z + 0.5} 0.25 0.15 0.25 0 ${n}`)
    run(`playsound minecraft:block.sand.${sound} block @a[distance=..14] ${x + 0.5} ${y + 0.3} ${z + 0.5} 0.5 ${(0.9 + Math.random() * 0.2).toFixed(2)}`)
  }
  if (turn.stamp) {
    if (reecePlayOwn(level, turn.key)) {
      if (/^beachparty:sand/.test(id)) {
        run(`setblock ${x} ${y} ${z} minecraft:air`)
        dust(40, 'break')
      }
      reecePlayOwn(level, turn.key, false)
    }
    return false
  }
  if (turn.part >= REECE_CASTLE.length) return false
  if (turn.part ? !/^beachparty:sand(castle|_pile)$/.test(id) : id !== 'minecraft:air') return false // somebody else did something there
  let has = REECE_CASTLE.slice(0, turn.part + 1).join('')
  run(`setblock ${x} ${y} ${z} ${turn.part ? `beachparty:sandcastle[${['tall', 'right', 'top', 'left'].map(tower => `${tower}=${has.indexOf(tower) >= 0}`).join(',')}]` : 'beachparty:sand_pile'}`)
  if (!turn.part) reecePlayOwn(level, turn.key, true)
  dust(10, 'place')
  turn.part++
  return true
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
  if (Math.random() < REECE_PLAY_SAYS) global.REECE_TELL(turn.who, reecePlayPick(REECE_PLAY_LINES[turn.stamp ? 'stamp' : turn.kind === 'fort' && turn.step === 'down' ? 'slide' : turn.kind]))
}

function reecePlayPick(list) {
  return list[Math.floor(Math.random() * list.length)]
}

function reecePlayGetOn(id, turn) {
  let who = turn.who
  delete reeceRoutes[id]
  who.getBrain().eraseMemory($ReeceMemory.WALK_TARGET)
  who.getNavigation().stop()
  if (turn.kind === 'castle') {
    turn.step = 'on'
    turn.part = 0
    turn.next = reecePlayTicks + 30
    turn.until = reecePlayTicks + 1200
    return reecePlaySay(turn)
  }
  if (turn.kind === 'slide' || turn.kind === 'fort' || turn.kind === 'bars') {
    turn.step = 'up'
    turn.since = reecePlayTicks
    turn.left = turn.kind === 'bars' ? REECE_BARS.way.slice() : turn.kind === 'fort' ? reecePlayFort() : turn.slide.way.slice()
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

// up to the fort, now here, now there on its floor, and back to the long slide
function reecePlayFort() {
  let [x0, z0, x1, z1] = REECE_FORT_FLOOR
  let way = REECE_FORT.concat([{ say: true }])
  for (let n = 2 + Math.floor(Math.random() * 3); n > 0; n--) way.push([x0 + Math.random() * (x1 - x0), z0 + Math.random() * (z1 - z0)], { wait: reecePlayBetween([60, 180]) })
  return way.concat(REECE_FORT_BACK)
}

// Who still sits on something, or is up in the tree, from before the scripts were loaded again: nobody would ever call them down,
// and they'd be there all night.
function reecePlayLeft(level) {
  global.CREATURES_OF(level, 'minecraft:villager').forEach(who => {
    let id = String(who.uuid)
    if (!who.isAlive() || !who.tags.contains('reece_child') || reecePlayTurns[id] || global.REECE_SEATED(id)) return
    let [x0, y0, z0, x1, y1, z1] = REECE_PLAYGROUND_AREA
    if (who.x < x0 || who.x > x1 + 1 || who.z < z0 || who.z > z1 + 1) return
    let seat = who.getVehicle()
    let up = who.y > REECE_PLAYGROUND[1] + 1.5
    if (seat ? !String(seat.type).startsWith('village_playground:') : !up) return
    if (seat) who.stopRiding()
    if (up) reecePlayLand(who)
    console.info(`[reece] ${who.getName().getString()} was still on the playground, now at ${who.x.toFixed(1)} ${who.y.toFixed(1)} ${who.z.toFixed(1)}`)
  })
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
      if (turn.kind === 'castle' && reecePlayTicks <= turn.until) {
        reeceDaysLook(who, turn.at)
        if (reeceDaysFar(who, turn.stand) > 1.5) return reeceDaysWalk(who, turn.stand, 0.5)
        who.getBrain().eraseMemory($ReeceMemory.WALK_TARGET)
        if (reecePlayTicks < turn.next) return
        turn.next = reecePlayTicks + reecePlayBetween(REECE_CASTLE_STEP)
        if (!reecePlayDig(turn)) reecePlayDone(id)
        return
      }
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

// up the ladder and hand over hand along the bars, a pull at a time; at the end they drop
function reecePlayHang(id, turn, to) {
  let who = turn.who
  let [x, y, z] = [0, 1, 2].map(n => to[n] - turn.spot[n])
  let far = Math.sqrt(x * x + y * y + z * z)
  let along = Math.abs(x) > 0.05 && turn.left.length === 1
  let pull = along ? Math.sin(reecePlayTicks / 5) : 0
  let pace = along ? 0.06 * Math.max(0, pull) + 0.005 : 0.06
  let part = far > pace ? pace / far : 1
  turn.spot = [turn.spot[0] + x * part, turn.spot[1] + y * part, turn.spot[2] + z * part]
  let yaw = along ? -90 + 14 * Math.sin(reecePlayTicks / 10) : 90
  who.setYaw(yaw)
  who.setYBodyRot(yaw)
  who.setYHeadRot(along ? -90 : 90)
  who.setPosition(turn.spot[0], turn.spot[1], turn.spot[2])
  if (part < 1) return
  turn.left.shift()
  if (turn.left.length === 1) reecePlaySay(turn)
  if (turn.left.length) return
  turn.step = 'on'
  turn.until = 0
}

// one tick further up the tree
function reecePlayUp(id, turn) {
  let who = turn.who
  if (!who.isAlive() || who.isRemoved()) return
  who.fallDistance = 0
  who.setMotion(0, 0, 0)
  if (turn.step === 'up') {
    let to = turn.left[0]
    if (to.say || to.wait) { // at the top
      if (to.say) reecePlaySay(turn)
      if (to.wait && turn.wait == null) turn.wait = reecePlayTicks + to.wait
      if (to.say || reecePlayTicks > turn.wait) {
        turn.wait = null
        turn.left.shift()
      }
      return who.setPosition(turn.spot[0], turn.spot[1], turn.spot[2]) // and looks about
    }
    if (turn.kind === 'bars') return reecePlayHang(id, turn, to)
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
      let name = turn.kind === 'fort' ? 'fort' : turn.slide.name
      console.info(`[reece] no way up (${name}) any more at ${next.map(n => n.toFixed(1)).join(' ')}`)
      reecePlayShut[name] = reecePlayTicks + 24000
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
    if (reecePlayTicks % 2) for (let id in reecePlayTurns) if (reecePlayTurns[id].kind === 'seesaw' && reecePlayTurns[id].step === 'on') reeceSeatNeck(reecePlayTurns[id].who)
    for (let id in reecePlayTurns) if (/^(up|top)$/.test(reecePlayTurns[id].step)) reecePlayUp(id, reecePlayTurns[id])
    if (reecePlayTicks % 10 === 3) reecePlayRound(event.server.overworld())
    if (reecePlayTicks % 200 === 63) reecePlayLeft(event.server.overworld())
  } catch (e) {
    if (reecePlayTicks > reecePlayQuiet) {
      console.error(`[reece] playground failed: ${e}`)
      reecePlayQuiet = reecePlayTicks + 1200
    }
  }
})
