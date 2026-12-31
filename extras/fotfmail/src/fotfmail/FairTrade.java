package fotfmail;

import fotfmail.mixin.MerchantMenuAccessor;
import java.util.Set;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.inventory.MerchantMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.trading.Merchant;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraftforge.event.entity.player.PlayerContainerEvent;
import net.minecraftforge.registries.ForgeRegistries;

/**
 * Every trader asks 40% less of whatever you hand over, so buying is cheaper and selling pays better. Dylan, 2026-12-30:
 * things were too expensive and sold for too little. It is a price difference put on when the trade screen opens, the
 * way vanilla does reputation, so it covers old and modded traders and the saved trades keep their own prices.
 */
public final class FairTrade {
    private static final float OFF = 0.4F;
    /** Trades that would become a money machine: bought cheaper than another trader pays for them. */
    private static final Set<String> KEEP = Set.of("minecraft:glass_pane", "minecraft:stick",
            "irons_spellbooks:common_ink", "irons_spellbooks:uncommon_ink", "irons_spellbooks:rare_ink",
            "irons_spellbooks:epic_ink", "irons_spellbooks:legendary_ink", "irons_spellbooks:greater_healing_potion");
    /** Joke traders with endless stock keep their prices too. */
    private static final int ENDLESS = 1000;

    private FairTrade() {
    }

    /** Fires after vanilla has worked out a villager's prices and before they are sent to the player. */
    static void onOpen(PlayerContainerEvent.Open event) {
        if (!(event.getContainer() instanceof MerchantMenu menu) || event.getEntity().m_9236_().f_46443_) {
            return;
        }
        Merchant trader = ((MerchantMenuAccessor) menu).fotfmail$trader();
        // a villager's differences are worked out anew each time; other traders keep the last one, so theirs is replaced
        boolean fresh = trader instanceof Villager;
        for (MerchantOffer offer : menu.m_40075_()) {
            int off = discount(offer);
            offer.m_45359_((fresh ? offer.m_45377_() : 0) - off);
        }
    }

    private static int discount(MerchantOffer offer) {
        if (offer.m_45373_() > ENDLESS || keeps(offer.m_45352_()) || keeps(offer.m_45368_())) {
            return 0;
        }
        return Math.round(offer.m_45352_().m_41613_() * OFF);
    }

    private static boolean keeps(ItemStack stack) {
        return KEEP.contains(String.valueOf(ForgeRegistries.ITEMS.getKey(stack.m_41720_())));
    }
}
