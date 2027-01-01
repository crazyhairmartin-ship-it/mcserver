// People in Reece talk: what they say floats over their head for a moment.
//
// Two who meet stop, turn to each other and take turns; a customer talks to whoever minds the stall; the teacher and the
// class have a lesson; people greet a player who comes close, and say something to themselves now and then at work.
// Only where a player is near enough to read it. Quest characters (fq_npc.*) only have a word with their own kin, when those
// come by (reece_cast_kin.js); they never begin, and say nothing of quests.
// Dylan, 2026-12-31: "can we add dialog between the villagers and overhead text for them?"
//
// The text is a text_display (tag reece_speech) riding whoever speaks. {a} and {b} are the first and second speaker's names,
// {player} the player's. The lines themselves are in reece_talk_lines.js (global.REECE_LINES), those of people with a
// manner of their own in reece_voices.js.

const REECE_TALK_NEAR = 24 // a player this close, or nobody talks
const REECE_TALK_REACH = 4 // how close two have to be to start
const REECE_TALKS = 4 // conversations at a time
const REECE_TALK_CHANCE = 0.25 // per pair that could, per second
const REECE_TALK_REST = [1200, 3000] // ticks before the same person starts another
const REECE_MUTTER_CHANCE = 0.008 // per person, per second
const REECE_GREET_REACH = 4.5
const REECE_GREET_REST = 6000 // the same person to the same player
const REECE_GREET_GAP = 300 // between any two greetings to one player
const REECE_TALK_OWN = 0.45 // how often somebody says a thing in their own manner (reece_voices.js) instead of one that everyone says
const REECE_TALK_FORGET = 70 // what was said this many conversations ago may be said again, if there is choice

const REECE_TALK_PLACES = { // which lines go with a place (REECE_PLACES in reece_days.js)
  tavern: 'tavern', guild: 'guild', observatory: 'observatory', library: 'library', sanctuary: 'sanctuary', fountain: 'square', statue: 'square', lawn: 'water', dock: 'water',
  landing: 'water', orchard: 'garden', vineyard: 'garden', terraces: 'garden', barn: 'garden', readingroom: 'library', bookshop: 'library', green: 'square', arbour: 'garden', lookout: 'lookout', longtable: 'table', icecream: 'icecream', teahouse: 'tea', winegarden: 'wine', playground: 'playground', forge: 'craft', sawmill: 'craft', weaver: 'craft',
}

let $ReeceTalkParser = Java.loadClass('net.minecraft.nbt.TagParser')
let $ReeceTalkMemory = Java.loadClass('net.minecraft.world.entity.ai.memory.MemoryModuleType')

let reeceTalkTicks = 0
let reeceTalkQuiet = 0
let reeceFolk = [] // { who, id, kind: 'resident' | 'child' | 'worker' | 'merchant' | 'guard' | 'cast', trade, name }
let reeceTalking = {} // uuid: the conversation they are in
let reeceTalks = [] // { pair: [a, b], lines, next, at, hold, start }
let reeceTalkRest = {} // uuid: tick from which they may start again
let reeceGreeted = {} // uuid + player: tick
let reeceTalkBubbles = {} // uuid: { who, p, said, shown, faint, seen, until }
let reeceTalkUsed = [] // what was said lately

// for reece_days.js: they stand still while they talk
global.REECE_TALKING = id => reeceTalking[id] != null && reeceTalking[id].hold

// for reece_characters.js: whom they are having a word with, or null
global.REECE_TALKING_TO = id => {
  let talk = reeceTalking[id]
  return talk ? talk.pair[talk.pair[0].id === id ? 1 : 0].who : null
}

function reeceTalkPick(list) {
  return list[Math.floor(Math.random() * list.length)]
}

