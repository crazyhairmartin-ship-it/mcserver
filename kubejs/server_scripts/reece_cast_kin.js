// The quest characters of Reece have kin among its people. They keep to their posts, need no bed and look as they always did;
// but the villagers know whose they are: they ask after them, come by with something to eat, and the two have a word together.
// Dylan, 2026-12-31: "give them families, they don't need to go to bed or anything like that"
//
// global.REECE_CAST_KIN: per character what they are called among kin, whether kin come to see them (not those who live out of
// the way or don't want to be found), and their ties, as in REECE_TIES of reece_families.js: 'elder' is the parent of somebody
// grown. global.REECE_CAST_LINES: what a visitor and they say; whoever comes by begins. They talk to nobody else, nothing here
// is about a quest, and each keeps the way of speaking they have in tools/quests/src/pack.json.
// None of the characters or villagers is called he or she.

global.REECE_CAST_KIN = {
  maren: { name: 'Maren', visits: true, ties: [['Agnes', 'elder'], ['Tansy', 'grandparent']] },
  wren: { name: 'Sister Wren', visits: true, ties: [['Eloise', 'siblings']] }, // the Harrows have a child called Wren
  edda: { name: 'Edda', visits: true, ties: [['Thurstan', 'elder'], ['Posy', 'grandparent']] },
  hale: { name: 'Hale', visits: true, ties: [['Halden', 'siblings']] },
  dagna: { name: 'Dagna', visits: true, ties: [['Una', 'siblings']] },
  marta: { name: 'Marta', visits: true, ties: [['Ivy', 'siblings'], ['Clover', 'siblings'], ['Wynn', 'siblings']] },
  halloway: { name: 'Marlow', visits: true, ties: [['Fenwick', 'elder'], ['Morcar', 'elder']] },
  bess: { name: 'Bess', visits: true, ties: [['Radulf', 'siblings'], ['Hamo', 'elder']] },
  rue: { name: 'Rue', visits: true, ties: [['Winifred', 'elder'], ['Edlin', 'grandparent']] },
  bram: { name: 'Bram', visits: true, ties: [['Benedict', 'siblings'], ['Oswin', 'siblings']] },
  hesk: { name: 'Hesk', visits: true, ties: [['Mabel', 'siblings']] },
  nell: { name: 'Nell', visits: true, ties: [['Wystan', 'elder'], ['Perkin', 'elder'], ['Isolde', 'elder']] },
  olsen: { name: 'Olsen', visits: true, ties: [['Ottilie', 'elder'], ['Quenna', 'elder'], ['Linden', 'elder']] },
  odile: { name: 'Odile', visits: true, ties: [['Doran', 'siblings']] },
  corvin: { name: 'Corvin', visits: true, ties: [['Aldith', 'siblings']] },
  brannock: { name: 'Brannock', visits: true, ties: [['Garrick', 'elder'], ['Tilda', 'elder'], ['Bryn', 'grandparent']] },
  juniper: { name: 'Juniper', visits: true, ties: [['Florian', 'siblings'], ['Hugo', 'siblings']] },
  fern: { name: 'Fern', visits: true, ties: [['Yorick', 'siblings'], ['Linnet', 'siblings']] },
  orrin: { name: 'Orrin', visits: true, ties: [['Harding', 'siblings']] },
  vesna: { name: 'Vesna', visits: true, ties: [['Rowan', 'elder'], ['Edlin', 'grandparent']] },
  ilse: { name: 'Ilse', visits: true, ties: [['Cecily', 'siblings']] },
  gil: { name: 'Gil', visits: true, ties: [['Gytha', 'siblings']] },
  agathe: { name: 'Agathe', visits: false, ties: [['Ansel', 'siblings'], ['Birgit', 'siblings']] },
  pip: { name: 'Pip', visits: false, ties: [['Nesta', 'siblings']] },
  orla: { name: 'Orla', visits: false, ties: [['Sunniva', 'siblings']] }, // the hunters' lodge is a long way out
  tobiah: { name: 'Tobiah', visits: false, ties: [['Leofric', 'elder']] },
}
// kin of kin, among the townsfolk themselves: brothers and sisters by the same parent, and who is a grandchild's other elder
global.REECE_CAST_KIN_TOO = [
  ['Ivy', 'Clover', 'siblings'], ['Ivy', 'Wynn', 'siblings'], ['Benedict', 'Oswin', 'siblings'],
  ['Florian', 'Hugo', 'siblings'], ['Yorick', 'Linnet', 'siblings'],
]

