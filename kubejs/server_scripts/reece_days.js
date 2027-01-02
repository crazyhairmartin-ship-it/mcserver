// What people in Reece do all day, besides their work.
//
// Residents (ordinary villagers, tag reece_resident) go to the market or a well now and then: they walk there, stand at it
// for a moment, and carry home what they came for. Or they visit a place for a while, or rest on a bench (reece_seats.js). Every
// day of the week has something people do more of (REECE_WEEK), and in the evening some go to the tavern, the guild or the
// observatory before they go home. Those with kin at work bring them something to eat (REECE_VISIT). Nine children (tag reece_child, made and kept up here) have lessons in the
// schoolhouse in the morning with one of the residents teaching, play on the playground afterwards (reece_playground.js), later on
// the picnic lawn or by the fountain on some days,
// and go home for the evening, or when it rains. Towards nightfall everybody walks home.
//
// It works by setting the place a villager wants to walk to in its own memory, so they walk, open doors and flee as they
// always do. Two things a villager can't do by itself: plan a way further than about 48 blocks, and use a ladder. Most of
// Reece sleeps upstairs, so whoever is steered here goes by the street map (reece_streets.js), and climbs (REECE_LADDERS).
// Whoever is trading, asleep or frightened is left alone. Quest characters (fq_npc.*) are never touched.
// Dylan, 2026-12-30: "make villagers do things around the village like go to the market or have baby villagers go to school".
//
// global.REECE_DAYS_DEBUG() returns who is doing what (for tests).

const REECE_STALLS = [ // where a customer stands, where they look, and what they come away with
  { name: 'produce', at: [3367, 66, -4147], see: [3367, 67, -4151], goods: ['minecraft:carrot', 'minecraft:apple', 'minecraft:potato', 'farmersdelight:cabbage'] },
  { name: 'bakery', at: [3375, 67, -4147], see: [3375, 68, -4151], goods: ['minecraft:bread', 'minecraft:cookie', 'minecraft:pumpkin_pie'] },
  { name: 'butcher', at: [3388, 67, -4147], see: [3388, 68, -4151], goods: ['minecraft:beef', 'minecraft:porkchop', 'minecraft:mutton'] },
  { name: 'dairy', at: [3397, 67, -4147], see: [3397, 68, -4151], goods: ['minecraft:egg', 'minecraft:milk_bucket', 'meadow:piece_of_cheese'] },
  { name: 'fish', at: [3367, 66, -4145], see: [3367, 67, -4141], goods: ['minecraft:cod', 'minecraft:salmon'] },
  { name: 'wool', at: [3375, 67, -4145], see: [3375, 68, -4141], goods: ['minecraft:white_wool', 'minecraft:string'] },
  { name: 'timber', at: [3388, 67, -4145], see: [3388, 68, -4141], goods: ['minecraft:stick', 'minecraft:oak_planks'] },
  { name: 'stone', at: [3397, 67, -4145], see: [3397, 68, -4141], goods: ['minecraft:coal'] },
  // water from the wells, which is the only errand near enough for the outermost houses
  { name: 'west well', at: [3285, 70, -4116], see: [3282, 70, -4116], goods: ['minecraft:water_bucket'] },
  { name: 'north well', at: [3361, 75, -4206], see: [3361, 75, -4209], goods: ['minecraft:water_bucket'] },
  { name: 'east well', at: [3438, 65, -4146], see: [3435, 65, -4146], goods: ['minecraft:water_bucket'] },
  { name: 'lawn well', at: [3413, 63, -4070], see: [3413, 63, -4073], goods: ['minecraft:water_bucket'] },
  { name: 'vineyard well', at: [3505, 68, -4124], see: [3505, 68, -4127], goods: ['minecraft:water_bucket'] },
  // the small shops, while their keeper is behind the counter (reece_keepers.js)
  { name: 'icecream', keeper: 'Florian', at: [3386, 63, -4067], see: [3386, 64, -4065], goods: ['alexscaves:vanilla_ice_cream_scoop', 'alexscaves:chocolate_ice_cream_scoop', 'alexscaves:sweetberry_ice_cream_scoop', 'farmersdelight:melon_popsicle'] },
  { name: 'wineshop', keeper: 'Mabel', at: [3430, 68, -4157], see: [3432, 69, -4157], goods: ['vinery:red_grapejuice', 'vinery:apple_cider', 'vinery:mead', 'vinery:red_wine'] },
  { name: 'teahouse', keeper: 'Eloise', at: [3382, 65, -4120], see: [3384, 66, -4120], goods: ['herbalbrews:green_tea', 'herbalbrews:black_tea', 'herbalbrews:lavender_tea', 'herbalbrews:dried_green_tea'] },
  { name: 'cheesery', keeper: 'Ottilie', at: [3466, 68, -4146], see: [3464, 69, -4146], goods: ['meadow:piece_of_cheese', 'meadow:piece_of_goat_cheese', 'meadow:cheese_roll', 'meadow:cheesecake'] },
  { name: 'flowershop', keeper: 'Ivy', at: [3481, 66, -4128], see: [3481, 67, -4126], goods: ['minecraft:poppy', 'minecraft:cornflower', 'minecraft:pink_tulip', 'minecraft:peony', 'minecraft:rose_bush'] },
  { name: 'bookshop', keeper: 'Harding', at: [3355, 68, -4113], see: [3354, 69, -4115], goods: ['minecraft:book', 'minecraft:paper', 'minecraft:map'] },
  { name: 'petshop', keeper: 'Sunniva', at: [3363, 64, -4100], see: [3361, 65, -4100], goods: ['farm_and_charm:dog_food', 'farm_and_charm:cat_food', 'minecraft:bone', 'minecraft:lead'] },
]
REECE_STALLS.forEach(stall => { stall.goods = stall.goods.filter(id => Item.exists(id)) })
const REECE_ERRAND_REACH = 150 // no further than this from where they are
const REECE_ERRAND_PICK = 10 // one of this many, the nearest
const REECE_TEACHER_REACH = 100
const REECE_TEACHER_NAME = 'Thurstan'
const REECE_TEACHER_WAIT = 900 // how far into the lessons somebody else takes over
const REECE_SHOP_HOURS = [1500, 10500]
const REECE_OUT = 10 // out at a time by day, each on their own
const REECE_OUT_ALL = 17 // and with those who do something together (reece_company.js)
const REECE_OUT_CHANCE = 0.02 // per resident, every two seconds
const REECE_AT_STALL = 160 // ticks
const REECE_TRIP_TICKS = 3600 // then they give up, or put away what they carry
const REECE_BENCH_REACH = 48
const REECE_VISIT = { hours: [3000, 9500], weight: 4, stay: [300, 700], food: ['minecraft:bread', 'minecraft:apple', 'minecraft:pumpkin_pie', 'minecraft:baked_potato'] }

