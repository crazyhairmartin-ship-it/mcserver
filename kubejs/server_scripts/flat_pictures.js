// Pictures (Camerapture) laid flat on a table, a counter or the ground: the mod itself only hangs them on walls.
//
//   sneak + right-click the top of a block with a picture   lays it down, its top away from you, on the block where you point
//   right-click its lower left corner                       one block bigger, up to 6, then 1 again; that corner stays where it is
//   punch its lower left corner                             takes it up again
//
// It is an item display that holds the picture (the mod draws the real image wherever the item is shown), with a small
// interaction entity in its lower left block to click on. Both carry the tag fotf_flat_picture and a tag of their own that pairs them.
// Dylan, 2026-12-31: "i also want to be able to put maps flat on surfaces like tables"; 2027-01-01: "i dont want to resize [pictures] from the middle
// but from the lower left corner" (on a wall the mod does so already: the arrows up and right in its own screen).

const FLAT_PICTURE_MOST = 6 // blocks along the longer side
const FLAT_PICTURE_FILLS = 0.875 // of a block, by the mod, at size 1
const FLAT_PICTURE_LIFT = 0.015 // above the table, or the two flicker
const FLAT_PICTURE_TAG = 'fotf_flat_picture'

let $FlatPictureBox = Java.loadClass('net.minecraft.world.phys.AABB')
let $FlatPictureStack = Java.loadClass('net.minecraft.world.item.ItemStack')
let $FlatPictureParser = Java.loadClass('net.minecraft.nbt.TagParser')
let $FlatPictureStore = Java.loadClass('me.chrr.camerapture.picture.ServerPictureStore')
let $FlatPictureItem = Java.loadClass('me.chrr.camerapture.item.PictureItem')
let flatPictureTicks = 0

// How wide and how high a picture is, its longer side being 1: from the head of the picture file (WebP, in its three kinds).
function flatPictureSides(server, item) {
  try {
    let bytes = $FlatPictureStore.getInstance().get(server, $FlatPictureItem.getPictureData(item).id()).bytes()
    let at = n => Number(bytes[n]) & 255
    let kind = String.fromCharCode(at(15))
    let [w, h] = kind === 'X' ? [1 + at(24) + at(25) * 256 + at(26) * 65536, 1 + at(27) + at(28) * 256 + at(29) * 65536]
      : kind === 'L' ? [1 + at(21) + (at(22) & 63) * 256, 1 + (at(22) >> 6) + at(23) * 4 + (at(24) & 15) * 1024]
      : [at(26) + (at(27) & 63) * 256, at(28) + (at(29) & 63) * 256]
    if (w > 0 && h > 0) return [w / Math.max(w, h), h / Math.max(w, h)]
  } catch (e) {
    console.error(`flat_pictures: how large is ${item.nbt}? ${e}`)
  }
  return [1, 1]
}

// The entities stand in the middle of its lower left block; the picture is moved off from there as it grows, to the right and up.
function flatPictureShape(size, sides) {
  let s = (size / FLAT_PICTURE_FILLS).toFixed(4)
  let [right, up] = sides.map(side => (size * side / 2 - 0.5).toFixed(4))
  return `transformation:{left_rotation:[0.70710677f,0f,0f,0.70710677f],right_rotation:[0f,0f,0f,1f],translation:[${-right}f,0f,${up}f],scale:[${s}f,${s}f,${s}f]}`
}

// how high the top of a block is, or null if nothing can lie on it
function flatPictureTop(level, pos) {
  let top = null
  level.getBlockState(pos).getShape(level, pos).toAabbs().forEach(box => { top = Math.max(top || 0, Number(box.maxY)) })
  return top
}

global.FLAT_PICTURE_LAY = (server, dimension, item, x, y, z, yaw) => {
  let pair = 'fotf_flat_' + Math.floor(Math.random() * 1e9).toString(36) + Date.now().toString(36)
  let run = c => server.runCommandSilent(`execute in ${dimension} run ${c}`)
  let at = `${x} ${(y + FLAT_PICTURE_LIFT).toFixed(3)} ${z}`
  let tag = item.nbt ? `,tag:${item.nbt}` : ''
  run(`summon minecraft:item_display ${at} {Tags:["${FLAT_PICTURE_TAG}","${pair}"],item:{id:"${item.id}",Count:1b${tag}},item_display:"none",Rotation:[${yaw}f,0f],view_range:2f,${flatPictureShape(1, flatPictureSides(server, item))}}`)
  run(`summon minecraft:interaction ${at} {Tags:["${FLAT_PICTURE_TAG}","${pair}","fotf_flat_size_1"],width:0.8f,height:0.12f,response:1b}`)
  return pair
}

