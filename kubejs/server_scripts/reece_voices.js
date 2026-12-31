// How different people in Reece talk: everybody has a manner of their own, and keeps it.
//
// Next to the lines everyone shares (reece_talk_lines.js) each manner has its greetings, its mutterings, and conversations that
// someone with that manner begins (the other one may be anybody). Where two manners meet that rub each other the wrong way there
// is `clash`: the first speaker is the one named first. Same old tale, same old contractions; coarse is coarse as in a tavern,
// never cruel. Children, beggars and quest characters have none.
// Dylan, 2026-12-31: "i want a variety of voices too like some more crass some more polish some casual etc".

global.REECE_VOICES = {
  who: {
    coarse: ['Garrick', 'Brunna', 'Hamo', 'Wilf', 'Bertram', 'Radulf', 'Ottilie', 'Dunstan', 'Osric', 'Harding', 'Helga'],
    polished: ['Edmund', 'Isolde', 'Aldith', 'Benedict', 'Cecily', 'Linden', 'Winifred', 'Eloise', 'Elswyth'],
    easy: ['Rowan', 'Tobin', 'Perkin', 'Hugo', 'Clover', 'Florian', 'Mabel', 'Una', 'Thurstan', 'Jory', 'Sorrel', 'Fenwick', 'Tilda'],
    gruff: ['Ansel', 'Halden', 'Barnaby', 'Morcar', 'Doran', 'Birgit', 'Leofric', 'Alder'],
    grand: ['Quenna', 'Wystan', 'Pernel', 'Oswin', 'Yorick', 'Nesta', 'Hawise'],
    gentle: ['Ivy', 'Agnes', 'Sunniva', 'Linnet', 'Poppy', 'Wynn', 'Gytha', 'Isemay', 'Marjory'],
  },

  coarse: {
    greet: [
      'Oi, {player}! You look like something the cat sicked up.', 'Well, bugger me. {player} lives!', '{player}! Buy us an ale, you tight old boot.', 'Mind where you\'re treading, {player}. The goat\'s been.',
      'What are you gawping at, {player}?', 'By my hairy backside, \'tis {player}!', 'You smell like a wet troll, {player}. Good hunting?', 'Still got all your fingers, {player}? Good, good.',
    ],
    mutter: [
      'My arse has gone numb.', 'Who let that one rip? Oh. \'Twas me.', 'Bloody boots.', 'I could eat a horse, and the cart after it.', 'Pox on this weather.', 'I\'ve an itch where no gentle soul scratches.',
      'Damn and blast it.', 'I need a piss and a pint, and not in that order.', 'Sod it. That\'ll do.', 'Move, you great lump of a thing.', 'I\'ve seen better work out of a mule\'s hind end.',
    ],
    talk: [
      'Cor, what died in here? / That\'s my cheese. / Then bury it, for pity\'s sake.',
      'I\'ve a boil on my backside the size of a plum. / I\'m eating, {a}. / Is it plum pie?',
      'Pull my finger. / I\'m not falling for that again. / Suit yourself. \'Tis coming either way.',
      'That stew went through me like a cavalry charge. / I did not need to know that. / Nor did the neighbours, but there we are.',
      'You\'ve a face like a slapped rump today. / And yours is no feast either. / Ha! That\'s the spirit.',
      'I drank so much last night, I bade a fence post good evening. / Did it answer? / Better manners than you, it had.',
      'My feet stink. / I had noticed. / I hang the socks on the fence. Keeps the wolves off.',
      'Lend us a coin. / You still owe me two. / Then what\'s one more between friends, you skinflint?',
      'The privy door\'s come off again. / Then sing while you\'re in there. / I do. That\'s what scares folk.',
      'Work, work, work. Bugger it all. / \'Tis hardly past morning. / And I\'ve been sick of it since dawn.',
      'I sneezed so hard I split my breeches. / Can they be mended? / Aye. But those who saw it can\'t be.',
      'Best ale I ever had was out of a boot. / Whose boot? / D\'you know, I ne\'er asked.',
    ],
  },

  polished: {
    greet: [
      'Good day to you, {player}. I trust the road was kind?', 'Ah, {player}. What a pleasure, as always.', 'You honour our little town, {player}.', 'Might I say how well you look, {player}?',
      'Your servant, {player}.', 'Do forgive the state of the street, {player}.', 'I was hoping our paths would cross, {player}.', 'Pray give my regards to your household, {player}.',
    ],
    mutter: [
      'One does what one can.', 'Is that dust? On my sleeve?', 'A place for everything, and everything in its place.', 'I really must speak to someone about that gutter.', 'Posture, now. Posture.',
      'How very vexing.', 'I shall write a most courteous letter of complaint.', 'Manners cost nothing.', 'A touch to the left. There. Exquisite.', 'I declare, the light is most becoming today.',
    ],
    talk: [
      'I wonder if I might trouble you for the hour? / Past noon, by the shadow. / You\'re too kind.',
      'Might I offer you some tea? / Has it honey in it? / My dear {b}, I\'m not a barbarian.',
      'I find the evenings here quite incomparable. / They\'re pleasant enough. / Pleasant! What a gift you have for words.',
      'One hears the most shocking things at the market. / Such as? / Oh, I couldn\'t possibly. Come closer.',
      'Would you be so good as to hold this? / What is it? / I\'ve not the faintest notion. It was leaning on my door.',
      'I had the good fortune to dine at the manor. / How was it? / There were three spoons, {b}. Three.',
      'Forgive me, but your collar is a little crooked. / \'Tis always crooked. / Then we\'ll call it a fashion.',
      'I must commend you upon your garden. / I ne\'er touch it. / Then I commend your restraint.',
      'I\'ve been considering a new hat. / What\'s wrong with the old one? / It has been seen, {b}. Twice.',
      'We should have music in the square of an evening. / Old Wilf has a drum. / I said music.',
    ],
  },

  easy: {
    greet: [
      'Ho there, {player}!', '{player}! There you are. Fancy a sit-down?', 'All well, {player}?', 'Hey now, look who it is!', 'Morning, {player}. Or is it noon? I\'ve lost track.', '\'Lo, {player}. Nice day for doing not much.',
      'Off again, {player}? You ne\'er stop.', 'No rush, {player}. There\'s ne\'er any rush.',
    ],
    mutter: [
      'Eh, it can wait.', 'Close enough.', 'Now where\'d I put that?', 'Just five minutes. Then I\'ll start.', 'Doo-dee-doo...', 'Can\'t complain. Well, could. Won\'t.', 'Reckon it\'s about time for a bite.', 'That\'s tomorrow\'s trouble.',
      'Oh! I was meant to be somewhere.', 'Nice bit of sun, that.',
    ],
    talk: [
      'So, what\'s doing? / Not a lot. You? / Not a lot. / Grand, isn\'t it?',
      'Got any of that pie left? / There was half this morning. / Was. Right. That might\'ve been me.',
      'Reckon it\'ll rain? / Might do. / Might not, though. / Aye, might not.',
      'D\'you want to skive off and go fishing? / I\'ve work to do. / So\'s everyone. The fish don\'t mind.',
      'I was going to fix that gate today. / And? / And then I sat down.',
      'You know what\'s good? Toast. / Toast is good. / That\'s all. Just wanted to say.',
      'You coming down the tavern later? / I said I\'d have an early night. / So that\'s a yes, then.',
      'Did you ever find that hat? / I was wearing it. / Happens to me with the spectacles.',
      'What day is it, anyway? / Does it matter? / Ha! Now you\'re getting the hang of it.',
      'I owe you a favour, don\'t I? / Two. / Best keep it at two, then. Nice round number.',
      'Had the oddest dream. There was a duck. / And? / No, that was it. Just a duck. Looking at me.',
    ],
  },

  gruff: {
    greet: ['{player}.', 'Hm. You again.', 'Aye?', 'What d\'you need, {player}?', 'You\'re in my light.', 'Shut the gate behind you.', 'Still alive, then. Good.', 'Make it short, {player}.'],
    mutter: ['Hmph.', 'Too loud here.', 'Folk talk too much.', 'Should\'ve stayed abed.', 'Won\'t do itself.', 'Typical.', 'Knew it.', 'Bah.', 'In my day it held.', 'One more, then done.'],
    talk: [
      'Cold. / \'Tis, a bit. / Said so.',
      'You\'re late. / By a breath or two! / Late.',
      'Hm. / What is it, {a}? / Nothing. / You\'re sure? / I said nothing.',
      'That your cart? / It is. / Move it. / You might say please. / Might.',
      'I don\'t like it. / What don\'t you like? / Haven\'t decided.',
      'Good stew, last night. / Why, {a}! Is that praise? / Don\'t make a feast of it.',
      'You talk a lot. / Somebody has to. / Do they?',
      'Fence is down. / Shall I help you mend it? / ... Aye. Ta.',
      'Brought you this. / A whole ham! What for? / You were poorly. Eat it.',
      'They want me to dance at the harvest. / And will you? / I\'ll stand near it.',
    ],
  },

  grand: {
    greet: [
      'Hark! \'Tis {player}, in the very flesh!', '{player}! The sun itself comes out to greet you!', 'Sound the horns! {player} is come!', 'O {player}, you\'ll ne\'er believe the morning I\'ve had!', 'There stands a legend! Well, there stands {player}.',
      'Tell me everything, {player}. Leave out nothing!', 'At last, {player}! I was wasting away!', 'Make way, good people, make way for {player}!',
    ],
    mutter: [
      'They\'ll sing of this day.', 'Alas! I\'ve dropped it.', 'O cruel, cruel stairs.', 'If I perish of hunger, bury me by the bakery.', 'What a sky! What a day! What a smell!', 'Once more, my heart, once more!', 'I was born for greater things than turnips.',
      'Betrayed! By my own bootlace!', 'And the crowd falls silent...', 'Ne\'er has a bucket been carried so nobly.',
    ],
    talk: [
      'I have suffered a loss beyond all telling! / Who died? / My good spoon, {b}. It snapped.',
      'Picture it: midnight, thunder, and I, alone! / Where was this? / In my pantry. The candle went out.',
      'This is the finest day of my life! / You said that yesterday. / And I was right yesterday!',
      'I\'m writing a ballad. / What of? / Of me. It has forty verses, so far.',
      'I wrestled a beast at dawn. / What beast? / A goose. But a goose of dreadful size!',
      'Swear you\'ll tell no one! / I swear it. / I put turnip in the apple pie.',
      'Behold my new cloak! / Is it not your old one, turned about? / Behold it, I said!',
      'My enemy has returned. / What enemy? / The pigeon, {b}. It mocks me from the roof.',
      'If I should fall today, remember me! / You\'re only going to the well. / Many have gone to the well, {b}.',
      'Ne\'er has any soul been so weary! / You\'ve carried one basket. / But with what feeling!',
    ],
  },

  gentle: {
    greet: [
      'Oh, {player}! I was just thinking of you.', 'Come in out of the wind, {player}.', 'You will be careful out there, {player}?', 'Bless you, {player}. You\'ve a kind face.', 'Have you eaten, {player}? You look thin.', 'Softly, {player}. There\'s a wren on the sill.',
      'I left a lamp lit for you, {player}.', 'You\'re always welcome here, {player}. You know that.',
    ],
    mutter: [
      'There now, little one. Back to your leaf.', 'Even the weeds want to live.', 'What a dear old wall that is.', 'Hush, hush. All is well.', 'I do hope everyone is warm tonight.', 'Thank you, tree.', 'Look how the light lies on the water.',
      'I\'ll make a little extra, in case.', 'Good morrow, sparrow.', 'I think that cloud is smiling.',
    ],
    talk: [
      'You seem sad today, {b}. / Do I? / A little. I\'ve time, if you have words.',
      'I put out crumbs for the birds. / They ate my seeds, last spring. / Then they\'ll be fond of you already.',
      'I knitted you these. The nights are turning. / For me? / Your hands always look so cold.',
      'There\'s a hedgehog living under my step. / Will you chase it off? / Chase it? I\'ve named it.',
      'I moved every snail off the path this morning. / All of them? / They\'ve such a long way to go, otherwise.',
      'Listen. / I don\'t hear a thing. / Yes. Isn\'t it lovely?',
      'I couldn\'t sleep for thinking of the lambs. / They\'re well, I looked in. / Oh, bless you for that.',
      'You did a kind thing yesterday. I saw. / \'Twas nothing. / It meant the world to them.',
      'If you\'re e\'er lonely, my kettle\'s always on. / I may well come. / I\'ll set out the blue cup.',
      'I told the bees about the harvest. / And what did they say? / They were pleased for us.',
    ],
  },

  clash: {
    'coarse polished': [
      'What\'s that round your neck, a napkin? / \'Tis a cravat. / Good. You\'ve egg on it.',
      'Oi, fancy-breeches! You dropped your hanky. / How gallant. / I\'ve only blown my nose on it the once.',
      'D\'you ne\'er scratch, {b}? / Not in company. / Then what\'s company for?',
      'Care for a swig? / From the same jug? / I wiped it on my sleeve! / That was my fear.',
      'I belched so loud the dog left. / How proud your mother must be. / Where d\'you think I learned it?',
    ],
    'polished coarse': [
      'Must you spit, {b}? / Must you breathe so posh? / I\'ll take that as a yes.',
      'I believe the word you seek is "pardon". / Pardon my arse. / We\'re halfway there.',
      'Your boots, {b}. On my clean step. / \'Tis only dung. / Only!',
      'A gentle word opens many a door. / So does a good kick. / I tremble for your doors.',
    ],
    'grand gruff': [
      'Did you ever see such a sunset! It burns! It weeps! / \'Tis orange. / You have the soul of a turnip, {b}.',
      'Shall I tell you of my great sorrow? / No. / It began upon a Tuesday...',
      'Embrace me, old friend! / I\'d rather not. / Your eyes say otherwise! / They don\'t.',
    ],
    'gentle coarse': [
      'You\'ve a good heart under all that, {b}. / I\'ve a good belch under it, too. / I know. We all know.',
      'I washed your shirt for you. / What for? \'Twas only worn since harvest. / That is why, dear.',
    ],
    'easy polished': [
      'All right, {b}? Pull up a crate. / A crate? / \'Tis a good crate. / Well. When in Reece.',
      'You\'ve got a leaf in your hair. / Where? How long? Who has seen it? / Easy, now. It suits you.',
    ],
    'gruff easy': [
      'You\'re leaning. / I\'m resting. / You\'re leaning on my wall. / \'Tis a restful wall.',
      'Working hard? / Hardly. You? / Aye. / One of us had to, eh?',
    ],
  },
}

// 'coarse', 'polished', 'easy', 'gruff', 'grand' or 'gentle': always the same for the same name
global.REECE_VOICE_OF = name => {
  let who = global.REECE_VOICES.who
  let kinds = Object.keys(who)
  return kinds.filter(kind => who[kind].indexOf(name) >= 0)[0] || kinds[global.REECE_CHANCE(name.toLowerCase(), 3) % kinds.length]
}
