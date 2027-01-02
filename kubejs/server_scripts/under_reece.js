// Under Reece: the sewer's hidden doors, its gators and rats, and the folk who would rather not be found.
//
// The tunnels and rooms are drawn by tools/reece/sewer.py, which also writes kubejs/data/fotf/reece/sewer.json: where the doors,
// hatches, gators, rats and folk are. A hidden door is a piece of wall beside a chiseled stone at eye level: press the stone, and the
// wall gives way for a moment. Two open by touching a statue, one by a lamp in the wine shop, one by a bookcase in the library, two are bales of hay (the mill, the Great Barn).
// The hatch behind the inn's bar falls shut by itself. Where tunnels meet, blank arrow boards hang on the walls, the wood is the colour: red
// (mangrove) the tavern, pink (cherry) the market, teal (warped) the landing, orange (acacia) the Sink, pale (birch) a way up. Blood leads to where one had better not go.
// The gators keep to their stretch of water and go for a player who comes close; one killed is followed by another a day later.
// The folk stay at their trade, sell (and buy) for emeralds, and mutter at whoever comes near. Hob takes wagers on the gator in the pit.
// They aren't of the town (their tag is under_folk, not reece_...), so the town's scripts leave them alone, and nothing hurts them.
// Dylan, 2027-01-01: "follow the road plan like a real sewer and have seedy operations, hidden entrances, some parts that lead to danger and a few sewer gators".
//
// Those who live in the Sink, and what goes on between them and the town: under_life.js.
//
// `/kubejs custom_command under_reece` writes to the server log how it all stands.

const UNDER_OPEN = 100 // ticks a hidden door stands open
const UNDER_HATCH = 160
const UNDER_FLOOR = 53 // the height one stands at, down there
const UNDER_GATOR_SEES = 7
const UNDER_GATOR_LOSES = 13
const UNDER_GATOR_AGAIN = 24000
const UNDER_UNSEEN = 24 // nothing turns up nearer to a player than this
const UNDER_TALK_NEAR = 6
const UNDER_TALK_REST = [1600, 3600]
const UNDER_TALK_GAP = 160 // and after one of them has spoken, nobody else does for this long
const UNDER_ODDS = 0.45 // that Old Snapper does as the wager says; it pays double

