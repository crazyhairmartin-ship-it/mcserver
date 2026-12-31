// Keeps the otters (Critters & Companions) to a sensible number.
// Why they pile up: an otter that picks up an item becomes permanent, the game doesn't count permanent animals
// towards its spawn limit, and so another one spawns in its place. Here wild otters lose that mark again, and while
// a stretch of water has more than OTTER_LOCAL of them, one goes at a time, out of the players' sight.
// Named and leashed otters are left alone.

const OTTER_EVERY = 1200        // ticks between looks: at most one otter a minute
const OTTER_LOCAL = 4           // this many others within OTTER_AREA blocks are fine
const OTTER_AREA = 64
const OTTER_UNSEEN = 40         // never remove one this close to a player

function otterNear(a, b, range) {
  let dx = a.x - b.x
  let dy = a.y - b.y
  let dz = a.z - b.z
  return dx * dx + dy * dy + dz * dz < range * range
}

ServerEvents.tick(event => {
  let server = event.server
  if (server.tickCount % OTTER_EVERY != 700) return
  let level = server.overworld()
  let wild = []
  level.getEntities().forEach(e => {
    if (String(e.type) == 'crittersandcompanions:otter' && e.isAlive() && !e.hasCustomName() && !e.isLeashed()) wild.push(e)
  })
  wild.forEach(o => {
    if (o.isPersistenceRequired()) o.mergeNbt({ PersistenceRequired: false })
  })
  let players = []
  level.players.forEach(p => players.push(p))
  let spare = wild.filter(o => !players.some(p => otterNear(o, p, OTTER_UNSEEN))
    && wild.filter(other => other !== o && otterNear(o, other, OTTER_AREA)).length > OTTER_LOCAL)
  if (spare.length) spare[Math.floor(Math.random() * spare.length)].discard()
})
