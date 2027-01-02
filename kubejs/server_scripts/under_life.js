// The town under the town: who lives in the Sink, when they come up, who of Reece goes down, and what goes missing.
// Dylan, 2027-01-01: "I would like the sewers to feel like their own version of the city where low lifes live and i would like there to be some
// intermingling and crime and secrets between above and below reece".
//
// The dwellers are folk like those in under_reece.js (same tag, same talk, same trades), but with a day of their own: UNDER_DWELLERS says where they are
// from which hour on. They walk there if a player can see them, and are simply there if not. Some come up into Reece after dark.
// In the evening two or three of Reece's residents sit in the Drowned Rat, and are home again before they're missed.
// Once a day something small goes missing from one of the residents (never from a player): they complain of it, Pim has it that night, and by morning it
// is on Moll's stall for two emeralds. Whoever brings it back to its owner gets five.
// The tunnels have no lamps ("only soul lanterns and candles, moss, and skylights"), so monsters are kept from coming up there by themselves, out of the
// old works, the crypt and the spiders' cave; what wanders in from a cave, wanders in.
// Eight Blackguards walk the tunnels ("dark guards with black leather armour and eye patches"): guards like the town's, to and fro on the beats in
// sewer.json, after any monster they meet. One that falls is followed by another a day later. Their faces: tools/skins/villagers.py.
//
// `/kubejs custom_command under_life` writes to the server log who is where and what is missing.

const UNDER_CALM_Y = [44, 66]
const UNDER_GUESTS = { from: 13100, to: 14200, until: 17600, seats: [[[3380, 53, -4080], [3380, 53, -4079]], [[3382, 53, -4075], [3382, 53, -4076]], [[3380, 53, -4075], [3380, 53, -4076]], [[3382, 53, -4080], [3382, 53, -4079]]] }
const UNDER_THEFT = { at: 18500, price: 2, reward: 5, things: [['minecraft:clock', 'pocket clock'], ['minecraft:spyglass', 'spyglass'], ['supplementaries:goblet', 'goblet'], ['minecraft:compass', 'compass'], ['immersive_melodies:flute', 'flute'], ['supplementaries:hourglass', 'hourglass'], ['minecraft:shears', 'good shears']] }