const UNDER_FOLK = { // trades: [what they want, how many, what they give, how many, its data]
  Skarn: {
    job: 'minecraft:butcher', type: 'swamp',
    trades: [
      ['minecraft:emerald', 1, 'brewery:beer_wheat', 2], ['minecraft:emerald', 1, 'brewery:beer_barley', 2], ['minecraft:emerald', 1, 'brewery:beer_nettle', 2], ['minecraft:emerald', 3, 'brewery:whiskey_highland_hearth', 1],
      ['minecraft:emerald', 1, 'minecraft:rabbit_stew', 2], ['minecraft:emerald', 1, 'naturalist:cooked_catfish', 4],
    ],
    lines: ['There\'s a carved stone for them as look. Them as don\'t look drink elsewhere.', 'Drink up, or clear out.', 'You ne\'er saw this place. Nor did I see you.', 'The ale\'s honest. \'Tis the only thing here that is.', 'Mind the pit. We shan\'t fish you out.', 'Watchmen? They\'ve good boots. They\'ll not bring \'em down here.', 'That stool\'s Hob\'s. So\'s the debt that goes with it.', 'Lost? Follow the red boards. They all point to drink.'],
  },
  Hob: {
    job: 'minecraft:nitwit', type: 'swamp', trades: [],
    lines: ['An emerald says Old Snapper goes for the bone! Who\'ll take it?', 'Hand me an emerald, friend. What\'s the worst could befall?', 'I\'d a house once. Then I\'d a wager.', 'Snapper looks hungry tonight. That\'s luck, that is.', 'I\'ve a feeling about this one. I\'d a feeling about the last, too.'],
    won: ['Ha! Took the bone! Two for your one, blast you.', 'Well, I\'ll be drowned. \'Tis yours, and double.'],
    lost: ['Ooh, turned up that great snout. Hard luck, friend.', 'Not a twitch. The house thanks you.', 'Asleep! Asleep, the old brute. Another go?'],
  },
  Moll: {
    job: 'minecraft:cartographer', type: 'taiga',
    trades: [
      ['minecraft:emerald', 3, 'minecraft:ender_pearl', 1], ['minecraft:emerald', 4, 'minecraft:name_tag', 1], ['minecraft:emerald', 5, 'minecraft:saddle', 1], ['minecraft:emerald', 2, 'minecraft:spyglass', 1],
      ['minecraft:emerald', 2, 'minecraft:gunpowder', 4], ['minecraft:emerald', 3, 'supplementaries:bomb', 2], ['minecraft:emerald', 2, 'supplementaries:rope_arrow', 1], ['minecraft:emerald', 2, 'minecraft:lead', 2],
    ],
    lines: ['Carved stone at the height of your eyes. Press it, and mind your toes.', 'I\'ve a way out through a place you\'d ne\'er think to dust.', 'It fell off a cart. Carts are dreadful unsteady things.', 'No names, no questions, no coming back with it.', 'For you? The same as for everyone. Too much.', 'If \'tis missed above, \'tis found below.', 'Keep your hood up and your voice down.', 'Pink boards on the walls point to me. There\'s places no board points to, and don\'t ask.', 'Pale board means up and out. Learn that one first.'],
  },
  Grig: {
    job: 'minecraft:cleric', type: 'swamp',
    trades: [
      ['minecraft:emerald', 3, 'minecraft:potion', 1, '{Potion:"minecraft:invisibility"}'], ['minecraft:emerald', 2, 'minecraft:potion', 1, '{Potion:"minecraft:night_vision"}'], ['minecraft:emerald', 2, 'minecraft:potion', 1, '{Potion:"minecraft:water_breathing"}'],
      ['minecraft:emerald', 2, 'minecraft:splash_potion', 1, '{Potion:"minecraft:poison"}'], ['minecraft:emerald', 2, 'minecraft:splash_potion', 1, '{Potion:"minecraft:weakness"}'], ['minecraft:emerald', 1, 'minecraft:fermented_spider_eye', 2], ['minecraft:emerald', 1, 'minecraft:nether_wart', 4],
    ],
    lines: ['Don\'t sniff that one. Nor that one. Best you don\'t sniff at all.', 'A drop cures. Two drops... well. Don\'t take two drops.', 'The green ones bubble. \'Tis how you know they\'re fresh.', 'I\'d a helper once. I keep that jar at the back now.', 'For the eyes, for the lungs, or for an enemy?'],
  },
  Osk: {
    job: 'minecraft:leatherworker', type: 'savanna',
    trades: [
      ['minecraft:rotten_flesh', 16, 'minecraft:emerald', 1], ['minecraft:bone', 12, 'minecraft:emerald', 1], ['minecraft:string', 12, 'minecraft:emerald', 1], ['minecraft:spider_eye', 6, 'minecraft:emerald', 1],
      ['minecraft:gunpowder', 6, 'minecraft:emerald', 1], ['alexsmobs:crocodile_scute', 1, 'minecraft:emerald', 2], ['minecraft:ender_pearl', 3, 'minecraft:emerald', 2],
    ],
    lines: ['I buy. What is it? Nay, don\'t tell me. I\'ll still buy it.', 'Bones, webs, things with too many eyes. All good coin to Osk.', 'Somebody always wants it. I needn\'t know why.', 'Been down the east way, where the webs hang? Then empty your pockets here.', 'Smells? Aye. That\'s how I know \'tis real.'],
  },
  Coll: {
    job: 'minecraft:toolsmith', type: 'snow',
    trades: [
      ['minecraft:copper_ingot', 16, 'minecraft:emerald', 1], ['minecraft:iron_ingot', 5, 'minecraft:emerald', 1], ['minecraft:gold_ingot', 3, 'minecraft:emerald', 1], ['minecraft:emerald', 2, 'minecraft:gold_ingot', 3],
    ],
    lines: ['A mason owed me a favour. Now half the walls down here have manners.', 'Bite it. Go on. You\'ll not tell it from the true.', 'The Guild strikes a hundred a day. I strike a hundred and ten.', 'Hush, and hear it ring. Isn\'t that a pretty lie?', 'Don\'t lean on that. \'Tis hot, and \'tis evidence.', 'How\'d you find the stone? ...No matter. Shut the wall behind you.'],
  },
  Tibb: {
    job: 'minecraft:fisherman', type: 'swamp',
    trades: [
      ['minecraft:emerald', 1, 'minecraft:spruce_boat', 1], ['minecraft:emerald', 2, 'minecraft:nautilus_shell', 1], ['minecraft:emerald', 1, 'minecraft:tropical_fish', 4], ['minecraft:emerald', 1, 'minecraft:glow_ink_sac', 3], ['minecraft:emerald', 3, 'minecraft:chest_minecart', 1],
    ],
    lines: ['Some wells are for water. Some are for folk who can hold their breath.', 'Boat goes out at dark o\' the moon. You never heard it.', 'Under the sill, along, and up. Hold your breath and don\'t dawdle.', 'The lake keeps a secret better than folk do.', 'If the barrels knock, don\'t knock back.', 'Something long went by just now. Keep your fingers out o\' the water.'],
  },
}

