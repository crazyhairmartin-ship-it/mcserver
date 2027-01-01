// A lookout on top of each of Reece's eight watchtowers.
//
// The other guards (reece_town.js) walk the ground below and the streets. These stay up on the platform with a bow: every minute
// or so they go to another corner and look out over it. Behind the railing they can't see what is below, so the mod's own archery
// never starts: reeceLookShoot looks from the railing's edge and shoots from there. They don't chase: while they stand, their
// speed is nought. They leave alone what has a name or is too big for them, creepers (harmless in Reece) and endermen. Whoever falls down the ladder is put back up.
// Dylan, 2026-12-31: "can we add some guards to post up in the guard towers".
//
// `/kubejs custom_command reece_lookouts` writes where they are to the server log.

const REECE_LOOKOUTS = [ // the north-west corner of the platform's railing, and the height they stand at
  { name: 'Guard Asgar', at: [3294, 80, -4164] }, { name: 'Guard Brunhild', at: [3295, 131, -4245] },
  { name: 'Guard Dietmar', at: [3365, 122, -4260] }, { name: 'Guard Elke', at: [3440, 111, -4273] },
  { name: 'Guard Folkert', at: [3535, 127, -4289] }, { name: 'Guard Gerda', at: [3662, 110, -4119] },
  { name: 'Guard Harald', at: [3591, 107, -4073] }, { name: 'Guard Imke', at: [3238, 121, -4092] },
]
const REECE_LOOKOUT_CORNERS = [[1, 1], [5, 1], [5, 5], [1, 5]] // going round
const REECE_LOOKOUT_SIGHT = 40
const REECE_LOOKOUT_PACE = 0.4
const REECE_LOOKOUT_LEAVES = /creeper|enderman|piglin|warden/
const REECE_LOOKOUT_BIG = 60 // health

let $ReeceLookParser = Java.loadClass('net.minecraft.nbt.TagParser')
let $ReeceLookVec = Java.loadClass('net.minecraft.world.phys.Vec3')
let $ReeceLookClip = Java.loadClass('net.minecraft.world.level.ClipContext')
let $ReeceLookBlock = Java.loadClass('net.minecraft.world.level.ClipContext$Block')
let $ReeceLookFluid = Java.loadClass('net.minecraft.world.level.ClipContext$Fluid')
let reeceLookouts = {} // n: { who, corner, spot, since }
let reeceLookTicks = 0
let reeceLookQuiet = 0

function reeceLookSpot(level, at, corner) {
  let [i, k] = REECE_LOOKOUT_CORNERS[corner % 4]
  let [x, y, z] = [at[0] + i, at[1], at[2] + k]
  let free = String(level.getBlock(x, y, z).id) === 'minecraft:air' && String(level.getBlock(x, y + 1, z).id) === 'minecraft:air'
  let floor = new BlockPos(x, y - 1, z)
  return free && level.getBlockState(floor).isCollisionShapeFullBlock(level, floor) ? [x, y, z] : null
}

function reeceLookPace(who, pace) {
  who.getAttribute('minecraft:generic.movement_speed').setBaseValue(pace)
}