// posts: [from this hour on, where, what they look at, 'above' if that is up in Reece (then a free spot near there)]
const UNDER_DWELLERS = {
  Nan: { // picks rags
    job: 'minecraft:shepherd', type: 'swamp',
    posts: [[0, [3560, 53, -4176], [3560, 54, -4172]], [11000, [3580, 53, -4182], [3581, 53, -4180]], [14500, [3564, 53, -4182], [3566, 54, -4181]], [21500, [3387, 67, -4157], [3387, 68, -4150], 'above'], [23300, [3560, 53, -4176], [3560, 54, -4172]]],
    trades: [['minecraft:white_wool', 12, 'minecraft:emerald', 1], ['minecraft:leather', 6, 'minecraft:emerald', 1], ['minecraft:emerald', 1, 'minecraft:string', 8], ['minecraft:emerald', 1, 'minecraft:brown_wool', 6], ['minecraft:emerald', 2, 'supplementaries:sack', 1]],
    lines: ['Rags, buttons, one good boot. Who\'s for it?', 'What Reece throws out, the Sink puts on.', 'This was a curtain at the castle. Now \'tis my Sunday best.', 'Two boots from two gutters, and they near enough match.', 'Lift the gallery board if you hear the grates rattle. That\'s rain coming.'],
    above: ['Only looking, friend. Folk leave such fine things by the road.', 'You don\'t want that? Nor does the street. Mine, then.', 'I\'ll be gone ere the lamps go out.'],
  },
  Cobb: { // cooks for whoever's hungry
    job: 'minecraft:butcher', type: 'taiga',
    posts: [[0, [3554, 53, -4182], [3554, 54, -4183]], [5500, [3581, 53, -4181], [3581, 54, -4180]], [8000, [3554, 53, -4182], [3554, 54, -4183]], [11500, [3581, 53, -4181], [3581, 54, -4180]], [15500, [3554, 53, -4182], [3554, 54, -4183]]],
    trades: [['minecraft:emerald', 1, 'minecraft:mushroom_stew', 2], ['minecraft:emerald', 1, 'minecraft:baked_potato', 8], ['minecraft:emerald', 1, 'farmersdelight:bone_broth', 2], ['minecraft:potato', 20, 'minecraft:emerald', 1], ['minecraft:brown_mushroom', 12, 'minecraft:emerald', 1]],
    lines: ['Nobody starves in the Sink. They may wish they had, but they don\'t.', 'What\'s in it? Supper\'s in it.', 'Bowl\'s free if you\'ve naught. You don\'t look like you\'ve naught.', 'Stir from the bottom. No, don\'t look at the bottom.', 'The inn up there sends down what\'s left o\' the roast. We never say so. Nor do they.'],
  },
  Wat: { // catches rats
    job: 'minecraft:fletcher', type: 'swamp',
    posts: [[0, [3531, 53, -4200], [3531, 53, -4196]], [6000, [3575, 53, -4182], [3574, 53, -4183]], [12000, [3601, 53, -4180], [3601, 53, -4176]], [17000, [3575, 53, -4182], [3574, 53, -4183]]],
    trades: [['minecraft:emerald', 1, 'minecraft:arrow', 16], ['minecraft:emerald', 1, 'minecraft:cobweb', 2], ['minecraft:emerald', 2, 'minecraft:crossbow', 1], ['minecraft:rabbit_hide', 6, 'minecraft:emerald', 1]],
    lines: ['Shh. I\'d nearly got him.', 'The Guild pays by the tail. They ne\'er ask whose rats.', 'They run up the walls now. Didn\'t use to. I don\'t like it.', 'That big one\'s called Alderman. I let him be. We\'ve an understanding.', 'Don\'t go by the east drain. The floor stops, and the lane doesn\'t tell you.'],
  },
  Sib: { // reads the bones
    job: 'minecraft:cleric', type: 'taiga',
    posts: [[0, [3572, 53, -4160], [3571, 54, -4162]], [12600, [3409, 63, -4103], [3409, 64, -4106], 'above'], [15500, [3572, 53, -4160], [3571, 54, -4162]]],
    trades: [['minecraft:emerald', 1, 'minecraft:candle', 4], ['minecraft:emerald', 3, 'minecraft:ender_eye', 1], ['minecraft:emerald', 1, 'minecraft:glow_berries', 4], ['minecraft:amethyst_shard', 8, 'minecraft:emerald', 1]],
    lines: ['I see water. ...Well, we\'re in a sewer. Give me a moment.', 'You\'ll lose something small and find something you didn\'t want.', 'The bones say two emeralds. The bones always say two emeralds.', 'Half the fine folk o\' Reece have sat on that chair, hoods up. I know them all by their shoes.', 'Ask me aught but the day. I shan\'t tell anyone their day.'],
    above: ['A word of what\'s to come, traveller? It costs less after dark.', 'You\'ve a look o\' deep water about you.', 'That statue knows more than it lets on.'],
  },
  Nape: { // lends, and remembers
    job: 'minecraft:librarian', type: 'snow',
    posts: [[0, [3561, 53, -4159], [3561, 54, -4162]], [13000, [3468, 65, -4117], [3471, 66, -4118], 'above'], [17000, [3561, 53, -4159], [3561, 54, -4162]]],
    trades: [['minecraft:gold_nugget', 24, 'minecraft:emerald', 1], ['minecraft:clock', 1, 'minecraft:emerald', 2], ['minecraft:spyglass', 1, 'minecraft:emerald', 1], ['minecraft:emerald', 6, 'minecraft:diamond', 1], ['minecraft:emerald', 2, 'minecraft:golden_apple', 1]],
    lines: ['I don\'t threaten. I write things down.', '\'Tis all in the book. Read it, by all means. I like it to be read.', 'Good people borrow from me. Bad ones only steal, and there\'s no profit in it.', 'I had a counting house in Reece once. Same trade. Worse company.', 'Leave something, take something. Mostly leave something.'],
    above: ['A quiet drink, no more. And one or two small reminders.', 'They\'ve all gone very fond of the wall since I sat down.', 'I ne\'er collect at table. I only let them see me.'],
  },
  Pim: { // light fingers
    job: 'minecraft:nitwit', type: 'plains', trades: [],
    posts: [[0, [3576, 53, -4167], [3576, 54, -4171]], [2500, [3377, 67, -4127], [3374, 68, -4129], 'above'], [8000, [3579, 53, -4176], [3574, 54, -4171]], [14000, [3611, 53, -4178], [3612, 54, -4180]], [18500, [3581, 53, -4183], [3581, 54, -4180]]],
    lines: ['Is this yours? ...Would you swear to it?', 'I ne\'er take from them as would miss it. Well. Not much.', 'Hands in your pockets, friend. Or mine shall be.', 'The trick\'s to be sorry before they turn about.', 'Moll gives me half. Moll says \'tis half.'],
    above: ['Lovely crowd today. Lovely deep pockets.', 'Me? I\'m only looking at the water.', 'Watchman. Walk slow. Whistle.'],
    loot: ['Look what fell into my hand: a {thing}! Out of {owner}\'s, more or less.', '{owner} ought to shut that window. I\'ve a {thing} says so.'],
  },
  Jem: { // runs to the lake
    job: 'minecraft:fisherman', type: 'swamp',
    posts: [[0, [3581, 53, -4168], [3581, 53, -4171]], [14500, [3407, 64, -4056], [3407, 64, -4050], 'above'], [20000, [3581, 53, -4168], [3581, 53, -4171]]],
    trades: [['minecraft:emerald', 1, 'minecraft:cooked_cod', 6], ['minecraft:emerald', 1, 'minecraft:kelp', 12], ['minecraft:emerald', 2, 'minecraft:lily_pad', 6], ['minecraft:ink_sac', 8, 'minecraft:emerald', 1]],
    lines: ['Canal\'s low. Lake must be sulking.', 'From here to the lake, and nobody the wiser. Twice, on a good night.', 'Keep to the walk by the old cistern. It isn\'t empty.', 'Tibb has the landing. I have the legs.', 'You can tell what Reece had for supper by what floats past.'],
    above: ['Just minding a rope for a friend.', 'There\'s a light out there. Don\'t look at it.', 'Nothing in the boat. See? Nothing. Don\'t lift that.'],
  },
  Brack: { // stands at the way in
    job: 'minecraft:armorer', type: 'savanna', trades: [],
    posts: [[0, [3553, 53, -4174], [3549, 54, -4172]], [12000, [3583, 53, -4174], [3587, 54, -4172]], [18000, [3553, 53, -4174], [3549, 54, -4172]]],
    lines: ['You\'re new. Be new quietly.', 'No blades out in the Sink. No questions, neither.', 'I was of the watch, once. The pay\'s better down here. So\'s the talk.', 'Anyone asks, you came for the soup.', 'Trouble goes in the canal. That\'s all the law there is.'],
  },
  Magpie: { // keeps what's pretty
    job: 'minecraft:cartographer', type: 'snow',
    posts: [[0, [3611, 53, -4182], [3612, 54, -4179]]],
    trades: [['minecraft:gold_ingot', 4, 'minecraft:emerald', 2], ['minecraft:amethyst_shard', 10, 'minecraft:emerald', 2], ['minecraft:emerald', 8, 'minecraft:golden_carrot', 12], ['minecraft:emerald', 12, 'minecraft:diamond', 2], ['minecraft:emerald', 5, 'minecraft:experience_bottle', 4]],
    lines: ['So. You found the stone. Sit, or go, but shut it behind you.', 'One thing a day. No more. A town that\'s robbed politely ne\'er wakes up.', 'We don\'t take bread, nor tools, nor anything a child holds. There are rules.', 'I know who you are. I know where you sleep. \'Tis a compliment.', 'Every window in Reece has a loose catch. I had them made so.'],
  },
}

