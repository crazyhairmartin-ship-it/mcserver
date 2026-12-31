// The raccoons of the RACCOONS! mod replace those of Alex's Mobs and WilderNature. Both old kinds no longer spawn
// (spawn weight 0 in config/alexsmobs.toml and config/wildernature.toml); wild ones already in the world are swapped
// here when their chunk loads. Tame and named ones stay as they are.

const RACCOON_OLD = ['alexsmobs:raccoon', 'wildernature:raccoon']

function raccoonIsPet(old) {
  return old.hasCustomName() || (typeof old.isTame === 'function' && old.isTame())
}

function raccoonSwap(old) {
  if (!old.isAlive() || old.isRemoved() || raccoonIsPet(old)) return
  let level = old.level
  let fresh = level.createEntity('raccoons:raccoon')
  fresh.setPositionAndRotation(old.x, old.y, old.z, old.yaw, 0)
  fresh.finalizeSpawn(level, level.getCurrentDifficultyAt(old.blockPosition()), 'conversion', null, null)
  if (old.isBaby()) fresh.setBaby(true)
  if (level.addFreshEntity(fresh)) old.discard()
}

RACCOON_OLD.forEach(kind => EntityEvents.spawned(kind, event => {
  let old = event.entity
  if (old.level.clientSide) return
  // a moment later: the chunk is still loading now
  event.server.scheduleInTicks(20, () => {
    try {
      raccoonSwap(old)
    } catch (e) {
      console.error(`[raccoons] swap failed: ${e}`)
    }
  })
}))
