// The playground blocks (startup_scripts/playground.js): recipes, seats for players, what moves, and slide curves that fit themselves in.
//
// Right-click a swing, a spring horse or a seesaw to sit, sneak to get off. While someone sits there the block hides what moves (lit)
// and a block display shows it instead; the seat goes along. The village's children sit on swings and spring horses by themselves
// (reece_seats.js calls PLAY_RIDE). A seesaw tips to who is on it, and goes up and down with two.
// Dylan, 2027-01-01: "i want the swings to be able to work".
//
// PLAY_RIDE(level, [x, y, z], thing)   someone rides this thing, set down where the seat is at rest: it moves from now on

const PLAY_SEATS = /^fotf:\w+_(swing|spring_horse|seesaw)$/
const PLAY_SLIDES = /^fotf:\w+_(slide|slide_end|slide_curve)$/
const PLAY_SEAT_LOW = 0.235 // what a player rides is this far below the seat
// Blocks and degrees: the height it turns about, the seat above that, how far it turns, ticks there and back, ticks to get going
const PLAY_MOVES = {
  swing: { pivot: 2, seat: -1.375, far: 32, beat: 56, grow: 60 },
  spring_horse: { pivot: 0.125, seat: 0.6875, far: 11, beat: 26, grow: 12 },
  seesaw: { pivot: 0.5625, seat: 0.0625, far: 22.5, beat: 70, reach: 1.03 }
}
const PLAY_TURN = 3.14159265 / 180

let $PlayBox = Java.loadClass('net.minecraft.world.phys.AABB')
let playMoving = {} // 'x y z': { level, at, kind, id, front, show, riders: [{ thing, end, low }], tick, much, angle }
let playOld = null // what moved when the scripts or the server stopped
let playQuiet = 0
let playTicks = 0

ServerEvents.recipes(event => {
  let rope = '#forge:string'
  Object.keys(global.PLAY_WOODS || {}).forEach(wood => {
    let id = piece => `fotf:${wood}_${piece}`
    if (!Item.exists(id('slide'))) return
    let keys = { P: `minecraft:${wood}_planks`, L: `minecraft:stripped_${wood}_log`, R: rope, C: 'minecraft:chain', S: 'minecraft:stick', W: '#minecraft:wool', I: 'minecraft:iron_ingot', D: 'minecraft:sand' }
    let make = (piece, count, rows) => {
      let used = {}
      rows.join('').replace(/ /g, '').split('').forEach(k => { used[k] = keys[k] })
      event.shaped(Item.of(id(piece), count), rows, used).id(id(piece))
    }
    make('slide', 2, ['  P', ' PL', 'PLS'])
    make('slide_end', 2, ['P P', 'PLP'])
    make('slide_curve', 2, ['PPP', 'PL ', 'P P'])
    make('swing', 2, ['C C', 'C C', 'PPP'])
    make('seesaw', 1, ['S S', 'PPP', ' L '])
    make('climbing_net', 4, ['RSR', 'SRS', 'RSR'])
    make('sandbox_edge', 4, ['DDD', 'LLL'])
    make('sandbox_corner', 2, ['LDD', 'LLL'])
    make('spring_horse', 1, ['P  ', 'PWP', ' I '])
    make('monkey_bars', 4, ['L L', 'SSS', 'L L'])
  })
  if (Item.exists('fotf:sandbox_middle')) event.shaped('8x fotf:sandbox_middle', ['DDD'], { D: 'minecraft:sand' }).id('fotf:sandbox_middle')
})

ServerEvents.tags('block', event => {
  Object.keys(global.PLAY_WOODS || {}).forEach(wood => event.add('minecraft:mineable/axe', `fotf:${wood}_monkey_bars`))
})

// What is ahead of the front by `ahead` and above the pivot by `up`, after the front has gone up by so many degrees.
function playTilt(degrees, ahead, up) {
  let c = Math.cos(degrees * PLAY_TURN)
  let s = Math.sin(degrees * PLAY_TURN)
  return [ahead * c - up * s, ahead * s + up * c]
}

function playShow(m) { // the display stands in the middle of the block; the model turns about the pivot
  let { pivot } = PLAY_MOVES[m.kind]
  let degrees = m.angle + (m.kind === 'seesaw' ? 22.5 : 0) // its plank is drawn with the front down
  let [fx, fz] = m.front
  let [ahead, up] = playTilt(degrees, -0.5 * (fx + fz), -pivot)
  let side = 0.5 * (fz - fx) // sideways of the front, along (-fz, fx), nothing turns
  let x = fx * ahead - fz * side
  let z = fz * ahead + fx * side
  let s = Math.sin(degrees * PLAY_TURN / 2)
  let f = n => `${n.toFixed(5)}f`
  return `{start_interpolation:0,interpolation_duration:1,transformation:{translation:[${f(x)},${f(pivot - 0.5 + up)},${f(z)}],left_rotation:[${f(-fz * s)},0f,${f(fx * s)},${f(Math.cos(degrees * PLAY_TURN / 2))}],scale:[1f,1f,1f],right_rotation:[0f,0f,0f,1f]}}`
}