// Places to spend a while: where they come in, the building (x, z, how far in x, in z) or how far around, when, how many at
// a time, how long (ticks).
const REECE_PLACES = {
  tavern: { at: [3471, 65, -4118], box: [3461, -4121, 21, 12], indoor: true, hours: [9000, 13900], crowd: 9, stay: [1200, 2800] },
  guild: { at: [3413, 69, -4191], box: [3406, -4194, 15, 13], indoor: true, hours: [6000, 13600], crowd: 7, stay: [900, 2400] },
  observatory: { at: [3590, 78, -4161], box: [3583, -4173, 15, 15], indoor: true, hours: [10800, 14600], crowd: 6, stay: [1200, 2400] },
  library: { at: [3391, 64, -4132], box: [3385, -4136, 11, 12], indoor: true, hours: [5900, 12000], crowd: 4, stay: [800, 2000] }, // the new wing: one gets there through the school, so when that is out
  readingroom: { at: [3399, 69, -4132], box: [3396, -4134, 9, 5], indoor: true, hours: [5900, 12000], crowd: 5, stay: [900, 2200] }, // over the school, when that is out
  fountain: { at: [3374, 67, -4129], around: 7, hours: [1500, 12400], crowd: 6, stay: [400, 1400] }, // the square
  green: { at: [3387, 67, -4154], around: 3, hours: [1500, 11500], crowd: 3, stay: [300, 800] }, // the statues across from the market
  arbour: { at: [3332, 69, -4136], around: 3, hours: [1500, 11500], crowd: 3, stay: [500, 1400] },
  lookout: { at: [3421, 64, -4118], around: 2, hours: [1500, 12400], crowd: 3, stay: [400, 1100] }, // with the telescope
  longtable: { at: [3403, 63, -4082], around: 4, hours: [2500, 11500], crowd: 6, stay: [600, 1500] }, // the covered one by the lawn
  icecream: { at: [3385, 63, -4059], around: 3, hours: [3000, 10500], crowd: 5, stay: [400, 1100], keeper: 'Florian' }, // the tables behind the shop
  teahouse: { at: [3382, 65, -4121], box: [3378, -4123, 6, 5], indoor: true, hours: [1500, 10500], crowd: 2, stay: [500, 1200], keeper: 'Eloise' },
  bookshop: { at: [3354, 68, -4114], box: [3353, -4117, 4, 5], indoor: true, hours: [1500, 10500], crowd: 2, stay: [400, 1000], keeper: 'Harding' },
  winegarden: { at: [3426, 68, -4157], around: 3, hours: [5000, 10500], crowd: 3, stay: [500, 1300], keeper: 'Mabel' }, // the tables beside the shop
  playground: { at: [3405, 63, -4121], around: 3, hours: [5600, 10800], crowd: 4, stay: [500, 1400] }, // to watch the children
  statue: { at: [3409, 63, -4106], around: 5, hours: [1500, 11500], crowd: 3, stay: [300, 800] },
  lawn: { at: [3403, 63, -4080], around: 7, hours: [2000, 11500], crowd: 5, stay: [600, 1600] },
  dock: { at: [3407, 64, -4054], around: 4, hours: [1500, 12000], crowd: 4, stay: [500, 1500] },
  landing: { at: [3424, 65, -4070], around: 4, hours: [1500, 12000], crowd: 3, stay: [400, 1200] },
  quay: { at: [3471, 65, -4108], around: 4, hours: [1500, 12000], crowd: 5, stay: [400, 1200] }, // the terrace by the tavern's jetty
  sanctuary: { at: [3609, 76, -4142], around: 5, hours: [1500, 11000], crowd: 4, stay: [600, 1400] },
  weaver: { at: [3427, 67, -4187], around: 3, hours: [2000, 10500], crowd: 2, stay: [300, 700] },
  forge: { at: [3378, 69, -4173], around: 3, hours: [2000, 10500], crowd: 2, stay: [300, 700] },
  sawmill: { at: [3343, 69, -4164], around: 3, hours: [2000, 10500], crowd: 2, stay: [300, 700] },
  orchard: { at: [3301, 70, -4144], around: 6, hours: [1500, 11000], crowd: 3, stay: [400, 1200] },
  vineyard: { at: [3459, 68, -4197], around: 5, hours: [1500, 11000], crowd: 3, stay: [400, 1200] },
  terraces: { at: [3470, 69, -4189], around: 4, hours: [1500, 11000], crowd: 3, stay: [400, 1000] },
  barn: { at: [3528, 72, -4214], around: 4, hours: [1500, 11000], crowd: 3, stay: [400, 1000] },
}
// What there is more of on each day of the week (1 is ordinary), and where most who go out in the evening go.
const REECE_WEEK = [
  { name: 'market', more: { stalls: 4, shops: 4, parcel: 3, stroll: 2, green: 3 }, evening: 'tavern' },
  { name: 'guild', more: { forge: 6, sawmill: 6, weaver: 5, guild: 5, parcel: 5, tending: 0.5 }, evening: 'guild' },
  { name: 'books', more: { library: 10, readingroom: 10, bookshop: 8, statue: 3, story: 9, picnic: 0.5 }, evening: 'tavern' },
  { name: 'lake', more: { dock: 7, landing: 6, lawn: 6, row: 4, boatfish: 4, angling: 4, cross: 2, ferry: 3, sail: 5, lookout: 6, icecream: 4, longtable: 3 }, evening: 'tavern' },
  { name: 'garden', more: { orchard: 6, vineyard: 6, terraces: 5, barn: 4, tending: 7, stroll: 2, arbour: 6, winegarden: 3 }, evening: 'fountain' },
  { name: 'stars', more: { sanctuary: 10, fountain: 2, story: 4, ferry: 3, sail: 3, lookout: 5, teahouse: 3 }, evening: 'observatory' },
  { name: 'rest', more: { stalls: 0.3, bench: 5, lawn: 5, fountain: 6, icecream: 6, teahouse: 5, winegarden: 4, longtable: 5, playground: 4, dance: 14, picnic: 7, parcel: 0.3, row: 2, sail: 3 }, evening: 'tavern' },
]
const REECE_EVENINGS_OUT = 0.6 // of the residents, each evening; two thirds of them to the place of the day
const REECE_EVENING_PLACES = ['tavern', 'guild', 'observatory']
const REECE_EVENING_START = [10300, 11500]
const REECE_EVENING_REACH = 260

const REECE_PROPS = { // what some of them have in hand there
  tavern: ['farmersdelight:apple_cider', 'minecraft:bread', 'farmersdelight:beef_stew', 'minecraft:honey_bottle'], library: ['minecraft:book', 'minecraft:book', 'minecraft:map'], observatory: ['minecraft:spyglass', 'minecraft:spyglass', 'minecraft:book'],
  guild: ['minecraft:iron_pickaxe', 'minecraft:lantern', 'minecraft:raw_copper'], orchard: ['minecraft:apple', 'minecraft:honey_bottle'], vineyard: ['minecraft:sweet_berries', 'minecraft:shears'], terraces: ['minecraft:iron_hoe', 'minecraft:wheat_seeds'],
  barn: ['minecraft:wheat', 'minecraft:carrot'], dock: ['minecraft:fishing_rod', 'minecraft:cod'], landing: ['minecraft:spyglass', 'minecraft:bread'], forge: ['minecraft:iron_ingot', 'minecraft:iron_axe'], weaver: ['minecraft:string', 'minecraft:white_wool'],
  sawmill: ['minecraft:stick', 'minecraft:oak_planks'], lawn: ['minecraft:apple', 'minecraft:bread', 'minecraft:dandelion'], statue: ['minecraft:poppy', 'minecraft:cornflower'], readingroom: ['minecraft:book'], green: ['minecraft:poppy'], lookout: ['minecraft:spyglass'], longtable: ['minecraft:bread', 'farmersdelight:apple_cider', 'minecraft:pumpkin_pie'],
  icecream: ['alexscaves:vanilla_ice_cream_scoop', 'alexscaves:chocolate_ice_cream_scoop', 'alexscaves:sweetberry_ice_cream_scoop'], teahouse: ['herbalbrews:green_tea', 'herbalbrews:black_tea'], bookshop: ['minecraft:book'], winegarden: ['vinery:red_grapejuice', 'vinery:apple_cider'], sanctuary: ['minecraft:apple', 'minecraft:carrot'],
}
Object.keys(REECE_PROPS).forEach(place => { REECE_PROPS[place] = REECE_PROPS[place].filter(id => Item.exists(id)) })
const REECE_PROP_CHANCE = 0.6

const REECE_CHILDREN = [ // the resident home each sleeps at if need be; the spot in the aisle by their bench, and their seat on it
  { name: 'Wren', home: 2, desk: [3401, 64, -4132], seat: [3401, 64, -4133] },
  { name: 'Tansy', home: 11, desk: [3401, 64, -4131], seat: [3401, 64, -4130] },
  { name: 'Robin', home: 14, desk: [3399, 64, -4131], seat: [3399, 64, -4130] },
  { name: 'Hazel', home: 12, desk: [3401, 64, -4132], seat: [3401, 64, -4134] },
  { name: 'Tam', home: 17, desk: [3401, 64, -4131], seat: [3401, 64, -4129] },
  { name: 'Bryn', home: 19, desk: [3399, 64, -4132], seat: [3399, 64, -4133] },
  { name: 'Edlin', home: 20, desk: [3399, 64, -4132], seat: [3399, 64, -4134] },
  { name: 'Posy', home: 21, desk: [3399, 64, -4131], seat: [3399, 64, -4129] },
  { name: 'Colm', home: 22, desk: [3397, 64, -4131], seat: [3397, 64, -4130] },
]
const REECE_LESSONS = [2000, 5600]
const REECE_PLAYTIME = [5600, 10800]
const REECE_BLACKBOARD = [3408, 65, -4132]
const REECE_TEACHER = { at: [3407, 64, -4131], see: [3401, 65, -4131] }
const REECE_PLAY = [[3403, 63, -4073], [3374, 67, -4128], [3399, 63, -4121]] // the picnic lawn, the fountain, the playground (REECE_PLAYGROUND in reece_playground.js)
const REECE_PLAY_REACH = 10
const REECE_HOMEWARD = [10800, 15800]
const REECE_DARK = 12300 // from here on nothing can hurt whoever is still out

// The ladders to the bedrooms: x, z, the floor below, the floor above. An outside stair with a railing is one too (the game
// takes the railing for the height of the step, and finds no way up): then also where one walks, from the first step to the landing; and the reach, if more than REECE_UPSTAIRS_REACH.
const REECE_LADDERS = [
  [3373, -4182, 70, 74], [3419, -4190, 69, 74],
  [3435, -4190, 68, 72], [3435, -4212, 70, 75], [3496, -4114, 65, 70],
  [3392, -4135, 64, 69, [[3391.5, 64.5, -4134.5], [3390.5, 65.5, -4134.5], [3389.5, 66.5, -4134.5], [3388.5, 67.5, -4134.5], [3387.5, 68.5, -4134.5], [3386.5, 69, -4134.5], [3386.5, 69, -4133.5]], 12], // Dylan's log stair in the library
  [3405, -4172, 68, 72, [[3406.5, 68.8, -4171.5], [3407.5, 69.3, -4171.5], [3407.5, 69.8, -4172.5], [3407.5, 70.8, -4173.5], [3407.5, 71.8, -4174.5], [3407.5, 72, -4175.5], [3408.5, 72, -4175.5]]],
  [3474, -4118, 65, 70, [[3475.5, 65.8, -4117.5], [3476.5, 66.8, -4117.5], [3477.5, 67.8, -4117.5], [3478.5, 68.8, -4117.5], [3479.5, 69.8, -4117.5], [3480.5, 70, -4117.5]], 13], // was a ladder; a long house
]
const REECE_UPSTAIRS_REACH = 10 // from the ladder to the furthest corner of its upstairs
const REECE_CLIMB = 0.12 // blocks per tick
const REECE_IN_SIGHT = 28 // so near that they go straight there; beyond that by the street map (reece_streets.js)
const REECE_FARSIGHT = 260 // how far they plan a way, instead of 48, where the map doesn't help
const REECE_PLANNING = 6000000 // ns in one tick for planning ways; who comes after that asks again at their next turn
const REECE_SEARCH = 8 // times the usual effort, for a way that isn't found otherwise. Not for everyone all the time: a spot nobody
// can reach then costs 25 ms each time they think of it, half of what the server has for a tick