// said above about below, and below about above
global.REECE_LINES.neighbours.push(
  'Did you hear it last night? Under the street? / I heard naught. And I\'d say the same again, if I were you.',
  'My {thing} is gone from the sill. / Again? Shut your window, {b}. / \'Twas shut.'.replace('{thing}', 'best spoon'),
  'There\'s a light beneath the grates, after dark. Blue, it is. / Then don\'t look down, {b}.',
  'You\'ve mud on your boots, {b}. / It rained. / It hasn\'t rained in days.',
  'Somebody sold me a fine clock, and cheap. / Where? / ...At a stall. / Which stall? / I don\'t recall, {b}.',
  'They say a whole street of folk live down there. / Who says? / Nobody who\'d tell you how they know.')
global.REECE_LINES.guards.push(
  'Something\'s moving under the grate. / Rats. / Rats don\'t cough.',
  'Did you look into that matter of the drains? / Aye. I looked. / And? / And they gave me soup.',
  'Another window, another thing gone. / One a day. Ne\'er two. / \'Tis almost courteous.')

// of hidden doors, and the chiseled stones that open them: never quite said, and never where
// Dylan, 2027-01-01: "i want characters to be able to allude to the hidden passages and chiseled stone blocks"
global.REECE_LINES.neighbours.push(
  'There\'s a carved stone in the old wall, all by itself. / So? / So who carves one stone and leaves the rest plain?',
  'My grandfather laid stone in this town. / Fine work it is. / He used to say, a mason ne\'er carves a stone for naught.',
  'I leaned on a wall last night, and it grumbled at me. / Had you been at the cider? / A little. But the wall had had none.',
  'Whoever reads all those books? / Some aren\'t for reading, I\'m told. / What else would one do with a book? / Lean on it, {a}.',
  'I saw somebody go into the cellar at dusk. / And? / And nobody came out. I waited until the lamps burned low.',
  'This town has more doors than it has doorways. / You speak in riddles, {a}. / I only count them, {b}.',
  'The hay in there never gets any lower. / Then nobody\'s feeding from it. / So why are there boots about it every morning?',
  'One board on the old well isn\'t like the others. / Somebody mended it, I dare say. / A dry well, {b}? Whatever for?',
  'Can you hear that? Like a millstone, but under the floor. / I hear nothing. / It has stopped now. It always stops.',
  'I dropped a coin in the well and saw a pattern at the bottom. / The moon, surely. / At noon?',
  'They say the old folk could walk from the church to the lake in the rain, and come out dry. / How? / They only ever smiled, and patted the wall.')
