package fotfskills.mixin;

import com.talhanation.workers.entities.AbstractWorkerEntity;
import com.talhanation.workers.entities.ai.AbstractChestGoal;
import com.talhanation.workers.entities.ai.GetNeededItemsFromStorage;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * A worker fetching something also has a list of things that would be nice to have (a farmer: bone meal, a knife). The
 * mod's check is the wrong way round: it went on through every chest and every store as long as one of those was
 * missing. Once they have what they need, they're done.
 */
@Mixin(value = GetNeededItemsFromStorage.class, remap = false)
public abstract class GetNeededItemsFromStorageMixin extends AbstractChestGoal {
    private GetNeededItemsFromStorageMixin(AbstractWorkerEntity worker) {
        super(worker);
    }

    @Inject(method = "takeNeededItems", at = @At("RETURN"), cancellable = true)
    private void fotfskills$enough(CallbackInfoReturnable<Boolean> cir) {
        if (!cir.getReturnValueZ() && !worker.needsToGetItems()) {
            cir.setReturnValue(true);
        }
    }
}
