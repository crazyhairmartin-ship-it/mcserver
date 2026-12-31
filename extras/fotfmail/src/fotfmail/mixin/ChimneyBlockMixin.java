package fotfmail.mixin;

import com.berksire.furniture.block.ChimneyBlock;
import fotfmail.ChimneySmoke;
import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Chimney pots puffed near-black smoke that only showed from a few steps away (animateTick, m_214162_). That is off;
 * on the client the pot's block entity ticks instead, as a campfire's does, and gives ChimneySmoke. Dylan, 2026-12-30.
 */
@Mixin(value = ChimneyBlock.class, remap = false)
public abstract class ChimneyBlockMixin {
    @Inject(method = "m_214162_", at = @At("HEAD"), cancellable = true, remap = false)
    private void fotfmail$noBlackPuffs(BlockState state, Level level, BlockPos pos, RandomSource random, CallbackInfo ci) {
        ci.cancel();
    }

    @Inject(method = "m_142354_", at = @At("HEAD"), cancellable = true, remap = false)
    private void fotfmail$smokeOnClient(Level level, BlockState state, BlockEntityType<?> type,
            CallbackInfoReturnable<BlockEntityTicker<?>> cir) {
        if (level.f_46443_) {
            cir.setReturnValue((lvl, pos, now, pot) -> ChimneySmoke.tick(lvl, pos, now));
        }
    }
}
