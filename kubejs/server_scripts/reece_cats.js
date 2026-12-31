// Reece's cats (tagged reece_cat) keep creepers and phantoms away. Each one stays around the spot where it was put;
// a cat that somebody tames is theirs and may go anywhere.

const REECE_CAT_RANGE = 24

EntityEvents.spawned('minecraft:cat', event => {
  let cat = event.entity
  if (cat.level.clientSide || !cat.tags.contains('reece_cat') || cat.isTame()) return
  let home = cat.persistentData
  if (!home.contains('reeceCatX')) {
    home.putInt('reeceCatX', Math.floor(cat.x))
    home.putInt('reeceCatY', Math.floor(cat.y))
    home.putInt('reeceCatZ', Math.floor(cat.z))
  }
  // the game doesn't save this, so it is set each time the cat loads
  cat.restrictTo(new BlockPos(home.getInt('reeceCatX'), home.getInt('reeceCatY'), home.getInt('reeceCatZ')), REECE_CAT_RANGE)
})
