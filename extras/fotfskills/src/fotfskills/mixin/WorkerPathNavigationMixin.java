package fotfskills.mixin;

import com.talhanation.workers.entities.AbstractWorkerEntity;
import com.talhanation.workers.entities.ai.navigation.WorkerPathNavigation;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.ai.navigation.PathNavigation;
import net.minecraft.world.level.pathfinder.Path;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Villager Workers find their way with 512 steps of searching and no further than 32 blocks. In a village that isn't
 * enough to get round a row of houses, so they walk to the nearest point they did find, often the wrong side of the
 * wall their bed stands against. Search 4096 steps (AsyncPathNavigationMixin has the distance). The search runs off the
 * main thread; where there is no way at all, their goals ask again every 5 ticks, so then wait 2 seconds in between.
 */
@Mixin(value = WorkerPathNavigation.class, remap = false)
public abstract class WorkerPathNavigationMixin {
    @Unique
    private static final int FOTF_STEPS = 4096;
    @Unique
    private static final int FOTF_RETRY = 40;

    @Shadow
    @Final
    private AbstractWorkerEntity worker;
    @Unique
    private BlockPos fotfskills$noWayTo;
    @Unique
    private long fotfskills$since;

    @ModifyVariable(method = "m_5532_", at = @At("HEAD"), argsOnly = true)
    private int fotfskills$searchLonger(int steps) {
        return Math.max(steps, FOTF_STEPS);
    }

    @Inject(method = "m_26519_", at = @At("HEAD"), cancellable = true)
    private void fotfskills$waitBeforeRetry(double x, double y, double z, double speed, CallbackInfoReturnable<Boolean> cir) {
        Path path = ((PathNavigation) (Object) this).m_26570_();
        // a path without steps has no target to ask for
        if (path == null || path.m_77398_() == 0 || !path.m_77392_() || path.m_77403_()) {
            return;
        }
        BlockPos to = new BlockPos((int) x, (int) y, (int) z);
        if (!to.equals(path.m_77406_())) {
            return;
        }
        long now = worker.m_9236_().m_46467_();
        if (!to.equals(fotfskills$noWayTo)) {
            fotfskills$noWayTo = to;
            fotfskills$since = now;
        } else if (now - fotfskills$since >= FOTF_RETRY) {
            fotfskills$noWayTo = null;
            return;
        }
        cir.setReturnValue(true);
    }
}
