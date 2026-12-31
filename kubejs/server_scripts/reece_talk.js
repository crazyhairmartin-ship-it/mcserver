// People in Reece talk: what they say floats over their head for a moment.
//
// Two who meet stop, turn to each other and take turns; a customer talks to whoever minds the stall; the teacher and the
// class have a lesson; people greet a player who comes close, and say something to themselves now and then at work.
// Only where a player is near enough to read it. Quest characters (fq_npc.*) never take part.
// Dylan, 2026-12-31: "can we add dialog between the villagers and overhead text for them?"
//
// The text is a text_display (tag reece_speech) riding whoever speaks. {a} and {b} are the first and second speaker's names,
// {player} the player's. Lines are plain and kind: no jokes, nothing about quests.

const REECE_TALK_NEAR = 24 // a player this close, or nobody talks
const REECE_TALK_REACH = 4 // how close two have to be to start
const REECE_TALKS = 4 // conversations at a time
const REECE_TALK_CHANCE = 0.25 // per pair that could, per second
const REECE_TALK_REST = [1200, 3000] // ticks before the same person starts another
const REECE_MUTTER_CHANCE = 0.008 // per person, per second
const REECE_GREET_REACH = 4.5
const REECE_GREET_REST = 6000 // the same person to the same player
const REECE_GREET_GAP = 300 // between any two greetings to one player

const REECE_CHATS = {
  neighbours: [
    ['Good to see you, {b}.', 'And you, {a}. How are things at home?', 'Quiet, for once. I am enjoying it.'],
    ['Have you been to the market yet?', 'I am on my way. What looks good?', 'The bread is still warm. Go there first.', 'Then I will hurry.'],
    ['The carters were up before me today.', 'They always are. I hear the wheels from my bed.'],
    ['Did you hear the miners? They are deeper than ever.', 'As long as the lift holds, I am happy for them.', 'It holds. I asked.'],
    ['I left a loaf on your step this morning.', 'So that was you! Thank you, {a}.', 'You would do the same.'],
    ['My roof wants mending before the next storm.', 'Ask at the timber stall. They know good wood.', 'I will. Thank you.'],
    ['The trees are growing well this year.', 'The foresters plant more than they cut.', 'It shows.'],
    ['How is your garden?', 'Slow, but the herbs are coming in.', 'Save me a little thyme?', 'I will put some by for you.'],
    ['I saw the lamps from the hill last night.', 'Pretty, is it not?', 'I stood there longer than I meant to.'],
    ['Are you coming to the fountain later?', 'If my chores are done.', 'They will keep. Come and sit with us.'],
    ['You look tired, {b}.', 'The cockerels started early.', 'Rest a little. The work will still be there.'],
    ['Have you tried the cheese from the dairy?', 'Twice this week already.', 'Then I am not the only one.'],
    ['The guards say the night was calm.', 'Good. I sleep better knowing they are up there.'],
    ['The path by the vineyard is lovely now.', 'I will walk home that way, then.'],
    ['I am making soup tonight. There is enough for two.', 'What should I bring?', 'Only yourself. And a spoon.'],
  ],
  morning: [
    ['Good morning, {b}!', 'Good morning, {a}. Up early?', 'I like the town before it gets busy.'],
    ['Did you sleep well?', 'Like a stone. And you?', 'Well enough. The sun helps.'],
    ['Smell that? The baker has started.', 'Then I know where I am going first.'],
  ],
  evening: [
    ['Heading home?', 'I am. My feet have had enough.', 'Good night, {b}.', 'Good night, {a}.'],
    ['The light is going.', 'It is. Best be indoors before dark.'],
    ['That was a good day.', 'It was. Let us have another tomorrow.'],
  ],
  rain: [
    ['Listen to that rain.', 'The fields need it.', 'So they do. I will stay in all the same.'],
    ['No market for me today.', 'It will still be there when it dries.'],
    ['Is your roof keeping dry?', 'So far. Ask me again tonight.'],
  ],
  children: [
    ['Race you to the lamp!', 'You started first!', 'Then catch up!'],
    ['I saw a frog by the water.', 'How big?', 'This big!', 'Show me!'],
    ['You are it, {b}!', 'I was not ready!', 'Ready now?', 'Run!'],
    ['What did you bring to eat?', 'An apple. Want half?', 'Yes please!'],
    ['When I grow up I want to be a guard.', 'I want to drive a cart.', 'Then I will guard your cart.'],
    ['Did you do your letters?', 'All of them. Even the hard one.'],
    ['Can you hear the birds?', 'I can hear five.', 'I can hear six!'],
  ],
  child: [ // a child first, then a grown-up
    ['Good day, {b}!', 'Good day, {a}. Mind the steps.'],
    ['We learned about the seasons!', 'Did you? Which one do you like best?', 'The one with the most apples.'],
    ['May I pet your cat?', 'It is not mine, but I think it likes you.'],
    ['Look what I found!', 'A smooth stone. Keep it safe.', 'I will show it to everybody.'],
  ],
  worker: [ // a neighbour first, then someone at work
    ['Hard at it, {b}?', 'Always. It keeps me warm.', 'Come by for something to eat after.', 'I will hold you to that.'],
    ['Thank you for your work, {b}.', 'That is kind of you to say.'],
    ['Long day?', 'A good one. Nearly done.'],
  ],
  guard: [ // someone first, then a guard
    ['Anything out there, {b}?', 'Nothing we could not handle.', 'I am glad you are here.'],
    ['Quiet watch?', 'Quiet, and I hope it stays so.'],
    ['Do you ever sit down, {b}?', 'When the sun is high and the gates are clear.', 'I will bring you some tea.'],
  ],
  guards: [
    ['All clear on your side?', 'All clear. Yours?', 'Tracks by the trees, but old ones.'],
    ['Keep an eye on the woods tonight.', 'I always do.'],
  ],
  workmates: [
    ['Can you spare a hand later?', 'Once I have finished here.', 'Good. I will find you.'],
    ['The storehouse is filling up nicely.', 'It should be, the way we are going.'],
    ['Have you eaten?', 'Not yet.', 'Go on, then. I will manage a while.'],
  ],
}

