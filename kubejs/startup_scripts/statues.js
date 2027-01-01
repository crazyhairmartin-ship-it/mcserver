// Stone statues of the players, to set up in town (Dylan, 2027-01-01: "is it possible to make statues of me and fionah").
// Textures, models and blockstates come from tools/statues/make_statues.py; the recipes are in server_scripts/statue_recipes.js.
// A statue is one block that stands two high and looks at whoever places it.
global.STATUES = { dylan: 'Dylan', fionah: 'Fionah' }
global.STATUE_POSES = { standing: 'Standing', waving: 'Waving', guarding: 'with a Sword' }

StartupEvents.registry('block', event => {
  Object.keys(global.STATUES).forEach(who => {
    Object.keys(global.STATUE_POSES).forEach(pose => {
      let id = `fotf:statue_${who}_${pose}`
      event.create(id, 'cardinal')
        .displayName(Text.of(`Statue of ${global.STATUES[who]} (${global.STATUE_POSES[pose]})`))
        .model(`fotf:block/statue_${who}_${pose}`)
        .stoneSoundType()
        .hardness(1.5)
        .resistance(6)
        .box(3, 0, 4, 13, 30, 12)
        .defaultCutout()
        .fullBlock(false)
        .notSolid()
        .redstoneConductor(false)
        .suffocating(false)
        .viewBlocking(false)
        .tagBlock('minecraft:mineable/pickaxe')
    })
  })
})

StartupEvents.registry('creative_mode_tab', event => {
  event.create('fotf:aa_statues').displayName(Text.of('Statues')).icon(() => 'fotf:statue_dylan_guarding').content(() => {
    let ids = []
    Object.keys(global.STATUES).forEach(who => Object.keys(global.STATUE_POSES).forEach(pose => ids.push(`fotf:statue_${who}_${pose}`)))
    return ids
  })
})
