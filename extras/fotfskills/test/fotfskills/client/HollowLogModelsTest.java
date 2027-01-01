package fotfskills.client;

import fotfskills.world.HollowLogShape;
import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;

/** The drawing of cut hollow logs, with the game's own face builder but no game: how many faces on which side, and the texture on them. */
public class HollowLogModelsTest {
    private static TextureAtlasSprite sprite(float u) throws Exception {
        Field unsafe = sun.misc.Unsafe.class.getDeclaredField("theUnsafe");
        unsafe.setAccessible(true);
        TextureAtlasSprite s = (TextureAtlasSprite) ((sun.misc.Unsafe) unsafe.get(null)).allocateInstance(TextureAtlasSprite.class);
        float[] at = {u, u + 0.25f, 0, 0.25f};
        int n = 0;
        for (Field f : TextureAtlasSprite.class.getDeclaredFields()) {
            if (f.getType() == float.class) {
                f.setAccessible(true);
                f.setFloat(s, at[n++]);
            }
        }
        if (n != 4) throw new AssertionError("sprite fields " + n);
        for (Field f : TextureAtlasSprite.class.getDeclaredFields()) {
            if (f.getType() != net.minecraft.client.renderer.texture.SpriteContents.class) continue;
            Object size = ((sun.misc.Unsafe) unsafe.get(null)).allocateInstance(f.getType());
            for (Field i : f.getType().getDeclaredFields()) {
                if (i.getType() != int.class) continue;
                i.setAccessible(true);
                i.setInt(size, 16);
            }
            f.setAccessible(true);
            f.set(s, size);
        }
        return s;
    }

    private static BakedQuad quad(Direction way, TextureAtlasSprite s, float[][] at) {
        int[] v = new int[32];
        for (int i = 0; i < 4; i++) for (int k = 0; k < 3; k++) v[i * 8 + k] = Float.floatToRawIntBits(at[i][k]);
        return new BakedQuad(v, -1, way, s, true);
    }

    /** a stand-in for Twilight Forest's model along x: a face of each wood, and if asked moss at the floor and over both ends */
    private static BakedModel model(TextureAtlasSprite bark, TextureAtlasSprite inner, TextureAtlasSprite rings, TextureAtlasSprite moss) {
        float[][] any = {{0, .5f, 0}, {1, .5f, 0}, {1, .5f, 1}, {0, .5f, 1}};
        return new Stand(bark, d -> {
            List<BakedQuad> out = new ArrayList<>();
            if (d != null) out.add(quad(d, d.m_122434_() == Direction.Axis.X ? rings : bark, any));
            else {
                out.add(quad(Direction.UP, inner, any));
                if (moss != null) {
                    out.add(quad(Direction.UP, moss, new float[][] {{0, .1875f, 0}, {1, .1875f, 0}, {1, .1875f, 1}, {0, .1875f, 1}}));
                    for (float x : new float[] {0, 1}) out.add(quad(Direction.EAST, moss, new float[][] {{x, 0, 0}, {x, .1875f, 0}, {x, .1875f, 1}, {x, 0, 1}}));
                }
            }
            return out;
        });
    }

    private static class Stand implements BakedModel, net.minecraftforge.client.extensions.IForgeBakedModel {
        private final TextureAtlasSprite icon;
        private final java.util.function.Function<Direction, List<BakedQuad>> faces;

        Stand(TextureAtlasSprite icon, java.util.function.Function<Direction, List<BakedQuad>> faces) {
            this.icon = icon;
            this.faces = faces;
        }

