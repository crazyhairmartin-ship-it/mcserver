package fotfskills.mixin;

import com.talhanation.workers.entities.FarmerEntity;
import com.talhanation.workers.entities.ai.FarmerWorkGoal;
import com.talhanation.workers.entities.workarea.CropArea;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * A farmer without seed for a field leaves to fetch it, then starts on whichever field has waited longest: usually
 * another one, and the bare field stays bare. Go back with the seed to the field it was for.
 */
@Mixin(value = FarmerWorkGoal.class, remap = false)
public abstract class FarmerWorkGoalMixin {
    @Shadow
    public FarmerEntity farmer;
    @Shadow
    public FarmerWorkGoal.State state;
    @Shadow
    boolean workDone;
    @Unique
    private CropArea fotfskills$bare;

    @Shadow
    public abstract void setState(FarmerWorkGoal.State next);

    @Inject(method = "setState", at = @At("HEAD"))
    private void fotfskills$rememberBare(FarmerWorkGoal.State next, CallbackInfo ci) {
        CropArea field = farmer.currentCropArea;
        if (next == FarmerWorkGoal.State.DONE && state == FarmerWorkGoal.State.PREPARE_PLANT_SEEDS && field != null
                && !field.stackToPlant.isEmpty() && !fotfskills$hasSeed(field)) {
            fotfskills$bare = field;
        }
    }

    @Inject(method = "m_8037_", at = @At("HEAD"))
    private void fotfskills$backToBare(CallbackInfo ci) {
        if (fotfskills$bare == null || state != FarmerWorkGoal.State.SELECT_WORK_AREA || farmer.currentCropArea != null) {
            return;
        }
        CropArea field = fotfskills$bare;
        fotfskills$bare = null;
        if (!field.m_213877_() && !field.isBeingWorkedOn() && fotfskills$hasSeed(field)) {
            farmer.currentCropArea = field;
            field.setBeingWorkedOn(true);
            field.setTime(0);
            workDone = false;
            setState(FarmerWorkGoal.State.MOVE_TO_WORK_AREA);
        }
    }

    @Unique
    private boolean fotfskills$hasSeed(CropArea field) {
        return farmer.getMatchingItem(stack -> stack.m_150930_(field.getSeedStack().m_41720_())) != null;
    }
}
