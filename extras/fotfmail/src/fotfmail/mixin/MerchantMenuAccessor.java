package fotfmail.mixin;

import net.minecraft.world.inventory.MerchantMenu;
import net.minecraft.world.item.trading.Merchant;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

/** MerchantMenu.trader (f_40027_) is private; FairTrade needs to know who is trading. */
@Mixin(MerchantMenu.class)
public interface MerchantMenuAccessor {
    @Accessor(value = "f_40027_", remap = false)
    Merchant fotfmail$trader();
}