function reeceTalkRoll(level) {
  let shown = {}
  Object.keys(reeceTalkBubbles).forEach(id => [reeceTalkBubbles[id].shown, reeceTalkBubbles[id].faint].forEach(box => { if (box) shown[String(box.uuid)] = true }))
  let folk = []
  global.REECE_FOLK(level).forEach(e => {
    if (!e.isAlive()) return
    if (String(e.type) === 'minecraft:text_display') {
      if (e.tags.contains('reece_speech') && !shown[String(e.uuid)]) e.discard() // left over from a restart
      return
    }
    let kind = null
    let trade = ''
    let cast = null
    e.tags.forEach(tag => {
      let t = String(tag)
      if (t.startsWith('fq_npc.')) {
        kind = 'quest'
        cast = global.REECE_CAST_KIN[t.substring(7)]
      }
      if (kind === 'quest') return
      if (t === 'reece_resident') kind = 'resident'
      else if (t === 'reece_child') kind = 'child'
      else if (t === 'reece_guard') kind = 'guard'
      else if (t.startsWith('reece_lookout.')) trade = 'lookout'
      else if (t === 'reece_beggar') kind = 'beggar'
      else if (t === 'reece_worker' && !kind) kind = 'worker'
      else if (t.startsWith('reece.')) trade = t.substring(6).replace(/_\d+$/, '')
    })
    if (cast && !e.tags.contains('fq_enc')) return folk.push({ who: e, id: String(e.uuid), kind: 'cast', trade: 'cast', name: cast.name })
    if (!kind || kind === 'quest') return
    if (trade === 'merchant') kind = 'merchant'
    if (kind === 'child' && !e.isSilent()) e.setSilent(true)
    e.ambientSoundTime = -2000 // no noises of their own accord; hurt and trading sounds stay
    let words = e.getName().getString().split(' ')
    folk.push({ who: e, id: String(e.uuid), kind: kind, trade: trade || kind, name: String(kind === 'resident' || kind === 'child' ? words[0] : words[words.length - 1]) }) // families have a surname
  })
  reeceFolk = folk
}

