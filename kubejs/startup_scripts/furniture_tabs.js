// Creative tabs with every piece of furniture and decoration of all mods together, by what it is (furniture_groups.js), and one
// with all the furniture. In survival the same groups work in JEI: #seating, #knickknacks, #all_furniture (server_scripts/furniture_tags.js).
// Dylan, 2026-12-31: "is there also a way to help us sort out furniture items when placing them"

// the ids of a group, without what a mod no longer has
global.FURNITURE_IDS = group => {
  let ids = []
  group.items.forEach(row => row[1].split(' ').forEach(path => {
    let id = row[0] + ':' + path
    if (Item.exists(id)) ids.push(id)
  }))
  return ids
}

StartupEvents.registry('creative_mode_tab', event => {
  let all = global.FURNITURE_GROUPS.filter(g => g.furniture)
  // tabs of mods stand in the order of their ids: this keeps ours together, before all others
  let id = (n, tag) => `fotf:aa_furniture_${n < 10 ? '0' : ''}${n}_${tag}`
  event.create(id(0, 'all')).displayName(Text.of('All Furniture')).icon(() => 'handcrafted:oak_couch')
    .content(() => all.reduce((ids, g) => ids.concat(global.FURNITURE_IDS(g)), []))
  global.FURNITURE_GROUPS.forEach((g, n) => {
    event.create(id(n + 1, g.tag)).displayName(Text.of(g.title)).icon(() => g.icon).content(() => global.FURNITURE_IDS(g))
  })
})
