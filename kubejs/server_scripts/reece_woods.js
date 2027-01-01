// Tidies up after Reece's woodcutters: wood left hanging in the air, and leaves with no tree to hold them.
//
// Villager Workers fells a tree by following logs that touch face to face. Most big branches are joined at a corner, so they
// stay up there; and many of the town's leaves were set never to wither (persistent=true, tools/reece/trees.py), so they stay
// too. Dylan, 2027-01-01: "the woodcutters have issues leaving behind leaves and floating tree parts".
//
// Every six minutes each woodcutter's plots and the ground around it are looked over, a little each tick:
//   - a piece of wood (corners count) goes if nothing but air, leaves and plants touches it. Whatever stands on the ground, is
//     built into a house or has a lantern hanging from it is left alone
//   - leaves go if no standing wood is within seven leaves of them, and hardly any of them lie on something. Hedges and bushes stay
//   - only what hung there the round before as well: a tree that is just being felled is none of its business
// The wood goes to the wood store.
//
// `/kubejs custom_command reece_woods` starts a round at every plot and writes what it finds to the server log.

const REECE_WOODS_EVERY = 7200 // ticks between two rounds at the same plot
const REECE_WOODS_AROUND = 16 // blocks beyond the plot
const REECE_WOODS_DEEP = 14 // below the plot's own height
const REECE_WOODS_HIGH = 76 // from there up
const REECE_WOODS_WORK = 1000000 // ns a tick
const REECE_WOODS_AWAY = 30 // blocks taken away in one go, every other tick
const REECE_WOODS_LEAF = 7 // as far as leaves hold on to wood
const REECE_WOODS_LYING = 0.2 // touching the ground at more spots than this, per leaf, they are a bush
const REECE_WOODS_SOFT = /vine|lichen|snow$|cocoa|bee_nest|moss_carpet|hanging_roots|spanish_moss|mushroom$/

let $ReeceWoodsBlock = Java.loadClass('net.minecraft.world.level.block.Block')
let $ReeceWoodsMap = Java.loadClass('net.minecraft.world.level.levelgen.Heightmap$Types')
let $ReeceWoodsUtil = Java.loadClass('net.minecraft.Util')

let reeceWoodsKinds = {} // per block state number: 0 air or a plant, 1 leaves, 2 wood, 3 anything else
let reeceWoodsBefore = {} // per plot: what was loose the last time
let reeceWoodsRound = null // the one under way
let reeceWoodsQueue = []
let reeceWoodsGone = [] // to take away: [x, y, z, kind]
let reeceWoodsTicks = 0
let reeceWoodsQuiet = 0

function reeceWoodsPlots() { // each of them has two
  let plots = []
  global.REECE_ROSTER().workers.filter(w => w.entity === 'workers:lumberjack').forEach(w => global.REECE_WORK_AREAS(w).forEach((area, n) => {
    if (area.type === 'workers:lumberarea') plots.push({ id: `${w.id} ${n + 1}`, at: area.pos, size: area.size })
  }))
  return plots
}

function reeceWoodsKind(level, x, y, z) {
  let pos = new BlockPos(x, y, z)
  let number = $ReeceWoodsBlock.getId(level.getBlockState(pos))
  let kind = reeceWoodsKinds[number]
  if (kind === undefined) {
    let id = String(level.getBlock(pos).id)
    let name = id.split(':')[1]
    kind = /(^|_)air$/.test(name) ? 0 : /leaves$/.test(name) ? 1 : /_(log|wood|branch)$/.test(name) && name.indexOf('stripped') < 0 ? 2 : REECE_WOODS_SOFT.test(name) ? 0 : 3
    reeceWoodsKinds[number] = kind
  }
  return kind
}

function reeceWoodsStart(level, plot) {
  let wide = plot.size[0] + 2 * REECE_WOODS_AROUND
  let deep = plot.size[2] + 2 * REECE_WOODS_AROUND
  let r = { plot: plot, x: plot.at[0] - plot.size[0] + 1 - REECE_WOODS_AROUND, y: plot.at[1] - REECE_WOODS_DEEP, z: plot.at[2] - REECE_WOODS_AROUND,
    wide: wide, deep: deep, level: level, known: {}, wood: [], leaves: [], piece: {}, loose: {}, looseWood: 0, looseLeaves: 0, n: 0, step: 'look', far: {}, queue: [], head: 0, seen: {}, flood: null }
  r.whole = level.isLoaded(new BlockPos(r.x, r.y, r.z)) && level.isLoaded(new BlockPos(r.x + wide, r.y, r.z + deep)) &&
    level.isLoaded(new BlockPos(r.x + wide, r.y, r.z)) && level.isLoaded(new BlockPos(r.x, r.y, r.z + deep))
  return r
}

