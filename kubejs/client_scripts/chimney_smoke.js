// The chimney pots of [Let's Do] Furniture only puff small smoke that shows from a few steps away. Here they also give off
// the smoke of a campfire, which shows as far as the chimney itself. A pot set to heavy smoke rises like a signal fire,
// one set to no smoke stays clean (sneak and right-click a pot to change it).

const $PotParticles = Java.loadClass('net.minecraft.core.particles.ParticleTypes')
const POT_CHUNKS = 11     // how far to look for pots, in chunks: one more than the server sends
const POT_LOOK = 14       // chunks looked through per tick, so a full round takes about two seconds
const POT_CHANCE = 0.11   // the same rate as a campfire
const potSmoke = { level: null, now: [], next: [], step: 0, x: 0, z: 0, broken: false }

function potLook(level, player) {
  let side = POT_CHUNKS * 2 + 1
  if (potSmoke.step == 0) {
    potSmoke.x = Math.floor(player.x / 16)
    potSmoke.z = Math.floor(player.z / 16)
  }
  for (let n = 0; n < POT_LOOK && potSmoke.step < side * side; n++) {
    let cx = potSmoke.x - POT_CHUNKS + potSmoke.step % side
    let cz = potSmoke.z - POT_CHUNKS + Math.floor(potSmoke.step / side)
    potSmoke.step++
    level.getChunk(cx, cz).getBlockEntities().forEach((pos, entity) => {
      let state = String(entity.getBlockState())
      if (state.indexOf('furniture:') < 0 || state.indexOf('_chimney}') < 0 || state.indexOf('no_smoke') >= 0) return
      potSmoke.next.push({ x: pos.getX(), y: pos.getY(), z: pos.getZ(), heavy: state.indexOf('heavy_smoke') >= 0 })
    })
  }
  if (potSmoke.step >= side * side) {
    potSmoke.now = potSmoke.next
    potSmoke.next = []
    potSmoke.step = 0
  }
}

function potPuff(level, pot) {
  if (Math.random() >= POT_CHANCE) return
  let puffs = 2 + Math.floor(Math.random() * 2)
  for (let n = 0; n < puffs; n++) {
    level.addAlwaysVisibleParticle(pot.heavy ? $PotParticles.CAMPFIRE_SIGNAL_SMOKE : $PotParticles.CAMPFIRE_COSY_SMOKE, true,
      pot.x + 0.5 + (Math.random() - 0.5) / 3, pot.y + 0.8 + Math.random(), pot.z + 0.5 + (Math.random() - 0.5) / 3, 0, 0.07, 0)
  }
}

ClientEvents.tick(event => {
  if (potSmoke.broken) return
  try {
    let level = event.level
    if (!level || Client.isPaused()) return
    let where = String(level.dimension)
    if (potSmoke.level != where) {
      potSmoke.level = where
      potSmoke.now = []
      potSmoke.next = []
      potSmoke.step = 0
    }
    potLook(level, event.player)
    potSmoke.now.forEach(pot => potPuff(level, pot))
  } catch (error) {
    potSmoke.broken = true  // once in the log is enough
    console.error('Chimney smoke stopped: ' + error)
  }
})