function playSeat(m, end) { // where the seat is now
  let move = PLAY_MOVES[m.kind]
  let [ahead, up] = playTilt(m.angle, end * (move.reach || 0), move.seat)
  return [m.at[0] + 0.5 + m.front[0] * ahead, m.at[1] + move.pivot + up, m.at[2] + 0.5 + m.front[1] * ahead]
}

function playSetState(m, lit, back) {
  let pos = new BlockPos(m.at[0], m.at[1], m.at[2])
  let state = m.level.getBlockState(pos)
  if (String(state.block.id) !== m.id) return
  state = state.setValue(BlockProperties.LIT, lit)
  if (m.kind === 'seesaw') state = state.setValue(BlockProperties.POWERED, back)
  m.level.setBlock(pos, state, 2)
}

function playClear(level, at, tags) { // what was left behind there
  level.getEntitiesWithin(new $PlayBox(at[0] - 1, at[1] - 1, at[2] - 1, at[0] + 2, at[1] + 2, at[2] + 2)).forEach(e => {
    if (e.tags.contains('play_show') && tags.show === `${Math.floor(e.x)} ${Math.floor(e.y)} ${Math.floor(e.z)}` || e.tags.contains('play_seat') && !e.isVehicle()) e.discard()
  })
}

function playRemember(server) {
  server.persistentData.putString('playMoving', Object.keys(playMoving).join(';'))
}

function playStart(level, at) {
  let key = at.join(' ')
  if (playMoving[key]) return playMoving[key]
  let state = level.getBlockState(new BlockPos(at[0], at[1], at[2]))
  let id = String(state.block.id)
  let kind = PLAY_SEATS.exec(id)
  if (!kind) return null
  let facing = state.getValue(BlockProperties.HORIZONTAL_FACING)
  let m = { level: level, at: at, kind: kind[1], id: id, front: [facing.getStepX(), facing.getStepZ()], riders: [], tick: 0, much: 0, angle: 0 }
  if (m.kind === 'seesaw') m.angle = state.getValue(BlockProperties.POWERED) ? 22.5 : -22.5
  playClear(level, at, { show: key })
  m.show = level.createEntity('minecraft:block_display')
  m.show.addTag('play_show')
  m.show.setPositionAndRotation(at[0] + 0.5, at[1] + 0.5, at[2] + 0.5, 0, 0)
  m.show.mergeNbt(`{block_state:{Name:"${id}",Properties:{facing:"${facing.getName()}",lit:"${m.kind === 'seesaw'}",powered:"true"}}}`)
  m.show.mergeNbt(playShow(m))
  m.show.spawn()
  playSetState(m, true, false)
  playMoving[key] = m
  playRemember(level.server)
  return m
}

function playStop(key) {
  let m = playMoving[key]
  delete playMoving[key]
  m.riders.forEach(r => {
    if (!r.thing.tags.contains('play_seat')) return
    r.thing.ejectPassengers()
    r.thing.discard()
  })
  playSetState(m, false, m.angle > 0)
  m.show.discard()
  playRemember(m.level.server)
}

global.PLAY_RIDE = (level, at, thing, end) => {
  let m = playStart(level, at)
  if (!m) return false
  let move = PLAY_MOVES[m.kind]
  m.riders.push({ thing: thing, end: end || 0, low: end ? PLAY_SEAT_LOW : at[1] + move.pivot + move.seat - thing.y })
  return true
}

global.PLAY_DEBUG = () => Object.keys(playMoving).map(key => `${playMoving[key].kind} ${key}: ${playMoving[key].riders.length} on it, ${playMoving[key].angle.toFixed(1)} degrees`).join('; ') || 'nothing moves'

function playMove(key) {
  let m = playMoving[key]
  let move = PLAY_MOVES[m.kind]
  m.tick++
  m.riders = m.riders.filter(r => {
    if (!r.thing.isRemoved() && r.thing.isVehicle()) return true
    if (!r.thing.isRemoved() && r.thing.tags.contains('play_seat')) r.thing.discard()
    return false
  })
  if (String(m.level.getBlock(m.at[0], m.at[1], m.at[2]).id) !== m.id) return playStop(key)
  let wave = Math.sin(m.tick / move.beat * 360 * PLAY_TURN)
  if (m.kind === 'seesaw') {
    let to = m.riders.length > 1 ? wave * move.far : m.riders.length ? -m.riders[0].end * move.far : m.angle > 0 ? move.far : -move.far
    if (!m.riders.length && m.angle === to) return playStop(key)
    m.angle += Math.max(-2.6, Math.min(2.6, to - m.angle))
  } else {
    m.much = Math.max(0, Math.min(1, m.much + (m.riders.length ? 1 : -1) / move.grow))
    if (!m.riders.length && !m.much) {
      m.angle = 0
      return playStop(key)
    }
    m.angle = wave * m.much * move.far
  }
  m.show.mergeNbt(playShow(m))
  m.riders.forEach(r => {
    let seat = playSeat(m, r.end)
    r.thing.setPosition(seat[0], seat[1] - r.low, seat[2])
  })
}

