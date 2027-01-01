// One statue in the item list; what it shows is chosen with a pickaxe (server_scripts/statue_recipes.js).
JEIEvents.hideItems(event => {
  event.hide(/^fotf:statue_/)
})