const REECE_PI = 3.141592653589793 // there is no Math.PI in these scripts
let $ReeceMemory = Java.loadClass('net.minecraft.world.entity.ai.memory.MemoryModuleType')
let $ReeceWalk = Java.loadClass('net.minecraft.world.entity.ai.memory.WalkTarget')['(net.minecraft.core.BlockPos,float,int)'] // scripts can't tell its constructors apart
let $ReeceLook = Java.loadClass('net.minecraft.world.entity.ai.behavior.BlockPosTracker')['(net.minecraft.core.BlockPos)']
let $ReeceActivity = Java.loadClass('net.minecraft.world.entity.schedule.Activity')
let $ReecePathTypes = Java.loadClass('net.minecraft.world.level.pathfinder.BlockPathTypes')
let $ReeceDaysParser = Java.loadClass('net.minecraft.nbt.TagParser')

let reeceDaysPeople = { residents: [], children: {}, workers: {}, cast: {} }
let reeceTrips = {} // per resident: { stall or place or bench, at, step: 'going' | 'buying' | 'staying' | 'home', since }
let reeceEvened = {} // per resident: the last day they thought about going out in the evening
let reeceSwims = {} // per person in the water: since when
let reeceLost = {} // per person with no way home: since when
let reeceSits = {} // per child: 'class', or how long they rest there
let reeceToday = REECE_WEEK[0]
let reeceDaysPens = []
let reeceTeacher = ''
let reeceChildless = 0
let reeceDayTicks = 0
let reeceDaysQuiet = 0
let reeceRoutes = {} // per person: { to, leg: [x, y, z], near, climb: ladder, up, until }
let reeceClimbs = {} // per person on a ladder: { who, ladder, up }
let reecePlanned = { at: -1, took: 0 } // the tick, and the time spent planning in it
let $ReeceDaysUtil = Java.loadClass('net.minecraft.Util')

function reeceDaysPos(at) {
  return new BlockPos(at[0], at[1], at[2])
}

function reeceDaysFar(who, at) {
  return Math.sqrt(Math.pow(who.x - at[0] - 0.5, 2) + Math.pow(who.z - at[2] - 0.5, 2)) + Math.max(0, Math.abs(who.y - at[1]) - 1.5)
}

function reeceDaysAway(who) {
  let brain = who.getBrain()
  return reeceClimbs[String(who.uuid)] != null || reecePlayAloft(String(who.uuid)) || who.isSleeping() || who.getTradingPlayer() != null || who.isPassenger() && !global.REECE_SEATED(String(who.uuid)) && !global.REECE_AFLOAT(String(who.uuid)) || who.isLeashed() ||
    brain.isActive($ReeceActivity.PANIC) || brain.isActive($ReeceActivity.HIDE) || brain.isActive($ReeceActivity.RAID)
}

function reeceDaysBusy(who) {
  return reeceDaysAway(who) || global.REECE_TALKING(String(who.uuid))
}

// for reece_talk.js
global.REECE_DAYS_AWAY = who => reeceDaysAway(who)
global.REECE_DAYS_LOOK = (who, other) => reeceDaysLook(who, [Math.floor(other.x), Math.floor(other.y + other.getEyeHeight()), Math.floor(other.z)])
global.REECE_DAYS_OF = id => {
  let trip = reeceTrips[id] || {}
  return { step: trip.step || '', stall: trip.stall || '', place: trip.step === 'staying' && trip.place || '', visit: trip.step === 'staying' && trip.visit || '', doing: trip.doing || '', lead: trip.lead === true, teacher: id === reeceTeacher, seated: global.REECE_SEATED(id) }
}
global.REECE_TODAY = () => reeceToday.name
// for reece_people.js
global.REECE_DAYS_WALK = (who, at, speed, near) => reeceDaysWalk(who, at, speed, near)
global.REECE_DAYS_REST = who => reeceDaysRest(who)
global.REECE_DAYS_HOLD = (who, item) => reeceDaysHold(who, item) // for reece_vintner.js
global.REECE_DAYS_FAR = (who, at) => reeceDaysFar(who, at)
// for reece_company.js, reece_boats.js and reece_games.js
global.REECE_DAYS_NOW = () => reeceDayTicks
global.REECE_DAYS_WEIGHT = what => reeceDaysWeight(what)
global.REECE_DAYS_FREE = who => reeceDaysFree(who)
global.REECE_DAYS_IDLE = () => reeceDaysPeople.residents.filter(reeceDaysFree)
global.REECE_DAYS_IS_FREE = who => reeceDaysFree(who)
global.REECE_DAYS_TRIP = (who, trip) => {
  global.REECE_STAND(String(who.uuid))
  delete reeceRoutes[String(who.uuid)]
  reeceTrips[String(who.uuid)] = trip
}
global.REECE_DAYS_AIM = (who, at, speed, near, ticks) => who.getBrain().setMemoryWithExpiry($ReeceMemory.WALK_TARGET, new $ReeceWalk(reeceDaysPos(at), speed, near), ticks)
global.REECE_DAYS_OPEN_NOW = (names, hour) => names.filter(name => hour >= REECE_PLACES[name].hours[0] && hour < REECE_PLACES[name].hours[1] - 1500)
global.REECE_DAYS_SPEND = (who, trip, name, now) => { // a while at one of the places
  let p = REECE_PLACES[name]
  trip.place = name
  if (trip.step !== 'staying') {
    if (!reeceDaysThere(who, p)) return reeceDaysWalk(who, p.at, 0.5)
    trip.step = 'staying'
    reeceDaysProp(who, trip, p)
  }
  reeceDaysStay(who, trip, p, now)
}
global.REECE_DAYS_CAN = (who, at, near) => {
  let can = reeceDaysRoute(who, at, near || 0) != null
  reeceDaysRest(who)
  return can
}

function reeceDaysSight(who, far, harder) {
  who.setAttributeBaseValue('minecraft:generic.follow_range', far ? REECE_FARSIGHT : 48)
  who.getNavigation().setMaxVisitedNodesMultiplier(harder ? REECE_SEARCH : 1)
}

function reeceDaysReaches(who, at, near) {
  let path = who.getNavigation().createPath(at[0] + 0.5, at[1], at[2] + 0.5, near)
  return path != null && path.canReach()
}

function reeceDaysUpstairs(at, ladder) {
  let reach = ladder[5] || REECE_UPSTAIRS_REACH
  return Math.abs(at[0] - ladder[0]) <= reach && Math.abs(at[2] - ladder[1]) <= reach && Math.abs(at[1] - ladder[3]) <= 1.5
}

// Villagers can't open a gate: whoever strolled into a pasture behind a herder stays there for days. The pen they are in, if
// the place they want to go to is outside it, as { inside, outside }: the spots on either side of its gate.
function reeceDaysGate(who, at) {
  let level = who.level
  let within = (pen, x, z) => pen.rows.some(row => row[0] === Math.floor(z) && x >= row[1] && x < row[2] + 1)
  let pen = reeceDaysPens.filter(p => Math.abs(p.gate[1] - who.y) < 12 && within(p, who.x, who.z) && !within(p, at[0], at[2]))[0]
  if (!pen) return null
  let [x, y, z] = pen.gate
  let across = /^(north|south)$/.test(String(level.getBlock(x, y, z).properties.get('facing'))) ? [0, 1] : [1, 0]
  let sides = [1, -1].map(d => [x + across[0] * d, y, z + across[1] * d]).map(side => {
    let clear = up => level.getBlockState(new BlockPos(side[0], y + up, side[2])).getCollisionShape(level, new BlockPos(side[0], y + up, side[2])).isEmpty()
    let up = [0, 1, -1].filter(j => !clear(j - 1) && clear(j) && clear(j + 1))[0]
    return up == null ? null : [side[0], y + up, side[2]]
  })
  if (!sides[0] || !sides[1]) return null
  return within(pen, sides[0][0], sides[0][2]) ? { inside: sides[0], outside: sides[1] } : { inside: sides[1], outside: sides[0] }
}

function reeceDaysHead(l) { // where one stands at the top of it
  let end = l[4] ? l[4][l[4].length - 1] : null
  return end ? [Math.floor(end[0]), l[3], Math.floor(end[2])] : [l[0], l[3], l[1]]
}

// for reece_streets.js: the foot of the ladder to this place, or null
global.REECE_DAYS_LADDER = at => {
  let l = REECE_LADDERS.filter(l => reeceDaysUpstairs(at, l))[0]
  return l ? [l[0], l[2], l[1]] : null
}

// Not through the water (the pool on the lawn was the shortest way across), unless they are in it already.
function reeceDaysDry(who) {
  who.setPathfindingMalus($ReecePathTypes.WATER, who.isInWater() ? 8 : -1)
}