// a spot is one number: x + z * wide + y * wide * deep, counted from the corner
function reeceWoodsAt(r, spot) {
  let flat = r.wide * r.deep
  let y = Math.floor(spot / flat)
  let rest = spot - y * flat
  let z = Math.floor(rest / r.wide)
  return [rest - z * r.wide, y, z]
}

function reeceWoodsLook(r, spot) {
  let kind = r.known[spot]
  if (kind === undefined) {
    let [i, j, k] = reeceWoodsAt(r, spot)
    kind = r.known[spot] = reeceWoodsKind(r.level, r.x + i, r.y + j, r.z + k)
  }
  return kind
}

function reeceWoodsEdge(r, at) {
  return at[0] <= 0 || at[2] <= 0 || at[0] >= r.wide - 1 || at[2] >= r.deep - 1 || at[1] <= 0 || at[1] >= REECE_WOODS_HIGH - 1
}

// Everything of one kind that hangs together with a spot, a block each step: then done(all, touches, edge), with the number of
// places where it touches anything solid
function reeceWoodsFlood(r, from, kind, done) {
  r.seen[from] = true
  r.flood = { all: [from], n: 0, kind: kind, touches: 0, edge: false, done: done }
}

function reeceWoodsSpread(r) {
  let f = r.flood
  let flat = r.wide * r.deep
  let here = f.all[f.n++]
  if (here === undefined) {
    r.flood = null
    return f.done(f.all, f.touches, f.edge)
  }
  if (reeceWoodsEdge(r, reeceWoodsAt(r, here))) {
    f.edge = true
    return
  }
  for (let i = -1; i < 2; i++) {
    for (let j = -1; j < 2; j++) {
      for (let k = -1; k < 2; k++) {
        if (!i && !j && !k) continue
        let next = here + i + k * r.wide + j * flat
        let what = reeceWoodsLook(r, next)
        if (what === f.kind) {
          if (r.seen[next] || r.far[next] !== undefined) continue
          r.seen[next] = true
          f.all.push(next)
        } else if (what === 3 && Math.abs(i) + Math.abs(j) + Math.abs(k) === 1) f.touches++
      }
    }
  }
}

// one small step; false when this part is done
const REECE_WOODS_STEPS = {
  look: r => { // one column, from the top of the trees down to the ground or a roof
    if (r.n >= r.wide * r.deep) return false
    let i = r.n % r.wide
    let k = Math.floor(r.n / r.wide)
    r.n++
    let top = r.level.getHeight($ReeceWoodsMap.MOTION_BLOCKING, r.x + i, r.z + k) - 1 - r.y
    for (let j = Math.min(top, REECE_WOODS_HIGH - 1); j >= 0; j--) {
      let spot = i + k * r.wide + j * r.wide * r.deep
      let kind = reeceWoodsLook(r, spot)
      if (kind === 3) break
      if (kind === 2) r.wood.push(spot)
      else if (kind === 1) r.leaves.push(spot)
    }
    return true
  },
  wood: r => {
    if (r.n >= r.wood.length) return false
    let from = r.wood[r.n++]
    if (r.seen[from]) return true
    reeceWoodsFlood(r, from, 2, (all, touches, edge) => {
      if (touches || edge) return all.forEach(spot => r.queue.push(spot))
      all.forEach(spot => { r.loose[spot] = 2 })
      r.looseWood += all.length
    })
    return true
  },
  hold: r => { // from the standing wood outwards: the leaves it holds
    if (r.head >= r.queue.length) return false
    let here = r.queue[r.head++]
    let far = r.far[here] || 0 // the wood itself: 0
    if (far >= REECE_WOODS_LEAF || reeceWoodsEdge(r, reeceWoodsAt(r, here))) return true
    let flat = r.wide * r.deep
    ;[1, -1, r.wide, -r.wide, flat, -flat].forEach(d => {
      if (r.far[here + d] !== undefined || reeceWoodsLook(r, here + d) !== 1) return
      r.far[here + d] = far + 1
      r.queue.push(here + d)
    })
    return true
  },
  leaves: r => {
    if (r.n >= r.leaves.length) return false
    let from = r.leaves[r.n++]
    if (r.far[from] !== undefined || r.seen[from]) return true
    reeceWoodsFlood(r, from, 1, (all, touches, edge) => {
      if (edge || touches > all.length * REECE_WOODS_LYING) return
      all.forEach(spot => { r.loose[spot] = 1 })
      r.looseLeaves += all.length
    })
    return true
  },
}
const REECE_WOODS_ORDER = ['look', 'wood', 'hold', 'leaves']