BlockEvents.rightClicked(event => {
  let { block, player } = event
  let id = String(block.id)
  if (!id.startsWith('fotf:') || String(event.hand) !== 'MAIN_HAND' || player.isShiftKeyDown() || player.isPassenger()) return
  if (/_slide_curve$/.test(id) && player.getMainHandItem().isEmpty()) { // the next of its four ways
    block.level.setBlock(block.pos, block.blockState.setValue(BlockProperties.HORIZONTAL_FACING, block.blockState.getValue(BlockProperties.HORIZONTAL_FACING).getClockWise()), 3)
    player.swing()
    return event.cancel()
  }
  let kind = PLAY_SEATS.exec(id)
  if (!kind) return
  event.cancel()
  let at = [block.x, block.y, block.z]
  let front = block.blockState.getValue(BlockProperties.HORIZONTAL_FACING)
  let riders = (playMoving[at.join(' ')] || { riders: [] }).riders
  let end = 0
  if (kind[1] === 'seesaw') {
    end = (player.x - at[0] - 0.5) * front.getStepX() + (player.z - at[2] - 0.5) * front.getStepZ() >= 0 ? 1 : -1
    if (riders.some(r => r.end === end)) end = -end
    if (riders.some(r => r.end === end)) return
  } else if (riders.length) return
  let m = playStart(block.level, at)
  if (!m) return
  let seat = playSeat(m, end)
  let yaw = end > 0 ? front.getOpposite().toYRot() : front.toYRot() // on a seesaw one looks at the other
  let thing = block.level.createEntity('minecraft:block_display')
  thing.addTag('play_seat')
  thing.setPositionAndRotation(seat[0], seat[1] - PLAY_SEAT_LOW, seat[2], yaw, 0)
  thing.spawn()
  player.setYaw(yaw)
  if (!player.startRiding(thing, true)) return thing.discard()
  m.riders.push({ thing: thing, end: end, low: PLAY_SEAT_LOW })
})

// Which sides of a curve have a slide that leads in or out: one on the same level that ends here, or one below that starts here.
function playSlideAt(level, x, y, z, side) {
  let bx = x + side.getStepX()
  let bz = z + side.getStepZ()
  let beside = level.getBlock(bx, y, bz)
  let kind = PLAY_SLIDES.exec(String(beside.id))
  if (kind) {
    let way = beside.blockState.getValue(BlockProperties.HORIZONTAL_FACING)
    if (kind[1] === 'slide') return way === side.getOpposite()
    if (kind[1] === 'slide_end') return way.getAxis() === side.getAxis()
    return way === side.getOpposite() || way.getClockWise() === side.getOpposite()
  }
  let below = level.getBlock(bx, y - 1, bz)
  return /^fotf:\w+_slide$/.test(String(below.id)) && below.blockState.getValue(BlockProperties.HORIZONTAL_FACING) === side
}

function playFitCurve(level, x, y, z) {
  let block = level.getBlock(x, y, z)
  if (!/^fotf:\w+_slide_curve$/.test(String(block.id))) return
  let now = block.blockState.getValue(BlockProperties.HORIZONTAL_FACING)
  let best = now
  let most = -1
  for (let n = 0, way = now; n < 4; n++, way = way.getClockWise()) {
    let fits = (playSlideAt(level, x, y, z, way) ? 1 : 0) + (playSlideAt(level, x, y, z, way.getClockWise()) ? 1 : 0)
    if (fits > most) {
      most = fits
      best = way
    }
  }
  if (best !== now) level.setBlock(block.pos, block.blockState.setValue(BlockProperties.HORIZONTAL_FACING, best), 3)
}

BlockEvents.placed(event => {
  let { block } = event
  if (!PLAY_SLIDES.test(String(block.id))) return
  let { x, y, z, level } = block
  playFitCurve(level, x, y, z)
  ;[[1, 0], [-1, 0], [0, 1], [0, -1]].forEach(d => {
    playFitCurve(level, x + d[0], y, z + d[1])
    playFitCurve(level, x + d[0], y + 1, z + d[1])
  })
})

// A swing in full swing when the server stopped comes back to rest.
function playRest(server) {
  if (playOld == null) playOld = String(server.persistentData.getString('playMoving')).split(';').filter(key => key)
  let level = server.overworld()
  playOld = playOld.filter(key => {
    if (playMoving[key]) return false
    let at = key.split(' ').map(Number)
    let pos = new BlockPos(at[0], at[1], at[2])
    if (!level.isLoaded(pos)) return true
    let state = level.getBlockState(pos)
    if (PLAY_SEATS.test(String(state.block.id))) level.setBlock(pos, state.setValue(BlockProperties.LIT, false), 2)
    playClear(level, at, { show: key })
    return false
  })
}

ServerEvents.tick(event => {
  playTicks++
  try {
    if (playTicks % 100 === 20 && (playOld == null || playOld.length)) playRest(event.server)
    Object.keys(playMoving).forEach(playMove)
  } catch (e) {
    if (playTicks > playQuiet) {
      console.error(`[playground] failed: ${e}`)
      playQuiet = playTicks + 1200
    }
  }
})
