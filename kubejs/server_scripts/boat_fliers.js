// Boats scoop up whatever bumps into them, small fliers too, and those never find their way out again.
// startup_scripts/otter_boats.js keeps them from getting in; this lets out the ones who are in one already.

const BOAT_FLIERS = ['crittersandcompanions:dragonfly', 'crittersandcompanions:ladybug', 'naturalist:dragonfly', 'naturalist:butterfly', 'naturalist:firefly', 'alexsmobs:fly']
const BOAT_FLIERS_EVERY = 200 // ticks

ServerEvents.tick(event => {
  if (event.server.tickCount % BOAT_FLIERS_EVERY != 130) return
  let level = event.server.overworld()
  BOAT_FLIERS.forEach(kind => global.CREATURES_OF(level, kind).forEach(e => { // creature_rounds.js
    let boat = e.isPassenger() ? e.getVehicle() : null
    if (!boat || !/boat/.test(String(boat.type)) || boat.getPassengers().some(p => p.isPlayer())) return
    e.stopRiding()
    e.setPosition(boat.x, boat.y + 2.5, boat.z) // clear of the boat, or it has them again at once
  }))
})
