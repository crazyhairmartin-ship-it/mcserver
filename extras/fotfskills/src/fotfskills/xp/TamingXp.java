package fotfskills.xp;

import java.util.Collections;
import java.util.Set;
import java.util.UUID;
import java.util.WeakHashMap;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;

/**
 * Taming XP, once per animal. Forge's AnimalTameEvent, horses' tameWithName and Gentle Hand pay directly. Many mods
 * (RACCOONS!, Adorable Hamster Pets...) fire no event but do set off vanilla's "tamed an animal" advancement trigger
 * (TameAnimalTriggerMixin); that pays only when the player right-clicked that animal in the same tick, so summoning
 * spells that hand you a tamed creature earn nothing.
 */
public final class TamingXp {
    private static final Set<Entity> PAID = Collections.newSetFromMap(new WeakHashMap<>());
    private static UUID touchedAnimal;
    private static UUID touchedBy;
    private static long touchedAt;

    private TamingXp() {
    }

    /** The player is right-clicking this animal now. */
    public static void touched(ServerPlayer player, Entity animal) {
        touchedAnimal = animal.m_20148_();
        touchedBy = player.m_20148_();
        touchedAt = player.m_9236_().m_46467_();
    }

    public static void tamedTrigger(ServerPlayer player, Entity animal) {
        if (animal.m_20148_().equals(touchedAnimal) && player.m_20148_().equals(touchedBy)
                && player.m_9236_().m_46467_() == touchedAt) {
            pay(player, animal);
        }
    }

    public static void pay(ServerPlayer player, Entity animal) {
        if (PAID.add(animal)) {
            AmountSource.award(player, "tame", 1);
        }
    }
}
