package fotfmail.mixin;

import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.List;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/**
 * Adorable Hamster Pets looks through the methods of every mob's class for one that names its owner. Villager Workers'
 * classes mention a client screen in theirs, which a server can't load, and the server crashed on the first worker it
 * met. A class like that is now looked through one parent at a time, leaving out only the part that can't be read.
 */
@Mixin(targets = "net.dawson.adorablehamsterpets.util.PetOwnershipUtil", remap = false)
public abstract class HamsterOwnerLookupMixin {
    @Redirect(method = "findMethod", remap = false, at = @At(value = "INVOKE", remap = false,
            target = "Ljava/lang/Class;getMethods()[Ljava/lang/reflect/Method;"))
    private static Method[] fotfmail$readableMethods(Class<?> type) {
        try {
            return type.getMethods();
        } catch (RuntimeException | LinkageError e) {
            List<Method> found = new ArrayList<>();
            for (Class<?> c = type; c != null; c = c.getSuperclass()) {
                try {
                    for (Method method : c.getDeclaredMethods()) {
                        if (java.lang.reflect.Modifier.isPublic(method.getModifiers())) {
                            found.add(method);
                        }
                    }
                } catch (RuntimeException | LinkageError unreadable) {
                    // this one's methods mention something only the client has
                }
            }
            return found.toArray(new Method[0]);
        }
    }
}
