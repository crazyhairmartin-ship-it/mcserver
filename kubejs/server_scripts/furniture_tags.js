// The groups of furniture and decoration (startup_scripts/furniture_groups.js) as item tags, to look for in JEI:
// #seating, #tables, #cabinets, #beds, #kitchen, #lighting, #windows, #rugs, #planters, #walldecor, #trophies, #table_food,
// #farmyard, #knickknacks, and #all_furniture. Another word narrows it down: "#seating spruce".
ServerEvents.tags('item', event => {
  global.FURNITURE_GROUPS.forEach(g => {
    let ids = global.FURNITURE_IDS(g)
    event.add('fotf:' + g.tag, ids)
    if (g.furniture) event.add('fotf:all_furniture', ids)
  })
})
