package fotfskills.compat;

import java.util.Collection;

/** Quest characters (quest_npcs.js tags them fq_npc.&lt;id&gt;), which other mods must leave as they are. */
public final class QuestCharacters {
    public static boolean tagged(Collection<String> tags) {
        for (String tag : tags) if (tag.startsWith("fq_npc.")) return true;
        return false;
    }
}