global.REECE_LINES.guards.push(
  'I chased a thief into a blind alley last night. / So you have them! / I have a blind alley.',
  'The captain wants a list of every carved stone in town. / What for? / I asked. I\'m to stop asking.',
  'If a wall gives way beneath your hand, what does the book say? / It says to call for help. / And what do you say? / I say I ne\'er touched it.')
global.REECE_LINES.children.push(
  'I know a stone that\'s a button! / Stones aren\'t buttons. / This one has a pattern on it. And it is so!',
  'Let\'s press every stone in the wall! / All of them? / Only the pretty ones. The plain ones don\'t do anything.',
  'I found a secret door! / Where? / If I tell, \'tisn\'t secret. / Then give me a hint! / It looks just like a wall.')
global.REECE_LINES.child.push(
  'Why is that one stone fancy? / Some mason was proud of it, little one. / I pushed it and the wall growled. / ...Come away from there.')
global.REECE_LINES.beggars.push(
  'Where did you sleep, in all that rain? / Behind a wall. / In front of it, you mean. / I know what I said, friend.')
global.REECE_LINES.greetings.resident.push(
  'You\'ve keen eyes, {player}. Have you ne\'er wondered at the carved stones?', 'If a wall looks back at you, {player}, give it a push.', 'Not every way in this town has a lamp over it, {player}.')
global.REECE_LINES.greetings.guard.push('If you see a carved stone where none should be, {player}, you saw nothing.')
global.REECE_LINES.greetings.child.push('{player}! Do you know about the stone that\'s a button?')
global.REECE_LINES.mutters.resident.push('Now who would carve a stone down there?', 'I could swear that wall was open yesterday.', 'There\'s a draught from behind that shelf again.')
global.REECE_LINES.mutters.guard.push('That wall again. I could swear it moved.')
global.REECE_LINES.mutters.beggar.push('Plain stone, plain stone, carved stone. Aye. Still there.')
global.REECE_LINES.mutters.courier.push('There\'s a shorter way. But I gave my word.')
Object.entries({
  Nan: ['Hay\'s a fine thing. Hides a needle. Hides a good deal more than that.'],
  Sib: ['I see a stone with a pattern in it. I see you walking past it. Twice.'],
  Pim: ['They bar the door and the window, bless them. They ne\'er think o\' the bookcase.'],
  Jem: ['Some ways down have no lid at all. For the rest, you have to ask the wall.'],
  Brack: ['Shut it behind you. A wall that stands open is only a hole.'],
}).forEach(([name, more]) => { UNDER_DWELLERS[name].lines = UNDER_DWELLERS[name].lines.concat(more) })

const UNDER_GUEST_LINES = ['You haven\'t seen me here.', 'I came in for the quiet. The inn is so... bright.', 'Nobody asks after your day down here. \'Tis a rest.', 'If anyone asks, I\'m abed.', 'The ale is dreadful. I come every week.', 'One game. I told them at home, one game.', 'That one by the bar? Lovely manners. Don\'t lend them anything.']
const UNDER_MISSING_LINES = ['Has anyone seen my {thing}? \'Twas on the sill last night.', 'My {thing}! Gone! And the door still barred!', 'I\'d pay good emeralds to have my {thing} back.', 'First the spoons at the neighbours\', now my {thing}.', 'They say what goes missing here turns up below. I\'d not know where to look.']
const UNDER_BACK_LINES = ['My {thing}! Where ever did you... Nay. I shan\'t ask. Here, and my thanks.', 'You found it! Bless you, friend. Take this, I\'ll not hear a no.']

const UNDER_GUARD_LINES = ['Move along. And quietly.', 'We\'ve the same law as above. We only keep less of it.', 'One eye\'s enough. There\'s but half as much to see.', 'You saw me. I didn\'t see you. That\'s how it goes, down here.', 'The watch has the streets. We\'ve what\'s under \'em.', 'Mind the water by the east road. It has teeth.', 'Who sent you? ...Nobody? Good answer.', 'Keep off the old works. We don\'t patrol there. Ask why.', 'Lose your way, follow the orange boards. Lose your purse, don\'t come to me.', 'Quiet night. I don\'t trust \'em.']
const UNDER_GUARD_GEAR = '{PersistenceRequired:1b,Tags:["under_guard"],HandItems:[{id:"minecraft:iron_sword",Count:1b},{id:"minecraft:soul_lantern",Count:1b}],ArmorItems:[' +
  ['boots', 'leggings', 'chestplate'].map(p => `{id:"minecraft:leather_${p}",Count:1b,tag:{display:{color:1381653}}}`).join(',') + ',{}]}'

