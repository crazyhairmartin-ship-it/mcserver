package fotfskills.mixin;

import fotfskills.perk.CraftPerks;
import java.util.function.Consumer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Book Saver hook: ItemStack.hurtAndBreak (m_41622_) shrinks the stack (m_41774_) only when durability actually ran out.
 * Right before that, the stack still has its enchantments, so CraftPerks.saveBook can turn them into a book. Covers
 * tools, weapons, fishing rods, bows, shields and armour alike.
 */
@Mixin(value = ItemStack.class, remap = false)
public abstract class ItemStackBreakMixin {
    @Inject(method = "m_41622_", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/item/ItemStack;m_41774_(I)V"),
            remap = false)
    private <T extends LivingEntity> void fotfskills$bookSaver(int amount, T entity, Consumer<T> onBroken, CallbackInfo ci) {
        if (entity instanceof ServerPlayer player) {
            CraftPerks.saveBook(player, (ItemStack) (Object) this);
        }
    }
}
