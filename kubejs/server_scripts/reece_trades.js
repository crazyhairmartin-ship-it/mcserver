// What everyone in Reece does for a living, and that it stays so; and no children but the town's own.
//
// The residents are plain villagers. Left alone they take up whatever workstation is free, lose it again and take another: the
// school's teacher turned into a beekeeper, and the outfit changed along with it. Here each has one trade by first name, in keeping
// with their shop, their kin and their name. A villager with some experience never gives up a trade, so theirs is topped up too.
// None is a farmer: a villager farmer would reap the fields of the town's own workers.
// Dylan, 2027-01-01: "characters are also changing occupation and appearance", "make sure named villagers arent picking up professions".
//
// They also had children of their own accord, nameless ones who grew up and stayed. A villager who just had a child waits a
// while before the next, so everyone grown in town is kept waiting. Villagers anywhere else do as they like.
// Dylan, 2027-01-01: "theres a lot of vanilla villagers spawning".
//
// `/kubejs custom_command reece_trades` writes to the server log who does what.

const REECE_TRADES = {
  Thurstan: 'minecraft:librarian', // the teacher (REECE_TEACHER in reece_days.js)
  Harding: 'minecraft:librarian', // The Turned Leaf
  Mabel: 'vinery:winemaker', Radulf: 'vinery:winemaker', // The Crooked Cork
  Ottilie: 'meadow:cheesemaker', // The Ripe Wheel
  Florian: 'meadow:cheesemaker', // The Merry Churn: it is all milk
  Eloise: 'minecraft:cleric', // The Singing Kettle: herbs
  Ivy: 'friendsandfoes:beekeeper', // Petal & Thorn
  Sunniva: 'domesticationinnovation:animal_tamer', // Paw & Whisker
  Winifred: 'minecraft:cleric', // Mother Rue's child
  Cecily: 'minecraft:cartographer', // kin of Ilse Varr
  Gytha: 'minecraft:fisherman', // kin of the ferryman
  Una: 'minecraft:toolsmith', // kin of the guildmaster
  Leofric: 'minecraft:fletcher', // Old Tobiah's child
  Aldith: 'minecraft:armorer', // kin of the bounty master
  Doran: 'minecraft:mason', // kin of the master joiner
  Wystan: 'minecraft:shepherd', Perkin: 'minecraft:leatherworker', // Nell the weaver's children
  Agnes: 'minecraft:shepherd', Benedict: 'minecraft:butcher',
  Quenna: 'butterflies:lepidopterist', Yorick: 'friendsandfoes:beekeeper', Halden: 'minecraft:leatherworker',
  Vidar: 'minecraft:fisherman', Ysolt: 'minecraft:shepherd',
}
const REECE_TRADES_ROUND = 600
const REECE_CHILD_WAIT = 24000

let $ReeceTradeList = Java.loadClass('net.minecraft.core.registries.BuiltInRegistries').VILLAGER_PROFESSION
let $ReeceTradeId = Java.loadClass('net.minecraft.resources.ResourceLocation')
let $ReeceTradeMemory = Java.loadClass('net.minecraft.world.entity.ai.memory.MemoryModuleType')
let reeceTradeTicks = 0
let reeceTradeQuiet = 0

function reeceTradeNow(who) {
  return String($ReeceTradeList.getKey(who.getVillagerData().getProfession()))
}

function reeceTradeKeep(level, who) {
  let trade = REECE_TRADES[String(who.getName().getString()).split(' ')[0]]
  if (!trade) return
  if (who.getVillagerXp() < 1) who.setVillagerXp(1)
  let now = reeceTradeNow(who)
  if (now === trade || who.isSleeping() || who.isTrading()) return
  let id = new $ReeceTradeId(trade)
  if (!$ReeceTradeList.containsKey(id)) return console.error(`[reece] no such trade: ${trade}`)
  let brain = who.getBrain()
  ;[$ReeceTradeMemory.JOB_SITE, $ReeceTradeMemory.POTENTIAL_JOB_SITE].forEach(memory => {
    if (!brain.getMemory(memory).isPresent()) return
    who.releasePoi(memory)
    brain.eraseMemory(memory)
  })
  let minding = who.persistentData.contains(REECE_KEEPER_OWN) // behind their counter: the shop's goods are out (reece_keepers.js)
  if (minding) global.REECE_KEEPER_OFFERS(who, null)
  who.setVillagerData(who.getVillagerData().setProfession($ReeceTradeList.get(id)).setLevel(1))
  who.refreshBrain(level) // it still holds the old trade's errands
  if (minding) global.REECE_KEEPER_OFFERS(who, reeceKeeperOf(who).trades)
  console.info(`[reece] ${who.getName().getString()} is a ${trade.split(':')[1]} again, was ${now.split(':')[1]}`)
}

function reeceTradeRound(level) {
  let ground = global.REECE_GROUND()
  global.CREATURES_OF(level, 'minecraft:villager').forEach(who => {
    if (!who.isAlive()) return
    if (who.tags.contains('reece_resident')) reeceTradeKeep(level, who)
    let age = who.getAge()
    if (age >= 0 && age < REECE_CHILD_WAIT / 2 && (who.tags.contains('reece_hireling') || reeceOverTown(level, who.x, who.z, ground))) who.setAge(REECE_CHILD_WAIT)
  })
}

ServerEvents.tick(event => {
  if (++reeceTradeTicks % REECE_TRADES_ROUND !== 90 || !event.server.persistentData.getBoolean('reeceTown')) return
  try {
    reeceTradeRound(event.server.overworld())
  } catch (e) {
    if (reeceTradeTicks > reeceTradeQuiet) console.error(`[reece] trades failed: ${e} (line ${e.lineNumber})`)
    if (reeceTradeTicks > reeceTradeQuiet) reeceTradeQuiet = reeceTradeTicks + 6000
  }
})

ServerEvents.customCommand('reece_trades', event => {
  global.CREATURES_OF(event.server.overworld(), 'minecraft:villager').forEach(who => {
    if (who.tags.contains('reece_resident')) console.info(`[reece] ${who.getName().getString()}: ${reeceTradeNow(who)}, experience ${who.getVillagerXp()}, next child ${who.getAge()}`)
  })
})