function reeceLookRoll(server) {
  let level = server.overworld()
  let there = {}
  global.REECE_FOLK(level).forEach(e => {
    if (!e.isAlive() || !e.tags.contains('reece_guard')) return
    e.tags.forEach(tag => {
      if (!String(tag).startsWith('reece_lookout.')) return
      let n = Number(String(tag).substring(14))
      if (there[n] || !REECE_LOOKOUTS[n]) return e.discard()
      there[n] = reeceLookouts[n] || { corner: n, spot: null, since: 0 }
      there[n].who = e
    })
  })
  let posted = 0
  REECE_LOOKOUTS.forEach((entry, n) => {
    if (there[n] || !level.isLoaded(new BlockPos(entry.at[0] + 3, entry.at[1], entry.at[2] + 3))) return
    let spot = [0, 1, 2, 3].map(c => reeceLookSpot(level, entry.at, c)).filter(at => at)[0]
    if (!spot) return // the tower is being rebuilt
    let who = level.createEntity('guardvillagers:guard')
    who.setPosition(spot[0] + 0.5, spot[1], spot[2] + 0.5)
    who.mergeNbt($ReeceLookParser.parseTag('{PersistenceRequired:1b,Tags:["reece_guard","reece_lookout.' + n + '"],' +
      'HandItems:[{id:"minecraft:bow",Count:1b,tag:{Unbreakable:1b}},{}],HandDropChances:[0f,0f],ArmorDropChances:[0f,0f,0f,0f],' +
      'ArmorItems:[{id:"minecraft:leather_boots",Count:1b},{id:"minecraft:leather_leggings",Count:1b},{id:"minecraft:chainmail_chestplate",Count:1b},{}]}'))
    who.setCustomName(Text.of(entry.name))
    who.setHealth(who.getMaxHealth())
    who.getAttribute('minecraft:generic.follow_range').setBaseValue(REECE_LOOKOUT_SIGHT)
    reeceLookPace(who, 0)
    who.spawn()
    posted++
  })
  if (posted) console.info(`[reece] lookouts +${posted}`)
  reeceLookouts = there
}

// from just outside the railing, on the side of the target: { from, to } when nothing is in between
function reeceLookLine(level, who, at, target) {
  let to = new $ReeceLookVec(target.x, target.y + target.bbHeight * 0.6, target.z)
  let [x, z] = [at[0] + 3.5, at[2] + 3.5]
  let far = Math.max(Math.abs(to.x() - x), Math.abs(to.z() - z))
  if (far < 5) return null // at the foot of the tower
  let from = new $ReeceLookVec(x + (to.x() - x) / far * 4.2, at[1] + 1.5, z + (to.z() - z) / far * 4.2)
  let hit = level.clip(new $ReeceLookClip(from, to, $ReeceLookBlock.COLLIDER, $ReeceLookFluid.NONE, who))
  return String(hit.getType()) === 'MISS' ? { from: from, to: to } : null
}

function reeceLookShoot(level, who, at) {
  let reach = REECE_LOOKOUT_SIGHT
  let around = level.getEntitiesWithin(AABB.of(at[0] - reach, at[1] - 45, at[2] - reach, at[0] + 7 + reach, at[1] + 12, at[2] + 7 + reach))
  let folk = []
  let foes = []
  around.forEach(e => {
    if (!e.isLiving() || !e.isAlive()) return
    if (e.isPlayer() || e.tags.contains('reece_guard') || REECE_FOLK.some(tag => e.tags.contains(tag))) folk.push(e)
    else if (e.isMonster() && !e.hasCustomName() && e.getMaxHealth() <= REECE_LOOKOUT_BIG && !REECE_LOOKOUT_LEAVES.test(String(e.type))) foes.push(e)
  })
  foes.sort((a, b) => a.distanceToEntity(who) - b.distanceToEntity(who))
  let foe = foes.slice(0, 6).filter(e => !folk.some(f => f.distanceToEntity(e) < 3) && reeceLookLine(level, who, at, e))[0]
  if (!foe) return false
  let face = () => {
    let yaw = Math.atan2(-(foe.x - who.x), foe.z - who.z) * 57.29578
    who.setYaw(yaw)
    who.setYBodyRot(yaw)
    who.setYHeadRot(yaw)
  }
  face()
  who.startUsingItem('MAIN_HAND')
  who.server.scheduleInTicks(20, () => {
    if (!who.isAlive()) return
    who.stopUsingItem()
    let line = foe.isAlive() && !foe.isRemoved() ? reeceLookLine(level, who, at, foe) : null
    if (!line) return
    face()
    let way = line.to.subtract(line.from).normalize()
    let arrow = level.createEntity('minecraft:arrow')
    arrow.setPosition(line.from.x(), line.from.y(), line.from.z())
    arrow.setOwner(who)
    arrow.setBaseDamage(2)
    arrow.setNoGravity(true) // it flies straight, however far down
    arrow.shoot(way.x(), way.y(), way.z(), 2.6, 0.6)
    arrow.spawn()
    who.server.runCommandSilent(`execute positioned ${who.x.toFixed(1)} ${(who.y + 1).toFixed(1)} ${who.z.toFixed(1)} run playsound minecraft:entity.arrow.shoot neutral @a[distance=..24] ~ ~ ~ 0.8 1`)
    who.server.scheduleInTicks(80, () => { if (arrow.isAlive()) arrow.discard() })
  })
  return true
}