const REECE_STALL_CHATS = { // the customer first
  any: [
    ['Good day, {b}. How is business?', 'Steady, thank you. What can I get you?', 'The usual, please.', 'Coming right up.'],
    ['It all looks good today.', 'It only came in this morning.', 'Then I will take some.'],
  ],
  produce: [['Are these carrots from Reece?', 'Pulled this morning, just up the hill.', 'A bunch, please.'], ['A cabbage, please. A big one.', 'This one will feed you for days.']],
  bakery: [['Is there any bread left?', 'I kept one back for you.', 'You are very good, {b}.'], ['What smells so nice?', 'Pumpkin pie, just out of the oven.', 'I cannot say no to that.']],
  butcher: [['Something for a stew, please.', 'This cut. Cook it slowly.', 'I have all afternoon.']],
  dairy: [['A piece of the mountain cheese?', 'Taste it first. Well?', 'I will take a big piece.'], ['Six eggs, please.', 'Carry them gently.']],
  fish: [['Is the cod fresh?', 'It was swimming this morning.', 'One for supper, then.']],
  wool: [['I need wool for a blanket.', 'White, or shall I find you a colour?', 'White will do nicely.']],
  timber: [['Have you planks for a shelf?', 'Oak. How long is the wall?', 'About so.', 'These will fit.']],
  stone: [['A little coal for the stove, please.', 'Cold nights?', 'Cold mornings, mostly.']],
}