let $UnderParser = Java.loadClass('net.minecraft.nbt.TagParser')
let $UnderVec3 = Java.loadClass('net.minecraft.world.phys.Vec3')
let $UnderSchedule = Java.loadClass('net.minecraft.world.entity.schedule.Schedule')
let underPlan = null
let underTicks = 0
let underQuiet = 0
let underOpen = {} // door name: true while it stands open
let underHatches = {} // place: ticks it has been open
let underGators = {} // n: the gator
let underGone = {} // n: tick from which another may come
let underFolk = {} // name: the villager
let underSaid = {} // name: tick from which they may speak again
let underHeard = 0 // tick from which anybody may
let underWager = false
let underHung = {} // rat: how often it was found up on a wall

function underData() {
  return underPlan || (underPlan = JSON.parse(String(JsonIO.readString('kubejs/data/fotf/reece/sewer.json'))))
}

let underMarks = null // 'x y z' of what one presses: its door

function underKnocks() {
  if (underMarks) return underMarks
  underMarks = {}
  underData().doors.forEach(d => d.knock.forEach(k => { underMarks[k.join(' ')] = d }))
  return underMarks
}

function underLoaded(level, at) {
  return level.isLoaded(new BlockPos(at[0], at[1], at[2]))
}

// dug yet? the first door's stone is there
function underBuilt(level) {
  let at = underData().doors[0].knock[0]
  return underLoaded(level, at) && String(level.getBlock(at[0], at[1], at[2]).id) === 'minecraft:chiseled_stone_bricks'
}

function underSound(server, at, sound, loud, pitch) {
  server.runCommandSilent(`playsound ${sound} block @a[distance=..16] ${at[0]} ${at[1]} ${at[2]} ${loud} ${pitch}`.replace('playsound', `execute positioned ${at[0]} ${at[1]} ${at[2]} run playsound`))
}

// ---- hidden doors and hatches ----

function underNoise(door) { // stone grinds, hay rustles, a board creaks
  let id = String(door.cells[0][3])
  return id === 'minecraft:hay_block' ? 'minecraft:block.grass.break' : id === 'minecraft:oak_slab' ? 'minecraft:block.wooden_trapdoor.open' : 'minecraft:block.grindstone.use'
}

function underShut(level, door) {
  let free = door.cells.every(c => {
    let inside = false
    level.getEntitiesWithin(AABB.of(c[0], c[1], c[2], c[0] + 1, c[1] + 1, c[2] + 1)).forEach(e => { if (e.isLiving()) inside = true })
    return !inside
  })
  if (!free) return level.server.scheduleInTicks(20, () => underShut(level, door))
  door.cells.forEach(c => {
    let block = level.getBlock(c[0], c[1], c[2])
    if (['minecraft:air', 'minecraft:ladder', 'minecraft:water'].includes(String(block.id))) { if (c[4]) block.set(c[3], c[4]); else block.set(c[3]) }
  })
  underSound(level.server, door.cells[0], underNoise(door), 0.5, 0.6)
  delete underOpen[door.name]
}