// The way to a place, or null: straight there, or to the ladder or the gate they need first. Further off, or when there is
// no short way, by the street map. What is left over, such as out of a pen or down from upstairs, takes the old long look.
function reeceDaysRoute(who, at, near) {
  reeceDaysDry(who)
  reeceDaysSight(who, false)
  let route = reeceDaysFar(who, at) < REECE_IN_SIGHT ? reeceDaysPlan(who, at, near) : null
  if (route) return route
  let street = global.REECE_STREET(who, at, near)
  if (street) return { leg: street, near: 1, part: true, street: true }
  reeceDaysSight(who, true)
  route = reeceDaysPlan(who, at, near)
  if (route) return route
  reeceDaysSight(who, true, true)
  route = reeceDaysPlan(who, at, near)
  if (!route) reeceDaysSight(who, true)
  return route
}

function reeceDaysPlan(who, at, near) {
  if (reeceDaysReaches(who, at, near)) return { leg: at, near: near }
  let me = [who.x, who.y, who.z]
  let up = REECE_LADDERS.filter(l => reeceDaysUpstairs(at, l) && reeceDaysReaches(who, [l[0], l[2], l[1]], 0))[0]
  if (up) return { leg: [up[0], up[2], up[1]], near: 0, climb: up, up: true }
  let down = REECE_LADDERS.filter(l => reeceDaysUpstairs(me, l) && reeceDaysReaches(who, reeceDaysHead(l), 1))[0]
  if (down) return { leg: reeceDaysHead(down), near: 1, climb: down, up: false }
  let gate = reeceDaysGate(who, at)
  if (gate && reeceDaysReaches(who, gate.inside, 0)) return { leg: gate.inside, near: 0, gate: gate.outside }
  if (reeceDaysFar(who, at) < 60) return null
  // too far to plan at once: a good way in that direction first
  let path = who.getNavigation().createPath(at[0] + 0.5, at[1], at[2] + 0.5, near)
  if (!path || path.getNodeCount() < 30) return null
  let end = path.getEndNode()
  return Math.hypot(end.x - at[0], end.z - at[2]) < Math.hypot(who.x - at[0], who.z - at[2]) - 24 ? { leg: [end.x, end.y, end.z], near: 1, part: true } : null
}

// Walks them there, over a ladder if need be. False when there is no way.
function reeceDaysWalk(who, at, speed, near) {
  let id = String(who.uuid)
  let to = at.join(' ')
  let route = reeceRoutes[id]
  if (!route || route.to !== to || reeceDayTicks > route.until || route.part && reeceDaysFar(who, route.leg) < (route.street ? 8 : 5)) {
    if (!who.onGround() && !who.isInWater() && who.level.isPositionEntityTicking(who.blockPosition())) return true // ask again when they have landed; a swimmer never does
    if (reecePlanned.at !== reeceDayTicks) reecePlanned = { at: reeceDayTicks, took: 0 }
    if (reecePlanned.took > REECE_PLANNING) return true
    let from = $ReeceDaysUtil.getNanos()
    let found = reeceDaysRoute(who, at, near || 0)
    reecePlanned.took += $ReeceDaysUtil.getNanos() - from
    route = found || { leg: null }
    route.to = to
    if (reeceRoutes[id]) { // how long they have been where they are
      route.at = reeceRoutes[id].at
      route.since = reeceRoutes[id].since
    }
    route.until = reeceDayTicks + (found ? 200 : 600) + Math.floor(Math.random() * 60)
    reeceRoutes[id] = route
  }
  if (!route.leg) return false
  if (route.climb && Math.abs(who.y - route.leg[1]) < 0.8 && Math.abs(who.x - route.leg[0] - 0.5) < 1.6 && Math.abs(who.z - route.leg[2] - 0.5) < 1.6) {
    reeceClimbs[id] = { who: who, ladder: route.climb, up: route.up }
    delete reeceRoutes[id]
    who.getNavigation().stop()
    who.getBrain().eraseMemory($ReeceMemory.WALK_TARGET)
    return true
  }
  if (route.gate && reeceDaysFar(who, route.leg) < 1.2) { // through the gate
    who.getNavigation().stop()
    who.getBrain().eraseMemory($ReeceMemory.WALK_TARGET) // that was the inside: they would go right back
    who.setPosition(route.gate[0] + 0.5, route.gate[1], route.gate[2] + 0.5)
    delete reeceRoutes[id]
    return reeceDaysWalk(who, at, speed, near)
  }
  route.who = who
  route.speed = speed
  route.asked = reeceDayTicks
  if (!who.level.isPositionEntityTicking(who.blockPosition())) { // ground that stands still while no player is near: they would too
    who.setPosition(route.leg[0] + 0.5, route.leg[1], route.leg[2] + 0.5)
    return true
  }
  reeceDaysHelp(who, route)
  reeceDaysAim(route)
  return true
}

function reeceDaysAim(route) {
  route.who.getBrain().setMemoryWithExpiry($ReeceMemory.WALK_TARGET, new $ReeceWalk(reeceDaysPos(route.leg), route.speed, route.near), 100)
}

// Their own habits take over whenever they pause, and would turn them round; so say it again until they are there.
function reeceDaysRemind() {
  Object.keys(reeceRoutes).forEach(id => {
    let route = reeceRoutes[id]
    if (!route.leg || !route.who || reeceDayTicks - route.asked > 45) return
    if (route.who.isAlive() && !route.who.isRemoved() && !reeceDaysBusy(route.who)) reeceDaysAim(route)
  })
}

// Caught on a corner for a while: a step further along their path.
function reeceDaysHelp(who, route) {
  if (reeceDaysFar(who, route.leg) < 2 || !route.at || Math.abs(who.x - route.at[0]) + Math.abs(who.z - route.at[1]) > 0.7) {
    route.at = [who.x, who.z]
    route.since = reeceDayTicks
    return
  }
  if (reeceDayTicks - route.since < 100) return
  route.since = reeceDayTicks
  let path = who.getNavigation().getPath()
  if (!path || path.isDone()) return
  let step = path.getNodePos(Math.min(path.getNextNodeIndex() + 1, path.getNodeCount() - 1))
  if (Math.abs(step.x - who.x) + Math.abs(step.z - who.z) < 5) who.setPosition(step.x + 0.5, step.y, step.z + 0.5)
}

// No way home for a while, nor to the market: they are up a tree or down a hole. Fetched to the nearest house, unseen.
function reeceDaysFetch(who, id) {
  if (!reeceLost[id]) reeceLost[id] = reeceDayTicks
  if (reeceDayTicks - reeceLost[id] < 1200) return
  reeceLost[id] = reeceDayTicks
  if (reeceDaysReaches(who, REECE_STALLS[1].at, 1) || reeceDaysReaches(who, REECE_STALLS[9].at, 1) || reeceDaysGate(who, REECE_STALLS[1].at)) return
  if (who.level.getPlayers().some(p => p.distanceToEntity(who) < 16)) return
  let spot = global.REECE_HOME_SPOT(who.server, global.REECE_ROSTER().residents.slice().sort((a, b) => reeceDaysFar(who, a) - reeceDaysFar(who, b))[0])
  console.info(`[reece] fetched ${who.getName().getString()} from ${Math.floor(who.x)} ${Math.floor(who.y)} ${Math.floor(who.z)}`)
  who.getNavigation().stop()
  who.setPosition(spot[0], spot[1], spot[2])
  delete reeceLost[id]
  delete reeceRoutes[id]
}

// Home. A bed they can't get to is no use: they give it up, and will look for another. Not the family's: that stays theirs,
// and they try again later (reece_families.js would only hand it back).
function reeceDaysGoHome(who, home, speed) {
  let id = String(who.uuid)
  if (reeceDaysWalk(who, home, speed, 1)) {
    delete reeceLost[id]
    return true
  }
  reeceDaysFetch(who, id)
  let bed = who.getBrain().getMemory($ReeceMemory.HOME)
  let own = global.REECE_BED_OF(who)
  if (bed.isPresent() && !(own && own[0] === bed.get().pos().x && own[1] === bed.get().pos().y && own[2] === bed.get().pos().z)) {
    who.releasePoi($ReeceMemory.HOME)
    who.getBrain().eraseMemory($ReeceMemory.HOME)
    delete reeceRoutes[String(who.uuid)]
  }
  return false
}

// Back to a villager's own eyes, once they are free to do as they like.
function reeceDaysRest(who) {
  delete reeceRoutes[String(who.uuid)]
  reeceDaysSight(who, false)
}

// Where to step off at the top: a free spot with a floor next to the ladder.
function reeceDaysLanding(level, l) {
  let clear = (x, y, z) => String(level.getBlock(x, y, z).id) === 'minecraft:air'
  let side = [[1, 0], [-1, 0], [0, 1], [0, -1]].filter(d => clear(l[0] + d[0], l[3], l[1] + d[1]) && clear(l[0] + d[0], l[3] + 1, l[1] + d[1]) &&
    !clear(l[0] + d[0], l[3] - 1, l[1] + d[1]))[0]
  return side ? [l[0] + side[0] + 0.5, l[3], l[1] + side[1] + 0.5] : null
}

