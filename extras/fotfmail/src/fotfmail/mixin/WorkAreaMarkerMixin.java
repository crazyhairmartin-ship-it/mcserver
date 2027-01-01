package fotfmail.mixin;

import com.talhanation.workers.entities.workarea.AbstractWorkAreaEntity;
import fotfmail.WorkAreaMarkers;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Villager Workers draws the turning item of every work spot, store and bed to everyone. Players who may not manage one don't
 * see it (m_6783_, shouldRenderAtSqrDistance) and click through it (m_6087_, isPickable). For Reece's that is everybody in
 * survival; their own workers' spots still show. Dylan, 2027-01-01: "atleast hide them when insurvival".
 */
@Mixin(value = AbstractWorkAreaEntity.class, remap = false)
public abstract class WorkAreaMarkerMixin extends Entity {
    private WorkAreaMarkerMixin(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    public boolean m_6783_(double distance) {
        return WorkAreaMarkers.shows((AbstractWorkAreaEntity) (Object) this) && super.m_6783_(distance);
    }

    @Inject(method = "m_6087_", at = @At("HEAD"), cancellable = true, remap = false)
    private void fotfmail$clickThroughHidden(CallbackInfoReturnable<Boolean> cir) {
        if (this.m_9236_().f_46443_ && !WorkAreaMarkers.shows((AbstractWorkAreaEntity) (Object) this)) {
            cir.setReturnValue(false);
        }
    }
}
