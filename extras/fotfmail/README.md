# Friends of the Forest Mail

Small Forge add-on for Ender Mail and Domestication Innovation (both sides).

- **Mailboxes in every wood.** Adds a `wood` block state to Ender Mail's locker (shown as a birdhouse "Mailbox"
  by `kubejs/assets/endermail`). The crafting recipe's planks set it (item NBT `BlockStateTag.wood`, see
  `kubejs/server_scripts/mail_recipes.js`), and breaking the mailbox keeps it (loot table `copy_state`).
- **Letters.** `fotfmail:letter`: write on it like a book and quill, sign it with the recipient's mailbox ID as
  the title, then right-click any mailbox. One of Ender Mail's mail carriers (wearing a mail cap, see
  `MailHatLayer`) appears 8-12 blocks from that mailbox in a random direction, walks up, takes the letter, walks off and
  teleports; then appears in front of the friend's mailbox, walks up, drops the letter in, walks away and
  teleports out (`CarrierGoal`; Ender Mail's own carrier goals and random teleports are off for these carriers).
  If nobody is near the friend's mailbox it's delivered straight in. Other dimensions get it instantly.
  A signed letter stays the same item and opens as a readable book. Letters are written and read on letter
  paper instead of the book page (`BookEditScreenMixin`, `BookViewScreenMixin`, texture from `draw_icons.py`).
  A signed letter can go on a lectern for anyone to read, on the same letter paper (`LetterItem.useOn`,
  `LecternScreenMixin`, `LecternBlockEntityMixin`, `LecternLetterMenuMixin` (before Amendments' book-and-quill editor), `kubejs/data/minecraft/tags/items/lectern_books.json`).
- **Collar effects on GeckoLib pets.** Domestication Innovation only draws its collar enchantment effects
  (shadow hands, magnet, auras, blazing bars...) on vanilla-style renderers, so Critters & Companions,
  Naturalist and unicorn-mod pets showed nothing. `PetOverlaysGeoLayer` runs DI's own `LayerPetOverlays` from a
  GeckoLib render layer on every GeoEntityRenderer. The immunity-frame glint and zombie-pet overlay redraw a
  vanilla model, so those two stay off on GeckoLib mobs.
  Shadow Hands and Blazing Protection bars (the two DI draws all the time) only show while the pet is
  fighting or was just hurt, then linger 5 seconds (`CollarEffectTiming`, client mixin on `LayerPetOverlays`).
- **Nightmare hoof fire is a short flicker**: never spreads or burns anything, gone in a second or two (`NightmareFireBlockMixin`, `FireBlockMixin`).
- **Mail carriers take 10 s to show up** after you send (letters: `CarrierGoal` WAITING phase; packages: `Mail.onServerTick`).
- **Ender Mail carriers are invulnerable** (rain and water used to hurt them).
- **Packages addressed on their own screen.** Package = chest + stamp (packing tape is trimmed). The package
  screen gets the mailbox layout: its 5 slots on the left (`PackageMenuMixin`, GUI texture from
  `tools/mailbox/make_package_gui.py`) and a Recipient box + Send button (`PackageScreenMixin`, `SendPackagePacket`
  on the `fotfmail:main` channel). Sending stamps the package for that mailbox and calls an Ender Mail carrier;
  mailboxes only, no coordinates (the stamp screen is off, `ScreenWrapperMixin`). Packages a carrier drops in a
  mailbox are marked received and disappear when their screen is closed empty (`PackageBlockEntityMixin`). A received
  package's screen just says who it's from (`PackageInfoPacket`, server -> client when it's opened). Drawn as a little chest with
  a crooked stamp (`tools/mailbox/make_package.py`, `PackageBlockMixin` for shape/occlusion).
- **Spider snacks.** Tamed jumping spiders heal from spider eyes and rotten flesh (`SpiderSnacks`). Handled at
  HIGHEST priority on both entity-click events: the spider's own click handling kept a KubeJS version from firing.
- **Move matching items into / restock from the Storage Lectern.** Two purple side tabs above the lectern's own
  (`AbstractStorageTerminalScreenMixin`, icons `textures/gui/lectern_*.png`) send `LecternDeposit`: up arrow puts
  main-inventory stacks whose item is already stored in via `pushStack`; down arrow tops up every partial stack
  (hotbar included) via `pullStack`. IPN's buttons are hidden on the lectern (config/inventoryprofilesnext/
  integrationHints/endermail.json), since they can't reach its virtual slots.
- **White chimney smoke that shows from far away.** [Let's Do] Furniture's chimney pots puffed near-black smoke, seen only from close by. `ChimneyBlockMixin` (client) turns that off and ticks the pot like a campfire; `ChimneySmoke` is the smoke, see-through because shaders only thin out dark smoke. Heavy smoke rises higher, no smoke gives none. Sprites: `draw_smoke.py`. Pots get sooty after about a day of normal smoke or six hours of heavy, never without smoke (`ChimneySootMixin`; it was ten minutes for all).
- **Hamsters and Villager Workers on one server.** Adorable Hamster Pets reads every mob class's methods to find its owner and crashed the server on the first worker. `HamsterOwnerLookupMixin` skips only the part of a class a server can't read.
- **Smoke stays smoke after rain.** Rainbows swapped the texture of the whole see-through particle batch for its own white square, so for minutes after rain all smoke was drawn as white squares. `RainbowTextureMixin` (client) gives the rainbow its white from the particle atlas instead.
- **Fairer trades** (`FairTrade`): every trader asks 40% less of what you hand over, so buying is cheaper and selling pays better. A price difference put on when the trade screen opens; saved trades are untouched. Inks, glass panes, sticks and greater healing potions keep their price, or they could be bought and sold back at a profit.
- **Mob sizes** (`MobSizes`, Pehkui): each mob gets its own size once. Animals run from 30% smaller to 25% larger, villagers and monsters stay within 15%. Body only, not speed, health or damage. The hitbox always takes up as many whole blocks as before (and never fits past a fence post), so nothing gets stuck or slips out; the model shows the full difference. Owned pets, named mobs, bosses, quest characters, hired people and slimes are left alone.
- **Villagers sit properly in boats.** They floated above the bench in rowing boats and ships; `VillagerInBoatMixin` seats grown villagers 0.36 lower.
- **Work spots you can't manage are hidden** (`WorkAreaMarkerMixin`, client): Villager Workers shows the floating item of every work spot, store and bed to everyone. Now only to who may manage it: its owner, their team, an operator in creative. A sneaking hit in creative no longer removes one of Reece's (`WorkAreaKeepMixin`).
- **Water one block below farmland hydrates it** (`FarmBlockMixin` lowers `isNearWater`'s scan box by one).

The wood list comes from `tools/mailbox/woods.json`; `tools/mailbox/make_mailbox.py` regenerates
`src/fotfmail/MailboxWood.java` and every mailbox model, blockstate and recipe list together. Rebuild the jar with
`./build.sh` (Docker, JDK 17 container). Bump the version in the filename, `mods.toml`, `MANIFEST.MF` and
`mods/fotfmail.pw.toml` (url + sha512) if you change it.

Compiled against Forge's SRG-named Minecraft jar without Gradle, so vanilla methods are written as `m_XXXX_`
and mixins use `remap = false`. Mixins: `LockerBlock.createBlockStateDefinition` (adds `wood`),
`ServerGamePacketListenerImpl.updateBookContents/signBook` (saves and signs letters like writable books) and
`EnderMailmanEntity.getPackageStack` (carriers flagged `fotfmail_letter` hand over the letter itself).
Icons and the hat texture: `draw_icons.py`.