// one tick further up or down a stair
function reeceDaysStair(id, c) {
  let who = c.who
  let l = c.ladder
  if (!c.way) c.way = c.up ? l[4].slice() : l[4].slice().reverse().concat([[l[0] + 0.5, l[2], l[1] + 0.5]])
  let to = c.way[0]
  let [x, y, z] = [to[0] - who.x, to[1] - who.y, to[2] - who.z]
  let far = Math.sqrt(x * x + y * y + z * z)
  let part = far > REECE_CLIMB ? REECE_CLIMB / far : 1
  who.fallDistance = 0
  who.setMotion(0, 0, 0)
  if (Math.abs(x) + Math.abs(z) > 0.05) {
    let yaw = Math.atan2(-x, z) * 180 / REECE_PI
    who.setYaw(yaw)
    who.setYBodyRot(yaw)
    who.setYHeadRot(yaw)
  }
  who.setPosition(who.x + x * part, who.y + y * part, who.z + z * part)
  if (part === 1) c.way.shift()
  if (!c.way.length) delete reeceClimbs[id]
}

function reeceDaysClimb(level) { // every tick
  Object.keys(reeceClimbs).forEach(id => {
    let c = reeceClimbs[id]
    let who = c.who
    let l = c.ladder
    let rung = l[4] ? level.getBlock(Math.floor(l[4][0][0]), Math.floor(l[4][0][1]), Math.floor(l[4][0][2])) : level.getBlock(l[0], l[2], l[1])
    if (!who.isAlive() || who.isRemoved() || who.isSleeping() || !/(ladder|stair)$/.test(String(rung.id))) {
      delete reeceClimbs[id]
      return
    }
    if (l[4]) return reeceDaysStair(id, c)
    let y = who.y + (c.up ? REECE_CLIMB : -REECE_CLIMB)
    who.fallDistance = 0
    who.setMotion(0, 0, 0)
    if (c.up && y >= l[3]) {
      let top = reeceDaysLanding(level, l)
      if (top) who.setPosition(top[0], top[1], top[2])
      delete reeceClimbs[id]
    } else if (!c.up && y <= l[2]) {
      who.setPosition(l[0] + 0.5, l[2], l[1] + 0.5)
      delete reeceClimbs[id]
    } else who.setPosition(l[0] + 0.5, y, l[1] + 0.5)
  })
}

function reeceDaysLook(who, at) {
  who.getBrain().setMemoryWithExpiry($ReeceMemory.LOOK_TARGET, new $ReeceLook(reeceDaysPos(at)), 40)
}

function reeceDaysHold(who, item) {
  who.setItemSlot('mainhand', item ? Item.of(item) : Item.empty)
  who.setDropChance('mainhand', 0)
  if (item) who.addTag('reece_shopping')
  else who.removeTag('reece_shopping')
}

function reeceDaysLoaded(level, at) {
  return level.isLoaded(reeceDaysPos(at))
}

// everyone this script steers, looked up afresh now and then
function reeceDaysRoll(level) {
  let people = { residents: [], children: {}, workers: {}, cast: {} }
  global.REECE_FOLK(level).forEach(e => {
    if (e.isAlive() && e.tags.contains('reece_worker')) people.workers[String(e.getName().getString()).split(' ').pop()] = e
    if (e.isAlive() && e.tags.contains('fq_npc') && !e.tags.contains('fq_enc')) { // the quest characters whom kin come to see
      e.tags.forEach(tag => {
        let kin = String(tag).startsWith('fq_npc.') && global.REECE_CAST_KIN[String(tag).substring(7)]
        if (kin && kin.visits) people.cast[kin.name] = e
      })
      return
    }
    if (!e.isAlive() || String(e.type) !== 'minecraft:villager') return
    let child = e.tags.contains('reece_child')
    if (!child && !e.tags.contains('reece_resident')) return
    let quest = false
    e.tags.forEach(tag => { if (String(tag).startsWith('fq_npc.')) quest = true })
    if (quest) return
    // Open trapdoors (flower boxes, the buckets in the wells): they think they fit through, and drop into the well.
    e.setPathfindingMalus($ReecePathTypes.TRAPDOOR, -1)
    reeceDaysDry(e)
    if (!child) return people.residents.push(e)
    REECE_CHILDREN.forEach(c => {
      if (!e.tags.contains('reece_child.' + c.name)) return
      if (people.children[c.name]) e.discard() // one of each
      else people.children[c.name] = e
    })
  })
  reeceDaysPeople = people
  reeceDaysPens = global.REECE_PENS()
}

// ---- out and about ----

function reeceDaysHome(server, who) {
  // the bed they chose, or else the nearest of the residents' houses
  let bed = who.getBrain().getMemory($ReeceMemory.HOME)
  if (bed.isPresent()) {
    let pos = bed.get().pos()
    return [pos.x, pos.y, pos.z]
  }
  return global.REECE_BED_OF(who) || global.REECE_ROSTER().residents.slice().sort((a, b) => reeceDaysFar(who, a) - reeceDaysFar(who, b))[0]
}

function reeceDaysBetween(range) {
  return range[0] + Math.floor(Math.random() * (range[1] - range[0]))
}

function reeceDaysWeight(what) {
  return reeceToday.more[what] == null ? 1 : reeceToday.more[what]
}

// Is that one behind the counter of their shop?
function reeceDaysKept(name) {
  return Object.keys(reeceTrips).some(id => reeceTrips[id].keeper === name && reeceTrips[id].step === 'keeping')
}
// for reece_talk.js: who minds this stall, or '' (then one of the market's merchants does)
global.REECE_DAYS_MINDS = name => (REECE_STALLS.filter(s => s.name === name)[0] || {}).keeper || ''

// the places open now, near enough, dry enough and not full
function reeceDaysOpen(who, hour, dry, reach, names) {
  let full = {}
  Object.keys(reeceTrips).forEach(id => { if (reeceTrips[id].place) full[reeceTrips[id].place] = (full[reeceTrips[id].place] || 0) + 1 })
  return names.filter(name => {
    let p = REECE_PLACES[name]
    return hour >= p.hours[0] && hour < p.hours[1] - 600 && (!p.keeper || reeceDaysKept(p.keeper)) && (dry || p.indoor) && (full[name] || 0) < p.crowd && reeceDaysFar(who, p.at) < reach && reeceDaysLoaded(who.level, p.at)
  })
}

function reeceDaysVisit(name, now) {
  return { place: name, at: REECE_PLACES[name].at, step: 'going', since: now, stay: reeceDaysBetween(REECE_PLACES[name].stay) }
}

// A number for this name or uuid on this day: the same all day, another tomorrow. (charCodeAt gives no number in these scripts.)
global.REECE_CHANCE = (name, day) => {
  let sum = day * 7919
  for (let i = 0; i < name.length; i++) sum = (sum * 31 + 'abcdefghijklmnopqrstuvwxyz0123456789-_'.indexOf(name.substring(i, i + 1))) % 1000003
  return Math.abs(sum)
}

// What this one does this evening: { place, start }, or null. The same answer all day.
function reeceDaysEvening(id, day) {
  let sum = global.REECE_CHANCE(id, day)
  if (sum % 100 >= REECE_EVENINGS_OUT * 100) return null
  let other = Math.floor(sum / 100) % 3 === 0
  let place = other ? REECE_EVENING_PLACES[Math.floor(sum / 300) % REECE_EVENING_PLACES.length] : reeceToday.evening
  let start = REECE_EVENING_START[0] + Math.floor(sum / 900) % (REECE_EVENING_START[1] - REECE_EVENING_START[0])
  return { place: place, start: Math.max(start, REECE_PLACES[place].hours[0]) }
}

// somewhere to go by day, or null
function reeceDaysOuting(who, hour, dry, now) {
  let level = who.level
  let choice = []
  if (dry) {
    let taken = Object.keys(reeceTrips).map(key => reeceTrips[key].stall)
    REECE_STALLS.filter(s => taken.indexOf(s.name) < 0 && (!s.keeper || reeceDaysKept(s.keeper)) && reeceDaysFar(who, s.at) < REECE_ERRAND_REACH && reeceDaysLoaded(level, s.at))
      .sort((a, b) => reeceDaysFar(who, a.at) - reeceDaysFar(who, b.at)).slice(0, REECE_ERRAND_PICK)
      .forEach(s => choice.push([reeceDaysWeight(s.keeper ? 'shops' : 'stalls'), () => ({ stall: s.name, at: s.at, step: 'going', since: now })]))
    choice.push([5 * reeceDaysWeight('bench'), () => {
      let found = global.REECE_SEAT_NEAR(who, [who.x, who.y, who.z], REECE_BENCH_REACH, null, Object.keys(REECE_PLACES).filter(name => REECE_PLACES[name].box).map(name => REECE_PLACES[name].box))
      return found ? { bench: true, seat: found.seat, at: found.stand, step: 'going', since: now, stay: reeceDaysBetween([600, 1800]) } : null
    }])
  }
  if (dry && hour >= REECE_VISIT.hours[0] && hour < REECE_VISIT.hours[1]) {
    let visited = Object.keys(reeceTrips).map(key => reeceTrips[key].visit)
    global.REECE_KIN_OF(String(who.getName().getString()).split(' ')[0]).forEach(kin => {
      let there = reeceDaysPeople.workers[kin.name] || reeceDaysPeople.cast[kin.name]
      if (!there || !there.isAlive() || visited.indexOf(kin.name) >= 0 || there.y < 56 || reeceDaysFar(who, reeceDaysAt(there)) > REECE_ERRAND_REACH) return // not down the mine
      choice.push([REECE_VISIT.weight, () => ({ visit: kin.name, at: reeceDaysAt(there), step: 'going', since: now, stay: reeceDaysBetween(REECE_VISIT.stay) })])
    })
  }
  reeceDaysOpen(who, hour, dry, REECE_ERRAND_REACH, Object.keys(REECE_PLACES)).forEach(name => choice.push([reeceDaysWeight(name), () => reeceDaysVisit(name, now)]))
  let all = choice.reduce((sum, c) => sum + c[0], 0)
  let at = Math.random() * all
  for (let i = 0; i < choice.length; i++) {
    at -= choice[i][0]
    if (at < 0) return choice[i][1]()
  }
  return null
}

