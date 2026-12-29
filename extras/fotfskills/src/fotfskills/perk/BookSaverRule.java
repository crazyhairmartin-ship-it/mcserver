package fotfskills.perk;

/**
 * Book Saver pays only for a real durability break: a damageable item at (or past) its maximum damage when
 * ItemStack.hurtAndBreak shrinks it (ItemStackBreakMixin).
 * Stacks that simply empty (item frames, allays, the last thrown javelin) never get there, and
 * gear enchanted by Enchanted Crafts never turns into books (no cheap-book loop).
 */
public final class BookSaverRule {
    private BookSaverRule() {
    }

    public static boolean isBreak(boolean damageable, int damage, int maxDamage, boolean perkEnchanted) {
        return damageable && maxDamage > 0 && damage >= maxDamage - 1 && !perkEnchanted;
    }
}
