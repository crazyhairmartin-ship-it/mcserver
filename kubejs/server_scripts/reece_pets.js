// The pets of Reece's families (reece_families.js): cats, dogs and hamsters. (No raccoons: Dylan wants those wild only.)
//
// By day a dog goes along with one of the family who is out of doors, a child if there is one about, and lies down when they
// stay in one place; a cat or a hamster keeps to the street in front of the house and sits where it pleases. In the evening, in the rain and
// when nobody is about, all of them go home and sit by the door. They belong to a villager, so no player can tame or lead them
// off; nothing can hurt them. One that is missing is brought back.
// Dylan, 2026-12-31: "can families get pets?"
//
// global.REECE_PET_OF('Agnes') is the name of the pet of Agnes's house, or ''. `/kubejs custom_command reece_pets` writes to the
// server log where they are.

const REECE_PETS = [ // family: whose names; home: the spot by the door
  { name: 'Bramble', kind: 'dog', family: ['Tansy', 'Benedict', 'Agnes'], home: [3526, 70, -4150], look: 'CollarColor:14b' },
  { name: 'Burdock', kind: 'dog', family: ['Robin', 'Tam', 'Gytha'], home: [3334, 70, -4087], look: 'CollarColor:11b' },
  { name: 'Bracken', kind: 'dog', family: ['Edlin', 'Winifred', 'Rowan'], home: [3315, 69, -4153], look: 'CollarColor:13b' },
  { name: 'Thistle', kind: 'cat', family: ['Wren', 'Florian', 'Cecily'], home: [3423, 64, -4087], look: 'variant:"minecraft:calico",CollarColor:3b' },
  { name: 'Mallow', kind: 'cat', family: ['Hazel', 'Doran', 'Sunniva'], home: [3355, 68, -4110], look: 'variant:"minecraft:white",CollarColor:10b' },
  { name: 'Soot', kind: 'cat', family: ['Ottilie', 'Quenna', 'Linden'], home: [3470, 69, -4164], look: 'variant:"minecraft:british_shorthair",CollarColor:1b' },
  { name: 'Nutmeg', kind: 'hamster', family: ['Bryn', 'Una', 'Garrick'], home: [3303, 69, -4130], look: 'HamsterGenome:{basePaletteId:"cream",wildOverlayPattern:0,breedingOverlayPattern:0,eyeGenotype:0}' },
  { name: 'Dumpling', kind: 'hamster', family: ['Colm', 'Pernel', 'Yorick'], home: [3424, 64, -4136], look: 'HamsterGenome:{basePaletteId:"white",wildOverlayPattern:0,breedingOverlayPattern:0,eyeGenotype:0}' },
  { name: 'Teasel', kind: 'hamster', family: ['Eloise', 'Isemay'], home: [3417, 63, -4096], look: 'HamsterGenome:{basePaletteId:"dark_gray",wildOverlayPattern:0,breedingOverlayPattern:0,eyeGenotype:0}' },
  { name: 'Crumb', kind: 'cat', family: ['Posy', 'Thurstan', 'Marjory'], home: [3505, 70, -4160], look: 'variant:"minecraft:red",CollarColor:5b' },
]
const REECE_PET_TYPES = { dog: 'minecraft:wolf', cat: 'minecraft:cat', hamster: 'adorablehamsterpets:hamster' }
const REECE_PET_HOURS = [1000, 11800]
const REECE_PET_FOLLOW = 40 // a dog joins whoever of the family is this near
const REECE_PET_ROAM = { cat: 9, hamster: 5 } // from the door; a dog goes along with somebody
const REECE_PET_LOST = 64 // further than this from home with nobody of theirs near: fetched
const REECE_PET_OWNER = '[I;1380271939,1380271939,1380271939,1380271939]' // nobody's: not a player

let $ReecePetParser = Java.loadClass('net.minecraft.nbt.TagParser')
let reecePetTicks = 0
let reecePetQuiet = 0
let reecePetsHere = {} // by name: the animal
let reecePetFolk = {} // by first name: who it is
let reecePetDoes = {} // by name: { sit, until, spot }
let reecePetGone = {} // by name: for how many rounds
let reecePetFamily = {}
REECE_PETS.forEach(pet => pet.family.forEach(one => { reecePetFamily[one] = pet.name }))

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
  level.getEntities().forEach(e => {
    if (!e.isAlive()) return
    if (e.tags.contains('reece_pet')) {
      let name = String(e.getName().getString())
      if (here[name]) e.discard() // one of each
      else {
        here[name] = e
        global.REECE_MANNERS(e) // reece_wildlife.js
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

function reecePetNew(level, pet) {
  let animal = level.createEntity(REECE_PET_TYPES[pet.kind])
  animal.mergeNbt($ReecePetParser.parseTag(`{PersistenceRequired:1b,Invulnerable:1b,Tags:["reece_pet"],Owner:${REECE_PET_OWNER},${pet.look}}`))
  animal.setPosition(pet.home[0] + 0.5, pet.home[1], pet.home[2] + 0.5)
  animal.setCustomName(Text.of(pet.name))
  animal.spawn()
  console.info(`[reece] ${pet.name} the ${pet.kind} is at home`)
}

function reecePetStep(level, pet, animal, hour, dry) {
  let does = reecePetDoes[pet.name] || (reecePetDoes[pet.name] = { until: 0 })
  if (animal.isPassenger() || animal.isLeashed()) return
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

ServerEvents.customCommand('reece_pets', event => {
  REECE_PETS.forEach(pet => {
    let animal = reecePetsHere[pet.name]
    console.info(`[reece] ${pet.name} the ${pet.kind}: ${animal ? `${Math.floor(animal.x)} ${Math.floor(animal.y)} ${Math.floor(animal.z)}${animal.isOrderedToSit() ? ', sitting' : ''}, ${Math.round(reecePetFar(animal, pet.home))} from home` : 'not here'}`)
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
