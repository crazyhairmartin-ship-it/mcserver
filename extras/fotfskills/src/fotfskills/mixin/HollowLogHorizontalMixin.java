package fotfskills.mixin;

import fotfskills.world.HollowLogCuts;
import fotfskills.world.HollowLogShape;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.minecraftforge.common.ToolAction;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import twilightforest.block.HollowLogHorizontal;
import twilightforest.enums.HollowLogVariants;

/** A lying hollow log can be cut with an axe (world/HollowLogShape). Pseudo: skipped without Twilight Forest. */
@Pseudo
@Mixin(targets = "twilightforest.block.HollowLogHorizontal", remap = false)
public abstract class HollowLogHorizontalMixin extends Block {
    protected HollowLogHorizontalMixin(Properties properties) {
        super(properties);
    }

    @Unique
    private static boolean fotfskills$carpet(BlockState state) {
        HollowLogVariants.Horizontal variant = state.m_61143_(HollowLogHorizontal.VARIANT);
        return variant != HollowLogVariants.Horizontal.EMPTY && variant != HollowLogVariants.Horizontal.WATERLOGGED;
    }

    @Inject(method = "m_7926_", at = @At("TAIL"), remap = false)
    private void fotfskills$property(StateDefinition.Builder<Block, BlockState> builder, CallbackInfo ci) {
        builder.m_61104_(HollowLogCuts.CUT);
    }

    @Inject(method = {"m_5940_", "m_5939_"}, at = @At("HEAD"), cancellable = true, remap = false)
    private void fotfskills$shape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext who, CallbackInfoReturnable<VoxelShape> cir) {
        int cut = state.m_61143_(HollowLogCuts.CUT);
        if (cut != 0) cir.setReturnValue(HollowLogCuts.shape(state.m_61143_(HollowLogHorizontal.HORIZONTAL_AXIS), cut, fotfskills$carpet(state)));
    }

    /** no moss, grass or snow where there is no floor for it */
    @Inject(method = "m_6227_", at = @At("HEAD"), cancellable = true, remap = false)
    private void fotfskills$noFloor(BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit, CallbackInfoReturnable<InteractionResult> cir) {
        if (!player.m_21120_(hand).m_41619_() && !HollowLogShape.has(state.m_61143_(HollowLogHorizontal.HORIZONTAL_AXIS), state.m_61143_(HollowLogCuts.CUT), Direction.DOWN)) {
            cir.setReturnValue(InteractionResult.PASS);
        }
    }

    public BlockState getToolModifiedState(BlockState state, UseOnContext use, ToolAction action, boolean simulate) {
        return HollowLogCuts.axed(state, state.m_61143_(HollowLogHorizontal.HORIZONTAL_AXIS), fotfskills$carpet(state), use, action);
    }
}