        public List<BakedQuad> m_213637_(net.minecraft.world.level.block.state.BlockState state, Direction d, RandomSource r) { return faces.apply(d); }
        public List<BakedQuad> getQuads(net.minecraft.world.level.block.state.BlockState state, Direction d, RandomSource r, net.minecraftforge.client.model.data.ModelData data, net.minecraft.client.renderer.RenderType type) { return faces.apply(d); }
        public boolean m_7541_() { return true; }
        public boolean m_7539_() { return true; }
        public boolean m_7547_() { return true; }
        public boolean m_7521_() { return false; }
        public TextureAtlasSprite m_6160_() { return icon; }
        public net.minecraft.client.renderer.block.model.ItemTransforms m_7442_() { return null; }
        public net.minecraft.client.renderer.block.model.ItemOverrides m_7343_() { return null; }
    }

    public static void main(String[] args) throws Exception {
        for (Field f : net.minecraft.server.Bootstrap.class.getDeclaredFields()) { // the registries only ask whether it ran
            if (f.getType() == boolean.class) {
                f.setAccessible(true);
                f.setBoolean(null, true);
            }
        }
        TextureAtlasSprite bark = sprite(0), inner = sprite(.25f), rings = sprite(.5f), moss = sprite(.75f);
        BakedModel plain = model(bark, inner, rings, null), mossy = model(bark, inner, rings, moss);
        Constructor<?> make = Class.forName("fotfskills.client.HollowLogModels$Cut").getDeclaredConstructors()[0];
        make.setAccessible(true);
        for (boolean moist : new boolean[] {false, true}) for (int cut = 1; cut < 64; cut++) {
            if (moist && !HollowLogShape.has(Direction.Axis.X, cut, Direction.DOWN)) continue;
            // the states are only handed on; whole and bare differ if something lies in the log
            Object cutModel = make.newInstance(moist ? mossy : plain, plain, null, null, Direction.Axis.X, cut);
            if (moist) cutModel = mossy(make, mossy, plain, cut);
            int got = 0, want = HollowLogShape.faces(Direction.Axis.X, cut, moist).size(), green = 0;
            for (int n = -1; n < 6; n++) {
                Direction side = n < 0 ? null : Direction.values()[n];
                for (BakedQuad q : ((BakedModel) cutModel).m_213637_(null, side, RandomSource.m_216335_(1))) {
                    if (q.m_173410_() == moss) {
                        green++;
                        continue;
                    }
                    got++;
                    float[][] f = BanisterCornerModels.read(q);
                    int axis = q.m_111306_().m_122434_().ordinal();
                    if (QuadGeometry.extent(f, axis) > 1e-4 || QuadGeometry.extent(f, (axis + 1) % 3) < .1 || QuadGeometry.extent(f, (axis + 2) % 3) < .1) throw new AssertionError("not a face: " + cut + " " + q.m_111306_());
                    if (side != null && (side != q.m_111306_() || Math.abs(QuadGeometry.centre(f, axis) - (side.m_122421_() == Direction.AxisDirection.POSITIVE ? 1 : 0)) > 1e-4)) throw new AssertionError("hidden by the wrong side: " + cut + " " + side);
                    float from = q.m_173410_() == bark ? 0 : q.m_173410_() == inner ? .25f : .5f;
                    for (float[] v : f) if (v[3] < from - 1e-4 || v[3] > from + .2501 || v[4] < -1e-4 || v[4] > .2501) throw new AssertionError("texture " + v[3] + "," + v[4] + " of " + cut);
                }
            }
            int ends = (HollowLogShape.has(Direction.Axis.X, cut, Direction.EAST) ? 0 : 1) + (HollowLogShape.has(Direction.Axis.X, cut, Direction.WEST) ? 0 : 1);
            if (got != want || green != (moist ? 1 + ends : 0)) throw new AssertionError(cut + ": " + got + " faces for " + want + ", " + green + " green");
        }
        System.out.println("HollowLogModelsTest ok");
    }

    private static Object mossy(Constructor<?> make, BakedModel mossy, BakedModel plain, int cut) throws Exception {
        Object model = make.newInstance(mossy, plain, null, null, Direction.Axis.X, cut);
        Field carpeted = model.getClass().getDeclaredField("carpeted");
        carpeted.setAccessible(true);
        carpeted.setBoolean(model, true);
        return model;
    }
}