const REECE_CLASS = [ // the teacher first, then a pupil
  ['Who can tell me why we plant new trees?', 'So there are more later!', 'Just so. Well done, {b}.'],
  ['How many days until the full moon?', 'Can we count together?', 'We can. Everybody, now.'],
  ['Read the first line for us, {b}.', 'The river runs down to the sea.', 'Very clear. Thank you.'],
  ['What do bees make?', 'Honey!', 'And what do they need for it?', 'Flowers!'],
  ['Three carts bring four barrels each.', 'Twelve barrels!', 'Quick as ever, {b}.'],
  ['Which way does the sun rise?', 'East, over the farms.', 'Right. Remember that when you are lost.'],
]

const REECE_GREETINGS = {
  resident: ['Good day, {player}.', 'Welcome back, {player}.', 'Oh, hello {player}!', 'It is good to see you, {player}.', 'Mind how you go, {player}.'],
  morning: ['Good morning, {player}.', 'Up early, {player}?'],
  evening: ['Good evening, {player}.', 'Get home safe, {player}.'],
  child: ['Hello {player}!', 'Look, it is {player}!', 'Are you going on an adventure?', 'Will you play with us?'],
  worker: ['Good day, {player}.', 'Hello, {player}. Busy, but well.', 'Careful there, {player}.'],
  merchant: ['Have a look, {player}.', 'Good day, {player}. Take your time.', 'What can I get you, {player}?'],
  guard: ['All is well, {player}.', 'Stay on the paths after dark, {player}.', 'Good to have you here, {player}.'],
}

const REECE_MUTTERS = { // by the start of a worker's id, or the kind of person
  resident: ['Now, what did I come out for?', 'Such fresh air today.', 'I must not forget the bread.', 'One more thing to do, and then I rest.'],
  child: ['One, two, three, four...', 'I can jump further than that.', 'Where did everybody go?'],
  miner: ['There is good ore in this wall.', 'Steady. One block at a time.', 'Mind the ceiling.'],
  woodcutter: ['This one is ready.', 'A sapling for every tree.', 'Good, straight grain.'],
  farmer: ['The soil is just right.', 'These will be ready soon.', 'Good rows, these.'],
  herder: ['Come along, there you are.', 'All here? Good.', 'Easy now. Plenty for everyone.'],
  fisherman: ['Something is nibbling.', 'Patience.', 'The water is clear today.'],
  cook: ['A pinch more salt.', 'That needs a little longer.'],
  storekeeper: ['Everything in its place.', 'I shall need more shelves.'],
  merchant: ['Come and have a look!', 'There, that looks tidier.'],
  courier: ['This goes to the market.', 'One more load, and then another.'],
  guard: ['Nothing on the road.', 'All quiet.'],
}

let $ReeceTalkParser = Java.loadClass('net.minecraft.nbt.TagParser')
let $ReeceTalkMemory = Java.loadClass('net.minecraft.world.entity.ai.memory.MemoryModuleType')

let reeceTalkTicks = 0
let reeceTalkQuiet = 0
let reeceFolk = [] // { who, id, kind: 'resident' | 'child' | 'worker' | 'merchant' | 'guard', trade, name }
let reeceTalking = {} // uuid: the conversation they are in
let reeceTalks = [] // { pair: [a, b], lines, next, at, hold, start }
let reeceTalkRest = {} // uuid: tick from which they may start again
let reeceGreeted = {} // uuid + player: tick
let reeceTalkBubbles = {} // uuid: { shown, until }
let reeceTalkUsed = [] // what was said lately

// for reece_days.js: they stand still while they talk
global.REECE_TALKING = id => reeceTalking[id] != null && reeceTalking[id].hold

function reeceTalkPick(list) {
  return list[Math.floor(Math.random() * list.length)]
}

