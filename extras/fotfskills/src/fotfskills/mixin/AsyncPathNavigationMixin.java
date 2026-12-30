package fotfskills.mixin;

import com.talhanation.recruits.pathfinding.AsyncPathNavigation;
import com.talhanation.workers.entities.ai.navigation.WorkerPathNavigation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

/** Workers look for a way up to 96 blocks long instead of 32; soldiers keep theirs. See WorkerPathNavigationMixin. */
@Mixin(value = AsyncPathNavigation.class, remap = false)
public abstract class AsyncPathNavigationMixin {
    @ModifyArg(method = "m_26551_", index = 4, at = @At(value = "INVOKE",
        target = "Lcom/talhanation/recruits/pathfinding/AsyncPathNavigation;m_148222_(Ljava/util/Set;IZIF)Lnet/minecraft/world/level/pathfinder/Path;"))
    private float fotfskills$searchFurther(float distance) {
        return (Object) this instanceof WorkerPathNavigation ? Math.max(distance, 96.0f) : distance;
    }
}
