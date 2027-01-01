// The emote wheel (J) starts out empty. This fills it once for each player, on their own computer: pages that each have a theme.
// Only pages with nothing on them are used, so whatever somebody already chose stays where it is, and the themed pages come after
// it, as many as there is room for. It is never done twice: who changes or clears them afterwards has the last word.
// Dylan, 2027-01-01: "can you also set up default emote wheels".

const EMOTE_PAGES = { // eight each; fotf: are the pack's own (tools/emotes/emotes.py), the rest come with the mod
  greetings: ['wave', 'bow_polite', 'hug', 'high_five', 'cheer', 'clap', 'salute', 'fotf:beckon'],
  sweet: ['fotf:blow_kiss', 'fotf:heart_hands', 'fotf:twirl', 'fotf:hair_flip', 'fotf:giggle', 'fotf:shy', 'fotf:strike_pose', 'fotf:give_flower'],
  tavern: ['fotf:toast', 'fotf:drink', 'fotf:play_lute', 'fotf:jig', 'fotf:read', 'fotf:march', 'fotf:stretch', 'clap_high'],
  court: ['kneel', 'bow_deep', 'bow_down', 'fotf:curtsy', 'fotf:oath', 'fotf:pray', 'fotf:sword_salute', 'fotf:royal_wave'],
  rest: ['sit_rest', 'sit_side', 'sit_lean_back', 'fotf:warm_hands', 'fotf:doze', 'lay_relaxed', 'lay_side', 'lean'],
  moods: ['laugh', 'shrug', 'facepalm', 'cry', 'fotf:swoon', 'fotf:happy_hop', 'fotf:think', 'fotf:point'],
  dances: ['arm_wave_dance', 'side_step_shuffle', 'robot_dance', 'thriller', 'floss', 'ground_spin', 'air_drum', 'fusion_dance'],
  showing_off: ['backflip', 'crane_kick', 'matrix_dodge', 'naruto_run', 'kamehameha', 'ginyu_pose', 'jotaro_point', 'lightning_bolt'],
  more: ['fotf:loves_me', 'yawn', 'arms_crossed', 'flex_muscle', 'titanic', 'hide_barrel', 'high_five_sport', 't_pose'],
}
const EMOTE_WHEEL_FILE = 'kubejs/config/emote_wheel.json' // on the player's own computer: that it was done

// `wheel` is the mod's settings; returns how many pages were filled
function emoteWheelFill(wheel, pages) {
  let $Id = Java.loadClass('net.minecraft.resources.ResourceLocation')
  let free = []
  for (let page = 0; page < wheel.PAGES; page++) {
    let empty = true
    for (let slot = 0; slot < wheel.SLOTS; slot++) if (wheel.wheelSlot(page, slot) != null) empty = false
    if (empty) free.push(page)
  }
  let filled = pages.slice(0, free.length)
  filled.forEach((emotes, n) => emotes.forEach((emote, slot) => wheel.setWheelSlot(free[n], slot, new $Id(emote.includes(':') ? emote : `playeremotes:${emote}`))))
  wheel.save()
  return filled.length
}

ClientEvents.loggedIn(event => {
  try {
    if (!Platform.isLoaded('playeremotes') || (JsonIO.read(EMOTE_WHEEL_FILE) || {}).done) return
    let pages = emoteWheelFill(Java.loadClass('com.yamikhal.playeremotes.client.PlayerEmotesClient').config(), Object.keys(EMOTE_PAGES).map(theme => EMOTE_PAGES[theme]))
    JsonIO.write(EMOTE_WHEEL_FILE, { done: true })
    console.info(`[emotes] ${pages} pages of the wheel filled`)
  } catch (e) {
    console.warn(`[emotes] the wheel stays as it is: ${e}`)
  }
})
