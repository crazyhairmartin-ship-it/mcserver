package fotfskills.mixin;

import fotfskills.perk.Perks;
import net.dawson.adorablehamsterpets.entity.custom.HamsterEntity;
import net.dawson.adorablehamsterpets.util.HamsterInteractionUtil;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Treat Saver for hamsters, which use up their food themselves: just before the stack shrinks by one, a successful
 * roll tops it up by one, as AnimalTreatMixin does for every other animal.
 */
@Mixin(value = HamsterInteractionUtil.class, remap = false)
public abstract class HamsterTreatMixin {
    @Inject(method = {"handleTaming", "handleFeeding"}, remap = false, at = @At(value = "INVOKE", remap = false,
            target = "Lnet/minecraft/world/item/ItemStack;m_41774_(I)V"))
    private static void fotfskills$saveTreat(HamsterEntity hamster, Player player, ItemStack stack, InteractionHand hand,
            CallbackInfoReturnable<InteractionResult> cir) {
        if (player instanceof ServerPlayer server && Perks.roll(server, "treat_saver")) {
            stack.m_41769_(1);
        }
    }
}
