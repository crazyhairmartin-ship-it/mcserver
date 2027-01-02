// Pictures (Camerapture) laid flat on a table, a counter or the ground: the mod itself only hangs them on walls.
//
//   sneak + right-click the top of a block with a picture   lays it down, its top away from you, on the block where you point
//   after that as on a wall: sneak + right-click            the mod's own screen: size (arrows, SHIFT to shrink), glowing, fixed
//                            right-click                    turns it a quarter
//                            punch                          takes it up again (fixed: only in creative)
//
// It is an item display that holds the picture (the mod draws the real image wherever the item is shown), with flat
// interaction entities all over it to click on. All carry the tag fotf_flat_picture and a tag of their own that belongs together. The display
// also carries how it lies: fotf_flat_is_<width>_<height>_<left edge>_<lower edge>_<quarter turns>_<glowing>_<fixed>, in blocks from where it was laid.
// The screen belongs to a picture frame that is never put into the world: what its buttons do to that frame is done to the picture on the table.
// Dylan, 2026-12-31: "i also want to be able to put maps flat on surfaces like tables"; 2027-01-02: "i want the pictures put on tables to use the
// same interface as ones hung on walls".

const FLAT_PICTURE_FILLS = 0.875 // of a block, by the mod, at size 1
const FLAT_PICTURE_LIFT = 0.015 // above the table, or the two flicker
const FLAT_PICTURE_SPOT = 4 // blocks: larger squares to click on are not always found from their edge
const FLAT_PICTURE_EIGHTH = Math.atan(1) // of a turn
const FLAT_PICTURE_TAG = 'fotf_flat_picture'

let $FlatPicturePos = Java.loadClass('net.minecraft.core.BlockPos')
let $FlatPictureStack = Java.loadClass('net.minecraft.world.item.ItemStack')
let $FlatPictureParser = Java.loadClass('net.minecraft.nbt.TagParser')
let $FlatPictureStore = Java.loadClass('me.chrr.camerapture.picture.ServerPictureStore')
let $FlatPictureItem = Java.loadClass('me.chrr.camerapture.item.PictureItem')
let flatPictureTicks = 0
let flatPictureScreens = {} // player: the frame behind their open screen, and the display it is for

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

// how it lies; those from before 2027-01-02 only had a size (the longer side) on the one interaction entity
function flatPictureLies(display) {
  let is = flatPictureTagged(display, 'fotf_flat_is_')
  if (is) {
    let [w, h, x, y, turn, glowing, fixed] = is.slice(13).split('_').map(Number)
    return { w: w, h: h, x: x, y: y, turn: turn, glowing: glowing, fixed: fixed }
  }
  let size = 1
  flatPictureSpots(display).forEach(e => { let old = flatPictureTagged(e, 'fotf_flat_size_'); if (old) size = Number(old.split('_').pop()) || 1 })
  let [w, h] = flatPictureSides(display.server, flatPictureHeld(display)).map(side => Math.max(1, Math.round(size * side)))
  let moved = String(display.nbt.get('transformation').get('translation')).match(/-?[\d.]+/g).map(Number) // it stays where it is, even half a block off
  return { w: w, h: h, x: -moved[0] - w / 2 + 0.5, y: moved[2] - h / 2 + 0.5, turn: 0, glowing: 0, fixed: 0 }
}

// The display stands in the middle of the block it was laid on; the picture is moved off from there to the middle of its frame, and as on a
// wall it is as large as the frame lets it be.
function flatPictureShape(lies, sides) {
  let [across, up] = lies.turn % 2 ? [sides[1], sides[0]] : sides
  let s = (Math.min(lies.w / across, lies.h / up) / FLAT_PICTURE_FILLS).toFixed(4)
  let half = -lies.turn * FLAT_PICTURE_EIGHTH // clockwise, seen from above
  let [a, b] = [Math.sqrt(0.5) * Math.cos(half), Math.sqrt(0.5) * Math.sin(half)].map(n => n.toFixed(6))
  let turned = `[${a}f,${b}f,${(-b).toFixed(6)}f,${a}f]`
  return `transformation:{left_rotation:${turned},right_rotation:[0f,0f,0f,1f],translation:[${(-(lies.x + lies.w / 2 - 0.5)).toFixed(4)}f,0f,${(lies.y + lies.h / 2 - 0.5).toFixed(4)}f],scale:[${s}f,${s}f,${s}f]}`
}

