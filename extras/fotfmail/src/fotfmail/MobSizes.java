package fotfmail;

import java.util.Set;
import net.minecraft.server.TickTask;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.EntityDimensions;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.animal.horse.AbstractHorse;
import net.minecraft.world.entity.monster.Slime;
import net.minecraftforge.common.Tags;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.registries.ForgeRegistries;
import virtuoel.pehkui.api.ScaleData;
import virtuoel.pehkui.api.ScaleType;
import virtuoel.pehkui.api.ScaleTypes;

/**
 * No two animals quite the same size. Each mob gets its own size once (Pehkui, saved with it): most are close to
 * normal, a few up to 15% smaller or larger. Only the body changes: speed, health and damage stay as they are.
 * Left alone: pets that already have an owner, named mobs, bosses, quest characters, hired people and slimes. An
 * animal tamed later keeps the size it had. Dylan, 2026-12-30.
 */
public final class MobSizes {
    private static final String DONE = "fotf_sized";
    private static final float SPREAD = 0.065F;
    private static final float MOST = 0.15F;
    /** Mods whose mobs are bosses, people or already sized. */
    private static final Set<String> SKIP_MODS = Set.of("cataclysm", "mowziesmobs", "player_mobs", "recruits", "workers",
            "endermail", "guardvillagers", "realmrpg_skeletons");

    private MobSizes() {
    }

    static void onJoin(EntityJoinLevelEvent event) {
        if (event.getLevel() instanceof ServerLevel level && event.getEntity() instanceof Mob mob
                && !mob.m_19880_().contains(DONE)) {
            // the mob isn't in the world yet, and its chunk may still be loading
            level.m_7654_().m_6937_(new TickTask(level.m_7654_().m_129921_() + 1, () -> size(mob)));
        }
    }

    private static void size(Mob mob) {
        if (!mob.m_6084_() || mob.m_19880_().contains(DONE) || leaveAlone(mob)) {
            return;
        }
        RandomSource random = mob.m_217043_();
        float size = 1 + Mth.m_14036_((float) random.m_188583_() * SPREAD, -MOST, MOST);
        EntityDimensions body = mob.m_6095_().m_20680_();
        set(ScaleTypes.WIDTH, mob, fit(size * (0.98F + random.m_188501_() * 0.04F), body.f_20377_));
        set(ScaleTypes.HEIGHT, mob, fit(size, body.f_20378_));
        mob.m_20049_(DONE);
    }

    private static boolean leaveAlone(Mob mob) {
        return mob.m_8077_() || mob instanceof Slime || mob.m_6095_().m_204039_(Tags.EntityTypes.BOSSES)
                || mob.m_21233_() > 100 || mob instanceof OwnableEntity pet && pet.m_21805_() != null
                || mob instanceof AbstractHorse horse && horse.m_30614_()
                || SKIP_MODS.contains(ForgeRegistries.ENTITY_TYPES.getKey(mob.m_6095_()).m_135827_())
                || mob.m_19880_().stream().anyMatch(tag -> tag.startsWith("fq_"))
                || ScaleTypes.BASE.getScaleData(mob).getBaseScale() != 1;
    }

    /** Never so large that the body needs another whole block: it would get stuck in doors, gates and pens. */
    private static float fit(float size, float body) {
        float room = Mth.m_14167_(body) - 0.01F;
        return size > 1 ? Math.max(1, Math.min(size, room / body)) : size;
    }

    private static void set(ScaleType type, Mob mob, float size) {
        ScaleData data = type.getScaleData(mob);
        data.setScaleTickDelay(0);
        data.setScale(size);
        data.setPersistence(true);
    }
}
