package fotfskills.perk;

import java.util.HashSet;
import java.util.Map;
import java.util.Random;
import java.util.Set;

/** Rare looks: raccoons only get rare coats, hamsters a whole genome, unknown animals nothing. */
public final class BloodlinesTest {
    public static void main(String[] args) {
        Set<Object> coats = new HashSet<>();
        Random random = new Random(7);
        for (int i = 0; i < 200; i++) {
            coats.add(Bloodlines.rare("raccoons:raccoon", random).get("ColorVariant"));
            Map<?, ?> genome = (Map<?, ?>) Bloodlines.rare("adorablehamsterpets:hamster", random).get("HamsterGenome");
            check(genome.get("eyeGenotype").equals(2) && genome.get("basePaletteId") instanceof String, "hamster genome");
        }
        check(coats.equals(Set.of((byte) 11, (byte) 12, (byte) 13, (byte) 14)), "raccoon coats " + coats);
        check(Bloodlines.rare("alexsmobs:raccoon", new Random()).isEmpty(), "others keep their own looks");
        System.out.println("BloodlinesTest ok");
    }

    private static void check(boolean ok, String what) {
        if (!ok) { System.out.println("FAIL: " + what); System.exit(1); }
    }
}
