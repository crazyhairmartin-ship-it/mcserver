package fotfskills.compat;

import java.util.List;

public class QuestCharactersTest {
    static int failed = 0;

    static void check(String name, boolean ok) {
        if (!ok) failed++;
        System.out.println((ok ? "PASS  " : "FAIL  ") + name);
    }

    public static void main(String[] args) {
        check("a placed character is one", QuestCharacters.tagged(List.of("fq_npc", "fq_npc.maren")));
        check("any character id is one", QuestCharacters.tagged(List.of("fq_npc.someone_new")));
        check("an untagged villager is not", !QuestCharacters.tagged(List.of()));
        check("other tags are not", !QuestCharacters.tagged(List.of("reece_worker", "fq_owner.x", "my_fq_npc.maren")));
        if (failed > 0) throw new AssertionError(failed + " QuestCharacters check(s) failed");
    }
}
