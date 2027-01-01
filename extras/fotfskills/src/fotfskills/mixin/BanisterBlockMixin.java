package fotfskills.mixin;

import fotfskills.world.BanisterCorners;
import fotfskills.world.BanisterForm;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.level.block.state.properties.StairsShape;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.level.pathfinder.BlockPathTypes;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.minecraftforge.common.ToolActions;
import net.minecraftforge.common.extensions.IForgeItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import twilightforest.block.BanisterBlock;
import twilightforest.enums.BanisterShape;

/**
 * Twilight Forest banisters (and Every Compat's, which use the same block class) turn corners like stairs: a "corner"
 * property set on placement and whenever a neighbour changes (see world/BanisterCorners). INNER = rails on the facing
 * edge and one side (an L), OUTER = just the corner post. Hitboxes follow: the union / overlap of the two straight
 * banisters. The corner models are built in game from the straight ones (client/BanisterCornerModels).
 * An axe has one more stop after the short banister: the low one, only its rail, flat on the ground (see BanisterForm). One
 * that is placed beside a low one is low too, unless the player sneaks. Pseudo: skipped without Twilight Forest.
 */
@Pseudo
@Mixin(targets = "twilightforest.block.BanisterBlock", remap = false)
public abstract class BanisterBlockMixin extends HorizontalDirectionalBlock {
    @Unique
    private static final EnumProperty<BanisterForm> FOTF_CORNER = EnumProperty.m_61587_("corner", BanisterForm.class);

    protected BanisterBlockMixin(Properties properties) {
        super(properties);
    }

    @Inject(method = "m_7926_", at = @At("TAIL"), remap = false)
    private void fotfskills$cornerProperty(StateDefinition.Builder<Block, BlockState> builder, CallbackInfo ci) {
        builder.m_61104_(FOTF_CORNER);
    }

    @Inject(method = "m_5573_", at = @At("RETURN"), cancellable = true, remap = false)
    private void fotfskills$cornerOnPlace(BlockPlaceContext context, CallbackInfoReturnable<BlockState> cir) {
        BlockState state = cir.getReturnValue();
        if (state != null && state.m_61138_(FOTF_CORNER)) {
            boolean low = false;
            for (Direction way : Direction.Plane.HORIZONTAL) {
                BlockState beside = context.m_43725_().m_8055_(context.m_8083_().m_121945_(way));
                low |= !context.m_7078_() && beside.m_61138_(FOTF_CORNER) && beside.m_61143_(FOTF_CORNER).low;
            }
            if (low) {
                state = state.m_61124_(FOTF_CORNER, BanisterForm.LOW).m_61124_(BanisterBlock.SHAPE, BanisterShape.SHORT);
            }
            cir.setReturnValue(state.m_61124_(FOTF_CORNER, fotfskills$corner(state, context.m_43725_(), context.m_8083_())));
        }
    }

    /** BanisterBlock has no updateShape of its own: this one re-picks the corner (and keeps water flowing when waterlogged). */
    @Override
    public BlockState m_7417_(BlockState state, Direction direction, BlockState neighbour, LevelAccessor level,
                              BlockPos pos, BlockPos neighbourPos) {
        BlockState updated = super.m_7417_(state, direction, neighbour, level, pos, neighbourPos);
        if (updated.m_61138_(net.minecraft.world.level.block.state.properties.BlockStateProperties.f_61362_)
                && updated.m_61143_(net.minecraft.world.level.block.state.properties.BlockStateProperties.f_61362_)) {
            level.m_186469_(pos, Fluids.f_76193_, Fluids.f_76193_.m_6718_(level));
        }
        if (direction.m_122434_().m_122479_() && updated.m_61138_(FOTF_CORNER)) {
            updated = updated.m_61124_(FOTF_CORNER, fotfskills$corner(updated, level, pos));
        }
        return updated;
    }

    @Inject(method = "m_6227_", at = @At("HEAD"), cancellable = true, remap = false)
    private void fotfskills$axe(BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit,
                                CallbackInfoReturnable<InteractionResult> cir) {
        if (!state.m_61138_(FOTF_CORNER) || !((IForgeItemStack) (Object) player.m_21120_(hand)).canPerformAction(ToolActions.AXE_WAX_OFF)) {
            return;
        }
        boolean low = state.m_61143_(FOTF_CORNER).low;
        if (!low && state.m_61143_(BanisterBlock.SHAPE) != BanisterShape.SHORT) {
            return;                                          // tall to posts only, posts only to short: as it was
        }
        BlockState next = state.m_61124_(FOTF_CORNER, BanisterForm.of(!low, StairsShape.STRAIGHT));
        if (low) {                                           // and on to what Twilight Forest has after the short one
            next = next.m_61124_(BanisterBlock.SHAPE, BanisterShape.TALL).m_61122_(BanisterBlock.EXTENDED);
        }
        level.m_5594_(null, pos, SoundEvents.f_11688_, SoundSource.BLOCKS, 1, 1);
        level.m_7731_(pos, next.m_61124_(FOTF_CORNER, fotfskills$corner(next, level, pos)), 3);
        cir.setReturnValue(InteractionResult.SUCCESS);
    }

    /** People and animals step over a low one; the others count as fences. */
    @Inject(method = "getBlockPathType", at = @At("HEAD"), cancellable = true, remap = false)
    private void fotfskills$stepOver(BlockState state, BlockGetter level, BlockPos pos, Mob mob, CallbackInfoReturnable<BlockPathTypes> cir) {
        if (state.m_61138_(FOTF_CORNER) && state.m_61143_(FOTF_CORNER).low) {
            cir.setReturnValue(null);
        }
    }

    @Inject(method = "m_5940_", at = @At("RETURN"), cancellable = true, remap = false)
    private void fotfskills$cornerShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx,
                                        CallbackInfoReturnable<VoxelShape> cir) {
        if (!state.m_61138_(FOTF_CORNER)) {
            return;
        }
        BanisterForm form = state.m_61143_(FOTF_CORNER);
        Direction facing = state.m_61143_(f_54117_);
        if (form.straight()) {
            if (form.low) {
                cir.setReturnValue(BanisterForm.bar(facing));
            }
            return;
        }
        Direction side = form.corner == StairsShape.INNER_LEFT ? facing.m_122428_() : facing.m_122427_();
        BlockState straight = state.m_61124_(FOTF_CORNER, BanisterForm.of(form.low, StairsShape.STRAIGHT));
        cir.setReturnValue(Shapes.m_83110_(this.m_5940_(straight, level, pos, ctx), this.m_5940_(straight.m_61124_(f_54117_, side), level, pos, ctx)));
    }

    /** the corner it makes with its neighbours, standing with standing and low with low */
    @Unique
    private BanisterForm fotfskills$corner(BlockState state, BlockGetter level, BlockPos pos) {
        boolean low = state.m_61143_(FOTF_CORNER).low;
        return BanisterForm.of(low, BanisterCorners.shape(state.m_61143_(f_54117_), dir -> {
            BlockState other = level.m_8055_(pos.m_121945_(dir));
            return other.m_60734_() instanceof HorizontalDirectionalBlock && other.m_61138_(FOTF_CORNER) && other.m_61143_(FOTF_CORNER).low == low
                    ? other.m_61143_(f_54117_) : null;
        }));
    }
}
