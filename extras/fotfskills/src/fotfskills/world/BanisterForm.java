package fotfskills.world;

import net.minecraft.core.Direction;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.properties.StairsShape;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * What a banister's "corner" property holds: straight or an L to one side, standing or low (just the top rail, lying on the
 * ground: Dylan, 2027-01-01, for the rim of a sandbox). One property for both keeps the number of block states small.
 */
public enum BanisterForm implements StringRepresentable {
    STRAIGHT("straight", false, StairsShape.STRAIGHT), INNER_LEFT("inner_left", false, StairsShape.INNER_LEFT), INNER_RIGHT("inner_right", false, StairsShape.INNER_RIGHT),
    LOW("low", true, StairsShape.STRAIGHT), LOW_LEFT("low_left", true, StairsShape.INNER_LEFT), LOW_RIGHT("low_right", true, StairsShape.INNER_RIGHT);

    public final boolean low;
    public final StairsShape corner;
    private final String id;

    BanisterForm(String id, boolean low, StairsShape corner) {
        this.id = id;
        this.low = low;
        this.corner = corner;
    }

    public static BanisterForm of(boolean low, StairsShape corner) {
        for (BanisterForm form : values()) {
            if (form.low == low && form.corner == corner) {
                return form;
            }
        }
        return low ? LOW : STRAIGHT;
    }

    public boolean straight() {
        return corner == StairsShape.STRAIGHT;
    }

    /** the low rail: a bar 4 pixels high and wide along the edge it faces */
    public static VoxelShape bar(Direction facing) {
        int x = facing.m_122429_() * 12, z = facing.m_122431_() * 12;
        return Block.m_49796_(Math.max(0, x), 0, Math.max(0, z), 16 + Math.min(0, x), 4, 16 + Math.min(0, z));
    }

    @Override
    public String m_7912_() {
        return id;
    }
}
