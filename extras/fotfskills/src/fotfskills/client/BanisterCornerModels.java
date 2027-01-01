package fotfskills.client;

import fotfskills.world.BanisterForm;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.BlockModelShaper;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.level.block.state.properties.StairsShape;
import net.minecraftforge.client.event.ModelEvent;
import net.minecraftforge.client.model.BakedModelWrapper;
import net.minecraftforge.client.model.data.ModelData;
import net.minecraftforge.registries.ForgeRegistries;

/**
 * Corner models for banisters, built when the game bakes its models, from each banister's own straight model (Twilight
 * Forest's woods, their random plank versions and Every Compat's modded woods alike; no model files in the pack). The
 * corner block state comes from mixin/BanisterBlockMixin; blockstates that don't list it map corner states to the
 * straight model, which is replaced here.
 *   inner (an L): the straight banister plus the one facing the side, its rail trimmed where it meets the first
 *   low: only the rail of the short one, on the ground
 */
public final class BanisterCornerModels {
    private static final float BAND = 0.25f;
    private static final float NEAR_POST = 9.0f / 16;   // between the two posts (5.5 and 10.5 px)
    private static final float RAIL_FOOT = 4.0f / 16;   // where a short banister's rail begins
    private static final float EPS = 1.0e-4f;

    private BanisterCornerModels() {
    }

    @SuppressWarnings("unchecked")
    public static void onModifyBakingResult(ModelEvent.ModifyBakingResult event) {
        Map<ResourceLocation, BakedModel> models = event.getModels();
        for (Block block : ForgeRegistries.BLOCKS) {
            if (!(block instanceof twilightforest.block.BanisterBlock)) {
                continue;
            }
            Property<?> prop = block.m_49965_().m_61081_("corner");
            if (!(prop instanceof EnumProperty<?> p) || p.m_61709_() != BanisterForm.class) {
                continue;
            }
            EnumProperty<BanisterForm> corner = (EnumProperty<BanisterForm>) p;
            for (BlockState state : block.m_49965_().m_61056_()) {
                if (state.m_61143_(corner) == BanisterForm.LOW) {          // first: the low corners are made of these
                    BlockState shorter = state.m_61124_(corner, BanisterForm.STRAIGHT).m_61124_(twilightforest.block.BanisterBlock.SHAPE, twilightforest.enums.BanisterShape.SHORT);
                    BakedModel model = models.get(BlockModelShaper.m_110895_(shorter));
                    if (model != null && !(model instanceof Low)) {
                        models.put(BlockModelShaper.m_110895_(state), new Low(model, shorter));
                    }
                }
            }
            for (BlockState state : block.m_49965_().m_61056_()) {
                BanisterForm form = state.m_61143_(corner);
                if (form.straight()) {
                    continue;
                }
                Direction facing = state.m_61143_(HorizontalDirectionalBlock.f_54117_);
                Direction side = form.corner == StairsShape.INNER_LEFT ? facing.m_122428_() : facing.m_122427_();
                BlockState straight = state.m_61124_(corner, BanisterForm.of(form.low, StairsShape.STRAIGHT));
                BlockState beside = straight.m_61124_(HorizontalDirectionalBlock.f_54117_, side);
                BakedModel main = models.get(BlockModelShaper.m_110895_(straight));
                BakedModel other = models.get(BlockModelShaper.m_110895_(beside));
                if (main != null && other != null) {
                    models.put(BlockModelShaper.m_110895_(state), new Corner(main, other, straight, beside, facing));
                }
            }
        }
    }

    /** Only the rail of the short banister, let down to the ground. */
    private static final class Low extends BakedModelWrapper<BakedModel> {
        private final BlockState shorter;

        Low(BakedModel shortModel, BlockState shorter) {
            super(shortModel);
            this.shorter = shorter;
        }

        @Override
        public List<BakedQuad> m_213637_(BlockState state, Direction dir, RandomSource rand) {
            return getQuads(state, dir, rand, ModelData.EMPTY, null);
        }

        @Override
        public List<BakedQuad> getQuads(BlockState state, Direction dir, RandomSource rand, ModelData data, RenderType type) {
            List<BakedQuad> out = new ArrayList<>();
            for (int n = -1; n < 6; n++) {                               // its faces may be hidden by other sides now
                for (BakedQuad q : Corner.faces(originalModel, shorter, n < 0 ? null : Direction.values()[n], data, type)) {
                    float[][] rail = QuadGeometry.letDown(read(q), RAIL_FOOT);
                    if (rail == null) {
                        continue;
                    }
                    BakedQuad low = write(q, rail);
                    Direction edge = null;
                    for (Direction d : Direction.values()) {
                        if (Corner.flush(low, d)) {
                            edge = d;
                        }
                    }
                    if (edge == dir) {
                        out.add(low);
                    }
                }
            }
            return out;
        }
    }

    private static final class Corner extends BakedModelWrapper<BakedModel> {
        private final BakedModel other;
        private final BlockState straight;
        private final BlockState beside;
        private final Direction facing;

        Corner(BakedModel main, BakedModel other, BlockState straight, BlockState beside, Direction facing) {
            super(main);
            this.other = other;
            this.straight = straight;
            this.beside = beside;
            this.facing = facing;
        }

