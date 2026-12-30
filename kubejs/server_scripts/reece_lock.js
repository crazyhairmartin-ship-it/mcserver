// Reece's town containers belong to the crew: players who aren't ops can't open or break them, or place anything
// against them, so goods come from the merchant. Workers aren't players, so their own transfers are untouched, as
// are explosions, pistons and hoppers already in place. Ops only:
//   /reece lockcheck x y z           is this block locked?
//   /reece lockprobe x y z <uuid> <survival|creative>
//                                    what would happen if that player right-clicked or broke it (changes nothing)
//   /reece lockplace x y z <uuid> <survival|creative> <north|south|east|west> <item>
//                                    could that player place that item there? (removes it again)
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

// a worker's home area (3 wide, 4 high, 3 deep, from its position west, up and south), with a block to spare
function reeceLockInHome(x, y, z) {
  return global.REECE_ROSTER().workers.some(w => x <= w.home[0] + 1 && x >= w.home[0] - 3 &&
    y >= w.home[1] - 1 && y <= w.home[1] + 4 && z >= w.home[2] - 1 && z <= w.home[2] + 3)
}

// The workers live in the village's own houses, and Workers keeps everyone out of any container in a home. Only the
// roster containers are the crew's, so the houses' other chests and furnaces stay usable: use the block for the
// player, the way the game would have (a loot chest still gives each player their own loot).
function reeceLockUseInHome(event) {
  let player = event.player
  if (!player || player.level.clientSide || String(event.hand) !== 'MAIN_HAND') return
  if (player.isSpectator() || player.isCrouching() || (player.isCreative() && player.hasPermissions(2))) return
  let block = event.block
  if (String(player.level.dimension) !== 'minecraft:overworld' || !reeceLockInHome(block.x, block.y, block.z)) return
  if (global.REECE_LOCKED(player.level.dimension, block.x, block.y, block.z)) return
  let $Container = Java.loadClass('net.minecraft.world.Container')
  if (!(player.level.getBlockEntity(block.pos) instanceof $Container)) return
  let $BlockHitResult = Java.loadClass('net.minecraft.world.phys.BlockHitResult')
  let $Direction = Java.loadClass('net.minecraft.core.Direction')
  let $Vec3 = Java.loadClass('net.minecraft.world.phys.Vec3')
  let $InteractionHand = Java.loadClass('net.minecraft.world.InteractionHand')
  let hit = new $BlockHitResult(new $Vec3(block.x + 0.5, block.y + 0.5, block.z + 0.5), $Direction.UP, block.pos, false)
  block.blockState.use(player.level, player, $InteractionHand.MAIN_HAND, hit)
  event.cancel()
}

// both hands are refused; one message
BlockEvents.rightClicked(event => {
  reeceLockRefuse(event, 'open', String(event.hand) === 'MAIN_HAND')
  reeceLockOpenForOp(event)
  reeceLockUseInHome(event)
})
BlockEvents.broken(event => reeceLockRefuse(event, 'break', true))

// Nothing goes against a town container either: a hopper under it, a storage mod's connector beside it or a chest
// joined to it would all get the goods out.
const REECE_LOCK_FACES = [[0, -1, 0], [0, 1, 0], [-1, 0, 0], [1, 0, 0], [0, 0, -1], [0, 0, 1]]

BlockEvents.placed(event => {
  let player = event.player
  if (!player || player.level.clientSide || player.hasPermissions(2)) return
  let block = event.block
  let dimension = player.level.dimension
  if (!REECE_LOCK_FACES.some(f => global.REECE_LOCKED(dimension, block.x + f[0], block.y + f[1], block.z + f[2]))) return
  player.tell(Text.red(REECE_LOCK_MESSAGE))
  console.info(`[reece] refused place ${player.username} ${block.x} ${block.y} ${block.z}: ${REECE_LOCK_MESSAGE}`)
  event.cancel()
})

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

// Has a fake player really place an item into an empty block, so the game's own place event decides, then takes
// the block away again. A chest is placed facing `facing`, so it joins a town chest beside it.
function reeceLockPlace(level, pos, uuid, mode, item, facing) {
  let $FakePlayerFactory = Java.loadClass('net.minecraftforge.common.util.FakePlayerFactory')
  let $GameProfile = Java.loadClass('com.mojang.authlib.GameProfile')
  let $InteractionHand = Java.loadClass('net.minecraft.world.InteractionHand')
  let $BlockHitResult = Java.loadClass('net.minecraft.world.phys.BlockHitResult')
  let $UseOnContext = Java.loadClass('net.minecraft.world.item.context.UseOnContext')
  let $Direction = Java.loadClass('net.minecraft.core.Direction')
  let $Vec3 = Java.loadClass('net.minecraft.world.phys.Vec3')
  let $GameType = Java.loadClass('net.minecraft.world.level.GameType')
  let $UUID = Java.loadClass('java.util.UUID')

  if (!level.getBlockState(pos).isAir()) return 'occupied'
  let player = $FakePlayerFactory.get(level, new $GameProfile($UUID.fromString(uuid), 'ReeceLockProbe'))
  player.setGameMode(mode === 'creative' ? $GameType.CREATIVE : $GameType.SURVIVAL)
  player.setPosition(pos.getX() + 0.5, pos.getY() + 3, pos.getZ() + 0.5)
  // the player looks the other way from the way the chest will face
  player.setYaw({ south: 180, west: 270, north: 0, east: 90 }[facing])
  player.setItemInHand($InteractionHand.MAIN_HAND, Item.of(item))
  let hit = new $BlockHitResult(new $Vec3(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5), $Direction.UP, pos, false)
  player.getItemInHand($InteractionHand.MAIN_HAND).useOn(new $UseOnContext(player, $InteractionHand.MAIN_HAND, hit))
  let placed = !level.getBlockState(pos).isAir()
  if (placed) level.removeBlock(pos, false)
  player.setItemInHand($InteractionHand.MAIN_HAND, Item.empty)
  return placed ? 'placed' : 'refused'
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
      })))))
    .then(Commands.literal('lockplace').then(position().then(Commands.argument('player', Arguments.WORD.create(event))
      .then(Commands.argument('mode', Arguments.WORD.create(event))
        .then(Commands.argument('facing', Arguments.WORD.create(event))
          .then(Commands.argument('item', Arguments.WORD.create(event)).executes(ctx => {
            try {
              let pos = Arguments.BLOCK_POS.getResult(ctx, 'pos')
              let word = name => String(Arguments.WORD.getResult(ctx, name))
              say(ctx, `lockplace: ${reeceLockPlace(ctx.source.level, pos, word('player'), word('mode'),
                'minecraft:' + word('item'), word('facing'))}`)
            } catch (e) {
              console.error(`[reece] lockplace failed: ${e}`)
              say(ctx, `lockplace failed: ${e}`)
            }
            return 1
          }))))))))
})
