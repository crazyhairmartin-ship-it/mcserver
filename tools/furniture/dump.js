// Put this in server/data/kubejs/server_scripts for a moment, `kubejs reload server_scripts`, and take it out again: it writes every
// item to the KubeJS log as id|class|name, for groups.py. Lines start with "ZZ ".
let $ZzReg = Java.loadClass('net.minecraft.core.registries.BuiltInRegistries')
let $ZzBlockItem = Java.loadClass('net.minecraft.world.item.BlockItem')
let zzDone = false
ServerEvents.tick(event => {
  if (zzDone) return
  zzDone = true
  let row = []
  $ZzReg.ITEM.forEach(item => {
    let block = item instanceof $ZzBlockItem
    let of = String((block ? item.getBlock() : item).getClass().getName()).split('.').pop()
    row.push(`${$ZzReg.ITEM.getKey(item)}|${block ? '' : '-'}${of}|${item.getDescription().getString()}`)
    if (row.length === 40) { console.info('ZZ ' + row.join(';;')); row = [] }
  })
  console.info('ZZ ' + row.join(';;'))
})
