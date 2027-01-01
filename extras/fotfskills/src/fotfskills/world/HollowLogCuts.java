package fotfskills.world;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.core.Direction;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.minecraftforge.common.ToolAction;
import net.minecraftforge.common.ToolActions;

/** The part both of Twilight Forest's hollow logs, lying and standing, share (see HollowLogShape and the two mixins). */
public final class HollowLogCuts {
    public static final IntegerProperty CUT = IntegerProperty.m_61631_("cut", 0, HollowLogShape.ALL);
    private static final Map<Integer, VoxelShape> SHAPES = new ConcurrentHashMap<>();

    private HollowLogCuts() {
    }

    public static VoxelShape shape(Direction.Axis axis, int cut, boolean carpet) {
        return SHAPES.computeIfAbsent(cut << 3 | axis.ordinal() << 1 | (carpet ? 1 : 0), k -> HollowLogShape.shape(axis, cut, carpet));
    }

    /** What the game asks an axe's target for; it does the sound, the wear and the setting itself. Null: nothing happens. */
    public static BlockState axed(BlockState state, Direction.Axis axis, boolean carpet, UseOnContext use, ToolAction action) {
        if (action != ToolActions.AXE_STRIP) return null;
        int cut = state.m_61143_(CUT), next;
        Vec3 corner = Vec3.m_82528_(use.m_8083_());
        Player player = use.m_43723_();
        if (use.m_7078_() && player != null) {
            next = HollowLogShape.with(axis, cut, player.m_146892_().m_82546_(corner), player.m_20154_());
        } else {
            Vec3 at = use.m_43720_().m_82546_(corner).m_82490_(16);
            next = HollowLogShape.without(axis, cut, carpet, use.m_43719_(), at.f_82479_, at.f_82480_, at.f_82481_);
            if (next >= 0 && carpet && !HollowLogShape.has(axis, next, Direction.DOWN)) return null; // moss or snow lies on it
        }
        return next < 0 ? null : state.m_61124_(CUT, next);
    }
}