function reeceTalkRoll(level) {
  let shown = {}
  Object.keys(reeceTalkBubbles).forEach(id => { shown[String(reeceTalkBubbles[id].shown.uuid)] = true })
  let folk = []
  level.getEntities().forEach(e => {
    if (!e.isAlive()) return
    if (String(e.type) === 'minecraft:text_display') {
      if (e.tags.contains('reece_speech') && !shown[String(e.uuid)]) e.discard() // left over from a restart
      return
    }
    let kind = null
    let trade = ''
    e.tags.forEach(tag => {
      let t = String(tag)
      if (t.startsWith('fq_npc.')) kind = 'quest'
      if (kind === 'quest') return
      if (t === 'reece_resident') kind = 'resident'
      else if (t === 'reece_child') kind = 'child'
      else if (t === 'reece_guard') kind = 'guard'
      else if (t === 'reece_worker' && !kind) kind = 'worker'
      else if (t.startsWith('reece.')) trade = t.substring(6).replace(/_\d+$/, '')
    })
    if (!kind || kind === 'quest') return
    if (trade === 'merchant') kind = 'merchant'
    let words = e.getName().getString().split(' ')
    folk.push({ who: e, id: String(e.uuid), kind: kind, trade: trade || kind, name: String(words[words.length - 1]) })
  })
  reeceFolk = folk
}

