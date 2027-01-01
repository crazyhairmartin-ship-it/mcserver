package fotfmail.mixin;

import com.talhanation.workers.entities.workarea.AbstractWorkAreaEntity;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * A sneaking hit in creative takes a work spot away, without asking (m_6469_, hurt). Not Reece's (tag reece_area): the whole
 * crew works by them. Dylan, 2027-01-01: "i accidentally just removed a fishermans work site on the docks".
 */
@Mixin(value = AbstractWorkAreaEntity.class, remap = false)
public abstract class WorkAreaKeepMixin {
    @Inject(method = "m_6469_", at = @At("HEAD"), cancellable = true, remap = false)
    private void fotfmail$keepReeces(DamageSource source, float amount, CallbackInfoReturnable<Boolean> cir) {
        if (((Entity) (Object) this).m_19880_().contains("reece_area")) {
            cir.setReturnValue(false);
        }
    }
}
