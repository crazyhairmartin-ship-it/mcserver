package fotfskills.mixin;

import java.util.UUID;
import net.minecraft.world.entity.animal.Animal;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

/** Animal.loveCause: who fed this animal to breed. */
@Mixin(value = Animal.class, remap = false)
public interface AnimalLoveAccessor {
    @Accessor(value = "f_27555_", remap = false)
    void fotfskills$setLoveCause(UUID player);
}