function underKnock(level, door) {
  if (underOpen[door.name]) return
  underOpen[door.name] = true
  door.cells.slice().reverse().forEach(c => { // from the top: the cloth before the altar under it, or it would drop
    level.server.runCommandSilent(`particle minecraft:block ${c[3]} ${c[0] + 0.5} ${c[1] + 0.5} ${c[2] + 0.5} 0.3 0.3 0.3 0 15`)
    let below = level.getBlock(c[0], c[1] - 1, c[2]) // a stone over a ladder: the ladder goes on through it
    if (door.water) level.getBlock(c[0], c[1], c[2]).set('minecraft:water') // the bottom of a well
    else if (door.cells.length === 1 && String(below.id) === 'minecraft:ladder') level.getBlock(c[0], c[1], c[2]).set('minecraft:ladder', { facing: String(below.properties.facing) })
    else level.getBlock(c[0], c[1], c[2]).set('minecraft:air')
  })
  underSound(level.server, door.cells[0], underNoise(door), 0.7, 0.5)
  level.server.scheduleInTicks(UNDER_OPEN, () => underShut(level, door))
}

BlockEvents.rightClicked(event => {
  let { block, level } = event
  if (level.isClientSide() || String(event.hand) !== 'MAIN_HAND' || String(level.dimension) !== 'minecraft:overworld') return
  let id = String(block.id)
  let door = underKnocks()[`${block.x} ${block.y} ${block.z}`] || (id.startsWith('fotf:statue') ? underKnocks()[`${block.x} ${block.y - 1} ${block.z}`] : null)
  // from the ladder one presses the stone overhead
  if (!door && String(event.facing) === 'down') door = underData().doors.find(d => d.flat && d.cells[0][0] === block.x && d.cells[0][1] === block.y && d.cells[0][2] === block.z)
  if (!door) return
  if (id.startsWith('fotf:') && /pickaxe/.test(String(event.item.id))) return // that carves it (statues.js)
  underKnock(level, door)
  event.cancel()
})

function underHatchRound(level) {
  underData().hatches.forEach(at => {
    let key = at.join(' ')
    if (!underLoaded(level, at)) return
    let block = level.getBlock(at[0], at[1], at[2])
    if (!String(block.id).endsWith('_trapdoor') || String(block.properties.open) !== 'true') return delete underHatches[key]
    underHatches[key] = (underHatches[key] || 0) + 40
    if (underHatches[key] < UNDER_HATCH) return
    delete underHatches[key]
    block.set(block.id, Object.assign({}, { facing: block.properties.facing, half: block.properties.half, powered: 'false', waterlogged: block.properties.waterlogged, open: 'false' }))
    underSound(level.server, at, 'minecraft:block.wooden_trapdoor.close', 0.7, 0.9)
  })
}

// ---- gators and rats ----

function underAlone(level, at) {
  return !level.getPlayers().some(p => Math.hypot(p.x - at[0], p.y - at[1], p.z - at[2]) < UNDER_UNSEEN)
}

