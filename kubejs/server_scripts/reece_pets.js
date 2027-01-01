// The pets of Reece's families (reece_families.js): cats, dogs and hamsters. (No raccoons: Dylan wants those wild only.)
//
// By day a dog goes along with one of the family who is out of doors, a child if there is one about, and lies down when they
// stay in one place; a cat keeps to the street in front of the house and sits where it pleases. In the evening, in the rain and
// when nobody is about, all of them go home and sit by the door. They belong to a villager, so no player can tame or lead them
// off; nothing can hurt them. One that is missing is brought back.
// A hamster never leaves the house: it runs about in the bedroom of the child it belongs to, wherever the bed is moved.
// Dylan, 2026-12-31: "can families get pets?", "keep hamsters inside", "try and only give them to familys with kids"
//
// Whoever is first in `family` is the owner; the tooltip (Jade) says so once tools/reece/pet_owners.py has told the server
// their name.
//
// global.REECE_PET_OF('Agnes') is the name of the pet of Agnes's house, or ''. `/kubejs custom_command reece_pets` writes to the
// server log where they are.

const REECE_PETS = [ // family: whose names, the owner first; home: the spot by the door (a hamster's: if the child has no bed)
  { name: 'Bramble', kind: 'dog', family: ['Tansy', 'Benedict', 'Agnes'], home: [3526, 70, -4150], look: 'CollarColor:14b' },
  { name: 'Burdock', kind: 'dog', family: ['Robin', 'Tam', 'Gytha'], home: [3334, 70, -4087], look: 'CollarColor:11b' },
  { name: 'Bracken', kind: 'dog', family: ['Edlin', 'Winifred', 'Rowan'], home: [3315, 69, -4153], look: 'CollarColor:13b' },
  { name: 'Thistle', kind: 'cat', family: ['Wren', 'Florian', 'Cecily'], home: [3423, 64, -4087], look: 'variant:"minecraft:calico",CollarColor:3b' },
  { name: 'Mallow', kind: 'cat', family: ['Hazel', 'Doran', 'Sunniva'], home: [3355, 68, -4110], look: 'variant:"minecraft:white",CollarColor:10b' },
  { name: 'Soot', kind: 'cat', family: ['Ottilie', 'Quenna', 'Linden'], home: [3470, 69, -4164], look: 'variant:"minecraft:british_shorthair",CollarColor:1b' },
  { name: 'Nutmeg', kind: 'hamster', family: ['Bryn', 'Una', 'Garrick'], home: [3300, 75, -4127], look: 'HamsterGenome:{basePaletteId:"cream",wildOverlayPattern:0,breedingOverlayPattern:0,eyeGenotype:0}' },
  { name: 'Dumpling', kind: 'hamster', family: ['Colm', 'Pernel', 'Yorick'], home: [3426, 69, -4134], look: 'HamsterGenome:{basePaletteId:"white",wildOverlayPattern:0,breedingOverlayPattern:0,eyeGenotype:0}' },
  { name: 'Teasel', kind: 'hamster', family: ['Tam', 'Gytha', 'Robin'], home: [3341, 72, -4104], look: 'HamsterGenome:{basePaletteId:"dark_gray",wildOverlayPattern:0,breedingOverlayPattern:0,eyeGenotype:0}' },
  { name: 'Crumb', kind: 'cat', family: ['Posy', 'Thurstan', 'Marjory'], home: [3505, 70, -4160], look: 'variant:"minecraft:red",CollarColor:5b' },
]
const REECE_PET_TYPES = { dog: 'minecraft:wolf', cat: 'minecraft:cat', hamster: 'adorablehamsterpets:hamster' }
const REECE_PET_HOURS = [1000, 11800]
const REECE_PET_FOLLOW = 40 // a dog joins whoever of the family is this near
const REECE_PET_ROAM = { cat: 9, hamster: 4 } // from home; a dog goes along with somebody
const REECE_PET_LOST = 64 // further than this from home with nobody of theirs near: fetched
const REECE_PET_OWNER = '52656563-6500-4000-8000-' // and the owner's name in numbers: not a player
const REECE_PET_ASCII = '@ABCDEFGHIJKLMNOPQRSTUVWXYZ[_]^-`abcdefghijklmnopqrstuvwxyz' // from 64 on
const REECE_PET_OUT = 5 // looks at a hamster that got out before it is put back

let $ReecePetParser = Java.loadClass('net.minecraft.nbt.TagParser')
let reecePetTicks = 0
let reecePetQuiet = 0
let reecePetsHere = {} // by name: the animal
let reecePetFolk = {} // by first name: who it is
let reecePetDoes = {} // by name: { sit, until, spot }
let reecePetGone = {} // by name: for how many rounds
let reecePetFamily = {}
REECE_PETS.forEach(pet => pet.family.forEach(one => { if (!reecePetFamily[one] || one === pet.family[0]) reecePetFamily[one] = pet.name }))

