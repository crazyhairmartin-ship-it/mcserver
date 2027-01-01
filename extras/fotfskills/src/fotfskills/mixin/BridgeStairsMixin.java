package fotfskills.mixin;

import com.mcwbridges.kikoz.objects.Bridge_Stairs;
import fotfskills.world.BridgeStairShape;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.EntityCollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Macaw's bridge stairs get the hitboxes of what is drawn (world/BridgeStairShape): thin treads, so that there is room below them, and
 * a handrail that slopes and can be clicked. Pseudo: skipped without Macaw's Bridges.
 */
@Pseudo
@Mixin(targets = "com.mcwbridges.kikoz.objects.Bridge_Stairs", remap = false)
public abstract class BridgeStairsMixin extends HorizontalDirectionalBlock {
    /** for each state: seen, walled, support */
    @Unique
    private final Map<BlockState, VoxelShape[]> fotfskills$shapes = new ConcurrentHashMap<>();

    protected BridgeStairsMixin(Properties properties) {
        super(properties);
    }

    @Unique
    private VoxelShape fotfskills$shape(BlockState state, int which) {
        VoxelShape[] shapes = fotfskills$shapes.get(state);
        if (shapes == null) {
            Direction facing = state.m_61143_(f_54117_);
            Bridge_Stairs.ConnectionStatus rails = state.m_61143_(Bridge_Stairs.CONNECTION);
            boolean both = rails == Bridge_Stairs.ConnectionStatus.BASE;
            boolean left = both || rails == Bridge_Stairs.ConnectionStatus.LEFT, right = both || rails == Bridge_Stairs.ConnectionStatus.RIGHT;
            BridgeStairShape shape = BridgeStairShape.of(m_7705_());
            shapes = new VoxelShape[] {shape.seen(facing, left, right), shape.walled(facing, left, right), BridgeStairShape.support(facing, left, right)};
            fotfskills$shapes.put(state, shapes);
        }
        return shapes[which];
    }

    @Inject(method = "m_5939_", at = @At("HEAD"), cancellable = true, remap = false)
    private void fotfskills$collision(BlockState state, BlockGetter level, BlockPos pos, CollisionContext who, CallbackInfoReturnable<VoxelShape> cir) {
        cir.setReturnValue(fotfskills$shape(state, who instanceof EntityCollisionContext entity && entity.m_193113_() instanceof Player ? 0 : 1));
    }

    @Inject(method = "m_5940_", at = @At("HEAD"), cancellable = true, remap = false)
    private void fotfskills$outline(BlockState state, BlockGetter level, BlockPos pos, CollisionContext who, CallbackInfoReturnable<VoxelShape> cir) {
        cir.setReturnValue(fotfskills$shape(state, 0));
    }

    /** Bridge_Stairs has none of its own: vanilla's takes the collision. */
    @Override
    public VoxelShape m_7947_(BlockState state, BlockGetter level, BlockPos pos) {
        return fotfskills$shape(state, 2);
    }
}
