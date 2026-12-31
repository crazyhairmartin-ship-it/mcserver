// People in Reece talk: what they say floats over their head for a moment.
//
// Two who meet stop, turn to each other and take turns; a customer talks to whoever minds the stall; the teacher and the
// class have a lesson; people greet a player who comes close, and say something to themselves now and then at work.
// Only where a player is near enough to read it. Quest characters (fq_npc.*) never take part.
// Dylan, 2026-12-31: "can we add dialog between the villagers and overhead text for them?"
//
// The text is a text_display (tag reece_speech) riding whoever speaks. {a} and {b} are the first and second speaker's names,
// {player} the player's. The lines themselves are in reece_talk_lines.js (global.REECE_LINES).

const REECE_TALK_NEAR = 24 // a player this close, or nobody talks
const REECE_TALK_REACH = 4 // how close two have to be to start
const REECE_TALKS = 4 // conversations at a time
const REECE_TALK_CHANCE = 0.25 // per pair that could, per second
const REECE_TALK_REST = [1200, 3000] // ticks before the same person starts another
const REECE_MUTTER_CHANCE = 0.008 // per person, per second
const REECE_GREET_REACH = 4.5
const REECE_GREET_REST = 6000 // the same person to the same player
const REECE_GREET_GAP = 300 // between any two greetings to one player
const REECE_TALK_FORGET = 70 // what was said this many conversations ago may be said again, if there is choice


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

function reeceTalkStart(a, b, said, hold) {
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
  let words = talk.lines[talk.next].replace('{a}', a.name).replace('{b}', b.name)
  let ticks = reeceTalkTime(words)
  reeceTalkSay(talk.pair[talk.next % 2], words, ticks)
  talk.next++
  talk.at = reeceTalkTicks + ticks
}

// What these two would talk about: { pair: who speaks first and second, lists }, or null
function reeceTalkAbout(a, b, hour, wet) {
  let all = global.REECE_LINES
  let same = a.kind === b.kind
  let first = kind => a.kind === kind ? [a, b] : [b, a]
  let has = kind => a.kind === kind || b.kind === kind
  let by = (table, trade) => table[trade] ? [table[trade]] : []
  if (has('child')) {
    if (same) return { pair: [a, b], lists: [all.children] }
    let pair = first('child')
    return { pair: pair, lists: [all.child].concat(pair[1].kind === 'guard' ? [all.childGuard] : pair[1].kind === 'resident' ? [] : [all.childWorker]) }
  }
  if (has('guard')) return same ? { pair: [a, b], lists: [all.guards] } : { pair: a.kind === 'guard' ? [b, a] : [a, b], lists: [all.guard] }
  if (has('resident') && !same) {
    let pair = first('resident')
    return pair[1].kind === 'merchant' ? null : { pair: pair, lists: [all.worker].concat(by(all.workerBy, pair[1].trade)) } // customers: at the stall
  }
  if (!has('resident')) return { pair: [a, b], lists: [all.workmates].concat(a.trade === b.trade ? by(all.matesBy, a.trade) : []) }
  return { pair: [a, b], lists: [all.neighbours].concat(wet ? [all.rain] : hour < 3000 ? [all.morning] : hour >= 10500 ? [all.evening] : []) }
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
    let hello = global.REECE_LINES.greetings
    let lines = hello[p.kind]
    if (p.kind === 'resident' && hour < 3000) lines = lines.concat(hello.morning)
    if (p.kind === 'resident' && hour >= 10500) lines = hello.evening
    if (wet && player.isInWaterOrRain() && !player.isInWater()) lines = hello.rain
    let words = reeceTalkFresh(lines).replace('{player}', name)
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
      if (keeper) reeceTalkStart(a, keeper, reeceTalkFresh((global.REECE_LINES.stalls[doing.stall] || []).concat(global.REECE_LINES.stalls.any)), true)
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
    let b = ready.slice(i + 1).filter(p => !reeceTalking[p.id] && !(p.kind === 'child' && lesson) && p.who.distanceToEntity(a.who) < REECE_TALK_REACH && Math.abs(p.who.y - a.who.y) < 1.5)[0]
    if (b && Math.random() < REECE_TALK_CHANCE && a.who.hasLineOfSight(b.who)) {
      let about = reeceTalkAbout(a, b, hour, wet)
      if (about) {
        reeceTalkStart(about.pair[0], about.pair[1], reeceTalkFresh(reeceTalkPick(about.lists)), true)
        continue
      }
    }
    if (hour < 12500 && Math.random() < REECE_MUTTER_CHANCE) {
      let words = reeceTalkFresh(global.REECE_LINES.mutters[a.trade] || global.REECE_LINES.mutters.resident)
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