        @Override
        public List<BakedQuad> m_213637_(BlockState state, Direction dir, RandomSource rand) {
            return getQuads(state, dir, rand, ModelData.EMPTY, null);
        }

        @Override
        public List<BakedQuad> getQuads(BlockState state, Direction dir, RandomSource rand, ModelData data, RenderType type) {
            // the same plank pick for both halves (woods with random plank textures)
            List<BakedQuad> out = new ArrayList<>(faces(originalModel, straight, dir, data, type));
            for (BakedQuad q : faces(other, beside, dir, data, type)) {
                BakedQuad kept = trimmed(q);
                if (kept != null) {
                    out.add(kept);
                }
            }
            return out;
        }

        /**
         * A straight banister's faces for one side of the block, or (dir null) the ones that always show. Twilight Forest
         * marks the inward faces of the rail and posts as hidden by the block on that side, though they are 12-13 px
         * away from it. In a straight run nothing stands there, but at a corner the next banister does, and the posts
         * lost their fronts (Dylan's screenshot, 2026-12-30). Only faces right on the block's edge may be hidden.
         */
        private static List<BakedQuad> faces(BakedModel model, BlockState state, Direction dir, ModelData data, RenderType type) {
            List<BakedQuad> out = new ArrayList<>();
            net.minecraftforge.client.extensions.IForgeBakedModel m = (net.minecraftforge.client.extensions.IForgeBakedModel) model;
            if (dir != null) {
                for (BakedQuad q : m.getQuads(state, dir, RandomSource.m_216335_(42L), data, type)) {
                    if (flush(q, dir)) {
                        out.add(q);
                    }
                }
                return out;
            }
            out.addAll(m.getQuads(state, null, RandomSource.m_216335_(42L), data, type));
            for (Direction d : Direction.values()) {
                for (BakedQuad q : m.getQuads(state, d, RandomSource.m_216335_(42L), data, type)) {
                    if (!flush(q, d)) {
                        out.add(q);
                    }
                }
            }
            return out;
        }

        private static boolean flush(BakedQuad q, Direction dir) {
            int axis = dir.m_122434_() == Direction.Axis.X ? QuadGeometry.X
                : dir.m_122434_() == Direction.Axis.Y ? QuadGeometry.Y : QuadGeometry.Z;
            float[][] f = read(q);
            float at = QuadGeometry.centre(f, axis);
            return QuadGeometry.extent(f, axis) < EPS && (positive(dir) ? at > 1 - EPS : at < EPS);
        }

        /**
         * Inner corner: the side banister's rail stops at the straight banister's rail, and the half of it nearest the
         * corner loses everything else (its end cap and the post nearest the corner, which would poke through the
         * straight banister's rail and post).
         */
        private BakedQuad trimmed(BakedQuad q) {
            int axis = axis(facing);
            float[][] f = read(q);
            float ext = QuadGeometry.extent(f, axis);
            if (ext > 0.5f) {
                return write(q, positive(facing) ? QuadGeometry.clip(f, axis, 0, 1 - BAND) : QuadGeometry.clip(f, axis, BAND, 1));
            }
            // the whole post nearest the corner goes, every face of it: dropping only the faces that reach the rail left
            // its inner face standing as a thin plank (Dylan's screenshot, 2026-10-15). TF's posts sit at 2.5-5.5 and
            // 10.5-13.5 px, so the near one is everything past NEAR_POST.
            boolean nearCorner = positive(facing) ? QuadGeometry.reaches(f, axis, NEAR_POST, 1)
                : QuadGeometry.reaches(f, axis, 0, 1 - NEAR_POST);
            return nearCorner ? null : q;
        }
    }

    private static int axis(Direction d) {
        return d.m_122434_() == Direction.Axis.X ? QuadGeometry.X : QuadGeometry.Z;
    }

    private static boolean positive(Direction d) {
        return d.m_122421_() == Direction.AxisDirection.POSITIVE;
    }

    /** BakedQuad vertex data (block format: x, y, z, colour, u, v, light, normal per corner) to {x, y, z, u, v}. */
    private static float[][] read(BakedQuad q) {
        int[] v = q.m_111303_();
        int stride = v.length / 4;
        float[][] f = new float[4][5];
        for (int i = 0; i < 4; i++) {
            int o = i * stride;
            f[i][0] = Float.intBitsToFloat(v[o]);
            f[i][1] = Float.intBitsToFloat(v[o + 1]);
            f[i][2] = Float.intBitsToFloat(v[o + 2]);
            f[i][3] = Float.intBitsToFloat(v[o + 4]);
            f[i][4] = Float.intBitsToFloat(v[o + 5]);
        }
        return f;
    }

    private static BakedQuad write(BakedQuad q, float[][] f) {
        if (f == null) {
            return null;
        }
        int[] v = q.m_111303_().clone();
        int stride = v.length / 4;
        for (int i = 0; i < 4; i++) {
            int o = i * stride;
            v[o] = Float.floatToRawIntBits(f[i][0]);
            v[o + 1] = Float.floatToRawIntBits(f[i][1]);
            v[o + 2] = Float.floatToRawIntBits(f[i][2]);
            v[o + 4] = Float.floatToRawIntBits(f[i][3]);
            v[o + 5] = Float.floatToRawIntBits(f[i][4]);
        }
        return new BakedQuad(v, q.m_111305_(), q.m_111306_(), q.m_173410_(), q.m_111307_());
    }
}