global.REECE_CAST_LINES = {
  maren: [
    'I\'ve brought you a loaf. / And what have you eaten yourself, dearie? / I\'ll eat when I\'m home. / You\'ll eat now. Sit.',
    'You\'re out in the wind again. / I like to see who comes and goes, dearie. / So you do. The whole village knows it.',
    'How are your knees today? / Older than the rest of me, dearie. How\'s that roof of yours? / Dry as a bone. / Good. Then I\'ll sleep.',
    'They say there\'s a new face at the inn. / Two, dearie. One snores. / How d\'you always know?',
  ],
  wren: [
    'You look weary. / I kept watch with the candles. \'Twas a quiet night, Notch be thanked. / Then sleep a little. They\'ll burn without you.',
    'I left flowers at the altar. / I saw. White ones, as our mother used to. / I\'d hoped you\'d know them.',
    'Say a word for my nets, will you? / I do, each morning. For the nets, and for you. / Me first, I hope.',
    'Come and sup with us tonight. / After the evening bell, gladly. Notch keep you till then.',
  ],
  edda: [
    'I\'ve brought you a warm shawl. / I\'ve one laid by, for later. / For later? / For good.',
    'Must you sit among the stones all day? / The company\'s quiet. You were never quiet.',
    'You\'re looking well. / That\'s what they say just before. / Before what? / Quite.',
    'Shall we see you at supper? / If I\'m spared. / You say so every day. / And every day I\'m right.',
  ],
  hale: [
    'Your collar\'s crooked, Captain. / I\'m on duty. / You\'re blushing. / \'Tis the sun. Move along.',
    'Who are the flowers for? / What flowers? / Those behind your back. / Evidence.',
    'You\'ve not slept. / A wall doesn\'t watch itself. / Nor does a brave heart mend itself. Eat something. / ...Leave it there. My thanks.',
    'Do you remember our wooden swords? / I still have mine. If you tell the men, I\'ll deny it.',
  ],
  dagna: [
    'You\'ve coal on your nose. / Aye, an\' there it stays till supper. / Mother would\'ve had a word to say. / She\'d have had two, an\' baith loud.',
    'I\'ve brought you a pie. / Is there meat in it? / There is. / Then ye\'re ma favourite.',
    'Will you not rest a while? / Rest? The rock disnae rest. / The rock doesn\'t get a sore back. / ...Dinnae tell the lads.',
    'You shout louder every year. / They\'re deafer every year. It evens oot.',
  ],
  marta: [
    'I only came to say good day. / And you walked all this way! Here, have a turnip. Have six!',
    'You gave me a basket only yesterday. / And you look thin already, sweetheart! / \'Tis been one night. / A long one!',
    'Someone left flowers on your fence. / Again! Isn\'t this a friendly village? / ...Marta. / Such kind neighbours!',
    'Shall I help you with the weeding? / You\'ll sit down and have some soup, that\'s what you\'ll do.',
  ],
  halloway: [
    'How was the water this morning? / Flat as a plate, and the fish as long as your arm. / Yesterday \'twas as long as a boot. / They grow, my dear. They grow.',
    'You\'ll catch a chill out here. / I\'ve caught everything else. Why not that?',
    'I mended your good net. / Then you\'ve more patience than I taught you. / You taught me to swear at it. / That too has its season.',
    'Come ashore for supper. / When the tide says so. / \'Tis a lake. / Then I\'ll be prompt.',
  ],
  bess: [
    'I came to see how you are. / I\'m busy, that\'s how I am. Have you eaten? / I have. / Not here, you haven\'t. Sit.',
    'You look tired. / And you look underfed. We\'ve all our troubles.',
    'Is there aught I can carry? / Yourself, to that stool. Mind the step. Mind it, I said!',
    'You were shouting again. I heard you from the square. / I was asking nicely. / And the pan? / The pan slipped.',
  ],
  rue: [
    'I\'ve come to see how you fare. / Oh! Did you come by the well? \'Tis slippery there. And windy. Did you wear your scarf?',
    'You sent me nettles. / For tea. Not for the skin. Oh dear, did I write that down? / You did. Four times.',
    'All is well at home. / Well? Quite well? Nobody coughed? / Nobody. / Not even a little?',
    'Take a rest, do. / I would, only the thyme needs... and then the... what was I saying? / That you\'d rest. / Was I?',
  ],
  bram: [
    'Good day, Bram. All well? / The dough rose! It ROSE! / It does that. / Every time \'tis a wonder!',
    'What\'s burning? / Nothing! Everything! Only the edges! / I\'ll open a window. / You\'ve saved us all!',
    'I\'ve brought you the big spoon back. / My spoon! I had given it up for lost! I sang for it! / I had it since Tuesday.',
    'Breathe, Bram. / I\'ve no time to breathe! / In. And out. / ...Oh, that\'s much better. Do you do that often?',
  ],
  hesk: [
    'You could come and see us, you know. / Oh. I didn\'t like to be any trouble. / You\'re kin, Hesk. / Sorry. Yes. Sorry.',
    'There\'s flour in your hair. / Is there? Sorry. It just... settles. / It becomes you.',
    'Did you tell Nell what you meant to tell? / I began to. / And? / I said good morning. It seemed enough.',
    'I\'ve brought you soup. / Oh, you needn\'t have. / I know. / ...\'Tis very good soup.',
  ],
  nell: [
    'I made the bed this morning. / I know. I went and made it again.',
    'I\'ve brought you bread. / Cut straight, I hope. / Fairly straight. / Fairly.',
    'Look, I\'ve a new coat. / The third button\'s sewn with the wrong thread. Give it here. / I\'m still wearing it. / Stand still, then.',
    'We miss you at home. / Is the shelf still by height? / ...It was. / I\'ll come on the morrow.',
  ],
  olsen: [
    'The door you made us still hangs true. / \'Tis oak, and it had time. / And you made it. / That helps.',
    'I used a nail today. / A nail. / Only one. / We\'ll not speak of it.',
    'Will you come and look at our stair? / Does it creak? / A little. / Good. That\'s how you know who\'s coming home.',
    'You taught me well. / The wood taught you. I only stood by and grumbled.',
  ],
  odile: [
    'That chair of yours wobbles, Odile. / Which chair? Where? Who sat on it? / ...I only wished to see your face.',
    'You work too late. / Rule four: a day\'s work is done when \'tis done. / Rule five: your kin wait with the supper. / There\'s no such rule. / There ought to be.',
    'I made a stool. / Hm. The joint\'s clean. / Was that praise? / \'Twas an inspection. ...Aye. It was.',
    'Olsen says you\'re stubborn. / Olsen would know. The best of them always do.',
  ],
  corvin: [
    'You\'ve a new scar. / Shaving. / Truly? / No.',
    'I\'ve brought you supper. / What do I owe? / I\'m your kin, Corvin. / Then I owe double.',
    'Do you never smile? / Did once. Frightened a horse.',
    'Take care of yourself. / Always have. / Twenty-six stitches say otherwise. / Twenty-seven.',
  ],
  brannock: [
    'How fare the old knees? / They tell me \'twill rain. / It rained yesterday. / They\'re slow. Like the rest of me.',
    'Tell me the one of the bridge again. / Ah. There were ten of us on it. / Last time there were six. / The others were late.',
    'You ought to sit down. / I sat down in the year of the great snow. Didn\'t care for it.',
    'Have you eaten? / There was a biscuit. / When? / I\'ll have to think.',
  ],
  juniper: [
    'Good day, Juniper! / Good day, eleven steps from the door, you\'re quick today. What is it? / Only a visit. / Is it signed for?',
    'Sit with me a while. / I can give you a minute and a half. / Two. / Done. Sit!',
    'You\'ve ink on your cheek. / Sorting. Stamps. No time. Which cheek? / Both.',
    'Grandfather would be proud of you. / Grandfather would ask why the noon post left at one past. / ...And then he\'d be proud.',
  ],
  fern: [
    'I\'ve come to see you. / Hush. Clementine\'s just dropped off. / Who\'s Clementine? / The small one. No, the other small one.',
    'Do you ever talk to people? / I\'m talking to you. / You were looking at the goat. / He was listening.',
    'I brought apples. / For me? / ...Yes. / Bartholomew says you\'re lying. But he thanks you.',
    'There\'s straw all over you. / Someone slept on my cloak. I hadn\'t the heart to move her.',
  ],
  orrin: [
    'Your spectacles are on your head. / Impossible. I looked everywhere. / Everywhere but there. / A most cunning place!',
    'You missed supper. / Was there supper? / Three days running. / Fascinating. And what did I eat?',
    'Do you know what day it is? / A philosopher\'s question! / \'Tis Harding\'s question. / Ah. Then no.',
    'We shared a room for ten years, and you never once slept. / I was reading. / You were on fire. / Briefly. And I was still reading.',
  ],
  vesna: [
    'You could wear a lighter coat up here. / Habit. / \'Tis a mild day. / I\'ve been warmer.',
    'What was it like, down there? / Loud. Hot. Poor beds. / And you miss it. / Every day but washday.',
    'I found you a cool place by the water. / Water. Lying about, for anyone to look at. I\'ll never tire of it.',
    'Edlin asks for a tale. / A true one, or one for bedtime? / Is there a difference? / About a week\'s sleep.',
  ],
  ilse: [
    'Did you sleep at all? / There were so many of them out. It would\'ve been rude.',
    'Come down and eat, Ilse. / Is it evening? / \'Tis noon. / Of which day?',
    'What are you looking at? / That one. The faint one. It\'s been there longer than the hills. / And supper\'s been there since six.',
    'Draw me our street. / Which stars were over it? / I never looked. / Oh, {a}.',
  ],
  gil: [
    'Any folk to row today? / One. Then none. Then a duck. / And the duck paid? / In good company.',
    'You\'re late for supper, Gil. / Am I? The lake didn\'t mention it.',
    'The young ones want to row with you. / Send them. The boat\'s already wet. What more can they do? / You\'ve met them. / Aye. I\'ll bring a bucket.',
    'Father says you ought to find a proper trade. / Tell Father I\'ve crossed the lake four thousand times. / And where did it get you? / Home, every time.',
  ],
  agathe: [
    'You come up into the light so seldom. / The light manages without me. / And I don\'t. / ...I\'ll come on the feast day.',
    'Are you never afraid? / Once. It was brief, and it was wrong.',
  ],
  pip: [
    'That\'s my scarf. / I\'m keeping it warm for you. / And my gloves? / Those too. I\'m very kind.',
    'Edmund asks after you. / Say that I\'m well fed and well behaved. / Which of the two is true? / I\'ve eaten.',
  ],
  orla: [
    'You\'ve said four words since I came. / Counted them, did you? / Now \'tis eight.',
    'I brought you a warm hood. / Grey. Good. The deer won\'t mind it. / I made it so you\'d be warm, not hidden. / It does both. My thanks.',
  ],
  tobiah: [
    'Did you put salt in your boots? / I live in a village, Tobiah. / That\'s where they\'d least expect it. / Who? / Just so.',
    'You turned round thrice before you sat. / And have I ever fallen off a chair? / ...No. / There you are, then.',
  ],
}
