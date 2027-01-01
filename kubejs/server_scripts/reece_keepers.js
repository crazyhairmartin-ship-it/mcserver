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
  {
    shop: 'The Singing Kettle', name: 'Eloise', at: [3387, 65, -4120], see: [3385, 66, -4120], built: [3386, 65, -4120, 'handcrafted:spruce_counter'],
    trades: [
      [1, 'herbalbrews:green_tea', 2], [1, 'herbalbrews:black_tea', 2], [1, 'herbalbrews:hibiscus_tea', 2], [1, 'herbalbrews:lavender_tea', 2], [1, 'herbalbrews:rooibos_tea', 2],
      [1, 'herbalbrews:coffee', 2], [1, 'herbalbrews:milk_coffee', 2], [1, 'herbalbrews:dried_green_tea', 6], [1, 'herbalbrews:dried_black_tea', 6], [3, 'herbalbrews:tea_kettle', 1],
    ],
  },
  {
    shop: 'The Ripe Wheel', name: 'Ottilie', at: [3464, 68, -4146], see: [3466, 69, -4146], built: [3465, 68, -4146, 'handcrafted:oak_counter'],
    trades: [
      [1, 'meadow:piece_of_cheese', 4], [1, 'meadow:piece_of_goat_cheese', 4], [1, 'meadow:piece_of_sheep_cheese', 4], [1, 'meadow:piece_of_grain_cheese', 4], [1, 'meadow:piece_of_buffalo_cheese', 4],
      [1, 'meadow:cheese_sandwich', 2], [1, 'meadow:cheese_roll', 2], [2, 'meadow:cheese_tart', 1], [2, 'meadow:cheesecake', 1],
    ],
  },
  {
    shop: 'Petal & Thorn', name: 'Ivy', at: [3481, 66, -4126], see: [3481, 67, -4128], built: [3481, 66, -4127, 'handcrafted:oak_counter'],
    trades: [
      [1, 'minecraft:poppy', 8], [1, 'minecraft:cornflower', 8], [1, 'minecraft:allium', 8], [1, 'minecraft:oxeye_daisy', 8], [1, 'minecraft:lily_of_the_valley', 8],
      [1, 'minecraft:red_tulip', 8], [1, 'minecraft:pink_tulip', 8], [1, 'minecraft:white_tulip', 8], [1, 'minecraft:rose_bush', 4], [1, 'minecraft:peony', 4],
      [1, 'minecraft:flower_pot', 4], [1, 'supplementaries:planter', 2],
    ],
  },
  {
    shop: 'The Turned Leaf', name: 'Harding', at: [3354, 68, -4115], see: [3355, 69, -4112], built: [3353, 69, -4115, 'minecraft:bookshelf'],
    trades: [
      [1, 'minecraft:book', 3], [1, 'minecraft:paper', 12], [1, 'minecraft:writable_book', 1], [1, 'minecraft:bookshelf', 1], [2, 'minecraft:chiseled_bookshelf', 1], [2, 'minecraft:lectern', 1], [1, 'minecraft:map', 2],
    ],
  },
  {
    shop: 'Paw & Whisker', name: 'Sunniva', at: [3361, 64, -4100], see: [3364, 65, -4100], built: [3362, 64, -4099, 'handcrafted:oak_counter'],
    trades: [
      [1, 'farm_and_charm:dog_food', 4], [1, 'farm_and_charm:cat_food', 4], [1, 'minecraft:bone', 8], [1, 'farm_and_charm:pet_bowl', 1], [1, 'minecraft:lead', 2], [2, 'domesticationinnovation:collar_tag', 1],
      [3, 'domesticationinnovation:pet_bed_red', 1], [3, 'domesticationinnovation:pet_bed_light_blue', 1], [3, 'domesticationinnovation:pet_bed_yellow', 1], [3, 'domesticationinnovation:pet_bed_white', 1],
    ],
  },
]

const REECE_KEEPER_OWN = 'reeceOwnTrades'
const REECE_KEEPER_LOST = 1200 // ticks without a way to the counter before they go home
let $ReeceOffers = Java.loadClass('net.minecraft.world.item.trading.MerchantOffers')
let $ReeceOffersRead = $ReeceOffers['(net.minecraft.nbt.CompoundTag)']
let $ReeceOffer = Java.loadClass('net.minecraft.world.item.trading.MerchantOffer')['(net.minecraft.world.item.ItemStack,net.minecraft.world.item.ItemStack,int,int,float)']

function reeceKeeperOf(who) {
  let name = String(who.getName().getString()).split(' ')[0]
  return REECE_KEEPERS.filter(k => k.name === name)[0]
}

global.REECE_KEEPER = who => reeceKeeperOf(who) != null // they don't teach: the shop would stand empty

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
    who.removeEffect('minecraft:slowness')
    return false
  }
  if (global.REECE_DAYS_FAR(who, keeper.at) > 1.3) {
    who.removeEffect('minecraft:slowness')
    if (global.REECE_DAYS_WALK(who, keeper.at, 0.5)) {
      trip.lost = 0
      return true
    }
    let now = server.tickCount
    if (!trip.lost) trip.lost = now
    if (now - trip.lost > REECE_KEEPER_LOST) return false
    global.REECE_DAYS_REST(who) // one bad step doesn't shut the shop: look for a way again
    return true
  }
  trip.lost = 0
  global.REECE_DAYS_REST(who)
  who.potionEffects.add('minecraft:slowness', 80, 9, true, false) // or they stroll off between two looks; wears off by itself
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
