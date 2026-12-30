package fotfskills.mixin;

import com.talhanation.recruits.entities.VillagerNobleEntity;
import com.talhanation.recruits.network.MessageHireFromNobleVillager;
import com.talhanation.recruits.world.RecruitsGroup;
import fotfskills.compat.QuestCharacters;
import java.util.Comparator;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.entity.npc.VillagerProfession;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * The client names the villager a hire uses up (it can't see entity tags), so a quest character it picked is swapped
 * here for the nearest villager the mod would accept: a grown one without a job within 32 blocks of the player. With
 * none, nothing happens: no hire and no payment.
 */
@Mixin(value = MessageHireFromNobleVillager.class, remap = false)
public abstract class MessageHireFromNobleVillagerMixin {
    @Inject(method = "createRecruit", at = @At("HEAD"), cancellable = true)
    private void fotfskills$anotherVillager(ServerLevel level, Villager villager, VillagerNobleEntity noble,
                                            Player player, RecruitsGroup group, CallbackInfo ci) {
        if (!QuestCharacters.tagged(villager.m_19880_())) return;
        ci.cancel();
        level.m_6443_(Villager.class, player.m_20191_().m_82400_(32.0), other -> other.m_6084_() && !other.m_6162_()
                        && other.m_7141_().m_35571_().equals(VillagerProfession.f_35585_)
                        && !QuestCharacters.tagged(other.m_19880_()))
                .stream()
                .min(Comparator.comparingDouble(other -> other.m_20270_(player)))
                .ifPresent(other -> ((MessageHireFromNobleVillager) (Object) this)
                        .createRecruit(level, other, noble, player, group));
    }
}