function underBeastRound(level) {
  let plan = underData()
  let now = {}
  global.CREATURES_OF(level, 'naturalist:alligator').forEach(e => {
    plan.gators.forEach((g, n) => {
      if (!e.isAlive() || !e.tags.contains('under_gator.' + n)) return
      if (now[n]) return e.discard()
      now[n] = e
    })
  })
  plan.gators.forEach((g, n) => {
    if (underGators[n] && !now[n] && !underGators[n].isAlive()) underGone[n] = underTicks + (g.pit ? 2400 : UNDER_GATOR_AGAIN)
    if (now[n] || underTicks < (underGone[n] || 0) || !underLoaded(level, g.at) || !underAlone(level, g.at)) return
    let e = level.createEntity('naturalist:alligator')
    e.mergeNbt($UnderParser.parseTag(`{PersistenceRequired:1b,Tags:["under_gator","under_gator.${n}"]}`))
    e.setPosition(g.at[0] + 0.5, g.at[1], g.at[2] + 0.5)
    if (g.pit) {
      e.setCustomName(Text.of('Old Snapper'))
      e.setInvulnerable(true)
    }
    e.spawn()
    now[n] = e
    console.info(`[under] a gator at ${g.at.join(' ')}`)
  })
  underGators = now
  let rats = global.CREATURES_OF(level, 'naturalist:rat').filter(e => e.isAlive() && e.tags.contains('under_rat'))
  if (rats.length < plan.rats.length) {
    let at = plan.rats[Math.floor(Math.random() * plan.rats.length)]
    if (!underLoaded(level, at) || !underAlone(level, at)) return
    let rat = level.createEntity('naturalist:rat')
    rat.mergeNbt($UnderParser.parseTag('{PersistenceRequired:1b,Tags:["under_rat"]}'))
    rat.setPosition(at[0] + 0.5, at[1], at[2] + 0.5)
    rat.spawn()
  }
}

// they climb as spiders do, and then hang under the vault for good
// no rats round Old Snapper's pit: what falls in can't get out, and they crowd in the corners of the gallery. Out of the gallery only while nobody is near to see it
function underByPit(level, e) {
  let pit = underData().gators.find(g => g.pit)
  if (!pit) return false
  let [x1, z1, x2, z2] = pit.box
  let within = by => e.x >= x1 - by && e.x < x2 + 1 + by && e.z >= z1 - by && e.z < z2 + 1 + by && e.y < UNDER_FLOOR + 4
  return within(0) || (within(4) && underAlone(level, [e.x, e.y, e.z]))
}

function underRatStep(level) {
  global.CREATURES_OF(level, 'naturalist:rat').forEach(e => {
    if (!e.isAlive() || !e.tags.contains('under_rat')) return
    if (underByPit(level, e)) return e.discard() // another comes up elsewhere (underBeastRound)
    let high = e.y > UNDER_FLOOR + 0.6
    if (!high || e.onGround()) return
    e.getNavigation().stop()
    e.setDeltaMovement(new $UnderVec3(0, -0.4, 0))
    let n = (underHung[e.uuid] || 0) + 1
    underHung[e.uuid] = n
    if (n < 4) return
    delete underHung[e.uuid]
    let at = underData().rats.slice().sort((a, b) => Math.hypot(a[0] - e.x, a[2] - e.z) - Math.hypot(b[0] - e.x, b[2] - e.z))[0]
    e.teleportTo(at[0] + 0.5, at[1], at[2] + 0.5)
  })
}

function underGatorStep(level) {
  let plan = underData()
  let players = level.getPlayers().filter(p => !p.isCreative() && !p.isSpectator() && p.y < 62 && p.y > 44)
  Object.keys(underGators).forEach(n => {
    let e = underGators[n]
    let g = plan.gators[n]
    if (!e.isAlive() || e.isRemoved()) return
    let [x0, z0, x1, z1] = g.box
    if (e.x < x0 || e.x > x1 + 1 || e.z < z0 || e.z > z1 + 1) { // as far as it goes
      e.setTarget(null)
      if (underAlone(level, [e.x, e.y, e.z])) e.teleportTo(g.at[0] + 0.5, g.at[1], g.at[2] + 0.5)
      else e.getNavigation().moveTo(g.at[0] + 0.5, g.at[1], g.at[2] + 0.5, 1.2)
      return
    }
    let target = e.getTarget()
    if (target) {
      if (target.distanceToEntity(e) > UNDER_GATOR_LOSES || !target.isAlive()) e.setTarget(null)
      return
    }
    let prey = players.filter(p => p.distanceToEntity(e) < UNDER_GATOR_SEES && Math.abs(p.y - e.y) < 3 && e.hasLineOfSight(p))[0]
    if (prey) e.setTarget(prey)
  })
}

// ---- the folk ----

