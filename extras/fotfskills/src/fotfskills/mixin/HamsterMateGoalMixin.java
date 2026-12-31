package fotfskills.mixin;

import fotfskills.perk.BreedingPerks;
import net.dawson.adorablehamsterpets.entity.AI.HamsterMateGoal;
import net.dawson.adorablehamsterpets.entity.custom.HamsterEntity;
import net.minecraft.advancements.CriteriaTriggers;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.stats.Stats;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.Entity;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.entity.living.BabyEntitySpawnEvent;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Hamsters have their own breeding code, which skips everything vanilla does for a birth. The first of a litter now
 * counts as one: Forge's baby event (Breeder, Prized Stock, breeding quests), the "animals bred" stat (Taming and
 * Farming XP) and the advancement. Every baby of the litter gets Breeder's growth and Bloodlines' looks.
 */
@Mixin(value = HamsterMateGoal.class, remap = false)
public abstract class HamsterMateGoalMixin {
    @Shadow(remap = false) private HamsterEntity hamster;
    @Shadow(remap = false) private HamsterEntity targetMate;
    @Unique private boolean fotfskills$counted;

    @Inject(method = "breed", at = @At("HEAD"), remap = false)
    private void fotfskills$newLitter(CallbackInfo ci) {
        fotfskills$counted = false;
    }

    @Redirect(method = "breed", remap = false, at = @At(value = "INVOKE", remap = false,
            target = "Lnet/minecraft/server/level/ServerLevel;m_7967_(Lnet/minecraft/world/entity/Entity;)Z"))
    private boolean fotfskills$born(ServerLevel level, Entity baby) {
        ServerPlayer owner = hamster.m_269323_() instanceof ServerPlayer a ? a
                : targetMate.m_269323_() instanceof ServerPlayer b ? b : null;
        if (owner != null && baby instanceof AgeableMob child) {
            if (fotfskills$counted) {
                BreedingPerks.shape(owner, child, hamster, targetMate);
            } else {
                fotfskills$counted = true;
                ((AnimalLoveAccessor) hamster).fotfskills$setLoveCause(owner.m_20148_());
                MinecraftForge.EVENT_BUS.post(new BabyEntitySpawnEvent(hamster, targetMate, child));
                owner.m_36220_(Stats.f_12937_);
                CriteriaTriggers.f_10581_.m_147278_(owner, hamster, targetMate, child);
            }
        }
        return level.m_7967_(baby);
    }
}
