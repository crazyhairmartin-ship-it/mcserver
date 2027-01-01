package fotfskills.world;

import java.io.PrintWriter;
import java.util.List;
import net.minecraft.core.Direction;
import net.minecraft.world.phys.Vec3;

/** Every cut of a hollow log: no hole in its surface, and what an axe does where. With a file name, writes some faces there to look at. */
public class HollowLogShapeTest {
    private static int wrong;

    private static void check(String what, boolean ok) {
        if (!ok) {
            wrong++;
            System.out.println("WRONG " + what);
        }
    }

    public static void main(String[] args) throws Exception {
        for (Direction.Axis axis : Direction.Axis.values()) for (int cut = 0; cut < 64; cut++) for (boolean carpet : new boolean[] {false, true}) {
            if (carpet && (axis == Direction.Axis.Y || !HollowLogShape.has(axis, cut, Direction.DOWN))) continue;
            check("surface of " + axis + " " + cut + " " + carpet, closed(axis, cut, carpet));
        }
        // Twilight Forest's own: a block without its core
        for (int x = 0; x < 16; x++) for (int y = 0; y < 16; y++) for (int z = 0; z < 16; z++) {
            check("whole x", solid(Direction.Axis.X, 0, false, x, y, z) == !(y > 1 && y < 14 && z > 1 && z < 14));
            check("whole y", solid(Direction.Axis.Y, 0, false, x, y, z) == !(x > 1 && x < 14 && z > 1 && z < 14));
        }
        int up = HollowLogShape.bit(Direction.UP), down = HollowLogShape.bit(Direction.DOWN), north = HollowLogShape.bit(Direction.NORTH), south = HollowLogShape.bit(Direction.SOUTH),
                east = HollowLogShape.bit(Direction.EAST), west = HollowLogShape.bit(Direction.WEST);
        Direction.Axis x = Direction.Axis.X;
        check("from above: a trough", HollowLogShape.without(x, 0, false, Direction.UP, 8, 16, 8) == up);
        check("right at its edge too", HollowLogShape.without(x, 0, false, Direction.UP, 8, 16, 0.5) == up && HollowLogShape.without(x, 0, false, Direction.NORTH, 8, 15.5, 0) == north);
        check("from inside", HollowLogShape.without(x, 0, false, Direction.UP, 8, 2, 8) == down && HollowLogShape.without(x, 0, false, Direction.SOUTH, 8, 8, 2) == north);
        check("on the end of a wall", HollowLogShape.without(x, 0, false, Direction.EAST, 16, 8, 15) == south);
        check("on the cut edge of a wall", HollowLogShape.without(x, up, false, Direction.UP, 8, 16, 1) == (up | north));
        check("a cap", HollowLogShape.without(x, east, false, Direction.EAST, 16, 8, 8) == 0 && HollowLogShape.without(x, east, false, Direction.WEST, 14, 8, 8) == 0);
        check("the last wall stays", HollowLogShape.without(x, up | north | south, false, Direction.UP, 8, 2, 8) == -1);
        check("sneaking, from above into a trough", HollowLogShape.with(x, up, new Vec3(0.5, 2.6, -1), new Vec3(0, -0.8, 0.6)) == 0);
        check("nothing missing there", HollowLogShape.with(x, up, new Vec3(0.5, 0.6, -2), new Vec3(0, 0, 1)) == -1);
        check("an open end is capped", HollowLogShape.with(x, 0, new Vec3(3, 0.6, 0.5), new Vec3(-1, 0, 0)) == east);
        check("from inside, the end one looks at", HollowLogShape.with(x, 0, new Vec3(0.5, 0.5, 0.5), new Vec3(-1, 0.1, 0)) == west);
        if (wrong > 0) throw new AssertionError(wrong + " wrong");
        System.out.println("HollowLogShapeTest ok");
        if (args.length == 0) return;
        try (PrintWriter out = new PrintWriter(args[0])) {
            Object[][] show = {{"whole", x, 0}, {"trough", x, up}, {"half pipe", x, up | south}, {"slab", x, up | north | south}, {"tunnel", x, north | south}, {"bend", x, south | west}, {"T piece", x, south},
                    {"planter", x, up | east | west}, {"standing, open side", Direction.Axis.Y, south}, {"corner post", Direction.Axis.Y, south | east}, {"pot", Direction.Axis.Y, down}, {"disc", x, up | down | north | south | east}};
            for (Object[] s : show) {
                Direction.Axis axis = (Direction.Axis) s[1];
                for (HollowLogShape.Face f : HollowLogShape.faces(axis, (Integer) s[2], false)) {
                    double[] a = f.part().from().clone(), b = f.part().to().clone();
                    int n = f.way().m_122434_().ordinal(), u = (n + 1) % 3, v = (n + 2) % 3;
                    a[n] = b[n] = f.way().m_122421_() == Direction.AxisDirection.POSITIVE ? b[n] : a[n];
                    StringBuilder line = new StringBuilder(s[0] + ";" + f.wood() + ";" + f.way());
                    for (int c = 0; c < 4; c++) {
                        double[] p = a.clone();
                        if (c == 1 || c == 2) p[u] = b[u];
                        if (c > 1) p[v] = b[v];
                        double[] t = HollowLogShape.texture(axis, f.way(), p[0], p[1], p[2]);
                        line.append(";").append(p[0]).append(",").append(p[1]).append(",").append(p[2]).append(",").append(t[0]).append(",").append(t[1]);
                    }
                    out.println(line);
                }
            }
        }
    }

