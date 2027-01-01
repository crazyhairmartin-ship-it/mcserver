// The playground blocks (startup_scripts/playground.js): recipes, and a seat for players on swings, spring horses and seesaws.
// Right-click with the main hand to sit, sneak to get off. Whoever sits down on a seesaw tips it to their side.
// The village's children sit on swings and spring horses by themselves: reece_seats.js counts those as seats.

const PLAY_SEATS = /^fotf:\w+_(swing|spring_horse|seesaw)$/
const PLAY_SEAT_TOP = { swing: 9.5 / 16, spring_horse: 12 / 16 }
const PLAY_SEAT_LOW = 0.235 // what a player rides is this far below the seat
const PLAY_SEESAW = { reach: 0.92, low: 0.24, high: 1.0 } // the ends' seats: how far from the middle, and their tops

let $PlayBox = Java.loadClass('net.minecraft.world.phys.AABB')
let playSeats = [] // { thing, block, end }, for the players on them now
let playTicks = 0

ServerEvents.recipes(event => {
  let rope = '#forge:string'
  Object.keys(global.PLAY_WOODS || {}).forEach(wood => {
    let id = piece => `fotf:${wood}_${piece}`
    if (!Item.exists(id('slide'))) return
    let keys = { P: `minecraft:${wood}_planks`, L: `minecraft:stripped_${wood}_log`, R: rope, S: 'minecraft:stick', W: '#minecraft:wool', I: 'minecraft:iron_ingot', D: 'minecraft:sand' }
    let make = (piece, count, rows) => {
      let used = {}
      rows.join('').replace(/ /g, '').split('').forEach(k => { used[k] = keys[k] })
      event.shaped(Item.of(id(piece), count), rows, used).id(id(piece))
    }
    make('slide', 2, ['  P', ' PL', 'PLS'])
    make('slide_end', 2, ['P P', 'PLP'])
    make('swing', 2, ['R R', 'R R', 'PPP'])
    make('swing_frame', 2, [' L ', 'SSS', 'L L'])
    make('seesaw', 1, ['W W', 'PPP', ' L '])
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

function playRider(level, x, y, z) { // someone is there already; what was left behind by a player who logged off goes
  let taken = false
  level.getEntitiesWithin(new $PlayBox(x - 0.3, y - 0.9, z - 0.3, x + 0.3, y + 0.7, z + 0.3)).forEach(e => {
    if (e.tags.contains('play_seat') && !e.isVehicle()) e.discard()
    else if (e.isPassenger()) taken = true
  })
  return taken
}

// where an end of a seesaw is: 1 the front, -1 the back
function playSeesawEnd(block, down, end, back) {
  return [block.x + 0.5 + down.getStepX() * end * PLAY_SEESAW.reach, block.y + (back === (end < 0) ? PLAY_SEESAW.low : PLAY_SEESAW.high), block.z + 0.5 + down.getStepZ() * end * PLAY_SEESAW.reach]
}

BlockEvents.rightClicked(event => {
  let { block, player } = event
  let kind = PLAY_SEATS.exec(String(block.id))
  if (!kind || String(event.hand) !== 'MAIN_HAND' || player.isShiftKeyDown() || player.isPassenger()) return
  let level = block.level
  let state = block.blockState
  let down = state.getValue(BlockProperties.HORIZONTAL_FACING)
  let end = 0
  let at = [block.x + 0.5, block.y + PLAY_SEAT_TOP[kind[1]], block.z + 0.5]
  let yaw = down.toYRot()
  if (kind[1] === 'seesaw') {
    end = (player.x - at[0]) * down.getStepX() + (player.z - at[2]) * down.getStepZ() >= 0 ? 1 : -1
    let free = e => !playSeats.some(s => s.end === e && s.block.pos.equals(block.pos))
    if (!free(end)) end = -end
    if (!free(end)) return event.cancel()
    at = playSeesawEnd(block, down, end, end < 0)
    yaw = end > 0 ? down.getOpposite().toYRot() : down.toYRot()
  } else if (playRider(level, at[0], at[1], at[2])) return event.cancel()
  let thing = level.createEntity('minecraft:block_display')
  thing.addTag('play_seat')
  thing.setPositionAndRotation(at[0], at[1] - PLAY_SEAT_LOW, at[2], yaw, 0)
  thing.spawn()
  player.setYaw(yaw)
  if (!player.startRiding(thing, true)) {
    thing.discard()
    return
  }
  playSeats.push({ thing: thing, block: block, end: end })
  if (end) {
    level.setBlock(block.pos, state.setValue(BlockProperties.POWERED, end < 0), 3)
    playSeats.forEach(s => { // the other one goes up
      if (s.end !== -end || !s.block.pos.equals(block.pos)) return
      let up = playSeesawEnd(block, down, -end, end < 0)
      s.thing.setPosition(up[0], up[1] - PLAY_SEAT_LOW, up[2])
    })
  }
  event.cancel()
})

ServerEvents.tick(event => {
  if (++playTicks % 5 || !playSeats.length) return
  playSeats = playSeats.filter(s => {
    if (s.thing.isVehicle() && PLAY_SEATS.test(String(s.block.id))) return true
    s.thing.ejectPassengers()
    s.thing.discard()
    return false
  })
})
