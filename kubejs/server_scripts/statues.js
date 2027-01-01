// The statue (startup_scripts/statues.js) is cut from chiseled stone bricks, as Iron's own statue is. Right-click it with a pickaxe
// and the menu opens: above who it is, below how they stand. It changes at each click; close the menu when it is right.
const STATUE_ROWS = 6
const STATUE_POSES_FROM = 2 // the row the poses begin in

ServerEvents.recipes(event => {
  if (!Item.exists('fotf:statue')) return
  event.stonecutting('fotf:statue', 'minecraft:chiseled_stone_bricks').id('fotf:statue')
  global.STATUE_OLD.forEach(id => event.shapeless('fotf:statue', [id]).id(`${id}_to_statue`))
})

function statuePicture(figure, pose, name, chosen) {
  return Item.of('fotf:statue', `{CustomModelData:${figure * 100 + pose + 1}${chosen ? ',Enchantments:[{}]' : ''}}`).withName(Text.of(name).italic(false).color(chosen ? 'gold' : 'white'))
}

// the pictures, as the statue is now
function statueShow(gui, block) {
  let figure = Number(block.properties.figure)
  let pose = Number(block.properties.pose)
  global.STATUE_FIGURES.forEach((name, n) => statueSlot(gui, n, 0).setItem(statuePicture(n, pose, name, n === figure)))
  global.STATUE_POSES.forEach((name, n) => statueSlot(gui, n, STATUE_POSES_FROM).setItem(statuePicture(figure, n, name, n === pose)))
}

function statueSlot(gui, n, row) {
  return gui.getSlot(n % 9, row + Math.floor(n / 9))
}

function statueMenu(gui, level, at) {
  let carve = change => {
    let block = level.getBlock(at)
    if (String(block.id) !== 'fotf:statue' || Math.hypot(gui.player.x - at.x - 0.5, gui.player.y - at.y, gui.player.z - at.z - 0.5) > 10) return
    block.set('fotf:statue', Object.assign({ facing: block.properties.facing, figure: block.properties.figure, pose: block.properties.pose }, change))
    level.server.runCommandSilent(`playsound minecraft:ui.stonecutter.take_result block @a[distance=..16] ${at.x} ${at.y} ${at.z} 0.7 0.9`)
    level.server.runCommandSilent(`particle minecraft:block minecraft:stone ${at.x + 0.5} ${at.y + 1} ${at.z + 0.5} 0.3 0.6 0.3 0 25`)
    statueShow(gui, level.getBlock(at))
  }
  global.STATUE_FIGURES.forEach((name, n) => statueSlot(gui, n, 0).setLeftClicked(() => carve({ figure: String(n) })))
  global.STATUE_POSES.forEach((name, n) => statueSlot(gui, n, STATUE_POSES_FROM).setLeftClicked(() => carve({ pose: String(n) })))
  statueShow(gui, level.getBlock(at))
}

BlockEvents.rightClicked('fotf:statue', event => {
  let { block, player, item, level } = event
  if (level.isClientSide() || !(item.hasTag('minecraft:pickaxes') || item.hasTag('forge:tools/pickaxes') || /pickaxe/.test(String(item.id)))) return
  let at = block.pos.immutable()
  player.openChestGUI(Text.of('Carve the statue'), STATUE_ROWS, gui => statueMenu(gui, level, at))
  event.cancel()
})
