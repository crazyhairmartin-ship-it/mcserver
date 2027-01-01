// Playground blocks in three woods (Dylan, 2027-01-01: "how hard would it be to create some modded playground blocks?").
// Models come from tools/playground/make_playground.py; recipes and sitting are in server_scripts/playground.js.
// A piece looks at whoever places it: a slide comes down towards you, a sandbox edge has its plank on your side.
global.PLAY_WOODS = { oak: 'Oak', spruce: 'Spruce', birch: 'Birch' }
// piece: [name, its boxes in pixels]
global.PLAY_PIECES = {
  slide: ['Slide', [0, 1, 2, 3, 4, 5, 6, 7].map(n => [0, 0, 2 * n, 16, 2 * n + 2, 2 * n + 2])],
  slide_end: ['Slide End', [[0, 0, 0, 16, 1, 16]]],
  slide_curve: ['Slide Curve', [[0, 0, 0, 16, 1, 16]]], // open at the front and to the right of that
  swing: ['Swing', [[1, 8, 4, 15, 10, 12]]],
  seesaw: ['Seesaw', [[4, 0, 0, 12, 9, 16]]],
  climbing_net: ['Climbing Net', [[0, 0, 14, 16, 16, 16]]],
  sandbox_edge: ['Sandbox Edge', [[0, 0, 0, 16, 6, 4], [0, 0, 4, 16, 4, 16]]],
  sandbox_corner: ['Sandbox Corner', [[0, 0, 0, 16, 6, 4], [0, 0, 4, 4, 6, 16], [4, 0, 4, 16, 4, 16]]],
  spring_horse: ['Spring Horse', [[4, 0, 1, 12, 12, 15]]]
}
const PLAY_SLIDE_PUSH = 0.07 // blocks per tick, every tick
const PLAY_SLIDE_FAST = 0.42

// Runs for the player on their own game and for everyone else on the server. Who sneaks stays where they are.
global.PLAY_SLIDE = ctx => {
  let down = ctx.state.getValue(BlockProperties.HORIZONTAL_FACING)
  let who = ctx.entity
  let move = who.getDeltaMovement()
  let along = Math.min(PLAY_SLIDE_FAST, move.x() * down.getStepX() + move.z() * down.getStepZ() + PLAY_SLIDE_PUSH)
  who.setDeltaMovement(new Vec3d(down.getStepX() ? down.getStepX() * along : move.x() * 0.5, -Math.abs(along), down.getStepZ() ? down.getStepZ() * along : move.z() * 0.5))
}

// Round the corner: towards the middle line of the way out. Out is the side one doesn't come from.
global.PLAY_CURVE = ctx => {
  let who = ctx.entity
  let move = who.getDeltaMovement()
  let speed = Math.hypot(move.x(), move.z())
  if (speed < 0.03) return
  let a = ctx.state.getValue(BlockProperties.HORIZONTAL_FACING)
  let b = a.getClockWise()
  let to = side => move.x() * side.getStepX() + move.z() * side.getStepZ()
  let fromA = to(a) < -0.02 || to(b) < -0.02 ? to(a) <= to(b) : to(b) >= to(a)
  let out = fromA ? b : a
  let back = fromA ? a : b
  let late = (who.x - ctx.pos.x - 0.5) * back.getStepX() + (who.z - ctx.pos.z - 0.5) * back.getStepZ()
  let turn = -Math.max(-1, Math.min(1, late * 2.5))
  let x = out.getStepX() + back.getStepX() * turn
  let z = out.getStepZ() + back.getStepZ() * turn
  let k = Math.min(PLAY_SLIDE_FAST, Math.max(0.24, speed)) / Math.hypot(x, z)
  who.setDeltaMovement(new Vec3d(x * k, move.y(), z * k))
}

StartupEvents.registry('block', event => {
  Object.keys(global.PLAY_WOODS).forEach(wood => {
    Object.keys(global.PLAY_PIECES).forEach(piece => {
      let id = `fotf:${wood}_${piece}`
      let block = event.create(id, 'cardinal')
        .displayName(Text.of(`${global.PLAY_WOODS[wood]} ${global.PLAY_PIECES[piece][0]}`))
        .model(`fotf:block/${wood}_${piece}`)
        .woodSoundType()
        .hardness(1)
        .resistance(3)
        .fullBlock(false)
        .notSolid()
        .redstoneConductor(false)
        .suffocating(false)
        .viewBlocking(false)
        .tagBlock('minecraft:mineable/axe')
      global.PLAY_PIECES[piece][1].forEach(b => block.box(b[0], b[1], b[2], b[3], b[4], b[5]))
      if (piece === 'swing') block.noCollision()
      if (piece === 'climbing_net') block.tagBlock('minecraft:climbable')
      if (piece === 'slide') block.slipperiness(0.98).steppedOn(ctx => global.PLAY_SLIDE(ctx))
      if (piece === 'slide_end') block.slipperiness(0.94)
      if (piece === 'slide_curve') block.slipperiness(0.98).steppedOn(ctx => global.PLAY_CURVE(ctx))
      // lit: it moves, and a block display shows the part that does (server_scripts/playground.js)
      if (piece === 'swing' || piece === 'spring_horse') block.property(BlockProperties.LIT).defaultState(state => state.set(BlockProperties.LIT, false))
      // the front end is down; with power on, the back end is
      if (piece === 'seesaw') block.property(BlockProperties.LIT).property(BlockProperties.POWERED).defaultState(state => state.set(BlockProperties.LIT, false).set(BlockProperties.POWERED, false))
    })
    // A chain by its class: ParCool lets you hang from those.
    let $ChainBlock = Java.loadClass('net.minecraft.world.level.block.ChainBlock')
    let $BlockProperties = Java.loadClass('net.minecraft.world.level.block.state.BlockBehaviour$Properties')
    event.createCustom(`fotf:${wood}_monkey_bars`, () => new $ChainBlock($BlockProperties.of().strength(1, 3).sound(SoundType.WOOD).noOcclusion()))
  })
  event.create('fotf:sandbox_middle').displayName(Text.of('Sandbox Middle')).model('fotf:block/sandbox_middle').sandSoundType().hardness(0.6)
    .box(0, 0, 0, 16, 4, 16).fullBlock(false).notSolid().redstoneConductor(false).suffocating(false).viewBlocking(false).tagBlock('minecraft:mineable/shovel')
})

StartupEvents.registry('item', event => {
  let $BlockItem = Java.loadClass('net.minecraft.world.item.BlockItem')
  let $ItemProperties = Java.loadClass('net.minecraft.world.item.Item$Properties')
  Object.keys(global.PLAY_WOODS).forEach(wood => {
    event.createCustom(`fotf:${wood}_monkey_bars`, () => new $BlockItem(Block.getBlock(`fotf:${wood}_monkey_bars`), new $ItemProperties()))
  })
})

StartupEvents.registry('creative_mode_tab', event => {
  event.create('fotf:aa_playground').displayName(Text.of('Playground & Statues')).icon(() => 'fotf:oak_spring_horse').content(() => {
    let ids = []
    Object.keys(global.PLAY_WOODS).forEach(wood => Object.keys(global.PLAY_PIECES).concat('monkey_bars').forEach(piece => ids.push(`fotf:${wood}_${piece}`)))
    ids.push('fotf:sandbox_middle')
    Object.keys(global.STATUES).forEach(who => Object.keys(global.STATUE_POSES).forEach(pose => ids.push(`fotf:statue_${who}_${pose}`)))
    return ids.filter(id => Item.exists(id))
  })
})