// tools/reece/pet_owners.py makes the same of the name.
function reecePetOwner(pet) {
  let hex = ''
  for (let n = 0; n < 6; n++) {
    let code = n < pet.family[0].length ? REECE_PET_ASCII.indexOf(pet.family[0].charAt(n)) + 64 : 0
    hex += '0123456789abcdef'.charAt(Math.floor(code / 16)) + '0123456789abcdef'.charAt(code % 16)
  }
  return REECE_PET_OWNER + hex
}

global.REECE_PET_OF = name => reecePetFamily[name] || ''
global.REECE_PET_KIND = name => (REECE_PETS.filter(pet => pet.name === name)[0] || { kind: '' }).kind

function reecePetFar(e, at) {
  return Math.hypot(e.x - at[0] - 0.5, e.z - at[2] - 0.5) + Math.max(0, Math.abs(e.y - at[1]) - 1.5)
}

function reecePetSit(animal, sit) {
  if (animal.isOrderedToSit() === sit) return
  if (String(animal.type) === REECE_PET_TYPES.hamster) animal.setSitting(sit, true)
  else {
    animal.setOrderedToSit(sit)
    animal.setInSittingPose(sit)
  }
  if (sit) animal.getNavigation().stop()
}

function reecePetGo(animal, at, speed) {
  reecePetSit(animal, false)
  animal.getNavigation().moveTo(at[0] + 0.5, at[1], at[2] + 0.5, speed)
}

function reecePetRoll(level) {
  let here = {}
  let folk = {}
  let wanted = {}
  REECE_PETS.forEach(pet => pet.family.forEach(one => { wanted[one] = true }))
  global.REECE_FOLK(level).forEach(e => {
    if (!e.isAlive()) return
    if (e.tags.contains('reece_pet')) {
      let name = String(e.getName().getString())
      if (here[name]) e.discard() // one of each
      else {
        here[name] = e
        global.REECE_MANNERS(e) // reece_wildlife.js
        let pet = REECE_PETS.filter(one => one.name === name)[0]
        if (!pet) e.discard() // no longer anyone's
        else if (String(e.getOwnerUUID()) !== reecePetOwner(pet)) e.setOwnerUUID(reecePetOwner(pet))
      }
    } else if (e.tags.contains('reece_resident') || e.tags.contains('reece_child') || e.tags.contains('reece_worker')) {
      let words = String(e.getName().getString()).split(' ')
      let name = e.tags.contains('reece_worker') ? words[words.length - 1] : words[0]
      if (wanted[name]) folk[name] = e
    }
  })
  reecePetsHere = here
  reecePetFolk = folk
}

// A free spot on the floor next to the child's bed.
function reecePetRoom(level, pet) {
  let bed = (reeceBeds[pet.family[0]] || {}).bed || pet.home
  for (let reach = 1; reach <= 3; reach++) {
    for (let x = -reach; x <= reach; x++) for (let z = -reach; z <= reach; z++) {
      let spot = global.REECE_OPEN_SPOT(level, bed[0] + x, bed[1], bed[2] + z)
      if (spot && spot[1] === bed[1] && !level.canSeeSky(new BlockPos(spot[0], spot[1] + 1, spot[2]))) return spot
    }
  }
  return pet.home
}

function reecePetIndoors(level, pet, animal, does) {
  let home = reecePetRoom(level, pet)
  let under = new BlockPos(Math.floor(animal.x), Math.floor(animal.y + 1.2), Math.floor(animal.z))
  if (level.canSeeSky(under) || reecePetFar(animal, home) > REECE_PET_ROAM.hamster + 4) {
    does.out = (does.out || 0) + 1
    if (does.out <= REECE_PET_OUT) return reecePetGo(animal, home, 1)
    animal.getNavigation().stop()
    animal.setPosition(home[0] + 0.5, home[1], home[2] + 0.5)
  }
  does.out = 0
  if (reecePetTicks < does.until) return
  does.until = reecePetTicks + 120 + Math.floor(Math.random() * 400)
  if (Math.random() < 0.45) return reecePetSit(animal, true)
  let roam = REECE_PET_ROAM.hamster
  for (let n = 0; n < 12; n++) {
    let turn = () => Math.floor(Math.random() * (2 * roam + 1)) - roam
    let spot = global.REECE_OPEN_SPOT(level, home[0] + turn(), home[1], home[2] + turn())
    if (!spot || spot[1] !== home[1] || level.canSeeSky(new BlockPos(spot[0], spot[1] + 1, spot[2]))) continue
    reecePetSit(animal, false)
    let path = animal.getNavigation().createPath(spot[0] + 0.5, spot[1], spot[2] + 0.5, 0)
    if (path && path.canReach() && path.getNodeCount() <= 2 * roam) return reecePetGo(animal, spot, 0.8) // not round by the street
  }
}

