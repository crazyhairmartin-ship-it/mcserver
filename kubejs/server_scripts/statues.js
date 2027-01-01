// The statue (startup_scripts/statues.js) is cut from chiseled stone bricks, as Iron's own statue is. Right-click it with a pickaxe
// and the menu opens. Two tabs at the top: Model (who it is) and Pose (how they stand), with the statue as it is now between them;
// below, what there is to choose from. Every model can take every pose. It changes at each click; close the menu when it is right.
// Dylan, 2027-01-01: "it might be better to have 1 section to pick model and 1 section to pick pose".
const STATUE_ROWS = 6
const STATUE_TABS = { model: 2, pose: 6 } // where in the top row
const STATUE_FROM = 2 // the row the choices begin in
const STATUE_ROOM = 36

ServerEvents.recipes(event => {
  if (!Item.exists('fotf:statue')) return
  event.stonecutting('fotf:statue', 'minecraft:chiseled_stone_bricks').id('fotf:statue')
  global.STATUE_OLD.forEach(id => event.shapeless('fotf:statue', [id]).id(`${id}_to_statue`))
})

function statuePicture(figure, pose, name, chosen) {
  return statueNamed(Item.of('fotf:statue', `{CustomModelData:${figure * 100 + pose + 1}${chosen ? ',Enchantments:[{}]' : ''}}`), name, chosen)
}

function statueNamed(item, name, chosen) {
  return item.withName(Text.of(name).italic(false).color(chosen ? 'gold' : 'white'))
}

function statueSlot(gui, n) {
  return gui.getSlot(n % 9, STATUE_FROM + Math.floor(n / 9))
}

// the pictures, as the statue is now
function statueShow(gui, block, page) {
  let figure = Number(block.properties.figure)
  let pose = Number(block.properties.pose)
  let [who, how] = [global.STATUE_FIGURES[figure], global.STATUE_POSES[pose]]
  let models = page === 'model'
  for (let x = 0; x < 9; x++) { // a line under the tabs, lit beneath the open one
    let lit = Math.abs(x - STATUE_TABS[page]) < 2
    gui.getSlot(x, 1).setItem(statueNamed(Item.of(lit ? 'minecraft:yellow_stained_glass_pane' : 'minecraft:gray_stained_glass_pane'), models ? 'Choose a model' : 'Choose a pose', lit))
  }
  gui.getSlot(STATUE_TABS.model, 0).setItem(statueNamed(Item.of('minecraft:player_head'), `Model: ${who}`, models))
  gui.getSlot(4, 0).setItem(statuePicture(figure, pose, `${who}, ${how}`, false))
  gui.getSlot(STATUE_TABS.pose, 0).setItem(statueNamed(Item.of('minecraft:armor_stand'), `Pose: ${how}`, !models))
  let names = models ? global.STATUE_FIGURES : global.STATUE_POSES
  for (let n = 0; n < STATUE_ROOM; n++) {
    if (n >= names.length) statueSlot(gui, n).setItem(Item.of('minecraft:air'))
    else if (models) statueSlot(gui, n).setItem(statuePicture(n, pose, names[n], n === figure))
    else statueSlot(gui, n).setItem(statuePicture(figure, n, names[n], n === pose))
  }
}

// what a slot does is fixed once (changing that during a click breaks the menu); which tab is open decides what it means
function statueMenu(gui, level, at) {
  let page = 'model'
  let there = () => String(level.getBlock(at).id) === 'fotf:statue' && Math.hypot(gui.player.x - at.x - 0.5, gui.player.y - at.y, gui.player.z - at.z - 0.5) < 10
  let open = next => {
    if (!there()) return
    page = next
    statueShow(gui, level.getBlock(at), page)
  }
  let carve = n => {
    if (n >= (page === 'model' ? global.STATUE_FIGURES : global.STATUE_POSES).length || !there()) return
    let now = level.getBlock(at).properties
    let change = page === 'model' ? { figure: String(n) } : { pose: String(n) }
    level.getBlock(at).set('fotf:statue', Object.assign({ facing: now.facing, figure: now.figure, pose: now.pose }, change))
    level.server.runCommandSilent(`playsound minecraft:ui.stonecutter.take_result block @a[distance=..16] ${at.x} ${at.y} ${at.z} 0.7 0.9`)
    level.server.runCommandSilent(`particle minecraft:block minecraft:stone ${at.x + 0.5} ${at.y + 1} ${at.z + 0.5} 0.3 0.6 0.3 0 25`)
    statueShow(gui, level.getBlock(at), page)
  }
  gui.getSlot(STATUE_TABS.model, 0).setLeftClicked(() => open('model'))
  gui.getSlot(STATUE_TABS.pose, 0).setLeftClicked(() => open('pose'))
  global.STATUE_POSES.forEach((_, n) => statueSlot(gui, n).setLeftClicked(() => carve(n))) // the longer of the two lists
  statueShow(gui, level.getBlock(at), page)
}

BlockEvents.rightClicked('fotf:statue', event => {
  let { block, player, item, level } = event
  if (level.isClientSide() || !(item.hasTag('minecraft:pickaxes') || item.hasTag('forge:tools/pickaxes') || /pickaxe/.test(String(item.id)))) return
  let at = block.pos.immutable()
  player.openChestGUI(Text.of('Carve the statue'), STATUE_ROWS, gui => statueMenu(gui, level, at))
  event.cancel()
})
