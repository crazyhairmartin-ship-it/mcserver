// The statue (startup_scripts/statues.js) is cut from chiseled stone bricks, as Iron's own statue is. Right-click it with a
// pickaxe to choose what it shows. Whatever it shows, it gives back the one plain statue.
const STATUE_ANY = /^fotf:statue(_\w+)?$/
const STATUE_ROWS = 3

ServerEvents.recipes(event => {
  if (Item.exists('fotf:statue')) event.stonecutting('fotf:statue', 'minecraft:chiseled_stone_bricks').id('fotf:statue')
})

ServerEvents.blockLootTables(event => {
  if (Item.exists('fotf:statue')) global.STATUE_IDS().forEach(id => event.addSimpleBlock(id, 'fotf:statue'))
})

function statuePickaxe(item) {
  return item.hasTag('minecraft:pickaxes') || item.hasTag('forge:tools/pickaxes') || /pickaxe/.test(String(item.id))
}

BlockEvents.rightClicked(event => {
  let { block, player, item, level } = event
  if (level.isClientSide() || !STATUE_ANY.test(String(block.id)) || !statuePickaxe(item) || !Item.exists('fotf:statue')) return
  let at = block.pos
  player.openChestGUI(Text.of('Carve the statue'), STATUE_ROWS, gui => {
    global.STATUE_IDS().forEach((id, n) => {
      gui.button(n % 9, Math.floor(n / 9), Item.of(id), Item.of(id).hoverName, () => {
        let now = level.getBlock(at)
        if (STATUE_ANY.test(String(now.id)) && player.distanceToSqr(at.x + 0.5, at.y + 0.5, at.z + 0.5) < 100) {
          now.set(id, { facing: now.properties.facing })
          level.server.runCommandSilent(`playsound minecraft:ui.stonecutter.take_result block @a[distance=..16] ${at.x} ${at.y} ${at.z} 1 0.9`)
          level.server.runCommandSilent(`particle minecraft:block minecraft:stone ${at.x + 0.5} ${at.y + 1} ${at.z + 0.5} 0.3 0.6 0.3 0 40`)
        }
        player.closeMenu()
      })
    })
  })
  event.cancel()
})