function reecePetNew(level, pet) {
  let animal = level.createEntity(REECE_PET_TYPES[pet.kind])
  animal.mergeNbt($ReecePetParser.parseTag(`{PersistenceRequired:1b,Invulnerable:1b,Tags:["reece_pet"],Owner:"${reecePetOwner(pet)}",${pet.look}}`))
  let home = pet.kind === 'hamster' ? reecePetRoom(level, pet) : pet.home
  animal.setPosition(home[0] + 0.5, home[1], home[2] + 0.5)
  animal.setCustomName(Text.of(pet.name))
  animal.spawn()
  console.info(`[reece] ${pet.name} the ${pet.kind} is at home`)
}

function reecePetStep(level, pet, animal, hour, dry) {
  let does = reecePetDoes[pet.name] || (reecePetDoes[pet.name] = { until: 0 })
  if (animal.isPassenger() || animal.isLeashed()) return
  if (pet.kind === 'hamster') return reecePetIndoors(level, pet, animal, does)
  let out = dry && hour >= REECE_PET_HOURS[0] && hour < REECE_PET_HOURS[1]
  let friend = null
  if (out && !REECE_PET_ROAM[pet.kind]) {
    friend = pet.family.map(one => reecePetFolk[one]).filter(who => who && who.isAlive() && !who.isRemoved() && !who.isSleeping() && who.y > 56 && who.distanceToEntity(animal) < REECE_PET_FOLLOW &&
      level.canSeeSky(new BlockPos(Math.floor(who.x), Math.floor(who.y + 1), Math.floor(who.z))))[0]
  }
  if (friend) {
    let far = friend.distanceToEntity(animal)
    if (far > 4.5) {
      does.still = 0
      reecePetSit(animal, false)
      animal.getNavigation().moveTo(friend, far > 12 ? 1.25 : 1)
    } else if (++does.still > 4) reecePetSit(animal, true) // they are staying a while
    return
  }
  let far = reecePetFar(animal, pet.home)
  if (far > REECE_PET_LOST && !level.getPlayers().some(p => p.distanceToEntity(animal) < 24)) {
    animal.getNavigation().stop()
    animal.setPosition(pet.home[0] + 0.5, pet.home[1], pet.home[2] + 0.5)
    return
  }
  if (out && REECE_PET_ROAM[pet.kind]) {
    let roam = REECE_PET_ROAM[pet.kind]
    if (reecePetTicks < does.until) return
    does.until = reecePetTicks + 200 + Math.floor(Math.random() * 600)
    if (far > roam + 3) return reecePetGo(animal, pet.home, 0.9)
    if (Math.random() < 0.55) return reecePetSit(animal, true)
    for (let n = 0; n < 8; n++) {
      let turn = () => Math.floor(Math.random() * (2 * roam + 1)) - roam
      let spot = global.REECE_OPEN_SPOT(level, pet.home[0] + turn(), pet.home[1], pet.home[2] + turn())
      if (spot) return reecePetGo(animal, spot, 0.7)
    }
    return
  }
  if (far > 2.5) {
    if (animal.getNavigation().isDone()) reecePetGo(animal, pet.home, 1)
  } else reecePetSit(animal, true)
}

function reecePetOwnerName(pet) {
  return pet.family[0] + ' ' + (reeceBeds[pet.family[0]] || { surname: '' }).surname
}

ServerEvents.customCommand('reece_pets', event => {
  REECE_PETS.forEach(pet => {
    let animal = reecePetsHere[pet.name]
    console.info(`[reece] ${pet.name} the ${pet.kind}: ${animal ? `${Math.floor(animal.x)} ${Math.floor(animal.y)} ${Math.floor(animal.z)}${animal.isOrderedToSit() ? ', sitting' : ''}, ${Math.round(reecePetFar(animal, pet.kind === 'hamster' ? reecePetRoom(animal.level, pet) : pet.home))} from home, ${reecePetOwnerName(pet)}'s` : 'not here'}`)
  })
})

ServerEvents.tick(event => {
  if (++reecePetTicks % 40 !== 7) return
  let server = event.server
  if (!server.persistentData.getBoolean('reeceTown')) return
  try {
    let level = server.overworld()
    if (reecePetTicks % 200 === 7) reecePetRoll(level)
    let hour = Number(level.getDayTime()) % 24000
    let dry = !level.isRaining()
    REECE_PETS.forEach(pet => {
      let animal = reecePetsHere[pet.name]
      if (animal && animal.isAlive() && !animal.isRemoved()) {
        reecePetGone[pet.name] = 0
        return reecePetStep(level, pet, animal, hour, dry)
      }
      // Not missing while the part of the town it may be in isn't loaded.
      if (reecePetTicks % 200 !== 7 || global.REECE_ROSTER().residents.some(home => !level.isLoaded(new BlockPos(home[0], home[1], home[2])))) return
      reecePetGone[pet.name] = (reecePetGone[pet.name] || 0) + 1
      if (reecePetGone[pet.name] < 6) return
      reecePetGone[pet.name] = 0
      reecePetNew(level, pet)
    })
  } catch (e) {
    if (reecePetTicks > reecePetQuiet) console.error(`[reece] pets failed: ${e}`)
    if (reecePetTicks > reecePetQuiet) reecePetQuiet = reecePetTicks + 1200
  }
})
