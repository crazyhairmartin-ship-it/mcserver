// Hiring at the Hunters' Lodge: what the noble offers, and two op-only probes for testing that run the mod's own code
// (a client can't be scripted to press Hire):
//   /reece hiretest <villager uuid> <recruit type>   the noble hires, with a client having picked that villager
//   /reece nobletest <villager uuid>                 the mod tries to make that villager a noble
// Both use the villager up, so they refuse any that isn't tagged reece_hiretest (hiretest: or reece_hireling).
// Quest characters are kept out of both by fotfskills (MessageHireFromNobleVillagerMixin, VillagerEventsMixin).

const REECE_HIRE_USES = 5 // of each offer; the mod restores one every 10 minutes

// Every soldier and worker Recruits and Villager Workers register, on the noble. A noble normally has one random
// trader type and gains offers as it levels; this one starts at the top level, so it never adds any on its own.
// Setup calls this again each time, which also refills the uses.
global.REECE_NOBLE_OFFERS = noble => {
  let $Registry = Java.loadClass('com.talhanation.recruits.world.RecruitsHireTradesRegistry')
  let costs = {}
  $Registry.getAllTraderTypes().forEach(traderType => {
    for (let level = 1; level <= 5; level++) {
      $Registry.getTrades(traderType, level).forEach(trade => { costs[String(trade.resourceLocation)] = trade.cost })
    }
  })
  let trades = Object.keys(costs).sort().map(id =>
    `{recruitType:"${id}",cost:${costs[id]},maxUses:${REECE_HIRE_USES},uses:${REECE_HIRE_USES}}`)
  noble.mergeNbt(Java.loadClass('net.minecraft.nbt.TagParser')
    .parseTag(`{TraderLevel:5,TraderProgress:100,Trades:{Trades:[${trades.join(',')}]}}`))
  return trades.length
}

// The villager with this UUID, or null.
function reeceVillager(server, uuid) {
  let found = null
  server.overworld().getEntities().forEach(e => {
    if (e.isAlive() && String(e.uuid) === uuid && String(e.type) === 'minecraft:villager') found = e
  })
  return found
}

// A stand-in player beside the noble with 64 emeralds presses Hire. Returns what they paid.
function reeceHireProbe(server, noble, villager, type) {
  let $FakePlayerFactory = Java.loadClass('net.minecraftforge.common.util.FakePlayerFactory')
  let $GameProfile = Java.loadClass('com.mojang.authlib.GameProfile')
  let $UUID = Java.loadClass('java.util.UUID')
  let $GameType = Java.loadClass('net.minecraft.world.level.GameType')
  let $ResourceLocation = Java.loadClass('net.minecraft.resources.ResourceLocation')
  let $Registry = Java.loadClass('com.talhanation.recruits.world.RecruitsHireTradesRegistry')
  let $Group = Java.loadClass('com.talhanation.recruits.world.RecruitsGroup')
  let $Hire = Java.loadClass('com.talhanation.recruits.network.MessageHireFromNobleVillager')

  let level = server.overworld()
  let trade = $Registry.getByResourceLocation(new $ResourceLocation(type))
  if (!trade) return 'no such trade'
  let uuid = $UUID.fromString('00000000-0000-4000-8000-00000000c0de')
  let player = $FakePlayerFactory.get(level, new $GameProfile(uuid, 'ReeceHireProbe'))
  player.setGameMode($GameType.SURVIVAL)
  player.setPosition(noble.x, noble.y, noble.z + 1)
  player.inventory.clearContent()
  player.inventory.setItem(0, Item.of('minecraft:emerald', 64))
  let group = new $Group('ReeceProbe', player, 0)
  let message = new $Hire(noble.uuid, villager.uuid, trade, group, true, false)
  message.createRecruit(level, villager, noble, player, group)
  let left = 0
  for (let slot = 0; slot < player.inventory.getContainerSize(); slot++) {
    let stack = player.inventory.getItem(slot)
    if (String(stack.id) === 'minecraft:emerald') left += stack.count
  }
  player.inventory.clearContent()
  return `paid=${64 - left}`
}

ServerEvents.commandRegistry(event => {
  let { commands: Commands, arguments: Arguments } = event
  let say = (ctx, text) => ctx.source.sendSuccess(Text.of(text), false)
  let word = name => Commands.argument(name, Arguments.STRING.create(event))
  let probe = (tags, action) => ctx => {
    let server = ctx.source.server
    let villager = reeceVillager(server, String(Arguments.STRING.getResult(ctx, 'villager')))
    if (!villager) say(ctx, 'no such villager')
    else if (!tags.some(tag => villager.tags.contains(tag))) say(ctx, `refused: not tagged ${tags.join(' or ')}`)
    else {
      try {
        say(ctx, action(ctx, server, villager))
      } catch (e) {
        console.error(`[reece] probe failed: ${e}`)
        say(ctx, `probe failed: ${e}`)
      }
    }
    return 1
  }
  // Brigadier merges this with the /reece in reece_setup.js
  event.register(Commands.literal('reece').requires(src => src.hasPermission(2))
    .then(Commands.literal('hiretest').then(word('villager').then(
      Commands.argument('type', Arguments.GREEDY_STRING.create(event)).executes(probe(['reece_hiretest', 'reece_hireling'], (ctx, server, villager) => {
        let noble = null
        server.overworld().getEntities().forEach(e => {
          if (e.tags.contains('reece_noble')) noble = e
        })
        if (!noble) return 'no noble'
        return 'hiretest: ' + reeceHireProbe(server, noble, villager,
          String(Arguments.GREEDY_STRING.getResult(ctx, 'type')))
      })))))
    .then(Commands.literal('nobletest').then(word('villager').executes(probe(['reece_hiretest'], (ctx, server, villager) => {
      Java.loadClass('com.talhanation.recruits.VillagerEvents').createNobleVillager(villager)
      return 'nobletest done'
    })))))
})
