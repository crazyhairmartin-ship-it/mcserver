package fotfskills.mixin;

import com.talhanation.recruits.VillagerEvents;
import com.talhanation.recruits.entities.AbstractRecruitEntity;
import com.talhanation.recruits.world.RecruitsGroup;
import fotfskills.compat.QuestCharacters;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Villager Recruits replaces a villager with a new entity in three places; none of them may take a quest character:
 * becoming a noble (VillagerBecomeNobleGoal), turning into a soldier because of its profession, and being hired.
 * Villager Workers' hires go through the same method as soldiers'.
 */
@Mixin(value = VillagerEvents.class, remap = false)
public abstract class VillagerEventsMixin {
    @Inject(method = "createNobleVillager", at = @At("HEAD"), cancellable = true)
    private static void fotfskills$noQuestNoble(Villager villager, CallbackInfo ci) {
        if (QuestCharacters.tagged(villager.m_19880_())) ci.cancel();
    }

    @Inject(method = "createRecruit", at = @At("HEAD"), cancellable = true)
    private static void fotfskills$noQuestSoldier(Villager villager, EntityType<? extends AbstractRecruitEntity> type,
                                                  CallbackInfo ci) {
        if (QuestCharacters.tagged(villager.m_19880_())) ci.cancel();
    }

    @Inject(method = "createHiredRecruitFromVillager", at = @At("HEAD"), cancellable = true)
    private static void fotfskills$noQuestHire(ServerLevel level, Villager villager,
                                               EntityType<? extends AbstractRecruitEntity> type, Player player,
                                               RecruitsGroup group, CallbackInfo ci) {
        if (QuestCharacters.tagged(villager.m_19880_())) ci.cancel();
    }
}
