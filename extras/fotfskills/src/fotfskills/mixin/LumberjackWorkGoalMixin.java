package fotfskills.mixin;

import com.talhanation.workers.entities.LumberjackEntity;
import com.talhanation.workers.entities.ai.LumberjackWorkGoal;
import net.minecraft.core.BlockPos;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

/**
 * On a slope the corner a woodcutter walks to lies under the ground (their area starts at its lowest tree), and they
 * stop at whatever spot is nearest to it through the earth, for good. Walk to the ground above it instead.
 */
@Mixin(value = LumberjackWorkGoal.class, remap = false)
public abstract class LumberjackWorkGoalMixin {
    @Shadow
    public LumberjackEntity lumberjack;

    @ModifyVariable(method = "moveToPosition", at = @At("HEAD"), argsOnly = true)
    private BlockPos fotfskills$aboveGround(BlockPos pos) {
        if (pos == null) {
            return null;
        }
        Level level = lumberjack.m_9236_();
        BlockPos up = pos;
        for (int i = 0; i < 24 && fotfskills$earth(level, up); i++) {
            up = up.m_7494_();
        }
        return up;
    }

    private static boolean fotfskills$earth(Level level, BlockPos pos) {
        BlockState state = level.m_8055_(pos);
        return state.m_60815_() && !state.m_204336_(BlockTags.f_13106_) && !state.m_204336_(BlockTags.f_13035_);
    }
}
