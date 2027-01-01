// Stone statues, to set up in town: one block that stands two high and looks at whoever places it. Right-click it with a pickaxe to
// choose who it is and how they stand (server_scripts/statues.js). Dylan, 2027-01-01: "is it possible to make statues of me and
// fionah", then knights, guards, villagers, "herobrine and steve and alex", "one statue that when you right click it with a pick axe
// you can pick from all the different options", "alot more poses".
// Who and how: statue_list.js, with the models from tools/statues/make_statues.py. The world only keeps the two numbers.
const $StatueNumber = Java.loadClass('net.minecraft.world.level.block.state.properties.IntegerProperty')
global.STATUE_OLD = ['dylan', 'fionah'].reduce((all, who) => all.concat(['standing', 'waving', 'guarding'].map(pose => `fotf:statue_${who}_${pose}`)), []) // the first ones, each a block of its own

StartupEvents.registry('block', event => {
  let statue = (id, label, model) => event.create(id, 'cardinal')
    .displayName(Text.of(label))
    .model(model)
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
  let figure = $StatueNumber.create('figure', 0, global.STATUE_FIGURES.length - 1)
  statue('fotf:statue', 'Statue', 'fotf:block/statue/steve_standing')
    .property(figure)
    .property($StatueNumber.create('pose', 0, global.STATUE_POSES.length - 1))
    .defaultState(state => state.set(figure, 2)) // Steve
  global.STATUE_OLD.forEach(id => statue(id, 'Statue', id.replace('fotf:', 'fotf:block/')))
})

StartupEvents.registry('creative_mode_tab', event => {
  event.create('fotf:aa_statues').displayName(Text.of('Statues')).icon(() => 'fotf:statue').content(() => ['fotf:statue'])
})
