package fotfskills.mixin;

import com.talhanation.workers.entities.AbstractWorkerEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/**
 * Workers dig at the speed of the item they are "using" (as in eating or drawing a bow), so always bare-handed: 45 ticks
 * for deepslate with an iron pickaxe. Go by the tool in their hand, at a player's speed (15 ticks). The method doubles
 * what this returns; without a proper tool they keep the speed they had.
 */
@Mixin(value = AbstractWorkerEntity.class, remap = false)
public abstract class AbstractWorkerEntityMixin {
    @Redirect(method = "mineBlock", at = @At(value = "INVOKE",
        target = "Lnet/minecraft/world/item/ItemStack;m_41691_(Lnet/minecraft/world/level/block/state/BlockState;)F"))
    private float fotfskills$toolSpeed(ItemStack used, BlockState state) {
        ItemStack tool = ((AbstractWorkerEntity) (Object) this).m_21205_();
        return Math.max(used.m_41691_(state), tool.m_41691_(state) / 2.0f);
    }
}