function reeceLookOne(level, n) {
  let one = reeceLookouts[n]
  let who = one.who
  let at = REECE_LOOKOUTS[n].at
  if (!who.isAlive() || who.isRemoved() || !level.isLoaded(who.blockPosition())) return
  if (!one.spot) {
    for (let c = 0; c < 4 && !one.spot; c++) one.spot = reeceLookSpot(level, at, ++one.corner)
    if (!one.spot) return
    one.since = reeceLookTicks
    one.there = false
  }
  let [x, y, z] = one.spot
  let off = who.x < at[0] || who.x > at[0] + 7 || who.z < at[2] || who.z > at[2] + 7 || Math.abs(who.y - y) > 1.5
  if (off) { // down the ladder, or knocked over the railing
    who.setTarget(null)
    who.teleportTo(x + 0.5, y, z + 0.5)
  }
  if (who.getTarget()) return reeceLookPace(who, 0) // shoots from where they stand
  if (one.there) {
    if ((Math.floor(reeceLookTicks / 20) + n) % 2 === 0 && reeceLookShoot(level, who, at)) return
    if (reeceLookTicks - one.since > 1100 + n * 90) one.spot = null
    return
  }
  let far = Math.abs(who.x - x - 0.5) + Math.abs(who.z - z - 0.5)
  if (far < 0.8 || reeceLookTicks - one.since > 300) {
    if (far >= 0.8) who.teleportTo(x + 0.5, y, z + 0.5)
    who.getNavigation().stop()
    reeceLookPace(who, 0)
    let yaw = Math.atan2(-(x - at[0] - 3), z - at[2] - 3) * 57.29578 // out over the corner
    who.setYaw(yaw)
    who.setYBodyRot(yaw)
    who.setYHeadRot(yaw)
    one.there = true
    return
  }
  reeceLookPace(who, REECE_LOOKOUT_PACE)
  who.getNavigation().moveTo(x + 0.5, y, z + 0.5, 0.8)
}

ServerEvents.customCommand('reece_lookouts', event => {
  REECE_LOOKOUTS.forEach((entry, n) => {
    let one = reeceLookouts[n]
    console.info(one ? `[reece] ${entry.name} ${one.who.x.toFixed(1)} ${one.who.y.toFixed(1)} ${one.who.z.toFixed(1)} ${one.there ? 'on the lookout' : 'walking'}${one.who.getTarget() ? ', aims at ' + one.who.getTarget().type : ''}` : `[reece] ${entry.name} is not here`)
  })
})

ServerEvents.tick(event => {
  if (++reeceLookTicks % 20 !== 13) return
  let server = event.server
  if (!server.persistentData.getBoolean('reeceTown')) return
  try {
    if (reeceLookTicks % 600 === 13) reeceLookRoll(server)
    let level = server.overworld()
    Object.keys(reeceLookouts).forEach(n => reeceLookOne(level, Number(n)))
  } catch (e) {
    if (reeceLookTicks > reeceLookQuiet) {
      console.error(`[reece] lookouts failed: ${e}`)
      reeceLookQuiet = reeceLookTicks + 1200
    }
  }
})
