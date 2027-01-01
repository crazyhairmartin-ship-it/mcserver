// Stone statues, to set up in town (Dylan, 2027-01-01: "is it possible to make statues of me and fionah", then "herobrine and
// steve and alex", "swap to one statue that when you right click it with a pick axe you can pick from all the different options").
// There is one item, fotf:statue; every design is a block of its own that it is turned into (server_scripts/statue_recipes.js).
// Textures, models and blockstates come from tools/statues/make_statues.py.
// A statue is one block that stands two high and looks at whoever places it.
global.STATUES = { dylan: 'Dylan', fionah: 'Fionah', steve: 'Steve', alex: 'Alex', herobrine: 'Herobrine' }
global.STATUE_POSES = { standing: 'Standing', waving: 'Waving', guarding: 'with a Sword' }
// Knights, guards and townsfolk ("i dont want all the statues to be of fionah and i"), carved by tools/statues/make_folk.py: name, height
global.STATUE_FOLK = {
  knight_sword: ['Knight (Hands on Sword)', 32], knight_shield: ['Knight (Sword and Shield)', 32], knight_kneeling: ['Knight (Kneeling)', 27],
  guard_spear: ['Guard (with a Spear)', 32], guard_lantern: ['Guard (with a Lantern)', 32],
  villager_folded: ['Villager (Arms Folded)', 32], villager_farmer: ['Farmer', 32], villager_basket: ['Villager (with a Basket)', 32],
  villager_elder: ['Village Elder', 32], villager_child: ['Child (with a Flower)', 20],
}
global.STATUE_IDS = () => {
  let ids = []
  Object.keys(global.STATUES).forEach(who => Object.keys(global.STATUE_POSES).forEach(pose => ids.push(`fotf:statue_${who}_${pose}`)))
  return ids.concat(Object.keys(global.STATUE_FOLK).map(name => `fotf:statue_${name}`))
}

StartupEvents.registry('block', event => {
  let statue = (id, label, tall) => event.create(`fotf:${id}`, 'cardinal')
    .displayName(Text.of(label))
    .model(`fotf:block/${id === 'statue' ? 'statue_steve_standing' : id}`)
    .stoneSoundType()
    .hardness(1.5)
    .resistance(6)
    .box(3, 0, 4, 13, tall, 12)
    .defaultCutout()
    .fullBlock(false)
    .notSolid()
    .redstoneConductor(false)
    .suffocating(false)
    .viewBlocking(false)
    .tagBlock('minecraft:mineable/pickaxe')
  statue('statue', 'Statue', 30)
  Object.keys(global.STATUES).forEach(who => Object.keys(global.STATUE_POSES).forEach(pose => statue(`statue_${who}_${pose}`, `Statue of ${global.STATUES[who]} (${global.STATUE_POSES[pose]})`, 30)))
  Object.keys(global.STATUE_FOLK).forEach(name => statue(`statue_${name}`, `Statue of a ${global.STATUE_FOLK[name][0]}`, global.STATUE_FOLK[name][1]))
})

StartupEvents.registry('creative_mode_tab', event => {
  event.create('fotf:aa_statues').displayName(Text.of('Statues')).icon(() => 'fotf:statue_knight_shield').content(() => ['fotf:statue'])
})