function underOffers(who, trades) {
  let offers = new $ReeceOffers()
  trades.forEach(t => {
    let goods = t[4] ? Item.of(t[2], t[3], t[4]) : Item.of(t[2], t[3])
    let price = Item.of(t[0], t[1])
    if (goods.isEmpty() || price.isEmpty()) return console.error(`[under] no such thing: ${t[0]} or ${t[2]}`)
    offers.add(new $ReeceOffer(price, goods, 999999, 0, 0))
  })
  who.setOffers(offers)
}

function underFolkRound(level) {
  let now = {}
  global.CREATURES_OF(level, 'minecraft:villager').forEach(e => {
    if (!e.isAlive() || !e.tags.contains('under_folk')) return
    let name = String(e.getName().getString())
    let own = UNDER_FOLK[name] || UNDER_DWELLERS[name]
    if (now[name] || !own) return e.discard()
    now[name] = e
    if (String(underFolk[name] && underFolk[name].uuid) !== String(e.uuid)) { // new, or after a reload
      e.getBrain().setSchedule($UnderSchedule.EMPTY)
      underOffers(e, own.trades)
    }
  })
  underData().folk.concat(Object.keys(UNDER_DWELLERS).map(name => [name, UNDER_DWELLERS[name].posts[0][1]])).forEach(one => {
    let [name, at] = one
    if (now[name] || !underLoaded(level, at)) return
    let own = UNDER_FOLK[name] || UNDER_DWELLERS[name]
    let e = level.createEntity('minecraft:villager')
    e.mergeNbt($UnderParser.parseTag(`{PersistenceRequired:1b,Invulnerable:1b,Xp:1,VillagerData:{profession:"${own.job}",level:1,type:"minecraft:${own.type}"},Tags:["under_folk"]}`))
    e.setPosition(at[0] + 0.5, at[1], at[2] + 0.5)
    e.setCustomName(Text.of(name))
    e.spawn()
    e.getBrain().setSchedule($UnderSchedule.EMPTY)
    underOffers(e, own.trades)
    now[name] = e
    console.info(`[under] ${name} at ${at.join(' ')}`)
  })
  underFolk = now
}

// whether this one may speak now; if so, not again for a good while
function underSpeaks(name) {
  if (underTicks < (underSaid[name] || 0) || underTicks < underHeard) return false
  underSaid[name] = underTicks + UNDER_TALK_REST[0] + Math.floor(Math.random() * (UNDER_TALK_REST[1] - UNDER_TALK_REST[0]))
  underHeard = underTicks + UNDER_TALK_GAP
  return true
}

function underSay(name, list) {
  let who = underFolk[name]
  let words = list[Math.floor(Math.random() * list.length)]
  reeceTalkSay({ who: who, id: String(who.uuid), kind: 'resident', trade: '', name: name }, words, reeceTalkTime(words))
}

function underFolkStep(level) {
  underData().folk.forEach(one => {
    let [name, at, see] = one
    let who = underFolk[name]
    if (!who || !who.isAlive() || who.isRemoved()) return
    let far = Math.hypot(who.x - at[0] - 0.5, who.z - at[2] - 0.5)
    if (far > 0.9 && underAlone(level, [who.x, who.y, who.z])) { who.teleportTo(at[0] + 0.5, at[1], at[2] + 0.5); far = 0 }
    if (far > 6 || Math.abs(who.y - at[1]) > 1.5) who.teleportTo(at[0] + 0.5, at[1], at[2] + 0.5)
    let pace = who.getAttribute('minecraft:generic.movement_speed')
    pace.setBaseValue(far > 0.9 ? 0.5 : 0)
    if (far > 0.9) who.getNavigation().moveTo(at[0] + 0.5, at[1], at[2] + 0.5, 0.5)
    let near = level.getPlayers().filter(p => !p.isSpectator() && p.distanceToEntity(who) < UNDER_TALK_NEAR && who.hasLineOfSight(p))[0]
    if (near) who.getLookControl().setLookAt(near.x, near.eyeY, near.z)
    else if (far <= 0.9) who.getLookControl().setLookAt(see[0] + 0.5, see[1] + 0.5, see[2] + 0.5)
    who.ambientSoundTime = -2000 // heard when they speak, and only then (as in reece_talk.js)
    if (!near || who.isTrading() || !underSpeaks(name)) return
    underSay(name, UNDER_FOLK[name].lines)
  })
}

