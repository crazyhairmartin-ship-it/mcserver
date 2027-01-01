// Boats scoop up any animal that bumps into them, so the otters (Critters & Companions) filled every moored boat.
// An otter now only gets into a boat with a player aboard,
// and so do dragonflies and other small fliers (server_scripts/boat_fliers.js lets out those already in one). ForgeEvents is only available to startup scripts.
//
// The same for the people of Reece who brush against a moored boat, theirs or yours: only those who go rowing get in (reece_boats.js). And
// for any villager and a ship (Small Ships): they may take a helm now (reece_ferry.js), and would sit down at yours. Once you
// are aboard they come along as ever. Aboard the ferry of Reece there is nobody but its own people and players.
const $OtterPlayer = Java.loadClass('net.minecraft.world.entity.player.Player')
const OTTER_KINDS = ['crittersandcompanions:otter', 'crittersandcompanions:dragonfly', 'crittersandcompanions:ladybug', 'naturalist:dragonfly', 'naturalist:butterfly', 'naturalist:firefly', 'alexsmobs:fly']
const OTTER_FOLK = ['reece_resident', 'reece_child', 'reece_worker', 'reece_guard', 'reece_beggar', 'fq_npc']

ForgeEvents.onEvent('net.minecraftforge.event.entity.EntityMountEvent', event => {
  if (!event.isMounting() || event.getLevel().isClientSide()) return
  let who = event.getEntityMounting()
  if (who instanceof $OtterPlayer) return
  let vehicle = event.getEntityBeingMounted()
  let ship = /^smallships:/.test(String(vehicle.type))
  if (!ship && !/boat/.test(String(vehicle.type))) return
  let ferry = vehicle.tags.contains('reece_ferry')
  let folk = OTTER_FOLK.some(tag => who.tags.contains(tag))
  if (folk && global.REECE_AFLOAT && global.REECE_AFLOAT(String(who.uuid))) return
  if (ferry) return event.setCanceled(true)
  let asks = OTTER_KINDS.indexOf(String(who.type)) >= 0 || folk || ship && String(who.type) == 'minecraft:villager'
  if (!asks) return
  let aboard = false
  vehicle.getPassengers().forEach(p => { if (p instanceof $OtterPlayer) aboard = true })
  if (!aboard) event.setCanceled(true)
})
