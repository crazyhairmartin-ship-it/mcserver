package fotfskills.mixin;

import fotfskills.xp.TamingXp;
import net.minecraft.advancements.critereon.TameAnimalTrigger;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.animal.Animal;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Taming XP for mods that skip Forge's tame event: vanilla's "tamed an animal" trigger (m_68829_). See TamingXp. */
@Mixin(value = TameAnimalTrigger.class, remap = false)
public abstract class TameAnimalTriggerMixin {
    @Inject(method = "m_68829_", at = @At("HEAD"), remap = false)
    private void fotfskills$tamed(ServerPlayer player, Animal animal, CallbackInfo ci) {
        TamingXp.tamedTrigger(player, animal);
    }
}