function flatPictureTagged(entity, start) {
  let found = null
  entity.getTags().forEach(t => { if (String(t).startsWith(start) && String(t) !== FLAT_PICTURE_TAG) found = String(t) })
  return found
}

function flatPicturePair(spot) { // its display
  let pair = null
  spot.getTags().forEach(t => { if (/^fotf_flat_(?!picture$|size_)/.test(String(t))) pair = String(t) })
  let display = null
  if (pair) spot.level.getEntitiesWithin(spot.getBoundingBox().inflate(1)).forEach(e => { if (String(e.type) === 'minecraft:item_display' && e.getTags().contains(pair)) display = e })
  return display
}

function flatPictureHeld(display) {
  let held = String(display.nbt.get('item'))
  return /^\{.*\}$/.test(held) ? $FlatPictureStack.of($FlatPictureParser.parseTag(held)) : null
}

global.FLAT_PICTURE_GROW = spot => {
  let display = flatPicturePair(spot)
  if (!display) return 0
  let old = flatPictureTagged(spot, 'fotf_flat_size_')
  let size = (Number(String(old).split('_').pop()) || 1) % FLAT_PICTURE_MOST + 1
  spot.removeTag(old)
  spot.addTag('fotf_flat_size_' + size)
  spot.server.runCommandSilent(`data merge entity ${display.uuid} {${flatPictureShape(size, flatPictureSides(spot.server, flatPictureHeld(display)))}}`)
  return size
}

global.FLAT_PICTURE_TAKE = (spot, player) => {
  let display = flatPicturePair(spot)
  if (display) {
    let item = flatPictureHeld(display)
    if (!item || item.isEmpty()) return console.error('flat_pictures: nothing in the picture at ' + display.blockPosition()) // it stays where it is
    display.discard()
    if (player) player.give(item)
    else spot.block.popItem(item)
  }
  spot.discard()
  return display != null
}

BlockEvents.rightClicked(event => {
  let { player, item, level, block } = event
  if (String(item.id) !== 'camerapture:picture' || !player.isCrouching() || String(event.facing) !== 'up') return
  let top = flatPictureTop(level, block.pos)
  if (top == null) return
  let [x, z] = [block.x + 0.5, block.z + 0.5]
  let hit = player.rayTrace(6).hit
  if (hit) [x, z] = [Math.round(Number(hit.x()) * 2) / 2, Math.round(Number(hit.z()) * 2) / 2] // to half a block, so that it can line up with the table
  let yaw = Math.round(player.yaw / 90) * 90
  global.FLAT_PICTURE_LAY(event.server, String(level.dimension), item, x, block.y + top, z, yaw)
  if (!player.isCreative()) item.shrink(1)
  player.tell(Text.gray('Right-click its lower left corner to make it bigger, punch that corner to take it up.'))
  event.cancel()
})

ItemEvents.entityInteracted(event => {
  let spot = event.target
  if (String(event.hand) !== 'MAIN_HAND' || String(spot.type) !== 'minecraft:interaction' || !spot.getTags().contains(FLAT_PICTURE_TAG)) return
  global.FLAT_PICTURE_GROW(spot)
  event.cancel()
})

ServerEvents.tick(event => { // punches: the game only writes down who it was
  if (++flatPictureTicks % 4) return
  event.server.players.forEach(player => {
    player.level.getEntitiesWithin(player.getBoundingBox().inflate(6)).forEach(e => {
      if (String(e.type) !== 'minecraft:interaction' || !e.getTags().contains(FLAT_PICTURE_TAG)) return
      let who = e.getLastAttacker()
      if (who) global.FLAT_PICTURE_TAKE(e, who)
    })
  })
})
