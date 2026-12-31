// Boats scoop up any animal that bumps into them, so the otters (Critters & Companions) filled every moored boat.
// An otter now only gets into a boat with a player aboard. ForgeEvents is only available to startup scripts.
const $OtterPlayer = Java.loadClass('net.minecraft.world.entity.player.Player')

ForgeEvents.onEvent('net.minecraftforge.event.entity.EntityMountEvent', event => {
  if (!event.isMounting() || event.getLevel().isClientSide()) return
  if (String(event.getEntityMounting().type) != 'crittersandcompanions:otter') return
  let vehicle = event.getEntityBeingMounted()
  if (!/boat/.test(String(vehicle.type))) return
  let aboard = false
  vehicle.getPassengers().forEach(p => { if (p instanceof $OtterPlayer) aboard = true })
  if (!aboard) event.setCanceled(true)
})
