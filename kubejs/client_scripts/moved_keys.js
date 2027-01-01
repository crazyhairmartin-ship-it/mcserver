// Keys the pack has moved since people began to play. config/defaultoptions only reaches whoever has never started the game with
// that mod, so each of these is moved once for everyone else, when they join a world; not if they had chosen another key already,
// and never again afterwards, so that whoever likes the old key better can put it back.
// Dylan, 2026-12-31: "we need to change the keybind for recruits too" (R, U and M each did something else as well; B is the backpack).

const MOVED_KEYS = [ // key, where it was, where it goes
  ['key.playeremotes.wheel', 'key.keyboard.b', 'key.keyboard.j'],
  ['key.recruits.command_screen_key', 'key.keyboard.r', 'key.keyboard.semicolon'],
  ['key.recruits.team_screen_key', 'key.keyboard.u', 'key.keyboard.comma'],
  ['key.recruits.map_screen_key', 'key.keyboard.m', 'key.keyboard.period'],
]
const MOVED_KEYS_FILE = 'kubejs/config/moved_keys.json' // on the player's own computer: what was moved already

let $MovedKeysInput = Java.loadClass('com.mojang.blaze3d.platform.InputConstants')
let $MovedKeysMapping = Java.loadClass('net.minecraft.client.KeyMapping')

ClientEvents.loggedIn(event => {
  let done = JsonIO.read(MOVED_KEYS_FILE) || {}
  let moved = 0
  let options = Client.options
  MOVED_KEYS.forEach(([name, from, to]) => {
    if (done[name] != null) return
    let mapping = null
    options.keyMappings.forEach(k => { if (String(k.getName()) === name) mapping = k })
    if (!mapping) return // the mod isn't there
    if (String(mapping.saveString()) === from) {
      options.setKey(mapping, $MovedKeysInput.getKey(to)) // saves the options too
      moved++
    }
    done[name] = to
  })
  $MovedKeysMapping.resetMapping()
  JsonIO.write(MOVED_KEYS_FILE, done)
  if (moved) console.info(`[keys] ${moved} moved`)
})
