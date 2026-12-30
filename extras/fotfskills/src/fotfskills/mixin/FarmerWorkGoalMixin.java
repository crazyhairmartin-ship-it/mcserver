package fotfskills.mixin;

import com.talhanation.workers.entities.FarmerEntity;
import com.talhanation.workers.entities.ai.FarmerWorkGoal;
import com.talhanation.workers.entities.workarea.CropArea;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * A farmer without seed for a field leaves to fetch it, then starts on whichever field has waited longest: usually
 * another one, and the bare field stays bare. Go back with the seed to the field it was for.
 * They also pick fields by waiting time alone, and with many fields spend the day walking to ones where nothing is ripe.
 * Go first where there is something to harvest or plant, the more and the nearer the better.
 */
@Mixin(value = FarmerWorkGoal.class, remap = false)
public abstract class FarmerWorkGoalMixin {
    @Unique
    private static final int FOTF_REST = 1200;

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

    @Inject(method = "getAvailableWorkAreasByPriority", at = @At("RETURN"), cancellable = true)
    private static void fotfskills$whereWorkIs(ServerLevel level, FarmerEntity farmer, CropArea current,
                                               CallbackInfoReturnable<List<CropArea>> cir) {
        Map<CropArea, Double> worth = new HashMap<>();
        for (CropArea field : cir.getReturnValue()) {
            // one they have only just left has nothing they can do now (no seed to be had, say)
            int work = field.getTime() < FOTF_REST ? 0 : fotfskills$work(level, field);
            double score = work / (16.0 + Math.sqrt(farmer.m_20280_(field)));
            worth.put(field, field.isBeingWorkedOn() ? score / 4 : score);
        }
        if (worth.values().stream().anyMatch(score -> score > 0)) {
            List<CropArea> sorted = new ArrayList<>(cir.getReturnValue());
            sorted.sort(Comparator.comparingDouble((CropArea field) -> -worth.get(field)));
            cir.setReturnValue(sorted);
        }
    }

    /** Ripe crops, bushes to pick and bare soil. */
    @Unique
    private static int fotfskills$work(ServerLevel level, CropArea field) {
        AABB box = field.getArea();
        int work = 0;
        for (BlockPos pos : BlockPos.m_121976_((int) Math.floor(box.f_82288_), (int) Math.floor(box.f_82289_), (int) Math.floor(box.f_82290_),
                (int) Math.floor(box.f_82291_), (int) Math.floor(box.f_82292_), (int) Math.floor(box.f_82293_))) {
            BlockState state = level.m_8055_(pos);
            if (state.m_60795_() ? field.isFarmland(level.m_8055_(pos.m_7495_())) : field.isCropDone(state) || field.isPickable(state)) {
                work++;
            }
        }
        return work;
    }

    @Unique
    private boolean fotfskills$hasSeed(CropArea field) {
        return farmer.getMatchingItem(stack -> stack.m_150930_(field.getSeedStack().m_41720_())) != null;
    }
}
