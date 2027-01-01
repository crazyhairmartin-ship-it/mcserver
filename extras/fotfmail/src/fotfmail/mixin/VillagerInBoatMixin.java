package fotfmail.mixin;

import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.npc.AbstractVillager;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.entity.vehicle.Boat;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;

/**
 * A grown villager sits as low in a boat or ship as a player does (getMyRidingOffset, m_6049_), not with their feet on the
 * thwart: the people of Reece go rowing and take the ferry. Chairs and everything else stay as they are.
 */
@Mixin(Villager.class)
public abstract class VillagerInBoatMixin extends AbstractVillager {
    private VillagerInBoatMixin(EntityType<? extends AbstractVillager> type, Level level) {
        super(type, level);
    }

    public double m_6049_() {
        return m_20202_() instanceof Boat && !m_6162_() ? -0.36D : super.m_6049_();
    }
}