function reeceTalkSay(p, words, ticks) {
  reeceTalkHush(p.id)
  let who = p.who
  let small = p.kind === 'child'
  let said = JSON.stringify({ text: words }).replace(/\\/g, '\\\\').replace(/'/g, "\\'")
  let shown = who.level.createEntity('minecraft:text_display')
  shown.mergeNbt($ReeceTalkParser.parseTag(`{Tags:["reece_speech"],text:'${said}',billboard:"center",line_width:150,view_range:0.4f,background:1711276032,` +
    `brightness:{sky:15,block:15},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,${small ? '0.95' : '1.2'}f,0f],scale:[0.8f,0.8f,0.8f]}}`))
  shown.setPosition(who.x, who.y + (small ? 0.73 : 1.46), who.z)
  shown.spawn()
  shown.startRiding(who, true)
  reeceTalkBubbles[p.id] = { shown: shown, until: reeceTalkTicks + ticks }
}

function reeceTalkHush(id) {
  let bubble = reeceTalkBubbles[id]
  if (!bubble) return
  bubble.shown.discard()
  delete reeceTalkBubbles[id]
}

function reeceTalkTime(words) {
  return 50 + Math.floor(words.length * 1.3)
}

function reeceTalkFree(p) {
  if (!p.who.isAlive() || p.who.isRemoved() || p.who.isSleeping() || p.who.isInWater() || p.who.getTarget() != null) return false
  return String(p.who.type) !== 'minecraft:villager' || !global.REECE_DAYS_AWAY(p.who)
}

function reeceTalkEnd(talk) {
  talk.pair.forEach(p => {
    delete reeceTalking[p.id]
    reeceTalkRest[p.id] = reeceTalkTicks + REECE_TALK_REST[0] + Math.floor(Math.random() * (REECE_TALK_REST[1] - REECE_TALK_REST[0]))
  })
  reeceTalks = reeceTalks.filter(t => t !== talk)
}

function reeceTalkStart(a, b, lines, hold) {
  let talk = { pair: [a, b], lines: lines, next: 0, at: reeceTalkTicks, hold: hold }
  reeceTalking[a.id] = talk
  reeceTalking[b.id] = talk
  reeceTalks.push(talk)
  reeceTalkUsed.push(lines[0])
  if (reeceTalkUsed.length > 14) reeceTalkUsed.shift()
}

function reeceTalkGoOn(talk) {
  let [a, b] = talk.pair
  if (!reeceTalkFree(a) || !reeceTalkFree(b) || a.who.distanceToEntity(b.who) > (talk.hold ? 7 : 14)) {
    reeceTalkHush(a.id)
    reeceTalkHush(b.id)
    return reeceTalkEnd(talk)
  }
  if (talk.hold) {
    talk.pair.forEach((p, n) => {
      if (String(p.who.type) !== 'minecraft:villager') return // workers and guards get on with it
      p.who.getNavigation().stop()
      p.who.getBrain().eraseMemory($ReeceTalkMemory.WALK_TARGET)
      global.REECE_DAYS_LOOK(p.who, talk.pair[1 - n].who)
    })
  }
  if (reeceTalkTicks < talk.at) return
  if (talk.next >= talk.lines.length) return reeceTalkEnd(talk)
  let words = talk.lines[talk.next].replace('{a}', a.name).replace('{b}', b.name)
  let ticks = reeceTalkTime(words)
  reeceTalkSay(talk.pair[talk.next % 2], words, ticks)
  talk.next++
  talk.at = reeceTalkTicks + ticks
}

// What these two would talk about: { first, second, lists }, or null
function reeceTalkAbout(a, b, hour, wet) {
  let kinds = [a.kind, b.kind]
  let has = kind => kinds.indexOf(kind) >= 0
  let first = kind => a.kind === kind ? [a, b] : [b, a]
  if (has('child')) {
    if (a.kind === b.kind) return { pair: [a, b], lists: [REECE_CHATS.children] }
    return { pair: first('child'), lists: [REECE_CHATS.child] }
  }
  if (has('guard')) return a.kind === b.kind ? { pair: [a, b], lists: [REECE_CHATS.guards] } : { pair: a.kind === 'guard' ? [b, a] : [a, b], lists: [REECE_CHATS.guard] }
  if (has('merchant')) return a.kind === b.kind ? { pair: [a, b], lists: [REECE_CHATS.workmates] } : null // customers: reeceTalkShop
  if (has('worker')) return a.kind === b.kind ? { pair: [a, b], lists: [REECE_CHATS.workmates] } : { pair: first('resident'), lists: [REECE_CHATS.worker] }
  let lists = [REECE_CHATS.neighbours]
  if (wet) lists.push(REECE_CHATS.rain)
  else if (hour < 3000) lists.push(REECE_CHATS.morning)
  else if (hour >= 10500) lists.push(REECE_CHATS.evening)
  return { pair: [a, b], lists: lists }
}

function reeceTalkFresh(list) {
  let fresh = list.filter(lines => reeceTalkUsed.indexOf(lines[0]) < 0)
  return reeceTalkPick(fresh.length ? fresh : list)
}

function reeceTalkRound(server) {
  let level = server.overworld()
  let players = level.getPlayers().filter(p => !p.isSpectator())
  Object.keys(reeceTalkBubbles).forEach(id => {
    let bubble = reeceTalkBubbles[id]
    if (reeceTalkTicks >= bubble.until || !bubble.shown.isPassenger()) reeceTalkHush(id)
  })
  reeceTalks.slice().forEach(talk => reeceTalkGoOn(talk))
  if (!players.length) return
  let near = reeceFolk.filter(p => p.who.isAlive() && !reeceTalking[p.id] && players.some(player => player.distanceToEntity(p.who) < REECE_TALK_NEAR) && reeceTalkFree(p))
  let hour = Number(level.getDayTime()) % 24000
  let wet = level.isRaining()

  // someone comes by
  players.forEach(player => {
    let name = String(player.username)
    if ((reeceGreeted[name] || 0) > reeceTalkTicks) return
    let p = near.filter(one => player.distanceToEntity(one.who) < REECE_GREET_REACH && !reeceTalkBubbles[one.id] && (reeceGreeted[one.id + name] || 0) <= reeceTalkTicks && one.who.hasLineOfSight(player))[0]
    if (!p) return
    let lines = REECE_GREETINGS[p.kind]
    if (p.kind === 'resident' && hour < 3000) lines = lines.concat(REECE_GREETINGS.morning)
    if (p.kind === 'resident' && hour >= 10500) lines = REECE_GREETINGS.evening
    let words = reeceTalkPick(lines).replace('{player}', name)
    reeceTalkSay(p, words, reeceTalkTime(words))
    if (String(p.who.type) === 'minecraft:villager') global.REECE_DAYS_LOOK(p.who, player)
    reeceGreeted[name] = reeceTalkTicks + REECE_GREET_GAP
    reeceGreeted[p.id + name] = reeceTalkTicks + REECE_GREET_REST
  })

  let ready = near.filter(p => (reeceTalkRest[p.id] || 0) <= reeceTalkTicks && !reeceTalkBubbles[p.id])
  for (let i = 0; i < ready.length && reeceTalks.length < REECE_TALKS; i++) {
    let a = ready[i]
    if (reeceTalking[a.id]) continue
    let doing = a.kind === 'resident' ? global.REECE_DAYS_OF(a.id) : {}
    if (doing.step === 'buying') { // at a stall: to whoever minds it, however lately they spoke
      let keeper = near.filter(p => p.kind === 'merchant' && !reeceTalking[p.id] && p.who.distanceToEntity(a.who) < 7)
        .sort((p, q) => p.who.distanceToEntity(a.who) - q.who.distanceToEntity(a.who))[0]
      if (keeper) reeceTalkStart(a, keeper, reeceTalkFresh((REECE_STALL_CHATS[doing.stall] || []).concat(REECE_STALL_CHATS.any)), true)
      continue
    }
    if (doing.teacher) {
      let pupils = ready.filter(p => p.kind === 'child' && !reeceTalking[p.id] && p.who.distanceToEntity(a.who) < 12)
      if (pupils.length > 1 && Math.random() < REECE_TALK_CHANCE) {
        reeceTalkStart(a, reeceTalkPick(pupils), reeceTalkFresh(REECE_CLASS), false)
        reeceTalkRest[a.id] = 0
      }
      continue
    }
    let lesson = hour >= 2000 && hour < 5600
    if (a.kind === 'child' && lesson) continue
    let b = ready.slice(i + 1).filter(p => !reeceTalking[p.id] && !(p.kind === 'child' && lesson) && p.who.distanceToEntity(a.who) < REECE_TALK_REACH && Math.abs(p.who.y - a.who.y) < 1.5)[0]
    if (b && Math.random() < REECE_TALK_CHANCE && a.who.hasLineOfSight(b.who)) {
      let about = reeceTalkAbout(a, b, hour, wet)
      if (about) {
        reeceTalkStart(about.pair[0], about.pair[1], reeceTalkFresh(reeceTalkPick(about.lists)), true)
        continue
      }
    }
    if (hour < 12500 && Math.random() < REECE_MUTTER_CHANCE) {
      let words = reeceTalkPick(REECE_MUTTERS[a.trade] || REECE_MUTTERS.resident)
      reeceTalkSay(a, words, reeceTalkTime(words))
    }
  }
}

global.REECE_TALK_DEBUG = () => reeceTalks.map(t => `${t.pair[0].name} (${t.pair[0].kind}) and ${t.pair[1].name} (${t.pair[1].kind}), line ${t.next} of ${t.lines.length}: ${t.lines[Math.max(0, t.next - 1)]}`)
  .concat(`${reeceFolk.length} people, ${Object.keys(reeceTalkBubbles).length} speaking`)

// `/kubejs custom_command reece_talk` writes who is talking to the server log
ServerEvents.customCommand('reece_talk', event => {
  global.REECE_TALK_DEBUG().forEach(line => console.info(`[reece] ${line}`))
})

ServerEvents.tick(event => {
  if (++reeceTalkTicks % 10) return
  if (!event.server.persistentData.getBoolean('reeceTown')) return
  try {
    if (reeceTalkTicks % 200 === 0) reeceTalkRoll(event.server.overworld())
    if (reeceTalkTicks % 20 === 0) reeceTalkRound(event.server)
  } catch (e) {
    if (reeceTalkTicks > reeceTalkQuiet) {
      console.error(`[reece] talk failed: ${e}`)
      reeceTalkQuiet = reeceTalkTicks + 1200
    }
  }
})
