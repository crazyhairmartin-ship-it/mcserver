package fotfskills.client;

import fotfskills.world.HollowLogCuts;
import fotfskills.world.HollowLogShape;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.BlockModelShaper;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.block.model.BlockElementFace;
import net.minecraft.client.renderer.block.model.BlockFaceUV;
import net.minecraft.client.renderer.block.model.FaceBakery;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.client.resources.model.BlockModelRotation;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.client.event.ModelEvent;
import net.minecraftforge.client.extensions.IForgeBakedModel;
import net.minecraftforge.client.model.BakedModelWrapper;
import net.minecraftforge.client.model.data.ModelData;
import net.minecraftforge.registries.ForgeRegistries;
import org.joml.Vector3f;
import twilightforest.block.HollowLogHorizontal;
import twilightforest.block.HollowLogVertical;

/**
 * Cut hollow logs, drawn from the boxes of world/HollowLogShape with the textures of Twilight Forest's own model; moss, grass and snow
 * are taken from that model as they are. Each is put together when it is first seen.
 */
public final class HollowLogModels {
    private static final float EPS = 1.0e-3f;
    private static final FaceBakery BAKERY = new FaceBakery();
    private static final ResourceLocation NAME = new ResourceLocation("fotfskills", "hollow_log");

    private HollowLogModels() {
    }

    public static void onModifyBakingResult(ModelEvent.ModifyBakingResult event) {
        Map<ResourceLocation, BakedModel> models = event.getModels();
        for (Block block : ForgeRegistries.BLOCKS) {
            boolean lies = block instanceof HollowLogHorizontal;
            if (!lies && !(block instanceof HollowLogVertical) || block.m_49965_().m_61081_("cut") == null) {
                continue;
            }
            for (BlockState state : block.m_49965_().m_61056_()) {
                int cut = state.m_61143_(HollowLogCuts.CUT);
                if (cut == 0) {
                    continue;
                }
                BlockState whole = state.m_61124_(HollowLogCuts.CUT, 0);
                BlockState bare = lies ? whole.m_61124_(HollowLogHorizontal.VARIANT, twilightforest.enums.HollowLogVariants.Horizontal.EMPTY) : whole;
                BakedModel model = models.get(BlockModelShaper.m_110895_(whole)), plain = models.get(BlockModelShaper.m_110895_(bare));
                if (model != null && plain != null) {
                    models.put(BlockModelShaper.m_110895_(state), new Cut(model, plain, whole, bare, lies ? state.m_61143_(HollowLogHorizontal.HORIZONTAL_AXIS) : Direction.Axis.Y, cut));
                }
            }
        }
    }

    private static final class Cut extends BakedModelWrapper<BakedModel> {
        private final BakedModel plain;
        private final BlockState whole, bare;
        private final Direction.Axis axis;
        private final int cut;
        private boolean carpeted; // moss, grass or snow in it
        private volatile List<List<BakedQuad>> quads; // for each side, and last those nothing hides

        Cut(BakedModel model, BakedModel plain, BlockState whole, BlockState bare, Direction.Axis axis, int cut) {
            super(model);
            this.plain = plain;
            this.whole = whole;
            this.bare = bare;
            this.axis = axis;
            this.cut = cut;
            carpeted = whole != bare;
        }

        @Override
        public List<BakedQuad> m_213637_(BlockState state, Direction dir, RandomSource rand) {
            return getQuads(state, dir, rand, ModelData.EMPTY, null);
        }

        @Override
        public List<BakedQuad> getQuads(BlockState state, Direction dir, RandomSource rand, ModelData data, RenderType type) {
            List<List<BakedQuad>> all = quads;
            if (all == null) {
                quads = all = build();
            }
            return all.get(dir == null ? 6 : dir.m_122411_());
        }

        private static List<BakedQuad> of(BakedModel model, BlockState state, Direction dir) {
            return ((IForgeBakedModel) model).getQuads(state, dir, RandomSource.m_216335_(42L), ModelData.EMPTY, null);
        }

        private List<List<BakedQuad>> build() {
            Map<HollowLogShape.Wood, TextureAtlasSprite> woods = new EnumMap<>(HollowLogShape.Wood.class);
            for (Direction d : Direction.values()) {
                for (BakedQuad q : of(plain, bare, d)) {
                    woods.putIfAbsent(d.m_122434_() == axis ? HollowLogShape.Wood.RINGS : HollowLogShape.Wood.BARK, q.m_173410_());
                }
            }
            for (BakedQuad q : of(plain, bare, null)) {
                woods.putIfAbsent(HollowLogShape.Wood.INNER, q.m_173410_());
            }
            List<List<BakedQuad>> out = new ArrayList<>();
            for (int n = 0; n < 7; n++) {
                out.add(new ArrayList<>());
            }
            boolean carpet = carpeted && model(out.get(6), woods);
            for (HollowLogShape.Face face : HollowLogShape.faces(axis, cut, carpet)) {
                TextureAtlasSprite sprite = woods.getOrDefault(face.wood(), originalModel.m_6160_());
                out.get(face.edge() ? face.way().m_122411_() : 6).add(quad(face, sprite));
            }
            return out;
        }

        /** what lies and grows on the floor; true if anything does */
        private boolean model(List<BakedQuad> out, Map<HollowLogShape.Wood, TextureAtlasSprite> woods) {
            boolean any = false;
            for (BakedQuad q : of(originalModel, whole, null)) {
                if (woods.containsValue(q.m_173410_())) {
                    continue;
                }
                any = true;
                int n = axis.ordinal();
                float[][] f = BanisterCornerModels.read(q);
                boolean hangs = QuadGeometry.extent(f, n) < EPS && Math.abs(QuadGeometry.centre(f, n) - 0.5f) > 0.5f - EPS;
                Direction end = Direction.m_122390_(QuadGeometry.centre(f, n) > 0.5f ? Direction.AxisDirection.POSITIVE : Direction.AxisDirection.NEGATIVE, axis);
                if (!hangs || !HollowLogShape.has(axis, cut, end)) { // over an open end only
                    out.add(q);
                }
            }
            return any;
        }

        private BakedQuad quad(HollowLogShape.Face face, TextureAtlasSprite sprite) {
            double[] a = face.part().from(), b = face.part().to();
            BakedQuad q = BAKERY.m_111600_(new Vector3f((float) a[0], (float) a[1], (float) a[2]), new Vector3f((float) b[0], (float) b[1], (float) b[2]),
                    new BlockElementFace(null, -1, "", new BlockFaceUV(new float[] {0, 0, 16, 16}, 0)), sprite, face.way(), BlockModelRotation.X0_Y0, null, true, NAME);
            float[][] f = BanisterCornerModels.read(q);
            for (float[] v : f) {
                double[] t = HollowLogShape.texture(axis, face.way(), v[0] * 16, v[1] * 16, v[2] * 16);
                v[3] = sprite.m_118367_(t[0]);
                v[4] = sprite.m_118393_(t[1]);
            }
            return BanisterCornerModels.write(q, f);
        }
    }
}
