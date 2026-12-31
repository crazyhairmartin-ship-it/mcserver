package fotfmail.mixin;

import com.berksire.furniture.block.ChimneyBlock;
import com.berksire.furniture.block.entity.ChimneyBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Chimney pots got sooty after ten minutes on average, smoking or not. Now it goes by their smoke: about a day of
 * running for normal smoke, six hours for heavy, never without smoke. A brush still cleans them. Dylan, 2026-12-30.
 */
@Mixin(value = ChimneyBlockEntity.class, remap = false)
public abstract class ChimneySootMixin {
    private static final int HOUR = 72000;

    @Inject(method = "tick", at = @At("HEAD"), cancellable = true, remap = false)
    private static void fotfmail$slowSoot(Level level, BlockPos pos, BlockState state, CallbackInfo ci) {
        ci.cancel();
        if (level.f_46443_ || state.m_61143_(ChimneyBlock.SOOTY)) {
            return;
        }
        String smoke = state.m_61143_(ChimneyBlock.SMOKE_TYPE).m_7912_();
        if (!smoke.equals("no_smoke") && level.m_213780_().m_188503_(smoke.equals("heavy_smoke") ? 6 * HOUR : 24 * HOUR) == 0) {
            level.m_7731_(pos, state.m_61124_(ChimneyBlock.SOOTY, true), 3);
        }
    }
}
