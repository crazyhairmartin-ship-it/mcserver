package fotfskills.world;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.List;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import net.minecraft.core.Direction;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.VoxelShape;

/** Every state of every bridge stair: the hitbox against the model that is drawn. Takes the jar from the class path. */
public class BridgeStairShapeTest {
    private static ZipFile jar;

    public static void main(String[] args) throws Exception {
        jar = new ZipFile(java.nio.file.Path.of(Class.forName("com.mcwbridges.kikoz.MacawsBridges", false, BridgeStairShapeTest.class.getClassLoader())
                .getProtectionDomain().getCodeSource().getLocation().toURI()).toFile());
        List<String> wrong = new ArrayList<>();
        int states = 0, stairs = 0;
        for (ZipEntry e : java.util.Collections.list(jar.entries())) {
            if (!e.getName().matches("assets/mcwbridges/blockstates/.*_stair\\.json")) continue;
            stairs++;
            String name = e.getName().replaceAll(".*/|\\.json", "");
            JsonObject variants = json(e.getName()).getAsJsonObject("variants");
            for (String key : variants.keySet()) {
                states++;
                Direction facing = Direction.valueOf(key.replaceAll("facing=(\\w+),.*", "$1").toUpperCase());
                String rails = key.replaceAll(".*connection=", "");
                boolean left = rails.equals("base") || rails.equals("left"), right = rails.equals("base") || rails.equals("right");
                JsonObject v = variants.getAsJsonObject(key);
                List<double[]> flat = new ArrayList<>(), slanted = new ArrayList<>();
                read(elements(v.get("model").getAsString()), v.has("y") ? v.get("y").getAsInt() : 0, flat, slanted);
                VoxelShape seen = BridgeStairShape.of("block.mcwbridges." + name).seen(facing, left, right);
                // treads: along the middle, where the model has one the hitbox ends within a hair of it, above and below
                for (double[] b : flat) {
                    if (Math.min(b[3] - b[0], b[5] - b[2]) < 1.5) continue; // the lip of a glass tread, below the next one
                    double x = (Math.max(0, b[0]) + Math.min(16, b[3])) / 2, z = (Math.max(0, b[2]) + Math.min(16, b[5])) / 2;
                    if (b[3] - b[0] > 9) x = 8; else if (b[5] - b[2] > 9) z = 8; else continue;
                    double[] got = at(seen, x, z);
                    if (Math.abs(got[1] - b[4]) > 0.1 || Math.abs(got[0] - b[1]) > 0.6) wrong.add(name + " " + key + " tread " + b[1] + ".." + b[4] + " is " + got[0] + ".." + got[1]);
                }
                // rails: seen where the model has one, at its height, and nothing where it has none
                for (int side = 0; side < 2; side++) for (double a : new double[] {2.5, 8, 13.5}) {
                    boolean alongX = facing == Direction.NORTH || facing == Direction.SOUTH;
                    double edge = side == 0 ? 0.9 : 15.1, x = alongX ? a : edge, z = alongX ? edge : a, high = -1;
                    for (double[] s : slanted) if (edge >= s[alongX ? 1 : 0] - 0.7 && edge <= s[alongX ? 3 : 2] + 0.7) high = Math.max(high, s[4 + (int) (a / 5.4)]);
                    double got = at(seen, x, z)[1];
                    if (high < 0 ? got > 15.1 : Math.abs(got - high) > 1.6) wrong.add(name + " " + key + " rail at " + x + "," + z + " is " + got + ", drawn " + high);
                }
            }
        }
        VoxelShape walled = BridgeStairShape.LOG.walled(Direction.NORTH, true, false), support = BridgeStairShape.support(Direction.NORTH, true, false);
        if (at(walled, 8, 15.5)[1] != 32 || at(walled, 8, 0.5)[1] > 15) wrong.add("walls for animals");
        if (at(support, 15, 8)[0] != 0 || at(support, 15, 8)[1] != 8 || at(support, 1, 8)[1] != 16) wrong.add("support");
        if (stairs < 40 || !wrong.isEmpty()) throw new AssertionError(stairs + " stairs, " + wrong.size() + " wrong: " + String.join("\n", wrong.subList(0, Math.min(20, wrong.size()))));
        System.out.println("BridgeStairShapeTest ok: " + stairs + " stairs, " + states + " states");
    }

    /** lowest and highest point of the shape there, in pixels */
    private static double[] at(VoxelShape shape, double x, double z) {
        double low = 99, high = -99;
        for (AABB b : shape.m_83299_()) {
            if (x / 16 < b.f_82288_ || x / 16 > b.f_82291_ || z / 16 < b.f_82290_ || z / 16 > b.f_82293_) continue;
            low = Math.min(low, b.f_82289_ * 16);
            high = Math.max(high, b.f_82292_ * 16);
        }
        return new double[] {low, high};
    }

    private static JsonObject json(String path) throws Exception {
        try (InputStreamReader in = new InputStreamReader(jar.getInputStream(jar.getEntry(path)))) {
            return JsonParser.parseReader(in).getAsJsonObject();
        }
    }

    private static JsonArray elements(String model) throws Exception {
        while (true) {
            JsonObject m = json("assets/mcwbridges/models/" + model.replaceAll(".*:", "") + ".json");
            if (m.has("elements")) return m.getAsJsonArray("elements");
            model = m.get("parent").getAsString();
        }
    }

    /** level boxes as x y z to x y z; slanted rails as x z to x z and how high they are at 2.5, 8 and 13.5 along the axis they run */
    private static void read(JsonArray elements, int turn, List<double[]> flat, List<double[]> slanted) {
        for (JsonElement el : elements) {
            JsonObject o = el.getAsJsonObject();
            double[] f = three(o.getAsJsonArray("from")), t = three(o.getAsJsonArray("to"));
            JsonObject r = o.getAsJsonObject("rotation");
            boolean slant = r != null && r.get("angle").getAsDouble() == 45;
            double[] a = turned(f[0], f[2], turn), b = turned(t[0], t[2], turn);
            double x = Math.min(a[0], b[0]), z = Math.min(a[1], b[1]), toX = Math.max(a[0], b[0]), toZ = Math.max(a[1], b[1]);
            if (!slant) {
                flat.add(new double[] {x, f[1], z, toX, t[1], toZ});
                continue;
            }
            double[] o3 = three(r.getAsJsonArray("origin"));
            double top = o3[1] + (t[1] - o3[1]) * Math.sqrt(2); // where its upper edge is at the origin's z; it falls with z
            double[] s = {x, z, toX, toZ, 0, 0, 0};
            for (int n = 0; n < 3; n++) {
                double along = n == 0 ? 2.5 : n == 1 ? 8 : 13.5;
                boolean back = turned(8, 0, turn)[0] > 15 || turned(8, 0, turn)[1] > 15;
                s[4 + n] = top - ((back ? 16 - along : along) - o3[2]);
            }
            if (turn % 180 != 0) { s[0] = -99; s[2] = 99; } else { s[1] = -99; s[3] = 99; }
            slanted.add(s);
        }
    }

    private static double[] three(JsonArray a) {
        return new double[] {a.get(0).getAsDouble(), a.get(1).getAsDouble(), a.get(2).getAsDouble()};
    }

    private static double[] turned(double x, double z, int turn) {
        for (; turn > 0; turn -= 90) {
            double was = x;
            x = 16 - z;
            z = was;
        }
        return new double[] {x, z};
    }
}
