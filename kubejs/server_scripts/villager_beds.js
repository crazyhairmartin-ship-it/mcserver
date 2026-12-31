// Villagers can live in the furniture mods' beds. The game keeps a list of which blocks are a home to a villager, and only its own
// sixteen beds are on it; here the others join them: Handcrafted's fancy beds in every wood, and Meadow's. Not hammocks,
// sleeping bags, towels and loungers: those are for the road.
// Dylan, 2026-12-31: "it'd be nice if they could use modded beds"
//
// Runs as the scripts load, so before any chunk does: a bed that is put down after that counts at once. One that stood there
// before is only on the books when global.VILLAGER_BED asks for it (reece_families.js does for every bed in Reece it looks at).

const VILLAGER_BEDS_NOT = /hammock|sleeping_bag|towel|lounger|hamster|straw_bed/ // the straw bed is no bed by its tags: they would never lie down in it

let $VillagerBedsData = Java.loadClass('net.minecraftforge.registries.GameData')
let $VillagerBedsBlocks = Java.loadClass('net.minecraft.core.registries.BuiltInRegistries')
let $VillagerBedsPoi = Java.loadClass('net.minecraft.world.entity.ai.village.poi.PoiTypes')

try {
  let known = $VillagerBedsData.getBlockStatePointOfInterestTypeMap()
  let isHead = state => /part=head/.test(String(state))
  let states = block => block.getStateDefinition().getPossibleStates()
  let home = null
  states(Block.getBlock('minecraft:white_bed')).forEach(state => { if (isHead(state)) home = known.get(state) })
  let kinds = 0
  $VillagerBedsBlocks.BLOCK.forEach(block => {
    let id = String($VillagerBedsBlocks.BLOCK.getKey(block))
    if (!/_bed$/.test(id) || id.startsWith('minecraft:') || VILLAGER_BEDS_NOT.test(id)) return
    let added = false
    states(block).forEach(state => {
      if (!isHead(state)) return
      if (!known.containsKey(state)) known.put(state, home)
      added = true
    })
    if (added) kinds++
  })
  console.info(`[beds] ${kinds} kinds of modded beds are a home to villagers`)
} catch (e) {
  console.error(`[beds] villagers only take the game's own beds: ${e}`)
}

// true if a villager can live in the bed whose head is at [x, y, z]; puts it on the books if it wasn't yet
global.VILLAGER_BED = (level, at) => {
  let pos = new BlockPos(at[0], at[1], at[2])
  let poi = level.getPoiManager()
  if (poi.exists(pos, kind => true)) return true
  let kind = $VillagerBedsPoi.forState(level.getBlockState(pos))
  if (!kind.isPresent()) return false
  poi.add(pos, kind.get())
  return true
}