function reeceDaysDone(who, trip) {
  global.REECE_STAND(String(who.uuid))
  if (who.tags.contains('reece_shopping')) reeceDaysHold(who, null)
  delete reeceTrips[String(who.uuid)]
  reeceDaysRest(who)
}

function reeceDaysLeave(server, who, trip, now) { // home, on foot
  if (trip.prop) reeceDaysHold(who, null)
  trip.prop = false
  global.REECE_STAND(String(who.uuid))
  delete reeceRoutes[String(who.uuid)]
  trip.step = 'home'
  trip.since = now
  trip.home = reeceDaysHome(server, who)
}

function reeceDaysThere(who, p) {
  if (Math.abs(who.y - p.at[1]) > 3) return false
  return p.box ? who.x >= p.box[0] && who.x < p.box[0] + p.box[2] && who.z >= p.box[1] && who.z < p.box[1] + p.box[3] : reeceDaysFar(who, p.at) < 3
}

function reeceDaysProp(who, trip, p) {
  let choice = REECE_PROPS[trip.place]
  if (!choice || !choice.length || Math.random() > REECE_PROP_CHANCE || who.tags.contains('reece_shopping')) return
  trip.prop = true
  reeceDaysHold(who, choice[Math.floor(Math.random() * choice.length)])
}

// At a place: on a chair if there is one, or now here, now there.
function reeceDaysStay(who, trip, p, now) {
  if (global.REECE_SEATED(String(who.uuid))) return who.getBrain().eraseMemory($ReeceMemory.WALK_TARGET)
  if (!trip.spot || now > trip.move) {
    let reach = p.around || 12
    let found = Math.random() < 0.8 ? global.REECE_SEAT_NEAR(who, p.at, reach, p.box) : null
    trip.seat = found ? found.seat : null
    trip.spot = found ? found.stand : null
    for (let n = 0; n < 12 && !trip.spot; n++) {
      let x = p.box ? p.box[0] + 1 + Math.floor(Math.random() * (p.box[2] - 2)) : p.at[0] - reach + Math.floor(Math.random() * (2 * reach + 1))
      let z = p.box ? p.box[1] + 1 + Math.floor(Math.random() * (p.box[3] - 2)) : p.at[2] - reach + Math.floor(Math.random() * (2 * reach + 1))
      trip.spot = global.REECE_OPEN_SPOT(who.level, x, p.at[1], z)
    }
    if (!trip.spot) trip.spot = p.at
    trip.move = now + 300 + Math.floor(Math.random() * 400)
  }
  if (trip.seat && reeceDaysFar(who, trip.spot) < 1.4) {
    if (global.REECE_SIT(who, trip.seat, trip.spot)) return delete reeceRoutes[String(who.uuid)]
    trip.seat = null
  }
  if (!reeceDaysWalk(who, trip.spot, 0.4)) trip.spot = null // no way there: somewhere else
}

function reeceDaysAt(who) {
  return [Math.floor(who.x), Math.floor(who.y + 0.2), Math.floor(who.z)]
}

// To someone of theirs who is at work, with something to eat. False when it is time to go home.
function reeceDaysCall(who, trip, now) {
  let kin = reeceDaysPeople.workers[trip.visit] || reeceDaysPeople.cast[trip.visit]
  if (!kin || !kin.isAlive() || kin.isRemoved() || kin.isSleeping()) return false
  let far = reeceDaysFar(who, reeceDaysAt(kin))
  if (trip.step === 'going') {
    if (far > 3.2) {
      if (reeceDaysFar(kin, trip.at) > 5) trip.at = reeceDaysAt(kin) // they are about their work
      return reeceDaysWalk(who, trip.at, 0.5, 2)
    }
    trip.step = 'staying'
    trip.since = now
    trip.spot = reeceDaysAt(who)
  }
  if (now - trip.since >= trip.stay || far > 9) return false
  reeceDaysWalk(who, trip.spot, 0.4) // stays put
  global.REECE_DAYS_LOOK(who, kin)
  return true
}

// The teacher doesn't wander off before school, or there would be nobody to give the lesson.
function reeceDaysTeaches(who) {
  return String(who.getName().getString()).split(' ')[0] === REECE_TEACHER_NAME && Number(who.level.getDayTime()) % 24000 < REECE_LESSONS[1]
}

function reeceDaysFree(who) {
  return who.isAlive() && !who.isBaby() && !who.isSleeping() && !reeceTrips[String(who.uuid)] && String(who.uuid) !== reeceTeacher && !reeceDaysTeaches(who) && !reeceDaysBusy(who)
}

// What they do in company; if that goes wrong it is over for them, not for everyone in town.
function reeceDaysRun(server, who, trip, hour, dry, now) {
  try {
    return global[trip.run](server, who, trip, hour, dry, now)
  } catch (e) {
    console.error(`[reece] ${who.getName().getString()}, ${trip.doing}: ${e} (line ${e.lineNumber}) ${e.stack}`)
    return false
  }
}

function reeceDaysOut(server, now, day, hour, dry) {
  let open = hour >= REECE_SHOP_HOURS[0] && hour < REECE_SHOP_HOURS[1]
  let there = {}
  global.REECE_KEEPERS_DUE(server, reeceDaysPeople.residents.filter(reeceDaysFree), open, now).forEach(due => { reeceTrips[String(due.who.uuid)] = due.trip }) // the shops (reece_keepers.js)
  if (!Object.keys(reeceTrips).some(id => reeceTrips[id].grapes)) { // the grape harvest (reece_vintner.js)
    let free = reeceDaysPeople.residents.filter(reeceDaysFree)
    let harvest = global.REECE_GRAPES_TRIP(server, free, day, hour, dry, now)
    if (harvest) reeceTrips[String(harvest.who.uuid)] = harvest.trip
  }
  global.REECE_INN_DUE(server, reeceDaysPeople.residents, day, hour, now) // music at the inn (reece_company.js)
  if (Object.keys(reeceTrips).length < REECE_OUT_ALL) global.REECE_COMPANY_DUE(server, reeceDaysPeople.residents.filter(reeceDaysFree), hour, dry, now)
  reeceDaysPeople.residents.forEach(who => there[String(who.uuid)] = true)
  Object.keys(reeceTrips).forEach(id => { if (!there[id]) delete reeceTrips[id] }) // gone, or out of sight
}

// What one of them does next. Each has their own tick of the forty: planning ways for everyone at once took too long, and
// those at the end of the list were left standing.
function reeceDaysOne(server, who, now, day, hour, dry) {
  let id = String(who.uuid)
  let open = hour >= REECE_SHOP_HOURS[0] && hour < REECE_SHOP_HOURS[1]
  if (!who.isAlive()) return
  let trip = reeceTrips[id]
  if (!trip) {
    if (who.tags.contains('reece_shopping') && id !== reeceTeacher) reeceDaysHold(who, null) // the server stopped half way
    if (id === reeceTeacher || who.isBaby() || reeceDaysTeaches(who) || reeceDaysBusy(who)) return
    let evening = reeceEvened[id] === day ? null : reeceDaysEvening(id, day)
    if (evening && hour >= evening.start && hour < evening.start + 1500) {
      reeceEvened[id] = day
      let place = reeceDaysOpen(who, hour, dry, REECE_EVENING_REACH, [evening.place].concat(REECE_EVENING_PLACES))[0]
      if (place) reeceTrips[id] = reeceDaysVisit(place, now)
      return
    }
    if (!open || Math.random() >= REECE_OUT_CHANCE) return
    let out = Object.keys(reeceTrips)
    if (out.length >= REECE_OUT_ALL || out.filter(key => !reeceTrips[key].run).length >= REECE_OUT) return
    trip = reeceDaysOuting(who, hour, dry, now)
    if (!trip) return
    reeceTrips[id] = trip
    if (trip.visit) reeceDaysHold(who, REECE_VISIT.food[Math.floor(Math.random() * REECE_VISIT.food.length)])
    return
  }
  if (hour >= REECE_DARK) who.potionEffects.add('minecraft:resistance', 100, 4, true, false)
  if (trip.run && trip.step !== 'home') { // in company, or with a boat
    if (!reeceDaysBusy(who) && !reeceDaysRun(server, who, trip, hour, dry, now)) reeceDaysLeave(server, who, trip, now)
    return
  }
  if (trip.grapes && trip.step !== 'home') {
    if (!reeceDaysBusy(who) && !global.REECE_GRAPES_STEP(server, who, trip, hour, dry, now)) reeceDaysLeave(server, who, trip, now)
    return
  }
  if (trip.keeper && trip.step !== 'home') {
    if (!reeceDaysBusy(who) && !global.REECE_KEEPERS_STEP(server, who, trip, open)) reeceDaysLeave(server, who, trip, now)
    return
  }
  if (now - trip.since > REECE_TRIP_TICKS) return reeceDaysDone(who, trip)
  let p = trip.place ? REECE_PLACES[trip.place] : null
  if (trip.step !== 'home' && (!dry && !(p && p.indoor) || p && hour >= p.hours[1] || !p && !open)) return reeceDaysLeave(server, who, trip, now)
  if (reeceDaysBusy(who)) return
  if (trip.visit && trip.step !== 'home') {
    if (reeceDaysCall(who, trip, now)) return
    if (trip.step === 'staying') reeceDaysHold(who, null) // it was for them
    return reeceDaysLeave(server, who, trip, now)
  }
  if (trip.step === 'going') {
    if (p ? !reeceDaysThere(who, p) : reeceDaysFar(who, trip.at) > 1.6) {
      if (!reeceDaysWalk(who, trip.at, 0.5)) reeceDaysDone(who, trip) // no way there
      return
    }
    if (trip.bench && !global.REECE_SIT(who, trip.seat, trip.at)) return reeceDaysDone(who, trip) // someone was first
    if (trip.bench) delete reeceRoutes[id]
    trip.step = trip.stall ? 'buying' : 'staying'
    if (p) reeceDaysProp(who, trip, p)
    trip.since = now
  }
  if (trip.step === 'buying') {
    let stall = REECE_STALLS.filter(s => s.name === trip.stall)[0]
    reeceDaysLook(who, stall.see)
    reeceDaysWalk(who, stall.at, 0.4) // stays put
    if (now - trip.since < REECE_AT_STALL) return
    reeceDaysHold(who, stall.goods[Math.floor(Math.random() * stall.goods.length)])
    return reeceDaysLeave(server, who, trip, now)
  }
  if (trip.step === 'staying') {
    if (now - trip.since >= trip.stay || trip.bench && !global.REECE_SEATED(id)) return trip.bench && open ? reeceDaysDone(who, trip) : reeceDaysLeave(server, who, trip, now)
    if (p) reeceDaysStay(who, trip, p, now)
    return
  }
  if (reeceDaysFar(who, trip.home) > 3 && reeceDaysGoHome(who, trip.home, 0.5)) return
  reeceDaysDone(who, trip)
}