let underWatch = {} // name: { who, stop, step, still, x, z }
let underFell = {} // name: tick from which another may come
let underCalm = null
let underGuests = {} // id: { who, seat, from }
let underGuestDay = -1
let underSpots = {} // dweller and hour: the free spot up there
let underMoved = {} // dweller: since when they should be elsewhere
let underMissSaid = 0
let underLost = null // { day, owner, thing, name, sold }

function underAny(list) {
  return list[Math.floor(Math.random() * list.length)]
}

// ---- where they are at this hour ----

function underPost(level, name) { // [at, see, above]
  let posts = UNDER_DWELLERS[name].posts
  let hour = level.getDayTime() % 24000
  let post = posts.filter(p => hour >= p[0]).pop()
  if (!post[3]) return [post[1], post[2], false]
  let key = name + post[0]
  if (!underSpots[key] && underLoaded(level, post[1])) {
    let [x, y, z] = post[1]
    for (let r = 0; r < 5 && !underSpots[key]; r++) {
      for (let dx = -r; dx <= r && !underSpots[key]; dx++) for (let dz = -r; dz <= r && !underSpots[key]; dz++) {
        if (Math.max(Math.abs(dx), Math.abs(dz)) === r) underSpots[key] = global.REECE_OPEN_SPOT(level, x + dx, y, z + dz)
      }
    }
  }
  return underSpots[key] ? [underSpots[key], post[2], true] : [posts[0][1], posts[0][2], false]
}

// Returns false while they are on their way.
function underGetThere(level, name, who, at) {
  let far = Math.hypot(who.x - at[0] - 0.5, who.z - at[2] - 0.5)
  let pace = who.getAttribute('minecraft:generic.movement_speed')
  if (far < 0.9 && Math.abs(who.y - at[1]) < 1.5) {
    delete underMoved[name]
    pace.setBaseValue(0)
    return true
  }
  let since = underMoved[name] || (underMoved[name] = underTicks)
  let seen = spot => level.getPlayers().some(p => !p.isSpectator() && Math.hypot(p.x - spot[0], p.y - spot[1], p.z - spot[2]) < UNDER_UNSEEN)
  if (!seen([who.x, who.y, who.z]) && !seen(at) || underTicks - since > 1800 && !level.getPlayers().some(p => who.hasLineOfSight(p))) {
    who.getNavigation().stop()
    who.teleportTo(at[0] + 0.5, at[1], at[2] + 0.5)
    return false
  }
  pace.setBaseValue(0.5)
  who.getNavigation().moveTo(at[0] + 0.5, at[1], at[2] + 0.5, 0.5)
  return false
}

// For under_reece.js, once a second.
function underDwellersStep(level) {
  Object.keys(UNDER_DWELLERS).forEach(name => {
    let who = underFolk[name]
    if (!who || !who.isAlive() || who.isRemoved()) return
    let own = UNDER_DWELLERS[name]
    let post = underPost(level, name)
    let there = who.isTrading() || underGetThere(level, name, who, post[0])
    let near = level.getPlayers().filter(p => !p.isSpectator() && p.distanceToEntity(who) < UNDER_TALK_NEAR && who.hasLineOfSight(p))[0]
    if (near) who.getLookControl().setLookAt(near.x, near.eyeY, near.z)
    else if (there) who.getLookControl().setLookAt(post[1][0] + 0.5, post[1][1] + 0.5, post[1][2] + 0.5)
    if (!near || who.isTrading() || underTicks < (underSaid[name] || 0)) return
    underSaid[name] = underTicks + UNDER_TALK_REST[0] + Math.floor(Math.random() * (UNDER_TALK_REST[1] - UNDER_TALK_REST[0]))
    let lines = who.y > 60 && own.above ? own.above : own.lines
    if (own.loot && underLost && underLost.day === underDay(level) && Math.random() < 0.6) lines = own.loot.map(underFill)
    underSay(name, lines)
  })
}

// ---- of Reece, down for the evening ----

function underDay(level) {
  return Math.floor(level.getDayTime() / 24000)
}

function underPlayerBy(level, at, far) {
  return level.getPlayers().some(p => !p.isSpectator() && Math.hypot(p.x - at[0], p.y - at[1], p.z - at[2]) < far)
}

function underGuestHome(server, who) { // to their own door; from there on the town's ways hold again
  let bed = reeceDaysHome(server, who)
  let spot = reeceStandingSpot(server.overworld(), [Math.floor(bed[0]), Math.floor(bed[1]), Math.floor(bed[2])])
  if (underPlayerBy(server.overworld(), spot, 12)) return false
  global.REECE_STAND(String(who.uuid))
  who.teleportTo(spot[0], spot[1], spot[2])
  return true
}