function reeceWoodsEnd(r) {
  let before = reeceWoodsBefore[r.plot.id]
  let now = {}
  let taken = 0
  Object.keys(r.loose).forEach(spot => {
    now[spot] = r.loose[spot]
    if (!before || before[spot] !== r.loose[spot]) return
    let [i, j, k] = reeceWoodsAt(r, Number(spot))
    reeceWoodsGone.push([r.x + i, r.y + j, r.z + k, r.loose[spot]])
    taken++
  })
  reeceWoodsBefore[r.plot.id] = now
  if (taken || r.aloud) console.info(`[reece] woods ${r.plot.id}: ${r.looseWood} wood and ${r.looseLeaves} leaves hang loose, ${taken} go`)
}

function reeceWoodsTake(server) {
  let level = server.overworld()
  let wood = {}
  reeceWoodsGone.splice(0, REECE_WOODS_AWAY).forEach((spot, n) => {
    let [x, y, z, kind] = spot
    let pos = new BlockPos(x, y, z)
    if (!level.isLoaded(pos) || reeceWoodsKind(level, x, y, z) !== kind) return
    let id = String(level.getBlock(pos).id)
    if (kind === 2 && !/branch$/.test(id)) wood[id] = (wood[id] || 0) + 1
    if (n % 6 === 0) level.destroyBlock(pos, false) // a rustle now and then
    else level.removeBlock(pos, false)
  })
  for (let id in wood) global.REECE_STORE(server, Item.of(id, wood[id]), 'wood')
}

ServerEvents.customCommand('reece_woods', event => {
  reeceWoodsPlots().forEach(plot => reeceWoodsQueue.push({ plot: plot, aloud: true }))
})

ServerEvents.tick(event => {
  reeceWoodsTicks++
  let server = event.server
  try {
    if (reeceWoodsGone.length && reeceWoodsTicks % 2 === 0) return reeceWoodsTake(server)
    if (!reeceWoodsRound) {
      if (reeceWoodsTicks % 20) return
      if (!server.persistentData.getBoolean('reeceTown')) return
      let plots = reeceWoodsPlots()
      plots.forEach((plot, n) => {
        if (reeceWoodsTicks % REECE_WOODS_EVERY === Math.floor((n + 0.5) * REECE_WOODS_EVERY / plots.length / 20) * 20) reeceWoodsQueue.push({ plot: plot, aloud: false })
      })
      let next = reeceWoodsQueue.shift()
      if (!next) return
      let round = reeceWoodsStart(server.overworld(), next.plot)
      round.aloud = next.aloud
      if (round.whole) reeceWoodsRound = round
      return
    }
    let r = reeceWoodsRound
    let end = $ReeceWoodsUtil.getNanos() + REECE_WOODS_WORK
    while ($ReeceWoodsUtil.getNanos() < end) {
      if (r.flood) {
        reeceWoodsSpread(r)
        continue
      }
      if (REECE_WOODS_STEPS[r.step](r)) continue
      r.n = 0
      let after = REECE_WOODS_ORDER[REECE_WOODS_ORDER.indexOf(r.step) + 1]
      if (!after) {
        reeceWoodsRound = null
        return reeceWoodsEnd(r)
      }
      r.step = after
    }
  } catch (e) {
    reeceWoodsRound = null
    if (reeceWoodsTicks - reeceWoodsQuiet > 1200 || !reeceWoodsQuiet) {
      reeceWoodsQuiet = reeceWoodsTicks
      console.error(`[reece] woods: ${e}`)
    }
  }
})
