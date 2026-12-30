package fotfskills.mixin;

import com.talhanation.recruits.entities.AbstractRecruitEntity;
import com.talhanation.recruits.entities.ai.RecruitUpkeepEntityGoal;
import com.talhanation.workers.entities.AbstractWorkerEntity;
import com.talhanation.workers.entities.ai.RecruitStorageUpkeepGoal;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** A hungry worker's walk to the store ran alongside going to bed, so they were dragged to and fro all night: bed first. */
@Mixin(value = RecruitStorageUpkeepGoal.class, remap = false)
public abstract class RecruitStorageUpkeepGoalMixin extends RecruitUpkeepEntityGoal {
    private RecruitStorageUpkeepGoalMixin(AbstractRecruitEntity recruit) {
        super(recruit);
    }

    @Inject(method = {"m_8036_", "m_8045_"}, at = @At("HEAD"), cancellable = true)
    private void fotfskills$bedFirst(CallbackInfoReturnable<Boolean> cir) {
        if (recruit instanceof AbstractWorkerEntity worker && worker.needsToSleep()) {
            cir.setReturnValue(false);
        }
    }
}