function underGuestRound(server, level, hour) {
  let day = underDay(level)
  if (hour >= UNDER_GUESTS.from && hour < UNDER_GUESTS.to && underGuestDay !== day) {
    underGuestDay = day
    let free = global.REECE_DAYS_IDLE().filter(who => !global.REECE_KEEPER(who) && who.y > 58)
    let most = 2 + Math.floor(Math.random() * 2)
    UNDER_GUESTS.seats.slice().sort(() => Math.random() - 0.5).slice(0, most).forEach(seat => {
      let who = free.length ? free.splice(Math.floor(Math.random() * free.length), 1)[0] : null
      if (!who) return
      underGuests[String(who.uuid)] = { who: who, seat: seat, there: false, said: 0, since: underTicks }
      global.REECE_DAYS_TRIP(who, { run: 'UNDER_GUEST_STEP', doing: 'the Drowned Rat', step: 'company', since: global.REECE_DAYS_NOW(), at: [Math.floor(who.x), Math.floor(who.y), Math.floor(who.z)] })
    })
  }
  // anybody left down there, as after a reload
  reeceDaysPeople.residents.forEach(who => {
    if (!who.isAlive() || underGuests[String(who.uuid)] || who.y > 57 || who.y < 50 || who.x < 3370 || who.x > 3398 || who.z < -4086 || who.z > -4070) return
    if (!underPlayerBy(level, [who.x, who.y, who.z], 20) && underGuestHome(server, who)) console.info(`[under] ${who.getName().getString()} sent home`)
  })
}

// For reece_days.js, every two seconds; false when they are done.
global.UNDER_GUEST_STEP = (server, who, trip, hour) => {
  let level = server.overworld()
  let id = String(who.uuid)
  let g = underGuests[id]
  if (!g) return false
  let here = [who.x, who.y, who.z]
  if (!g.there) {
    who.getNavigation().stop()
    if (underTicks - g.since > 2400) { // somebody kept looking
      delete underGuests[id]
      return false
    }
    if (underPlayerBy(level, here, 20) || underPlayerBy(level, g.seat[1], 14)) return true
    who.teleportTo(g.seat[1][0] + 0.5, g.seat[1][1], g.seat[1][2] + 0.5)
    global.REECE_SIT(who, g.seat[0], g.seat[1])
    g.there = true
    return true
  }
  if (hour >= UNDER_GUESTS.until || hour < UNDER_GUESTS.from) {
    if (underPlayerBy(level, here, 16) && hour >= UNDER_GUESTS.until && hour < 21000) return true // nobody leaves while they're watched
    if (!underGuestHome(server, who) && hour < 21500 && hour >= UNDER_GUESTS.until) return true
    global.REECE_STAND(id)
    delete underGuests[id]
    return false
  }
  if (underTicks > g.said && underPlayerBy(level, here, 7)) {
    g.said = underTicks + 700 + Math.floor(Math.random() * 800)
    global.REECE_TELL(who, underAny(UNDER_GUEST_LINES))
  }
  return true
}

function underGuestHold() { // every tick: or they get up and look for their beds
  Object.keys(underGuests).forEach(id => {
    let g = underGuests[id]
    if (!g.who.isAlive() || g.who.isRemoved()) return delete underGuests[id]
    if (!g.there) return
    g.who.getNavigation().stop()
    g.who.getBrain().eraseMemory($ReeceMemory.WALK_TARGET)
  })
}

// ---- what goes missing ----

function underFill(words) {
  return words.replace('{thing}', underLost.name).replace('{owner}', underLost.owner)
}

function underTheftRead(server) {
  let text = String(server.persistentData.getString('underTheft') || '')
  underLost = text ? JSON.parse(text) : null
}

function underTheftWrite(server) {
  server.persistentData.putString('underTheft', JSON.stringify(underLost))
}

