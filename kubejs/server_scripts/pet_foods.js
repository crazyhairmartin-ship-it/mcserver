// Food from the pet mods works in everyone else's recipes, 2026-12-31.
// Hamsters' cheese, cucumbers and green beans already share the common tags; RACCOONS! gives its crayfish none.
// (Hamsters can be lured with Meadow's cheeses and eat the pack's vegetables: config/adorablehamsterpets.)
ServerEvents.tags('item', event => {
  event.add('forge:raw_fishes', 'raccoons:crayfish')
  event.add('forge:raw_fishes/crayfish', 'raccoons:crayfish')
  event.add('forge:cooked_fishes', 'raccoons:cooked_crayfish')
  event.add('forge:cooked_fishes/crayfish', 'raccoons:cooked_crayfish')
  event.add('minecraft:fishes', ['raccoons:crayfish', 'raccoons:cooked_crayfish'])
})