    private static boolean solid(Direction.Axis axis, int cut, boolean carpet, double x, double y, double z) {
        double[] at = {x + 0.5, y + 0.5, z + 0.5};
        for (HollowLogShape.Part p : HollowLogShape.parts(axis, cut, carpet)) {
            boolean in = true;
            for (int n = 0; n < 3; n++) in &= at[n] > p.from()[n] && at[n] < p.to()[n];
            if (in) return true;
        }
        return false;
    }

    /** wherever wood meets air there is a face */
    private static boolean closed(Direction.Axis axis, int cut, boolean carpet) {
        List<HollowLogShape.Face> faces = HollowLogShape.faces(axis, cut, carpet);
        boolean[][][] wood = new boolean[16][16][16];
        for (int x = 0; x < 16; x++) for (int y = 0; y < 16; y++) for (int z = 0; z < 16; z++) wood[x][y][z] = solid(axis, cut, carpet, x, y, z);
        for (int x = 0; x < 16; x++) for (int y = 0; y < 16; y++) for (int z = 0; z < 16; z++) {
            if (!wood[x][y][z]) continue;
            for (Direction d : Direction.values()) {
                int a = x + d.m_122429_(), b = y + d.m_122430_(), c = z + d.m_122431_();
                boolean out = a < 0 || b < 0 || c < 0 || a > 15 || b > 15 || c > 15;
                if (!out && wood[a][b][c] || carpet && d == Direction.UP && y == 2) continue;
                double[] at = {x + 0.5 + d.m_122429_() * 0.5, y + 0.5 + d.m_122430_() * 0.5, z + 0.5 + d.m_122431_() * 0.5};
                boolean seen = false;
                for (HollowLogShape.Face f : faces) {
                    if (f.way() != d) continue;
                    boolean in = true;
                    for (int n = 0; n < 3; n++) in &= at[n] >= f.part().from()[n] && at[n] <= f.part().to()[n];
                    int n = d.m_122434_().ordinal();
                    in &= at[n] == (d.m_122421_() == Direction.AxisDirection.POSITIVE ? f.part().to()[n] : f.part().from()[n]);
                    seen |= in && f.edge() == out;
                }
                if (!seen) return false;
            }
        }
        return true;
    }
}