function underLoot() {
  let title = JSON.stringify({ text: `${underLost.owner}'s ${underLost.name}`, italic: false, color: 'gold' }).replace(/'/g, "\\'")
  let note = JSON.stringify({ text: 'Somebody above is missing this.', italic: true, color: 'gray' })
  return `{reece_lost:"${underLost.owner}",display:{Name:'${title}',Lore:['${note}']}}`
}

// Moll's goods; by day with what was taken the night before
function underMollOffers(level) {
  let moll = underFolk.Moll
  if (!moll || !moll.isAlive() || moll.isTrading()) return
  let has = null
  moll.getOffers().forEach(o => { let tag = o.getResult().nbt; if (tag && tag.contains('reece_lost')) has = o })
  if (has && has.isOutOfStock() && underLost && !underLost.sold) {
    underLost.sold = true
    underTheftWrite(level.server)
  }
  let due = underLost && !underLost.sold && underLost.day < underDay(level)
  if (due === (has != null)) return
  underOffers(moll, UNDER_FOLK.Moll.trades)
  if (due) moll.getOffers().add(new $ReeceOffer(Item.of('minecraft:emerald', UNDER_THEFT.price), Item.of(underLost.thing, 1, underLoot()), 1, 0, 0))
}

function underTheftRound(server, level, hour) {
  let day = underDay(level)
  if (hour >= UNDER_THEFT.at && (!underLost || underLost.day !== day)) {
    let folk = reeceDaysPeople.residents.filter(who => who.isAlive() && !who.isBaby())
    let things = UNDER_THEFT.things.filter(t => Item.exists(t[0]))
    if (folk.length) {
      let thing = underAny(things)
      underLost = { day: day, owner: String(underAny(folk).getName().getString()).split(' ')[0], thing: thing[0], name: thing[1], sold: false, back: false }
      underTheftWrite(server)
      console.info(`[under] ${underLost.owner}'s ${underLost.name} is gone`)
    }
  }
  underMollOffers(level)
  if (!underLost || underLost.back || underTicks < underMissSaid) return
  let owner = reeceDaysPeople.residents.filter(who => who.isAlive() && String(who.getName().getString()).split(' ')[0] === underLost.owner)[0]
  if (!owner || owner.isSleeping() || !underPlayerBy(level, [owner.x, owner.y, owner.z], 9)) return
  underMissSaid = underTicks + 1800
  global.REECE_TELL(owner, underFill(underAny(UNDER_MISSING_LINES)))
}

ItemEvents.entityInteracted(event => { // it comes home
  let { target, player, item, server } = event
  if (player.level.clientSide || String(event.hand) !== 'MAIN_HAND' || !item.nbt || !item.nbt.contains('reece_lost')) return
  if (!target.tags.contains('reece_resident') || String(target.getName().getString()).split(' ')[0] !== String(item.nbt.getString('reece_lost'))) return
  event.cancel()
  let owner = String(item.nbt.getString('reece_lost'))
  let name = String(item.getHoverName().getString()).split('\'s ').pop()
  item.shrink(1)
  player.give(Item.of('minecraft:emerald', UNDER_THEFT.reward))
  underSound(server, [target.x, target.y, target.z], 'minecraft:entity.villager.celebrate', 0.8, 1)
  server.runCommandSilent(`particle minecraft:heart ${target.x} ${target.y + 2} ${target.z} 0.3 0.2 0.3 0 4`)
  global.REECE_TELL(target, underAny(UNDER_BACK_LINES).replace('{thing}', name))
  if (underLost && underLost.owner === owner) { underLost.back = true; underLost.sold = true; underTheftWrite(server) }
})

// ---- dark, and nothing in it ----

EntityEvents.checkSpawn(event => {
  let y = event.y
  if (y < UNDER_CALM_Y[0] || y > UNDER_CALM_Y[1] || String(event.type) !== 'NATURAL') return
  if (!underCalm) {
    underCalm = {}
    underData().calm.forEach(c => { underCalm[c[0] + ' ' + c[1]] = true })
  }
  if (!underCalm[Math.floor(event.x / 8) + ' ' + Math.floor(event.z / 8)]) return
  if (String(event.level.dimension) === 'minecraft:overworld' && event.entity.isMonster()) event.cancel()
})

// ---- the Blackguards ----

function underGuardRound(level) {
  let there = {}
  global.CREATURES_OF(level, 'guardvillagers:guard').forEach(e => {
    if (!e.isAlive() || !e.tags.contains('under_guard')) return
    let name = String(e.getName().getString()).split(' ').pop()
    if (there[name]) return e.discard()
    there[name] = e
  })
  underData().patrols.forEach(p => {
    let [name, beat] = p
    let w = underWatch[name]
    if (w && !there[name] && !w.who.isAlive()) underFell[name] = underTicks + 24000
    if (there[name]) {
      if (!w || String(w.who.uuid) !== String(there[name].uuid)) underWatch[name] = { who: there[name], stop: 0, step: 1, still: 0, x: 0, z: 0 }
      return
    }
    delete underWatch[name]
    if (underTicks < (underFell[name] || 0) || !underLoaded(level, beat[0]) || !underAlone(level, beat[0])) return
    let e = level.createEntity('guardvillagers:guard')
    e.setPosition(beat[0][0] + 0.5, beat[0][1], beat[0][2] + 0.5)
    e.mergeNbt($UnderParser.parseTag(UNDER_GUARD_GEAR))
    e.setCustomName(Text.of('Blackguard ' + name))
    e.setHealth(e.getMaxHealth())
    e.spawn()
    underWatch[name] = { who: e, stop: 0, step: 1, still: 0, x: 0, z: 0 }
    console.info(`[under] Blackguard ${name} at ${beat[0].join(' ')}`)
  })
}

function underGuardWay(w, name) { // how far from it, and whether a way leads there
  let to = underData().patrols.filter(p => p[0] === name)[0][1][w.stop]
  let way = w.who.getNavigation().getPath()
  return `${Math.hypot(w.who.x - to[0], w.who.z - to[2]).toFixed(0)} off, ${way ? way.canReach() ? 'a way' : 'half a way' : 'no way'}${w.who.getNavigation().isDone() ? ', standing' : ''}`
}

function underGuardStep(level) { // every second: on to the next stop, and back again from the last
  underData().patrols.forEach(p => {
    let [name, beat] = p
    let w = underWatch[name]
    if (!w || !w.who.isAlive() || w.who.isRemoved()) return
    let e = w.who
    let near = level.getPlayers().filter(q => !q.isSpectator() && q.distanceToEntity(e) < UNDER_TALK_NEAR && e.hasLineOfSight(q))[0]
    if (near && underTicks >= (underSaid['guard ' + name] || 0)) {
      underSaid['guard ' + name] = underTicks + 900 + Math.floor(Math.random() * 900)
      let words = underAny(UNDER_GUARD_LINES)
      reeceTalkSay({ who: e, id: String(e.uuid), kind: 'guard', trade: '', name: name }, words, reeceTalkTime(words))
    }
    if (e.getTarget()) return
    let to = beat[w.stop]
    if (Math.hypot(e.x - to[0] - 0.5, e.z - to[2] - 0.5) < 1.8 && Math.abs(e.y - to[1]) < 1.5) {
      if (w.stop + w.step < 0 || w.stop + w.step >= beat.length) w.step = -w.step
      w.stop += w.step
      to = beat[w.stop]
    }
    if (w.who.getAttributeValue('minecraft:generic.follow_range') < 48) e.getAttribute('minecraft:generic.follow_range').setBaseValue(48) // or the way ends after 20 blocks
    w.still = Math.abs(e.x - w.x) + Math.abs(e.z - w.z) < 0.5 ? w.still + 1 : 0
    w.x = e.x
    w.z = e.z
    if (w.still > 20 && underAlone(level, [e.x, e.y, e.z]) && underAlone(level, to)) {
      w.still = 0
      return e.teleportTo(to[0] + 0.5, to[1], to[2] + 0.5)
    }
    e.setPatrolPos(new BlockPos(to[0], to[1], to[2]))
    e.setPatrolling(true)
    // their own goals (strolling, looking about) take the lead now and then: the way is asked for anew unless it already leads there
    let way = e.getNavigation().getPath()
    let end = way && !e.getNavigation().isDone() ? way.getTarget() : null
    if (!end || Math.abs(end.x - to[0]) + Math.abs(end.z - to[2]) > 1 || w.still > 3) e.getNavigation().moveTo(to[0] + 0.5, to[1], to[2] + 0.5, 0.55)
  })
}

ServerEvents.customCommand('under_life', event => {
  let level = event.server.overworld()
  Object.keys(underWatch).forEach(name => { let w = underWatch[name]; console.info(`[under] Blackguard ${name} at ${w.who.x.toFixed(1)} ${w.who.y.toFixed(1)} ${w.who.z.toFixed(1)}, stop ${w.stop} (${underGuardWay(w, name)}), still ${w.still}${w.who.getTarget() ? ', after ' + w.who.getTarget().getName().getString() : ''}`) })
  Object.keys(UNDER_DWELLERS).forEach(name => { let e = underFolk[name]; console.info(`[under] ${name}: ${e ? `at ${e.x.toFixed(1)} ${e.y.toFixed(1)} ${e.z.toFixed(1)}, ${e.getOffers().size()} trades` : 'not there'}, should be at ${underPost(level, name)[0].join(' ')}`) })
  Object.keys(UNDER_DWELLERS).forEach(name => UNDER_DWELLERS[name].posts.forEach(p => { if (!p[3] && !global.REECE_OPEN_SPOT(level, p[1][0], p[1][1], p[1][2])) console.info(`[under] ${name} can't stand at ${p[1].join(' ')}: ${level.getBlock(p[1][0], p[1][1], p[1][2]).id}`) }))
  console.info(`[under] down for the evening: ${Object.keys(underGuests).map(id => underGuests[id].who.getName().getString() + (underGuests[id].there ? '' : ' (not yet)')).join(', ') || 'nobody'}; missing: ${JSON.stringify(underLost)}`)
})

let underLifeQuiet = 0
ServerEvents.tick(event => {
  underGuestHold()
  if (underTicks % 20 !== 3) return
  let server = event.server
  let level = server.overworld()
  try {
    underGuardStep(level)
    if (underTicks % 100 !== 63 || !underBuilt(level)) return
    underGuardRound(level)
    if (!underLost) underTheftRead(server)
    let hour = level.getDayTime() % 24000
    underGuestRound(server, level, hour)
    underTheftRound(server, level, hour)
  } catch (e) {
    if (underTicks < underLifeQuiet) return
    console.error(`[under] life failed: ${e} (line ${e.lineNumber})`)
    underLifeQuiet = underTicks + 1200
  }
})