// Everybody is heard when they say something, and only then: the noises villagers make by themselves are put off in
// reeceTalkRoll. Grown-ups have the villager's voice, children a toddler's (assets/fotf/sounds.json; recordings by
// FunWithSound, CC0), a tenth lower; each person always a little higher or deeper than the next.
// Dylan, 2026-12-31: "make noise less often and always when they say something, also the cute noises [...] too high pitched",
// and of three samples: "option a pitched down a bit".
function reeceTalkVoice(p, words) {
  let small = p.kind === 'child'
  let own = global.REECE_CHANCE(p.name.toLowerCase(), 5) % 20 / 100 // 0 to 0.19
  let mood = /^(No|Not|Nay|Ne'er)\b/.test(words) ? 'no' : /^(Yes|Aye)\b/.test(words) ? 'yes' : small && /!$/.test(words) ? 'happy' : small ? 'talk' : /\?$/.test(words) ? 'trade' : /!$/.test(words) && Math.random() < 0.3 ? 'celebrate' : 'ambient' // Vocal Villagers has more of each
  let pitch = (small ? 0.82 + own * 0.6 : 0.86 + own) + Math.random() * 0.05
  p.who.server.runCommandSilent(`execute positioned ${p.who.x.toFixed(2)} ${(p.who.y + (small ? 0.8 : 1.6)).toFixed(2)} ${p.who.z.toFixed(2)} run playsound ${small ? 'fotf:reece.child.' : 'minecraft:entity.villager.'}${mood} neutral @a[distance=..${small ? 20 : 16}] ~ ~ ~ ${small ? 0.6 : 0.5} ${pitch.toFixed(2)}`)
}

// Blocks would cut into the words (low ceilings, posts, eaves), so they are drawn over everything; but only once a player
// sees who speaks, or talk indoors would show through the walls.
function reeceTalkSeen(who) {
  return who.level.getPlayers().some(player => !player.isSpectator() && player.distanceToEntity(who) < REECE_TALK_NEAR + 4 && who.hasLineOfSight(player))
}

// What is drawn over everything leaves no depth, so clouds (the shader's too) would be painted over the words. So once the
// speaker is seen there are two boxes in the same place: one over everything, and a fainter plain one that keeps clouds off.
const REECE_BOX = { plain: 'see_through:0b,background:1711276032', over: 'see_through:1b,background:1291845632', faint: 'see_through:0b,background:637534208' }

function reeceTalkBox(p, said, look) {
  let who = p.who
  let small = p.kind === 'child'
  let shown = who.level.createEntity('minecraft:text_display')
  shown.mergeNbt($ReeceTalkParser.parseTag(`{Tags:["reece_speech"],text:'${said}',billboard:"center",line_width:150,view_range:0.4f,${REECE_BOX[look]},` +
    `brightness:{sky:15,block:15},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,${small ? '0.95' : p.kind === 'cast' ? '1.5' : '1.2'}f,0f],scale:[0.8f,0.8f,0.8f]}}`))
  shown.setPosition(who.x, who.y + (small ? 0.73 : 1.46), who.z)
  shown.spawn()
  shown.startRiding(who, true)
  return shown
}

function reeceTalkSay(p, words, ticks) {
  reeceTalkHush(p.id)
  let who = p.who
  let seen = reeceTalkSeen(who)
  let said = JSON.stringify({ text: words }).replace(/\\/g, '\\\\').replace(/'/g, "\\'")
  let shown = reeceTalkBox(p, said, seen ? 'over' : 'plain')
  let faint = seen ? reeceTalkBox(p, said, 'faint') : null
  reeceTalkVoice(p, words)
  reeceTalkBubbles[p.id] = { who: who, p: p, said: said, shown: shown, faint: faint, seen: seen, until: reeceTalkTicks + ticks }
}

// for reece_beggars.js
global.REECE_SAY = (who, list) => {
  let p = reeceFolk.filter(one => one.id === String(who.uuid))[0]
  if (!p || reeceTalking[p.id]) return
  let words = reeceTalkFresh(global.REECE_LINES[list])
  reeceTalkSay(p, words, reeceTalkTime(words))
}

// for reece_company.js and reece_games.js: this, now (somebody has to be near to hear it)
function reeceTalkHeard(who) {
  return who.level.getPlayers().some(player => !player.isSpectator() && player.distanceToEntity(who) < REECE_TALK_NEAR)
}
global.REECE_TELL = (who, words) => {
  let p = reeceFolk.filter(one => one.id === String(who.uuid))[0]
  if (!p || reeceTalking[p.id] || !reeceTalkHeard(who)) return
  reeceTalkSay(p, words, reeceTalkTime(words))
}
global.REECE_CONVERSE = (one, other, list) => {
  let [a, b] = [one, other].map(who => reeceFolk.filter(p => p.id === String(who.uuid))[0])
  if (!a || !b || reeceTalking[a.id] || reeceTalking[b.id] || reeceTalks.length > REECE_TALKS || !reeceTalkHeard(one)) return
  reeceTalkStart(a, b, reeceTalkFresh(list), true)
}

function reeceTalkHush(id) {
  let bubble = reeceTalkBubbles[id]
  if (!bubble) return
  bubble.shown.discard()
  if (bubble.faint) bubble.faint.discard()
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

function reeceTalkStart(a, b, said, hold, about) {
  if (about) said = said.replace(/\{kin\}/g, about.kin || '').replace(/\{pet\}/g, about.pet || '')
  let talk = { pair: [a, b], lines: said.split(' / '), next: 0, at: reeceTalkTicks, hold: hold }
  reeceTalking[a.id] = talk
  reeceTalking[b.id] = talk
  reeceTalks.push(talk)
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
  let words = talk.lines[talk.next].replace(/\{a\}/g, a.name).replace(/\{b\}/g, b.name)
  let ticks = reeceTalkTime(words)
  reeceTalkSay(talk.pair[talk.next % 2], words, ticks)
  talk.next++
  talk.at = reeceTalkTicks + ticks
}

// how this one speaks, or '' (children and beggars)
function reeceTalkManner(p) {
  return p.kind === 'child' || p.kind === 'beggar' ? '' : global.REECE_VOICE_OF(p.name)
}

// a conversation in the manner of one of them, who begins it; or null
function reeceTalkOwn(a, b) {
  let all = global.REECE_VOICES
  if (Math.random() < 0.5) [a, b] = [b, a]
  let [mine, yours] = [reeceTalkManner(a), reeceTalkManner(b)]
  if (!mine || !yours) return null
  let clash = [[a, b, all.clash[mine + ' ' + yours]], [b, a, all.clash[yours + ' ' + mine]]].filter(way => way[2])[0]
  if (clash && Math.random() < 0.5) return { pair: [clash[0], clash[1]], lists: [clash[2]] }
  return { pair: [a, b], lists: [all[mine].talk] }
}

let reeceTalkCastId = name => Object.keys(global.REECE_CAST_KIN).filter(id => global.REECE_CAST_KIN[id].name === name)[0]

// What these two would talk about: { pair: who speaks first and second, lists }, or null
function reeceTalkAbout(a, b, hour, wet) {
  let all = global.REECE_LINES
  let same = a.kind === b.kind
  let first = kind => a.kind === kind ? [a, b] : [b, a]
  let has = kind => a.kind === kind || b.kind === kind
  let by = (table, trade) => table[trade] ? [table[trade]] : []
  let [mineNow, yoursNow] = [global.REECE_DAYS_OF(a.id), global.REECE_DAYS_OF(b.id)] // busy with something together (reece_company.js)
  let shared = mineNow.doing && mineNow.doing === yoursNow.doing && global.REECE_COMPANY_LINES[mineNow.doing]
  if (shared && Math.random() < 0.75) return { pair: yoursNow.lead ? [b, a] : [a, b], lists: [shared] }
  let kin = global.REECE_KIN(a.name, b.name)
  if (kin === 'child' || kin === 'grandchild' || kin === 'grown') return reeceTalkAbout(b, a, hour, wet) // the elder one starts
  if (has('cast')) { // whoever came by begins; a grandchild has its own talk
    let pair = first('cast')
    return kin === 'grandparent' ? { pair: pair, lists: [all.family.grandparent] } : { pair: [pair[1], pair[0]], lists: [global.REECE_CAST_LINES[reeceTalkCastId(pair[0].name)]] }
  }
  if (has('beggar')) return same ? { pair: [a, b], lists: [all.beggars] } : { pair: a.kind === 'beggar' ? [b, a] : [a, b], lists: [all.beggar] }
  if (has('child')) {
    if (kin === 'parent' || kin === 'grandparent') return { pair: [a, b], lists: [all.family[kin]] }
    if (same) return { pair: [a, b], lists: [kin === 'siblings' && Math.random() < 0.6 ? all.family.young : all.children] }
    let pair = first('child')
    return { pair: pair, lists: [all.child].concat(pair[1].kind === 'guard' ? [all.childGuard] : pair[1].kind === 'resident' ? [] : [all.childWorker]) }
  }
  if (!kin && !(has('resident') && has('merchant')) && Math.random() < REECE_TALK_OWN) {
    let own = reeceTalkOwn(a, b)
    if (own) return own
  }
  if (has('guard')) return same ? { pair: [a, b], lists: [all.guards] } : { pair: a.kind === 'guard' ? [b, a] : [a, b], lists: [all.guard] }
  let place = has('resident') && same && all.places[REECE_TALK_PLACES[global.REECE_DAYS_OF(a.id).place || global.REECE_DAYS_OF(b.id).place]]
  if (place && Math.random() < 0.6) return { pair: [a, b], lists: [place] }
  if (kin) {
    let ours = kin === 'couple' && global.REECE_KIN_OF(a.name).filter(one => one.kin === 'child')[0]
    if (ours && Math.random() < 0.35) return { pair: [a, b], lists: [all.about.ours], kin: ours.name }
    if (Math.random() < 0.8) return { pair: [a, b], lists: [all.family[kin]] }
  } else if (Math.random() < 0.3) { // a asks after somebody of b's
    let theirs = global.REECE_KIN_OF(b.name).filter(one => all.about[one.kin])
    let pet = global.REECE_PET_OF(b.name)
    if (pet && Math.random() < 0.3) return { pair: [a, b], lists: [all.about.pet].concat(by(all.about, global.REECE_PET_KIND(pet) === 'hamster' ? 'petHamster' : '')), pet: pet }
    if (theirs.length) {
      let one = reeceTalkPick(theirs)
      return { pair: [a, b], lists: [all.about[one.kin]], kin: one.name }
    }
  }
  if (has('resident') && !same) {
    let pair = first('resident')
    return pair[1].kind === 'merchant' ? null : { pair: pair, lists: [all.worker].concat(by(all.workerBy, pair[1].trade)) } // customers: at the stall
  }
  if (!has('resident')) return { pair: [a, b], lists: [all.workmates].concat(a.trade === b.trade ? by(all.matesBy, a.trade) : []) }
  let [mine, yours] = [global.REECE_DAYS_OF(a.id), global.REECE_DAYS_OF(b.id)]
  if (mine.seated && yours.seated && Math.random() < 0.4) return { pair: [a, b], lists: [all.seated] }
  return { pair: [a, b], lists: [all.neighbours].concat(hour < 9000 ? by(all.days, global.REECE_TODAY()) : [], wet ? [all.rain] : hour < 3000 ? [all.morning] : hour >= 10500 ? [all.evening] : []) }
}

// one that hasn't been heard lately
function reeceTalkFresh(list) {
  let fresh = list.filter(said => reeceTalkUsed.indexOf(said) < 0)
  if (!fresh.length) { // all of them have: any but the latest
    let last = list.reduce((a, b) => reeceTalkUsed.lastIndexOf(a) > reeceTalkUsed.lastIndexOf(b) ? a : b)
    fresh = list.length > 1 ? list.filter(said => said !== last) : list
  }
  let said = reeceTalkPick(fresh)
  reeceTalkUsed.push(said)
  if (reeceTalkUsed.length > REECE_TALK_FORGET) reeceTalkUsed.shift()
  return said
}

function reeceTalkRound(server) {
  let level = server.overworld()
  let players = level.getPlayers().filter(p => !p.isSpectator())
  Object.keys(reeceTalkBubbles).forEach(id => {
    let bubble = reeceTalkBubbles[id]
    if (reeceTalkTicks >= bubble.until || !bubble.shown.isPassenger()) return reeceTalkHush(id)
    if (!bubble.seen && reeceTalkSeen(bubble.who)) {
      bubble.seen = true
      bubble.shown.mergeNbt($ReeceTalkParser.parseTag(`{${REECE_BOX.over}}`))
      bubble.faint = reeceTalkBox(bubble.p, bubble.said, 'faint')
    }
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
    let p = near.filter(one => one.kind !== 'cast' && player.distanceToEntity(one.who) < REECE_GREET_REACH && !reeceTalkBubbles[one.id] && (reeceGreeted[one.id + name] || 0) <= reeceTalkTicks && one.who.hasLineOfSight(player))[0]
    if (!p) return
    let hello = global.REECE_LINES.greetings
    let lines = hello[p.kind]
    if (p.kind === 'resident' && hour < 3000) lines = lines.concat(hello.morning)
    if (p.kind === 'resident' && hour >= 10500) lines = hello.evening
    if (wet && player.isInWaterOrRain() && !player.isInWater()) lines = hello.rain
    let manner = reeceTalkManner(p)
    if (manner && !wet && Math.random() < REECE_TALK_OWN + 0.15) lines = global.REECE_VOICES[manner].greet
    let home = global.REECE_KIN_OF(p.name).filter(one => one.kin !== 'elder' && one.kin !== 'grown')
    let asks = home.length && !wet && Math.random() < 0.2
    if (asks) lines = p.kind === 'child' ? hello.kinChild : hello.kin
    let words = reeceTalkFresh(lines).replace(/\{player\}/g, name)
    if (asks) words = words.replace(/\{kin\}/g, reeceTalkPick(home).name)
    reeceTalkSay(p, words, reeceTalkTime(words))
    if (String(p.who.type) === 'minecraft:villager') global.REECE_DAYS_LOOK(p.who, player)
    reeceGreeted[name] = reeceTalkTicks + REECE_GREET_GAP
    reeceGreeted[p.id + name] = reeceTalkTicks + REECE_GREET_REST
  })

  let ready = near.filter(p => !/^(story|dance|inn)$/.test(global.REECE_DAYS_OF(p.id).doing) && (reeceTalkRest[p.id] || 0) <= reeceTalkTicks && !reeceTalkBubbles[p.id])
  for (let i = 0; i < ready.length && reeceTalks.length < REECE_TALKS; i++) {
    let a = ready[i]
    if (reeceTalking[a.id]) continue
    if (a.kind === 'cast') { // whoever of theirs is by, or nobody
      let kin = ready.filter(p => p !== a && !reeceTalking[p.id] && global.REECE_KIN(a.name, p.name) && p.who.distanceToEntity(a.who) < REECE_TALK_REACH && Math.abs(p.who.y - a.who.y) < 1.5)[0]
      let about = kin && Math.random() < REECE_TALK_CHANCE && a.who.hasLineOfSight(kin.who) ? reeceTalkAbout(a, kin, hour, wet) : null
      if (about) reeceTalkStart(about.pair[0], about.pair[1], reeceTalkFresh(reeceTalkPick(about.lists)), true, about)
      continue
    }
    let doing = a.kind === 'resident' ? global.REECE_DAYS_OF(a.id) : {}
    if (doing.step === 'buying') { // at a stall: to whoever minds it, however lately they spoke
      let minds = global.REECE_DAYS_MINDS(doing.stall)
      let keeper = near.filter(p => (minds ? p.name === minds : p.kind === 'merchant') && !reeceTalking[p.id] && p.who.distanceToEntity(a.who) < 7)
        .sort((p, q) => p.who.distanceToEntity(a.who) - q.who.distanceToEntity(a.who))[0]
      if (keeper) reeceTalkStart(a, keeper, reeceTalkFresh((global.REECE_LINES.stalls[doing.stall] || []).concat(global.REECE_LINES.stalls.any)), true)
      continue
    }
    if (doing.visit) { // something to eat for one of theirs
      let kin = near.filter(p => p.name === doing.visit && !reeceTalking[p.id] && p.who.distanceToEntity(a.who) < 7)[0]
      if (kin) reeceTalkStart(a, kin, reeceTalkFresh(kin.kind === 'cast' ? global.REECE_CAST_LINES[reeceTalkCastId(kin.name)] : global.REECE_LINES.family.visit), true)
      continue
    }
    if (doing.teacher) {
      let pupils = ready.filter(p => p.kind === 'child' && !reeceTalking[p.id] && p.who.distanceToEntity(a.who) < 12)
      if (pupils.length > 1 && Math.random() < REECE_TALK_CHANCE) {
        reeceTalkStart(a, reeceTalkPick(pupils), reeceTalkFresh(global.REECE_LINES.lessons), false)
        reeceTalkRest[a.id] = 0
      }
      continue
    }
    let lesson = hour >= 2000 && hour < 5600
    if (a.kind === 'child' && lesson) continue
    let b = ready.slice(i + 1).filter(p => !reeceTalking[p.id] && (p.kind !== 'cast' || global.REECE_KIN(a.name, p.name)) && !(p.kind === 'child' && lesson) && p.who.distanceToEntity(a.who) < REECE_TALK_REACH && Math.abs(p.who.y - a.who.y) < 1.5)[0]
    if (b && Math.random() < REECE_TALK_CHANCE && a.who.hasLineOfSight(b.who)) {
      let about = reeceTalkAbout(a, b, hour, wet)
      if (about) {
        reeceTalkStart(about.pair[0], about.pair[1], reeceTalkFresh(reeceTalkPick(about.lists)), true, about)
        continue
      }
    }
    if (hour < 12500 && Math.random() < REECE_MUTTER_CHANCE) {
      let kin = global.REECE_KIN_OF(a.name)
      let theirs = kin.length && a.kind !== 'child' && Math.random() < 0.15
      let words = reeceTalkFresh(theirs ? global.REECE_LINES.mutters.kin : global.REECE_LINES.mutters[a.trade] || global.REECE_LINES.mutters.resident)
      if (!theirs && reeceTalkManner(a) && Math.random() < REECE_TALK_OWN) words = reeceTalkFresh(global.REECE_VOICES[reeceTalkManner(a)].mutter)
      if (theirs) words = words.replace(/\{kin\}/g, reeceTalkPick(kin).name)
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
