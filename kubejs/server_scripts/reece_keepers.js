// The keepers of Reece's small shops.
//
// By day (REECE_SHOP_HOURS in reece_days.js) a keeper stands behind their counter and sells for emeralds, in the ordinary
// trading window; in the evening they shut up shop and go about like anyone else. It is a trip like the others in
// reece_days.js, which asks here who is due and what they do next. A shop that isn't built (yet) has no keeper in it: `built` is
// a block that must be there. Prices go with the market's (roster.json); nothing rare is for sale.
// Dylan, 2026-12-31: "replace some of the old uninhabited houses with specialized shops like icecream, or wine".
//
// `/kubejs custom_command reece_keepers` writes to the server log how the shops stand.

const REECE_KEEPERS = [ // trades: [emeralds, what for, how many]
  {
    shop: 'The Merry Churn', name: 'Florian', at: [3386, 63, -4065], see: [3386, 64, -4067], built: [3386, 63, -4066, 'alexscaves:sweetberry_ice_cream'],
    trades: [
      [1, 'alexscaves:vanilla_ice_cream_scoop', 4], [1, 'alexscaves:chocolate_ice_cream_scoop', 4], [1, 'alexscaves:sweetberry_ice_cream_scoop', 4],
      [1, 'farmersdelight:melon_popsicle', 3], [2, 'alexscaves:sundae', 1],
    ],
  },
  {
    shop: 'The Crooked Cork', name: 'Mabel', at: [3432, 68, -4157], see: [3430, 69, -4157], built: [3431, 68, -4158, 'handcrafted:oak_counter'],
    trades: [
      [1, 'vinery:red_grapejuice', 3], [1, 'vinery:white_grapejuice', 3], [1, 'vinery:apple_cider', 2], [1, 'vinery:mead', 2],
      [2, 'vinery:red_wine', 1], [2, 'vinery:chenet_wine', 1], [2, 'vinery:apple_wine', 1], [2, 'vinery:cherry_wine', 1],
      [1, 'vinery:wine_bottle', 4],
    ],
  },
]

const REECE_KEEPER_OWN = 'reeceOwnTrades'
let $ReeceOffers = Java.loadClass('net.minecraft.world.item.trading.MerchantOffers')
let $ReeceOffersRead = $ReeceOffers['(net.minecraft.nbt.CompoundTag)']
let $ReeceOffer = Java.loadClass('net.minecraft.world.item.trading.MerchantOffer')['(net.minecraft.world.item.ItemStack,net.minecraft.world.item.ItemStack,int,int,float)']

function reeceKeeperOf(who) {
  let name = String(who.getName().getString()).split(' ')[0]
  return REECE_KEEPERS.filter(k => k.name === name)[0]
}

function reeceKeeperBuilt(level, keeper) {
  let [x, y, z, id] = keeper.built
  return level.isLoaded(new BlockPos(x, y, z)) && String(level.getBlock(x, y, z).id) === id
}

// Puts the shop's goods out, or (trades: null) away. What they trade in as a villager is kept for them meanwhile.
global.REECE_KEEPER_OFFERS = (who, trades) => {
  let kept = who.persistentData
  if (!trades) {
    if (!kept.contains(REECE_KEEPER_OWN)) return
    who.setOffers(new $ReeceOffersRead(kept.getCompound(REECE_KEEPER_OWN)))
    kept.remove(REECE_KEEPER_OWN)
    return
  }
  let offers = new $ReeceOffers()
  trades.forEach(t => {
    let goods = Item.of(t[1], t[2])
    if (goods.isEmpty()) return console.error(`[reece] no such thing to sell: ${t[1]}`)
    offers.add(new $ReeceOffer(Item.of('minecraft:emerald', t[0]), goods, 999999, 0, 0)) // never sold out, never dearer
  })
  if (!kept.contains(REECE_KEEPER_OWN)) kept.put(REECE_KEEPER_OWN, who.getOffers().createTag())
  who.setOffers(offers)
}

// Who is due behind a counter now: [{ who, trip }]. (free: at home or about, and not held up)
global.REECE_KEEPERS_DUE = (server, free, open, now) => {
  let due = []
  free.forEach(who => {
    let keeper = reeceKeeperOf(who)
    if (!keeper) return
    if (open && reeceKeeperBuilt(server.overworld(), keeper)) due.push({ who: who, trip: { keeper: keeper.name, at: keeper.at, step: 'opening', since: now } })
    else global.REECE_KEEPER_OFFERS(who, null) // the server stopped while the shop was open
  })
  return due
}

// Their next move, once a second or so. False when the shop shuts.
global.REECE_KEEPERS_STEP = (server, who, trip, open) => {
  let keeper = reeceKeeperOf(who)
  if (!keeper || !open || !reeceKeeperBuilt(server.overworld(), keeper)) {
    global.REECE_KEEPER_OFFERS(who, null)
    return false
  }
  let there = global.REECE_DAYS_WALK(who, keeper.at, 0.5)
  if (global.REECE_DAYS_FAR(who, keeper.at) > 1.3) return there
  if (trip.step === 'opening') {
    trip.step = 'keeping'
    global.REECE_KEEPER_OFFERS(who, keeper.trades)
  }
  global.REECE_DAYS_LOOK(who, { x: keeper.see[0], y: keeper.see[1], z: keeper.see[2], getEyeHeight: () => 0 })
  return true
}

ServerEvents.customCommand('reece_keepers', event => {
  let level = event.server.overworld()
  REECE_KEEPERS.forEach(k => {
    let who = null
    level.getEntities().forEach(e => { if (e.tags.contains('reece_resident') && String(e.getName().getString()).split(' ')[0] === k.name) who = e })
    console.info(`[reece] ${k.shop}: ${reeceKeeperBuilt(level, k) ? 'built' : 'not built'}, ${k.name} ${who ? `at ${Math.floor(who.x)} ${Math.floor(who.y)} ${Math.floor(who.z)}, ${who.getOffers().size()} goods out` : 'not found'}`)
  })
})
