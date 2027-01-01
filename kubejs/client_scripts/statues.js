// One statue in the item list; the first ones, a block for each, are only kept for what is standing in the world.
JEIEvents.hideItems(event => {
  event.hide(/^fotf:statue_/)
})
