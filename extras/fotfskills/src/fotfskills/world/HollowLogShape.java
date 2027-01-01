package fotfskills.world;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.Direction;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Hollow logs cut to shape with an axe. "cut" has a bit for each of the six directions: along the log's sides it means the wall is
 * gone, at its two ends that there is a cap. 0 is Twilight Forest's own log. All in pixels; no game objects, so it can be tested.
 */
public final class HollowLogShape {
    public static final int ALL = 63;
    private static final double THICK = 2, CARPETED = 3;

    public enum Wood { BARK, INNER, RINGS }

    /** a wall or a cap, and which side of the block it is on */
    public record Part(Direction side, double[] from, double[] to) {}

    /** one face of a part; edge: it lies on the block's own side, so a block there may hide it */
    public record Face(Part part, Direction way, Wood wood, boolean edge) {}

    private HollowLogShape() {
    }

    public static boolean has(Direction.Axis axis, int cut, Direction side) {
        return (cut & bit(side)) != 0 == (side.m_122434_() == axis);
    }

    public static int bit(Direction side) {
        return 1 << side.m_122411_();
    }

    public static boolean isEmpty(Direction.Axis axis, int cut) {
        for (Direction side : Direction.values()) if (has(axis, cut, side)) return false;
        return true;
    }

    /** Caps reach over the whole end, up and down (west and east, if the log stands) over the whole width, the other two between them. */
    public static List<Part> parts(Direction.Axis axis, int cut, boolean carpet) {
        List<Part> out = new ArrayList<>();
        Direction.Axis wide = axis == Direction.Axis.Y ? Direction.Axis.X : Direction.Axis.Y;
        double[] from = {0, 0, 0}, to = {16, 16, 16};
        for (Direction.Axis next : new Direction.Axis[] {axis, wide, third(axis, wide)}) {
            int n = next.ordinal();
            double low = from[n], high = to[n];
            for (Direction side : Direction.values()) {
                if (side.m_122434_() != next || !has(axis, cut, side)) continue;
                double[] a = from.clone(), b = to.clone();
                double thick = carpet && side == Direction.DOWN ? CARPETED : THICK;
                if (positive(side)) a[n] = high = 16 - thick; else b[n] = low = thick;
                out.add(new Part(side, a, b));
            }
            from[n] = low;
            to[n] = high;
            if (next == axis) continue;
        }
        return out;
    }

    private static Direction.Axis third(Direction.Axis a, Direction.Axis b) {
        for (Direction.Axis c : Direction.Axis.values()) if (c != a && c != b) return c;
        throw new IllegalArgumentException();
    }

    private static boolean positive(Direction side) {
        return side.m_122421_() == Direction.AxisDirection.POSITIVE;
    }

    public static VoxelShape shape(Direction.Axis axis, int cut, boolean carpet) {
        VoxelShape all = Shapes.m_83040_();
        for (Part p : parts(axis, cut, carpet)) {
            all = Shapes.m_83110_(all, Shapes.m_83048_(p.from[0] / 16, p.from[1] / 16, p.from[2] / 16, p.to[0] / 16, p.to[1] / 16, p.to[2] / 16));
        }
        return all;
    }

    /** Bark outside, stripped wood inside and where it was cut along, rings at the ends. */
    public static List<Face> faces(Direction.Axis axis, int cut, boolean carpet) {
        List<Face> out = new ArrayList<>();
        for (Part p : parts(axis, cut, carpet)) {
            for (Direction way : Direction.values()) {
                int n = way.m_122434_().ordinal();
                double at = positive(way) ? p.to[n] : p.from[n];
                boolean edge = at == (positive(way) ? 16 : 0), cap = p.side.m_122434_() == axis;
                if (!edge && way != p.side.m_122424_()) continue; // it meets another part there
                if (carpet && way == Direction.UP && p.side == Direction.DOWN && !edge) continue; // the carpet is there
                Wood wood;
                if (way.m_122434_() == axis) wood = Wood.RINGS;
                else if (way == p.side) wood = Wood.BARK;
                else if (way == p.side.m_122424_()) wood = Wood.INNER;
                else wood = has(axis, cut, way) ? Wood.BARK : Wood.INNER;
                out.add(new Face(p, way, wood, edge));
            }
        }
        return out;
    }

    /** where in the texture a point of a face is: the grain runs along the log */
    public static double[] texture(Direction.Axis axis, Direction way, double x, double y, double z) {
        double[] at = {x, 16 - y, z};
        int n = way.m_122434_().ordinal(), along = axis.ordinal();
        if (n == along) return n == 1 ? new double[] {x, z} : new double[] {n == 0 ? z : x, 16 - y};
        return new double[] {at[3 - n - along], at[along]};
    }

    /** What an axe does there: the new cut, or -1 for nothing. Pointing at a wall or a cap takes it off, as long as something is left. */
    public static int without(Direction.Axis axis, int cut, boolean carpet, Direction face, double x, double y, double z) {
        double[] at = {x - face.m_122429_() * 0.1, y - face.m_122430_() * 0.1, z - face.m_122431_() * 0.1}; // just into the wood
        Direction best = null;
        for (Part p : parts(axis, cut, carpet)) {
            boolean in = true;
            for (int n = 0; n < 3; n++) in &= at[n] >= p.from[n] - 0.05 && at[n] <= p.to[n] + 0.05;
            if (in && (best == null || p.side == face)) best = p.side;
        }
        if (has(axis, cut, face) && at[face.m_122434_().ordinal()] * (positive(face) ? 1 : -1) > (positive(face) ? 14 : -2)) best = face; // its outside, corners too
        if (best == null || isEmpty(axis, cut ^ bit(best))) return -1;
        return cut ^ bit(best);
    }

    /** Sneaking: what is missing on the side one looks through is put back, or an open end capped. -1 if nothing is missing there. */
    public static int with(Direction.Axis axis, int cut, Vec3 eye, Vec3 look) {
        Direction side = entry(eye, look);
        return side == null || has(axis, cut, side) ? -1 : cut ^ bit(side);
    }

    /** the side of the block (from 0 0 0 to 1 1 1) a look from outside comes in by; from inside, the one it goes out by */
    static Direction entry(Vec3 eye, Vec3 look) {
        double[] e = {eye.f_82479_, eye.f_82480_, eye.f_82481_}, l = {look.f_82479_, look.f_82480_, look.f_82481_};
        boolean inside = true;
        for (double d : e) inside &= d > 0 && d < 1;
        double in = -1e9, out = 1e9;
        Direction enters = null, leaves = null;
        for (Direction side : Direction.values()) {
            int n = side.m_122434_().ordinal();
            double towards = l[n] * (positive(side) ? 1 : -1);
            if (Math.abs(towards) < 1e-9) continue;
            double when = ((positive(side) ? 1 : 0) - e[n]) / l[n];
            if (towards < 0 && when > in) {
                in = when;
                enters = side;
            } else if (towards > 0 && when < out) {
                out = when;
                leaves = side;
            }
        }
        return inside ? leaves : enters;
    }
}