// lays the display as it should lie now, and the squares to click on over it
function flatPictureSet(display, lies) {
  let server = display.server
  let run = c => server.runCommandSilent(`execute in ${display.level.dimension} run ${c}`)
  let pair = flatPicturePairTag(display)
  let old = flatPictureTagged(display, 'fotf_flat_is_')
  let spots = flatPictureSpots(display)
  let held = flatPictureHeld(display)
  let sides = flatPictureSides(server, held)
  let name = JSON.stringify({ text: String(held.getHoverName().getString()) }).replace(/\\/g, '\\\\').replace(/'/g, "\\'") // what one reads on looking at it
  if (old) display.removeTag(old)
  display.addTag('fotf_flat_is_' + [lies.w, lies.h, lies.x, lies.y, lies.turn, lies.glowing, lies.fixed].join('_'))
  run(`data merge entity ${display.uuid} {${flatPictureShape(lies, sides)}${lies.glowing ? ',brightness:{sky:15,block:15}' : ''}}`)
  if (!lies.glowing) run(`data remove entity ${display.uuid} brightness`)
  spots.forEach(e => e.discard())
  let size = Math.min(lies.w, lies.h, FLAT_PICTURE_SPOT)
  let [columns, rows] = [Math.ceil(lies.w / size), Math.ceil(lies.h / size)]
  let yaw = Number(display.yaw) * FLAT_PICTURE_EIGHTH / 45
  let [sin, cos] = [Math.sin(yaw), Math.cos(yaw)]
  for (let i = 0; i < columns; i++) {
    for (let j = 0; j < rows; j++) {
      let right = lies.x - 0.5 + size / 2 + (columns > 1 ? i * (lies.w - size) / (columns - 1) : 0)
      let ahead = lies.y - 0.5 + size / 2 + (rows > 1 ? j * (lies.h - size) / (rows - 1) : 0)
      let [x, z] = [display.x - sin * ahead - cos * right, display.z + cos * ahead - sin * right]
      run(`summon minecraft:interaction ${x.toFixed(3)} ${display.y.toFixed(3)} ${z.toFixed(3)} {Tags:["${FLAT_PICTURE_TAG}","${pair}"],CustomName:'${name}',width:${(size - 0.05).toFixed(2)}f,height:0.12f,response:1b}`)
    }
  }
}

// Dylan, 2027-01-02: "can you rename the pictures i've placed to maps". A new upload is a new picture: add it here, or name it on an anvil.
const FLAT_PICTURE_MAPS = {
  'b0c0bdde-28ab-4871-bb89-e9c5a1a012f9': 'Map of Reece',
  'd104372c-c40b-4b50-91c8-1a5b5983d1d0': 'Map of the Lands about Reece',
  'cdee4b96-e445-437b-9129-fe7945326993': 'Map of the Sewers',
  '6708bbb1-f3a0-4183-a5fa-553d07cf5e79': 'Map of the Sewers'
}
function flatPictureNamed(item) {
  let data = $FlatPictureItem.getPictureData(item)
  let name = data ? FLAT_PICTURE_MAPS[String(data.id())] : null
  if (name && !item.hasCustomHoverName()) item.setHoverName(Text.of(name).italic(false))
  return item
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
  let lies = { w: 1, h: 1, x: 0, y: 0, turn: 0, glowing: 0, fixed: 0 }
  run(`summon minecraft:item_display ${at} {Tags:["${FLAT_PICTURE_TAG}","${pair}"],item:{id:"${item.id}",Count:1b${tag}},item_display:"none",Rotation:[${yaw}f,0f],view_range:2f,${flatPictureShape(lies, flatPictureSides(server, item))}}`)
  let display = null
  server.getLevel(dimension).getEntitiesWithin(flatPictureRound(x, y, z, 1)).forEach(e => { if (String(e.type) === 'minecraft:item_display' && e.getTags().contains(pair)) display = e })
  if (display) flatPictureSet(display, lies)
  return display
}

function flatPictureTagged(entity, start) {
  let found = null
  entity.getTags().forEach(t => { if (String(t).startsWith(start) && String(t) !== FLAT_PICTURE_TAG) found = String(t) })
  return found
}

function flatPicturePairTag(entity) {
  let pair = null
  entity.getTags().forEach(t => { if (/^fotf_flat_(?!picture$|size_|is_)/.test(String(t))) pair = String(t) })
  return pair
}

function flatPictureRound(x, y, z, far) { return AABB.of(x - far, y - 1, z - far, x + far, y + 1, z + far) }

function flatPictureKin(entity, type) { // what belongs to the same picture
  let pair = flatPicturePairTag(entity)
  let found = []
  if (pair) entity.level.getEntitiesWithin(flatPictureRound(entity.x, entity.y, entity.z, 34)).forEach(e => { if (String(e.type) === type && e.isAlive() && e.getTags().contains(pair)) found.push(e) })
  return found
}
function flatPictureSpots(display) { return flatPictureKin(display, 'minecraft:interaction') }
function flatPicturePair(spot) { return flatPictureKin(spot, 'minecraft:item_display')[0] || null }

function flatPictureHeld(display) {
  let held = String(display.nbt.get('item'))
  return /^\{.*\}$/.test(held) ? $FlatPictureStack.of($FlatPictureParser.parseTag(held)) : null
}

// a frame that is not in the world, set as the picture lies; its left lower corner at 0 0 0
function flatPictureFrame(display) {
  let lies = flatPictureLies(display)
  let frame = display.level.createEntity('camerapture:picture_frame')
  frame.setAttachmentPos(new $FlatPicturePos(Math.floor(lies.x), Math.floor(lies.y), 0)) // it faces south: right is east
  frame.setItemStack(flatPictureHeld(display))
  frame.setFrameWidth(lies.w)
  frame.setFrameHeight(lies.h)
  frame.setRotation(lies.turn)
  frame.setPictureGlowing(!!lies.glowing)
  frame.setFixed(!!lies.fixed)
  return frame
}
function flatPictureOf(frame, off) { // off: the part of a block by which it lies beside the frame's whole ones
  let at = frame.getAttachmentPos()
  return { w: Number(frame.getFrameWidth()), h: Number(frame.getFrameHeight()), x: Number(at.x) + off[0], y: Number(at.y) + off[1], turn: Number(frame.getRotation()), glowing: frame.isPictureGlowing() ? 1 : 0, fixed: frame.isFixed() ? 1 : 0 }
}

function flatPictureOff(display) {
  let lies = flatPictureLies(display)
  return [lies.x - Math.floor(lies.x), lies.y - Math.floor(lies.y)]
}

function flatPictureOpen(player, display) {
  let frame = flatPictureFrame(display)
  let off = flatPictureOff(display)
  player.openMenu(frame)
  flatPictureScreens[player.uuid] = { player: player, menu: player.containerMenu, frame: frame, display: display, off: off, was: JSON.stringify(flatPictureOf(frame, off)) }
}

function flatPictureScreenStep() {
  Object.keys(flatPictureScreens).forEach(key => {
    let open = flatPictureScreens[key]
    let now = JSON.stringify(flatPictureOf(open.frame, open.off))
    if (now !== open.was && open.display.isAlive()) {
      open.was = now
      flatPictureSet(open.display, flatPictureOf(open.frame, open.off))
    }
    if (open.player.containerMenu !== open.menu || !open.display.isAlive()) delete flatPictureScreens[key]
  })
}

global.FLAT_PICTURE_TAKE = (spot, player) => {
  let display = flatPicturePair(spot)
  if (display) {
    let item = flatPictureHeld(display)
    if (!item || item.isEmpty()) return console.error('flat_pictures: nothing in the picture at ' + display.blockPosition()) // it stays where it is
    flatPictureSpots(display).forEach(e => e.discard())
    display.discard()
    if (player) player.give(item)
    else spot.block.popItem(item)
  }
  spot.discard()
  return display != null
}

BlockEvents.rightClicked(event => {
  let { player, item, level, block } = event
  if (String(item.id) !== 'camerapture:picture') return
  flatPictureNamed(item) // on a wall too
  if (!player.isCrouching() || String(event.facing) !== 'up') return
  let top = flatPictureTop(level, block.pos)
  if (top == null) return
  let [x, z] = [block.x + 0.5, block.z + 0.5]
  let hit = player.rayTrace(6).hit
  if (hit) [x, z] = [Math.round(Number(hit.x()) * 2) / 2, Math.round(Number(hit.z()) * 2) / 2] // to half a block, so that it can line up with the table
  let yaw = Math.round(player.yaw / 90) * 90
  global.FLAT_PICTURE_LAY(event.server, String(level.dimension), item, x, block.y + top, z, yaw)
  if (!player.isCreative()) item.shrink(1)
  event.cancel()
})

function flatPictureClicked(player, spot) {
  let display = flatPicturePair(spot)
  if (!display) return
  if (player.isCrouching()) return flatPictureOpen(player, display)
  let lies = flatPictureLies(display)
  if (lies.fixed) return
  lies.turn = (lies.turn + 1) % 4
  flatPictureSet(display, lies)
  display.server.runCommandSilent(`execute in ${display.level.dimension} run playsound minecraft:entity.item_frame.rotate_item neutral @a ${display.x} ${display.y} ${display.z}`)
}

ItemEvents.entityInteracted(event => {
  let spot = event.target
  if (String(event.hand) !== 'MAIN_HAND' || String(spot.type) !== 'minecraft:interaction' || !spot.getTags().contains(FLAT_PICTURE_TAG)) return
  flatPictureClicked(event.player, spot)
  event.cancel() // last: nothing after it is run
})

ServerEvents.tick(event => { // punches: the game only writes down who it was
  flatPictureScreenStep()
  if (++flatPictureTicks % 4) return
  event.server.players.forEach(player => {
    player.level.getEntitiesWithin(player.getBoundingBox().inflate(6)).forEach(e => {
      if (String(e.type) !== 'minecraft:interaction' || !e.getTags().contains(FLAT_PICTURE_TAG)) return
      if (flatPictureTagged(e, 'fotf_flat_size_') || !e.hasCustomName()) { // from before there was the screen, or its name
        let old = flatPicturePair(e)
        if (old) return flatPictureSet(old, flatPictureLies(old))
      }
      let who = e.getLastAttacker()
      if (!who || !e.isAlive()) return
      let display = flatPicturePair(e)
      if (display && flatPictureLies(display).fixed && !who.isCreative()) return event.server.runCommandSilent(`data remove entity ${e.uuid} attack`)
      global.FLAT_PICTURE_TAKE(e, who)
    })
  })
})