// Who fell in the lake often finds no way up the bank, and swims on and on. After half a minute they climb out at the nearest
// jetty; a little later if a player is watching.
function reeceDaysSwim(who) {
  let id = String(who.uuid)
  if (!who.isInWater() || global.REECE_AFLOAT(id)) return delete reeceSwims[id]
  if (!reeceSwims[id]) reeceSwims[id] = reeceDayTicks
  let seen = who.level.getPlayers().some(p => p.distanceToEntity(who) < 24)
  if (reeceDayTicks - reeceSwims[id] < (seen ? 1600 : 600)) return
  let to = global.REECE_JETTY(who)
  if (reeceDaysFar(who, to) > 200) return
  console.info(`[reece] ${who.getName().getString()} out of the water at ${reeceDaysAt(who).join(' ')}, to ${to.join(' ')}`)
  who.getNavigation().stop()
  who.setPosition(to[0] + 0.5, to[1], to[2] + 0.5)
  delete reeceSwims[id]
  delete reeceRoutes[id]
}

function reeceDaysNext(server, level, who) {
  if (who.isAlive()) reeceDaysSwim(who)
  let time = Number(level.getDayTime())
  let [day, hour] = [Math.floor(time / 24000), time % 24000]
  reeceDaysOne(server, who, reeceDayTicks, day, hour, !level.isRaining())
  reeceDaysHomeward(server, who, day, hour)
}

// ---- home for the night ----

function reeceDaysHomeward(server, who, day, hour) {
  let evening = hour >= REECE_HOMEWARD[0] && hour < REECE_HOMEWARD[1]
  let id = String(who.uuid)
  if (!who.isAlive() || reeceTrips[id] || id === reeceTeacher) return
  let plan = evening && reeceEvened[id] !== day ? reeceDaysEvening(id, day) : null
  if (plan && hour < plan.start) return // out later: no use going home first
  let home = evening && !reeceDaysBusy(who) ? reeceDaysHome(server, who) : null
  if (home && hour >= REECE_DARK) who.potionEffects.add('minecraft:resistance', 100, 4, true, false)
  if (home && reeceDaysFar(who, home) > 3 && reeceDaysGoHome(who, home, 0.5)) return
  if (!evening && reeceRoutes[id]) reeceDaysRest(who)
}

// ---- school ----

// In lessons the room is for the children and who teaches them: whoever else has strayed in, on two legs or four, is shown out.
// Dylan, 2027-01-01: "too many people walk through school while its in session", "including pets".
const REECE_SCHOOL = [3386, 64, -4135, 3409, 68.5, -4127.5] // with the library behind it, on the ground floor
const REECE_SCHOOL_YARD = [3405, 63, -4125]
global.REECE_IN_SCHOOL = at => at[0] >= REECE_SCHOOL[0] && at[0] < REECE_SCHOOL[3] && at[1] >= REECE_SCHOOL[1] && at[1] < REECE_SCHOOL[4] && at[2] >= REECE_SCHOOL[2] && at[2] < REECE_SCHOOL[5]

function reeceDaysHush(level, hour) {
  if (hour < REECE_LESSONS[0] - 300 || hour >= REECE_LESSONS[1]) return
  level.getEntitiesWithin(AABB.of(REECE_SCHOOL[0], REECE_SCHOOL[1], REECE_SCHOOL[2], REECE_SCHOOL[3], REECE_SCHOOL[4], REECE_SCHOOL[5])).forEach(e => {
    if (!e.isLiving() || e.isPlayer() || !e.isAlive() || e.tags.contains('reece_child') || String(e.uuid) === reeceTeacher || !e.getNavigation) return
    if (e.tags.contains('reece_resident')) {
      if (String(e.getName().getString()).split(' ')[0] === REECE_TEACHER_NAME || reeceDaysBusy(e)) return
      reeceDaysWalk(e, REECE_SCHOOL_YARD, 0.6, 1)
      return
    }
    if (e.isLeashed && e.isLeashed()) return
    if (e.tags.contains('reece_pet')) global.REECE_PET_UP(e)
    e.getNavigation().moveTo(REECE_SCHOOL_YARD[0] + 0.5, REECE_SCHOOL_YARD[1], REECE_SCHOOL_YARD[2] + 0.5, e.tags.contains('reece_pet') ? 1 : 0.7)
  })
}

function reeceDaysSchool(hour) {
  let lesson = hour >= REECE_LESSONS[0] && hour < REECE_LESSONS[1]
  REECE_CHILDREN.forEach(c => {
    let child = reeceDaysPeople.children[c.name]
    let id = child ? String(child.uuid) : ''
    if (reeceSits[id] === 'class' && (!lesson || !global.REECE_SEATED(id))) {
      global.REECE_STAND(id)
      delete reeceSits[id]
    }
    if (!lesson || !child || !child.isAlive() || reeceDaysBusy(child)) return
    if (reeceSits[id] === 'class') {
      child.getBrain().eraseMemory($ReeceMemory.WALK_TARGET)
      return reeceDaysLook(child, REECE_BLACKBOARD)
    }
    if (reeceSits[id]) {
      global.REECE_STAND(id)
      delete reeceSits[id]
    }
    if (reeceDaysFar(child, c.desk) < 1.3 && global.REECE_SIT(child, c.seat, c.desk)) {
      reeceSits[id] = 'class'
      delete reeceRoutes[id]
    } else reeceDaysWalk(child, c.desk, 0.6)
  })
  if (!lesson) return
  let teacher = reeceDaysPeople.residents.filter(who => String(who.uuid) === reeceTeacher)[0]
  if (!teacher || !teacher.isAlive() || reeceDaysBusy(teacher)) return
  reeceDaysWalk(teacher, REECE_TEACHER.at, 0.5)
  if (reeceDaysFar(teacher, REECE_TEACHER.at) < 1.5) {
    reeceDaysLook(teacher, REECE_TEACHER.see)
    if (!teacher.tags.contains('reece_shopping')) reeceDaysHold(teacher, 'minecraft:book')
  }
}

// Thurstan. Only when they aren't there, or can't come, does one of those who live near enough stand in, another each day.
function reeceDaysChooseTeacher(day, hour) {
  if (hour < REECE_LESSONS[0] - 200 || hour >= REECE_LESSONS[1]) {
    if (reeceTeacher) {
      reeceDaysPeople.residents.forEach(who => { if (String(who.uuid) === reeceTeacher) { reeceDaysHold(who, null); reeceDaysRest(who) } })
      reeceTeacher = ''
    }
    return
  }
  if (reeceTeacher && reeceDaysPeople.residents.some(who => String(who.uuid) === reeceTeacher && who.isAlive())) return
  let near = reeceDaysPeople.residents.filter(who => who.isAlive() && !who.isBaby() && !global.REECE_KEEPER(who) && !reeceTrips[String(who.uuid)] && !reeceDaysBusy(who) && reeceDaysFar(who, REECE_TEACHER.at) < REECE_TEACHER_REACH)
  let own = reeceDaysPeople.residents.filter(who => who.isAlive() && String(who.getName().getString()).split(' ')[0] === REECE_TEACHER_NAME)[0]
  if (own) {
    if (!own.isSleeping() && !reeceTrips[String(own.uuid)] && !reeceDaysBusy(own)) {
      if (reeceDaysRoute(own, REECE_TEACHER.at, 0)) {
        reeceTeacher = String(own.uuid)
        return
      }
      reeceDaysRest(own)
    }
    if (hour < REECE_LESSONS[0] + REECE_TEACHER_WAIT) return
    near = near.filter(who => who !== own)
  }
  if (!near.length) return
  near.sort((a, b) => String(a.uuid) < String(b.uuid) ? -1 : 1)
  for (let i = 0; i < near.length; i++) {
    let who = near[(day + i) % near.length]
    if (reeceDaysRoute(who, REECE_TEACHER.at, 0)) {
      reeceTeacher = String(who.uuid)
      return
    }
    reeceDaysRest(who)
  }
}

