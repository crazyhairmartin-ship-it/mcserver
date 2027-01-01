// Nothing that can be worn, carried or dropped is magnetic any more (Alex's Caves).
//
// Everyone in iron armour or with an iron tool counted as magnetic, and for each of them the game looked for magnets nearby
// every single tick: all of Reece's guards and workers, 3 to 4% of the server's time. Nobody uses the magnets.
// Gone with it: magnets pulling iron things and people in iron armour, and walking on the walls of the Magnetic Caves in
// iron boots.
// Dylan, 2026-12-31: "take all items off the magnet list"

ServerEvents.tags('item', event => {
  event.removeAll('alexscaves:ferromagnetic_items')
})
