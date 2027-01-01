// The statues of the players (startup_scripts/statues.js) are cut from chiseled stone bricks, as Iron's own statue is.
ServerEvents.recipes(event => {
  Object.keys(global.STATUES || {}).forEach(who => {
    Object.keys(global.STATUE_POSES).forEach(pose => {
      let id = `fotf:statue_${who}_${pose}`
      if (Item.exists(id)) event.stonecutting(id, 'minecraft:chiseled_stone_bricks').id(id)
    })
  })
})
