package fotfskills.world;

import net.minecraft.core.Direction;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Hitboxes of Macaw's bridge stairs as they are drawn: thin treads and a handrail that comes down with them. Macaw's own are a plain
 * vanilla stair with walls two blocks high. Numbers are pixels, read off the mod's models (the test compares them): along runs from
 * the high end, across from the left rail of someone walking up.
 */
public enum BridgeStairShape {
    /** treads at 15, 9.5 and 4: logs and the red one */
    LOG(31.6, 2, 3, new double[] {0, 5.3, 10.7, 16}, 15, 9.5, 4),
    STONE(31.6, 2.5, 3, new double[] {0, 5.3, 10.7, 16}, 15, 9.5, 4),
    ASIAN(28, 2, 3, new double[] {0, 5.3, 10.7, 16}, 15, 9.5, 4),
    ROPE(29.6, 2, 2, new double[] {0, 5.3, 10.7, 16}, 14, 8.5, 3),
    BAMBOO(31.6, 3, 3, new double[] {0, 5.3, 10.7, 16}, 15, 9.5, 4),
    DRY_BAMBOO(31.6, 2, 2, new double[] {0, 3.5, 7.8, 12.2, 16}, 15, 10.5, 6.5, 2),
    GLASS(31, 2, 1, new double[] {0, 5.3, 9.7, 16}, 15, 9.5, 4),
    IRON(31.6, 1, 1, new double[] {0, 4.3, 9.7, 16}, 15, 9.5, 4);

    private final double railTop; // of its top edge at the high end; it falls one for one
    private final double railWidth, thick;
    private final double[] ends, tops;

    BridgeStairShape(double railTop, double railWidth, double thick, double[] ends, double... tops) {
        this.railTop = railTop;
        this.railWidth = railWidth;
        this.thick = thick;
        this.ends = ends;
        this.tops = tops;
    }

    /** from a block's name, like oak_rope_bridge_stair */
    public static BridgeStairShape of(String name) {
        return name.contains("_rope_") ? ROPE : name.contains("_log_") ? LOG : name.contains("dry_bamboo") ? DRY_BAMBOO : name.contains("bamboo") ? BAMBOO
                : name.contains("asian") ? ASIAN : name.contains("glass") ? GLASS : name.contains("iron_") ? IRON : STONE;
    }

    /** what is seen, and what players walk on */
    public VoxelShape seen(Direction facing, boolean left, boolean right) {
        VoxelShape all = treads(facing);
        for (int n = 0; n < tops.length; n++) {
            double top = Math.round(railTop - (ends[n] + ends[n + 1]) / 2), bottom = tops[n] - thick;
            if (left) all = Shapes.m_83110_(all, box(facing, ends[n], ends[n + 1], 0, railWidth, bottom, top));
            if (right) all = Shapes.m_83110_(all, box(facing, ends[n], ends[n + 1], 16 - railWidth, 16, bottom, top));
        }
        return all;
    }

    /** For villagers and animals: the same treads, but between Macaw's high walls. They would hop over what is seen. */
    public VoxelShape walled(Direction facing, boolean left, boolean right) {
        return sides(facing, treads(facing), left, right, 32);
    }

    /** What lanterns, torches and the like hold on to: as Macaw's has it, so nothing that hangs there comes off. */
    public static VoxelShape support(Direction facing, boolean left, boolean right) {
        return sides(facing, Shapes.m_83110_(box(facing, 0, 16, 0, 16, 0, 8), box(facing, 0, 8, 0, 16, 8, 16)), left, right, 32);
    }

    private static VoxelShape sides(Direction facing, VoxelShape all, boolean left, boolean right, double high) {
        if (left) all = Shapes.m_83110_(all, box(facing, 0, 16, 0, 1, 0, high));
        if (right) all = Shapes.m_83110_(all, box(facing, 0, 16, 15, 16, 0, high));
        return all;
    }

    private VoxelShape treads(Direction facing) {
        VoxelShape all = Shapes.m_83040_();
        for (int n = 0; n < tops.length; n++) all = Shapes.m_83110_(all, box(facing, ends[n], ends[n + 1], 0, 16, tops[n] - thick, tops[n]));
        return all;
    }

    /** the high end is to the left of where the block faces */
    private static VoxelShape box(Direction facing, double from, double to, double left, double right, double bottom, double top) {
        return switch (facing) {
            case EAST -> pixels(left, from, right, to, bottom, top);
            case SOUTH -> pixels(16 - to, left, 16 - from, right, bottom, top);
            case WEST -> pixels(16 - right, 16 - to, 16 - left, 16 - from, bottom, top);
            default -> pixels(from, 16 - right, to, 16 - left, bottom, top);
        };
    }

    private static VoxelShape pixels(double x, double z, double toX, double toZ, double bottom, double top) {
        return Shapes.m_83048_(x / 16, bottom / 16, z / 16, toX / 16, top / 16, toZ / 16);
    }
}
