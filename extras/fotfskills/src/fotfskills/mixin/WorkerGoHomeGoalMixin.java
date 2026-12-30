package fotfskills.mixin;

import com.talhanation.workers.entities.AbstractWorkerEntity;
import com.talhanation.workers.entities.ai.WorkerGoHomeGoal;
import com.talhanation.workers.entities.workarea.HomeArea;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.BedBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BedPart;
import net.minecraft.world.phys.AABB;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Constant;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyConstant;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Going to bed. A home that was given to a worker (rather than found by them) never picked its bed, and without one
 * they stand near it all night: have it pick one. And they lay down from 6 blocks off, through the wall if need be:
 * have them walk up to the bed, and only after 20 seconds of not getting there allow the old distance.
 */
@Mixin(value = WorkerGoHomeGoal.class, remap = false)
public abstract class WorkerGoHomeGoalMixin {
    @Unique
    private static final double FOTF_BESIDE = 6.0; // squared, from the bed's corner
    @Unique
    private static final int FOTF_PATIENCE = 400;

    @Shadow
    @Final
    public AbstractWorkerEntity worker;
    @Shadow
    public WorkerGoHomeGoal.State state;
    @Unique
    private int fotfskills$bedSince;

    @Shadow
    private HomeArea resolveCurrentHome(ServerLevel level) {
        throw new AssertionError();
    }

    @Inject(method = "tickMoveToHome", at = @At("HEAD"))
    private void fotfskills$pickBed(CallbackInfo ci) {
        HomeArea home = resolveCurrentHome((ServerLevel) worker.m_9236_());
        if (home != null && home.assignedBedPos == null) {
            home.scanAndClaimBed(worker);
            if (home.assignedBedPos == null) {
                fotfskills$lastRow(home);
            }
        }
    }

    /** The mod's own search leaves out the last row and column of the room. The home itself marks the bed as taken. */
    @Unique
    private void fotfskills$lastRow(HomeArea home) {
        AABB room = home.area;
        for (BlockPos pos : BlockPos.m_121940_(BlockPos.m_274561_(room.f_82288_, room.f_82289_, room.f_82290_),
                BlockPos.m_274561_(room.f_82291_, room.f_82292_, room.f_82293_))) {
            BlockState state = worker.m_9236_().m_8055_(pos);
            if (state.m_60734_() instanceof BedBlock && state.m_61143_(BedBlock.f_49440_) == BedPart.HEAD) {
                home.assignedBedPos = pos.m_7949_();
                return;
            }
        }
    }

    @Inject(method = "setState", at = @At("HEAD"))
    private void fotfskills$startForBed(WorkerGoHomeGoal.State next, CallbackInfo ci) {
        if (next == WorkerGoHomeGoal.State.GO_TO_BED && state != next) {
            fotfskills$bedSince = worker.f_19797_;
        }
    }

    @ModifyConstant(method = "goToBed", constant = @Constant(doubleValue = 35.0))
    private double fotfskills$besideBed(double distance) {
        return worker.f_19797_ - fotfskills$bedSince < FOTF_PATIENCE ? FOTF_BESIDE : distance;
    }
}
