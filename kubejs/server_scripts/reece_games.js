// The children's games at playtime: tag, or all in a row behind the first. Which one goes by the day.
//
// reece_days.js sends them to the lawn, the fountain or the statue as before; whoever is there joins in. A game lasts a
// minute or so, then they do as they like for a while.
// Dylan, 2026-12-31: "add more variety to the villagers' activities [...] interacting with one another".

const REECE_GAME_TIME = 1300 // ticks
const REECE_GAME_REST = [900, 2400]
const REECE_GAME_REACH = 10 // from the middle of the place they play at

let reeceGame = null // { kind, place, kids: [{ who, id, goal }], it, safe, until, caught }
let reeceGameTicks = 0
let reeceGameQuiet = 0
let reeceGameNext = 400

// for reece_days.js: this child is in a game, leave them to it
global.REECE_PLAYING = id => reeceGame != null && reeceGame.kids.some(k => k.id === id)

// for reece_days.js, every two seconds at playtime: these are there. A new game begins now and then.
global.REECE_GAME_DUE = (children, place, day) => {
  if (reeceGame || reeceGameTicks < reeceGameNext) return
  let here = children.filter(child => global.REECE_DAYS_FAR(child, place) < REECE_GAME_REACH + 3 && !global.REECE_SEATED(String(child.uuid)) && !global.REECE_TALKING(String(child.uuid)) && !child.isSleeping())
  if (here.length < 3) return
  reeceGame = { kind: day % 2 ? 'tag' : 'row', place: place, kids: here.map(who => ({ who: who, id: String(who.uuid), goal: null })), it: Math.floor(Math.random() * here.length), safe: 0, until: reeceGameTicks + REECE_GAME_TIME }
  global.REECE_TELL(here[reeceGame.it], reeceGamePick(global.REECE_COMPANY_LINES[reeceGame.kind === 'tag' ? 'tagStart' : 'rowStart']))
}

global.REECE_GAME_DEBUG = () => reeceGame ? `${reeceGame.kind === 'tag' ? 'tag' : 'all in a row'} at ${reeceGame.place.join(' ')}: ${reeceGame.kids.map(k => `${k.who.getName().getString()} ${Math.floor(k.who.x)} ${Math.floor(k.who.z)}`).join(', ')}` : 'no game'

function reeceGamePick(list) {
  return list[Math.floor(Math.random() * list.length)]
}

function reeceGameSpot(level, place, x, z) { // as near to there as the place allows
  let far = Math.hypot(x - place[0], z - place[2])
  if (far > REECE_GAME_REACH) {
    x = place[0] + (x - place[0]) * REECE_GAME_REACH / far
    z = place[2] + (z - place[2]) * REECE_GAME_REACH / far
  }
  return global.REECE_OPEN_SPOT(level, Math.floor(x), place[1], Math.floor(z))
}

function reeceGameRun(kid, at, speed, near) {
  global.REECE_DAYS_AIM(kid.who, at, speed, near, 40)
}

function reeceGameRound() {
  let g = reeceGame
  let level = g.kids[0].who.level
  g.kids = g.kids.filter((k, n) => {
    let stays = k.who.isAlive() && !k.who.isRemoved() && !k.who.isSleeping() && !k.who.isInWater() && global.REECE_DAYS_FAR(k.who, g.place) < REECE_GAME_REACH + 8
    if (!stays && n < g.it) g.it--
    return stays
  })
  if (g.kids.length < 3 || reeceGameTicks > g.until) {
    g.kids.forEach(k => global.REECE_DAYS_REST(k.who))
    reeceGame = null
    reeceGameNext = reeceGameTicks + REECE_GAME_REST[0] + Math.floor(Math.random() * (REECE_GAME_REST[1] - REECE_GAME_REST[0]))
    return
  }
  g.it = Math.min(g.it, g.kids.length - 1)
  let it = g.kids[g.it]
  let around = (who, r) => reeceGameSpot(level, g.place, who.x + (Math.random() * 2 - 1) * r, who.z + (Math.random() * 2 - 1) * r)
  if (g.kind === 'row') {
    if (!it.goal || global.REECE_DAYS_FAR(it.who, it.goal) < 1.8 || Math.random() < 0.04) it.goal = reeceGameSpot(level, g.place, g.place[0] + (Math.random() * 2 - 1) * REECE_GAME_REACH, g.place[2] + (Math.random() * 2 - 1) * REECE_GAME_REACH)
    if (it.goal) reeceGameRun(it, it.goal, 0.5, 0)
    g.kids.filter(k => k !== it).forEach((k, n, rest) => {
      let before = n ? rest[n - 1].who : it.who
      if (k.who.distanceToEntity(before) > 1.6) reeceGameRun(k, [Math.floor(before.x), Math.floor(before.y + 0.2), Math.floor(before.z)], 0.62, 1)
    })
    return
  }
  let others = g.kids.filter(k => k !== it).sort((a, b) => a.who.distanceToEntity(it.who) - b.who.distanceToEntity(it.who))
  let prey = others.filter(k => k !== g.caught || reeceGameTicks > g.safe)[0]
  if (reeceGameTicks > g.safe - 40) {
    reeceGameRun(it, [Math.floor(prey.who.x), Math.floor(prey.who.y + 0.2), Math.floor(prey.who.z)], 0.78, 0)
    if (prey.who.distanceToEntity(it.who) < 1.5) {
      g.caught = it // not straight back again
      g.safe = reeceGameTicks + 100
      g.it = g.kids.indexOf(prey)
      if (Math.random() < 0.6) global.REECE_TELL(it.who, reeceGamePick(global.REECE_COMPANY_LINES.caught).replace(/\{b\}/g, String(prey.who.getName().getString()).split(' ')[0]))
      return
    }
  }
  others.forEach(k => {
    let far = k.who.distanceToEntity(it.who)
    if (far > 7 && k.goal && global.REECE_DAYS_FAR(k.who, k.goal) > 1.5) return reeceGameRun(k, k.goal, 0.5, 0)
    if (far > 7) k.goal = around(k.who, 4)
    else if (!k.goal || global.REECE_DAYS_FAR(k.who, k.goal) < 1.5 || Math.hypot(k.goal[0] + 0.5 - it.who.x, k.goal[2] + 0.5 - it.who.z) < far) {
      let a = Math.atan2(k.who.z - it.who.z, k.who.x - it.who.x) + (Math.random() - 0.5) * 1.6
      k.goal = reeceGameSpot(level, g.place, k.who.x + Math.cos(a) * 6, k.who.z + Math.sin(a) * 6) || around(k.who, 5)
    }
    if (k.goal) reeceGameRun(k, k.goal, far > 7 ? 0.5 : 0.72, 0)
  })
}

ServerEvents.tick(event => {
  reeceGameTicks++
  if (!reeceGame || reeceGameTicks % 10) return
  try {
    reeceGameRound()
  } catch (e) {
    reeceGame = null
    if (reeceGameTicks > reeceGameQuiet) {
      console.error(`[reece] games failed: ${e}`)
      reeceGameQuiet = reeceGameTicks + 1200
    }
  }
})
