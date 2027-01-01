package fotfmail;

import java.util.Set;
import net.minecraft.server.TickTask;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.EntityDimensions;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.WaterAnimal;
import net.minecraft.world.entity.animal.horse.AbstractHorse;
import net.minecraft.world.entity.monster.Slime;
import net.minecraftforge.common.Tags;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.registries.ForgeRegistries;
import virtuoel.pehkui.api.ScaleData;
import virtuoel.pehkui.api.ScaleType;
import virtuoel.pehkui.api.ScaleTypes;

/**
 * No two animals quite the same size. Each mob gets its own size once (Pehkui, saved with it). Animals run from 30%
 * smaller to 25% larger, most of them within 13%; villagers, monsters and the rest stay within 15%, most within 7%.
 * Only the body changes: speed, health and damage stay as they are. What it bumps into things with always takes up
 * as many blocks as before (see fit), what you see gets the whole difference.
 * Left alone: pets that already have an owner, named mobs, bosses, quest characters, hired people and slimes. An
 * animal tamed later keeps the size it had. Dylan, 2026-12-30.
 */
public final class MobSizes {
    private static final String DONE = "fotf_sized";
    /** Animals got a wider range on 2026-12-31: those sized before that are sized once more. */
    private static final String ANIMAL_DONE = "fotf_sized2";
    /** A little more than the gap between a fence post and the block beside it. */
    private static final float GAP = 0.385F;
    /** Mods whose mobs are bosses, people or already sized. */
    private static final Set<String> SKIP_MODS = Set.of("cataclysm", "mowziesmobs", "player_mobs", "recruits", "workers",
            "endermail", "guardvillagers", "realmrpg_skeletons");

    private MobSizes() {
    }

    static void onJoin(EntityJoinLevelEvent event) {
        if (event.getLevel() instanceof ServerLevel level && event.getEntity() instanceof Mob mob
                && !mob.m_19880_().contains(tag(mob))) {
            // the mob isn't in the world yet, and its chunk may still be loading
            level.m_7654_().m_6937_(new TickTask(level.m_7654_().m_129921_() + 1, () -> size(mob)));
        }
    }

    private static void size(Mob mob) {
        if (!mob.m_6084_() || mob.m_19880_().contains(tag(mob)) || leaveAlone(mob)) {
            return;
        }
        RandomSource random = mob.m_217043_();
        float roll = (float) random.m_188583_();
        float size = 1 + (isAnimal(mob) ? Mth.m_14036_(roll * 0.13F, -0.30F, 0.25F) : Mth.m_14036_(roll * 0.065F, -0.15F, 0.15F));
        EntityDimensions body = mob.m_6095_().m_20680_();
        set(mob, ScaleTypes.WIDTH, ScaleTypes.MODEL_WIDTH, size * (0.98F + random.m_188501_() * 0.04F), body.f_20377_, GAP);
        set(mob, ScaleTypes.HEIGHT, ScaleTypes.MODEL_HEIGHT, size, body.f_20378_, 0);
        mob.m_20049_(tag(mob));
    }

    private static boolean isAnimal(Mob mob) {
        return mob instanceof Animal || mob instanceof WaterAnimal;
    }

    private static String tag(Mob mob) {
        return isAnimal(mob) ? ANIMAL_DONE : DONE;
    }

    private static boolean leaveAlone(Mob mob) {
        return mob.m_8077_() || mob instanceof Slime || mob.m_6095_().m_204039_(Tags.EntityTypes.BOSSES)
                || mob.m_21233_() > 100 || mob instanceof OwnableEntity pet && pet.m_21805_() != null
                || mob instanceof AbstractHorse horse && horse.m_30614_()
                || SKIP_MODS.contains(ForgeRegistries.ENTITY_TYPES.getKey(mob.m_6095_()).m_135827_())
                || mob.m_19880_().stream().anyMatch(tag -> tag.startsWith("fq_"))
                || ScaleTypes.BASE.getScaleData(mob).getBaseScale() != 1;
    }

    /**
     * The body takes up as many whole blocks as it always did: one more and it would get stuck in doors, gates and
     * pens, one less (or narrower than the gap beside a fence post) and it would slip out of them.
     */
    private static float fit(float size, float body, float gap) {
        float blocks = Mth.m_14167_(body);
        float most = Math.max(1, (blocks - 0.01F) / body);
        float least = Math.min(1, (blocks > 1 ? blocks - 0.99F : gap) / body);
        return Mth.m_14036_(size, least, most);
    }

    /** The body gets the size that fits; the model, which follows the body, makes up the rest. */
    private static void set(Mob mob, ScaleType body, ScaleType model, float size, float normal, float gap) {
        float fitted = fit(size, normal, gap);
        set(body, mob, fitted);
        if (fitted != size) {
            set(model, mob, size / fitted);
        }
    }

    private static void set(ScaleType type, Mob mob, float size) {
        ScaleData data = type.getScaleData(mob);
        data.setScaleTickDelay(0);
        data.setScale(size);
        data.setPersistence(true);
    }
}
