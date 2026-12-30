// Reece's town containers belong to the crew: players who aren't ops can't open or break them, so goods come
// from the merchant. Workers aren't players, so their own transfers are untouched, as are explosions, pistons and
// hoppers. Ops only:
//   /reece lockcheck x y z           is this block locked?
//   /reece lockprobe x y z <uuid> <survival|creative>
//                                    what would happen if that player right-clicked or broke it (changes nothing)
//
// Global:
//   REECE_LOCKED(dimension, x, y, z) true for a roster container, or the other half of a double chest with one

const REECE_LOCK_MESSAGE = "Reece's stores. Buy from the merchant."
// [dx, dz] one step clockwise from the way a chest faces: where a left half's partner is (a right half's is opposite)
const REECE_LOCK_CLOCKWISE = { north: [1, 0], east: [0, 1], south: [-1, 0], west: [0, -1] }

let reeceLockSet = null // 'x,y,z' of every roster container, read on first use

function reeceLockListed(x, y, z) {
  if (!reeceLockSet) {
    let set = {}
    global.REECE_ROSTER().containers.forEach(c => { set[`${c[0]},${c[1]},${c[2]}`] = true })
    reeceLockSet = set
  }
  return reeceLockSet[`${x},${y},${z}`] === true
}

global.REECE_LOCKED = (dimension, x, y, z) => {
  if (String(dimension) !== 'minecraft:overworld') return false
  if (reeceLockListed(x, y, z)) return true
  // a chest set against a town chest joins it and shows its contents, roster or not
  let properties = Utils.server.overworld().getBlock(x, y, z).properties
  let type = String(properties.get('type'))
  if (type !== 'left' && type !== 'right') return false
  let step = REECE_LOCK_CLOCKWISE[String(properties.get('facing'))]
  let sign = type === 'left' ? 1 : -1
  return reeceLockListed(x + sign * step[0], y, z + sign * step[1])
}

// ---- the lock ----

// Refuses anyone who isn't an op (creative mode included). Villager Workers already stops most clicks on containers
// inside its work areas; this also covers breaking and a chest half added outside them.
function reeceLockRefuse(event, action, tell) {
  let player = event.player
  if (!player || player.level.clientSide || player.hasPermissions(2)) return
  let block = event.block
  if (!global.REECE_LOCKED(player.level.dimension, block.x, block.y, block.z)) return
  if (tell) {
    player.tell(Text.red(REECE_LOCK_MESSAGE))
    console.info(`[reece] refused ${action} ${player.username} ${block.x} ${block.y} ${block.z}: ${REECE_LOCK_MESSAGE}`)
  }
  event.cancel()
}

// Workers refuses an op in survival too (only the area owner and creative ops get through), so open it for them.
// Breaking is left to the mod: a survival op switches to creative.
function reeceLockOpenForOp(event) {
  let player = event.player
  if (!player || player.level.clientSide || String(event.hand) !== 'MAIN_HAND') return
  if (!player.hasPermissions(2) || player.isCreative() || player.isSpectator() || player.isCrouching()) return
  let block = event.block
  if (!global.REECE_LOCKED(player.level.dimension, block.x, block.y, block.z)) return
  let menu = block.blockState.getMenuProvider(player.level, block.pos) // both halves of a double chest
  if (!menu) return
  player.openMenu(menu)
  event.cancel()
}

// both hands are refused; one message
BlockEvents.rightClicked(event => {
  reeceLockRefuse(event, 'open', String(event.hand) === 'MAIN_HAND')
  reeceLockOpenForOp(event)
})
BlockEvents.broken(event => reeceLockRefuse(event, 'break', true))

// ---- debug commands ----

// Fires Forge's own right-click and break events for a fake player. Nothing is broken, and a menu that opens is
// closed again. open=menu: the lock opened it itself; allowed: the click went through to the game.
function reeceLockProbe(level, pos, uuid, mode) {
  let $FakePlayerFactory = Java.loadClass('net.minecraftforge.common.util.FakePlayerFactory')
  let $GameProfile = Java.loadClass('com.mojang.authlib.GameProfile')
  let $ForgeHooks = Java.loadClass('net.minecraftforge.common.ForgeHooks')
  let $InteractionHand = Java.loadClass('net.minecraft.world.InteractionHand')
  let $BlockHitResult = Java.loadClass('net.minecraft.world.phys.BlockHitResult')
  let $Direction = Java.loadClass('net.minecraft.core.Direction')
  let $Vec3 = Java.loadClass('net.minecraft.world.phys.Vec3')
  let $GameType = Java.loadClass('net.minecraft.world.level.GameType')
  let $UUID = Java.loadClass('java.util.UUID')

  let player = $FakePlayerFactory.get(level, new $GameProfile($UUID.fromString(uuid), 'ReeceLockProbe'))
  let gameType = mode === 'creative' ? $GameType.CREATIVE : $GameType.SURVIVAL
  player.setGameMode(gameType)
  player.setPosition(pos.getX() + 0.5, pos.getY() + 1, pos.getZ() + 0.5)
  let hit = new $BlockHitResult(new $Vec3(pos.getX() + 0.5, pos.getY() + 1, pos.getZ() + 0.5), $Direction.UP, pos, false)
  let click = $ForgeHooks.onRightClickBlock(player, $InteractionHand.MAIN_HAND, pos, hit)
  let menu = player.containerMenu !== player.inventoryMenu
  if (menu) player.closeMenu()
  let broken = $ForgeHooks.onBlockBreakEvent(level, gameType, player, pos)
  let result = blocked => blocked ? 'blocked' : 'allowed'
  return `open=${menu ? 'menu' : result(click.isCanceled())} break=${result(broken < 0)}`
}

ServerEvents.commandRegistry(event => {
  let { commands: Commands, arguments: Arguments } = event
  let say = (ctx, text) => ctx.source.sendSuccess(Text.of(text), false)
  let position = () => Commands.argument('pos', Arguments.BLOCK_POS.create(event))
  // Brigadier merges this with the /reece in reece_setup.js
  event.register(Commands.literal('reece').requires(src => src.hasPermission(2))
    .then(Commands.literal('lockcheck').then(position().executes(ctx => {
      let pos = Arguments.BLOCK_POS.getResult(ctx, 'pos')
      let dimension = ctx.source.level.dimension
      let locked = global.REECE_LOCKED(dimension, pos.getX(), pos.getY(), pos.getZ())
      say(ctx, `lockcheck: ${locked ? 'locked' : 'open'}`)
      return 1
    })))
    .then(Commands.literal('lockprobe').then(position().then(Commands.argument('player', Arguments.WORD.create(event))
      .then(Commands.argument('mode', Arguments.WORD.create(event)).executes(ctx => {
        try {
          let pos = Arguments.BLOCK_POS.getResult(ctx, 'pos')
          let word = name => String(Arguments.WORD.getResult(ctx, name))
          say(ctx, `lockprobe: ${reeceLockProbe(ctx.source.level, pos, word('player'), word('mode'))}`)
        } catch (e) {
          console.error(`[reece] lockprobe failed: ${e}`)
          say(ctx, `lockprobe failed: ${e}`)
        }
        return 1
      }))))))
})
