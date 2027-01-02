// Commands sent from outside the game (RCON) are told to every operator in chat, one line each: hundreds when something is being built.
// tools/reece/build_sewer.py turns command feedback off before a batch, and this turns it back on without a line of its own.
// From the next restart broadcast-rcon-to-ops=false does the same for everything.
ServerEvents.customCommand('feedback_on', event => {
  event.server.runCommandSilent('gamerule sendCommandFeedback true')
})