// an emerald in Hob's hand: a wager that Old Snapper takes the bone
ItemEvents.entityInteracted(event => {
  let { target, player, item, server } = event
  if (!target.tags.contains('under_folk') || String(target.getName().getString()) !== 'Hob') return
  if (player.level.clientSide || String(event.hand) !== 'MAIN_HAND') return
  event.cancel()
  if (String(item.id) !== 'minecraft:emerald' || underWager) return
  underWager = true
  if (!player.creative) item.shrink(1)
  let pit = underData().gators.filter(g => g.pit)[0]
  underSound(server, pit.at, 'naturalist:entity.alligator.ambient', 1, 0.9)
  player.setStatusMessage(Text.gray('The bone goes in...'))
  server.scheduleInTicks(70, () => {
    underWager = false
    let won = Math.random() < UNDER_ODDS
    underSound(server, pit.at, won ? 'minecraft:entity.evoker_fangs.attack' : 'minecraft:entity.generic.splash', 0.8, won ? 0.8 : 0.7)
    if (won && player.isAlive()) player.give(Item.of('minecraft:emerald', 2))
    if (underFolk.Hob && underFolk.Hob.isAlive()) underSay('Hob', won ? UNDER_FOLK.Hob.won : UNDER_FOLK.Hob.lost)
  })
})

ServerEvents.customCommand('under_reece', event => {
  let level = event.server.overworld()
  console.info(`[under] ${underBuilt(level) ? 'built' : 'not built'}; doors open: ${Object.keys(underOpen).join(', ') || 'none'}; rats ${global.CREATURES_OF(level, 'naturalist:rat').filter(e => e.tags.contains('under_rat')).length}`)
  Object.keys(underGators).forEach(n => { let e = underGators[n]; console.info(`[under] gator ${n} at ${e.x.toFixed(1)} ${e.y.toFixed(1)} ${e.z.toFixed(1)}${e.getTarget() ? ', after ' + e.getTarget().getName().getString() : ''}`) })
  Object.keys(underFolk).forEach(name => { let e = underFolk[name]; console.info(`[under] ${name} at ${e.x.toFixed(1)} ${e.y.toFixed(1)} ${e.z.toFixed(1)}, ${e.getOffers().size()} trades`) })
})

ServerEvents.tick(event => {
  underTicks++
  if (underTicks % 10 !== 7) return
  let level = event.server.overworld()
  try {
    if (underTicks % 200 === 47) {
      if (!underBuilt(level)) return
      underData().doors.forEach(door => { if (!underOpen[door.name] && underLoaded(level, door.cells[0]) && door.cells.some(c => ['minecraft:air', 'minecraft:ladder', 'minecraft:water'].includes(String(level.getBlock(c[0], c[1], c[2]).id)))) underShut(level, door) }) // the server stopped while it was open
      underBeastRound(level)
      underFolkRound(level)
      underFolkStep(level)
      underDwellersStep(level)
      underGatorStep(level) // these two also with nobody on, so that all are where they belong when somebody comes
    }
    if (underTicks % 40 === 27) underHatchRound(level)
    if (!level.getPlayers().length) return
    underGatorStep(level)
    underRatStep(level)
    if (underTicks % 20 === 17) {
      underFolkStep(level)
      underDwellersStep(level)
    }
  } catch (e) {
    if (underTicks > underQuiet) {
      console.error(`[under] failed: ${e} (line ${e.lineNumber})`)
      underQuiet = underTicks + 1200
    }
  }
})

// opens a hidden door, to try it without going there: /kubejs custom_command under_knock_crypt, under_knock_well
function underTry(command, name) {
  ServerEvents.customCommand(command, event => underKnock(event.server.overworld(), underData().doors.find(d => d.name === name)))
}

underTry('under_knock_crypt', 'church crypt')
underTry('under_knock_well', 'manor well')
underTry('under_knock_wine', 'wine shop')
underTry('under_knock_alchemist', 'alchemist')