// A child at play sits down for a moment, if there is a bench about.
function reeceDaysPause(child, place) {
  let id = String(child.uuid)
  let sit = reeceSits[id]
  if (!sit) {
    if (reeceDaysFar(child, place) > REECE_PLAY_REACH + 4 || Math.random() > 0.03) return false
    let found = global.REECE_SEAT_NEAR(child, place, 14)
    if (!found) return false
    sit = reeceSits[id] = { seat: found.seat, stand: found.stand, until: reeceDayTicks + 900 }
  }
  if (reeceDayTicks < sit.until) {
    if (global.REECE_SEATED(id)) return true
    if (reeceDaysFar(child, sit.stand) < 1.4) {
      if (global.REECE_SIT(child, sit.seat, sit.stand)) {
        delete reeceRoutes[id]
        sit.until = reeceDayTicks + reeceDaysBetween([300, 900])
        return true
      }
    } else if (reeceDaysWalk(child, sit.stand, 0.6)) return true
  }
  global.REECE_STAND(id)
  delete reeceSits[id]
  reeceDaysRest(child)
  return false
}

// Out of school everybody runs to the playground. Later it goes by the day.
function reeceDaysPlayground(day, hour) {
  return hour <= 8200 || day % REECE_PLAY.length === 2
}

function reeceDaysChildren(server, day, hour, dry) {
  let roster = global.REECE_ROSTER()
  let playground = reeceDaysPlayground(day, hour)
  let place = REECE_PLAY[playground ? 2 : day % REECE_PLAY.length]
  if (dry && playground && hour >= REECE_PLAYTIME[0] && hour < REECE_PLAYTIME[1]) global.REECE_PLAYGROUND_OPEN()
  if (dry && !playground && hour < REECE_PLAYTIME[1] - 1300) global.REECE_GAME_DUE(REECE_CHILDREN.map(c => reeceDaysPeople.children[c.name]).filter(child => child && child.isAlive()), place, day)
  REECE_CHILDREN.forEach(c => {
    let child = reeceDaysPeople.children[c.name]
    if (!child || !child.isAlive()) return
    if (child.getAge() > -20000) child.setAge(-24000) // they stay children
    if (global.REECE_ON_TURN(String(child.uuid)) && !(dry && playground && hour >= REECE_PLAYTIME[0] && hour < REECE_PLAYTIME[1])) return // they are about to stop
    if (reeceDaysBusy(child)) return
    if (hour >= REECE_LESSONS[0] && hour < REECE_LESSONS[1]) return
    if (dry && hour >= REECE_PLAYTIME[0] && hour < REECE_PLAYTIME[1]) {
      if (playground) return global.REECE_PLAYGROUND_TURN(child)
      if (global.REECE_PLAYING(String(child.uuid))) return delete reeceRoutes[String(child.uuid)]
      if (reeceDaysPause(child, place)) return
      if (reeceDaysFar(child, place) > REECE_PLAY_REACH) reeceDaysWalk(child, place, 0.6)
      return
    }
    if (reeceSits[String(child.uuid)]) {
      global.REECE_STAND(String(child.uuid))
      delete reeceSits[String(child.uuid)]
    }
    let bed = child.getBrain().getMemory($ReeceMemory.HOME)
    let home = bed.isPresent() ? [bed.get().pos().x, bed.get().pos().y, bed.get().pos().z] : global.REECE_BED_OF(child) || roster.residents[c.home]
    if (reeceDaysFar(child, home) > 4) reeceDaysGoHome(child, home, 0.6)
  })
}

function reeceDaysNewChildren(server) {
  let level = server.overworld()
  if (!server.persistentData.getBoolean('reeceResidents')) return
  let roster = global.REECE_ROSTER()
  let missing = REECE_CHILDREN.filter(c => !reeceDaysPeople.children[c.name])
  // nobody is missing while part of the town isn't there to look in
  if (!missing.length || roster.residents.some(home => !reeceDaysLoaded(level, home)) || REECE_PLAY.some(at => !reeceDaysLoaded(level, at))) {
    reeceChildless = 0
    return
  }
  if (++reeceChildless < 3) return
  reeceChildless = 0
  missing.forEach(c => {
    let spot = global.REECE_HOME_SPOT(server, roster.residents[c.home])
    let child = level.createEntity('minecraft:villager')
    child.mergeNbt($ReeceDaysParser.parseTag(`{PersistenceRequired:1b,Invulnerable:1b,Age:-24000,Tags:["reece_child","reece_child.${c.name}"]}`))
    child.setPosition(spot[0], spot[1], spot[2])
    child.setCustomName(Text.of(c.name))
    child.spawn()
  })
  console.info(`[reece] children +${missing.length}`)
}

// where their way to a place breaks off
function reeceDaysBreak(who, to) {
  let at = to.split(' ').map(Number)
  let path = who.getNavigation().createPath(at[0] + 0.5, at[1], at[2] + 0.5, 1)
  if (!path || !path.getNodeCount()) return 'nowhere to go at all'
  let end = path.getEndNode()
  return `gets to ${end.x} ${end.y} ${end.z}, ${path.getNodeCount()} steps`
}

global.REECE_DAYS_DEBUG = () => {
  let say = who => {
    let route = reeceRoutes[String(who.uuid)]
    return `${who.getName().getString()}${global.REECE_SEATED(String(who.uuid)) ? ' (seated)' : ''} ${Math.floor(who.x)} ${Math.floor(who.y)} ${Math.floor(who.z)}` +
      (route ? ` (to ${route.to}${route.climb ? ' by ladder ' + (route.up ? 'up' : 'down') + ' at' : route.gate ? ' by the gate at ' + route.leg.join(' ') : route.leg ? '' : ': no way, ' + reeceDaysBreak(who, route.to)} ${route.climb ? route.leg.join(' ') : ''})` : '')
  }
  let lines = [`${reeceToday.name} day, ${global.REECE_SEATS_DEBUG()}`].concat(Object.keys(reeceDaysPeople.children).map(name => 'child ' + say(reeceDaysPeople.children[name])))
  reeceDaysPeople.residents.forEach(who => {
    let trip = reeceTrips[String(who.uuid)]
    if (trip) lines.push(`${trip.step} ${trip.stall || trip.place || (trip.grapes ? 'grapes' : trip.visit ? 'visit to ' + trip.visit : 'bench')}: ${say(who)}`)
    else if (String(who.uuid) === reeceTeacher) lines.push('teacher ' + say(who))
    else if (reeceRoutes[String(who.uuid)]) lines.push('resident ' + say(who))
  })
  Object.keys(reeceClimbs).forEach(id => lines.push(`${reeceClimbs[id].up ? 'up' : 'down'} a ladder: ${say(reeceClimbs[id].who)}`))
  return lines
}

// `/kubejs custom_command reece_days` writes the same to the server log
ServerEvents.customCommand('reece_days', event => {
  global.REECE_DAYS_DEBUG().forEach(line => console.info(`[reece] ${line}`))
})

ServerEvents.tick(event => {
  reeceDayTicks++
  for (let id in reeceClimbs) { // someone is on a ladder
    reeceDaysClimb(event.server.overworld())
    break
  }
  if (reeceDayTicks % 5 === 0) reeceDaysRemind()
  let server = event.server
  if (!server.persistentData.getBoolean('reeceTown')) return
  try {
    let level = server.overworld()
    reeceDaysPeople.residents.forEach((who, n) => { if (n % 40 === reeceDayTicks % 40) reeceDaysNext(server, level, who) })
    if (reeceDayTicks % 20) return
    if (reeceDayTicks % 200 === 0) reeceDaysRoll(level)
    if (reeceDayTicks % 1200 === 0) reeceDaysNewChildren(server)
    let time = Number(level.getDayTime())
    let hour = time % 24000
    let day = Math.floor(time / 24000)
    reeceToday = REECE_WEEK[day % 7]
    reeceDaysChooseTeacher(day, hour)
    reeceDaysSchool(hour)
    reeceDaysHush(level, hour)
    if (reeceDayTicks % 40) return
    let dry = !level.isRaining()
    reeceDaysOut(server, reeceDayTicks, day, hour, dry)
    reeceDaysChildren(server, day, hour, dry)
  } catch (e) {
    if (reeceDayTicks > reeceDaysQuiet) console.error(`[reece] days failed: ${e}`)
    if (reeceDayTicks > reeceDaysQuiet) reeceDaysQuiet = reeceDayTicks + 1200 // once a minute will do
  }
})
