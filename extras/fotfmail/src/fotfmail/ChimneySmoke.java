package fotfmail;

import com.berksire.furniture.block.ChimneyBlock;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Soft white smoke for [Let's Do] Furniture's chimney pots, rising like a campfire's and seen from as far away. The
 * sprites (textures/particle/chimney_smoke_*.png, drawn by draw_smoke.py) are stitched into the particle atlas by
 * their folder, so no particle type is registered and the server needs to know nothing about it. Client only.
 */
public class ChimneySmoke extends TextureSheetParticle {
    private static final int SPRITES = 8;
    private final float fade;

    private ChimneySmoke(ClientLevel level, double x, double y, double z, boolean heavy) {
        super(level, x, y, z);
        RandomSource random = f_107223_;
        m_6569_(3.0F);
        m_107250_(0.25F, 0.25F);
        f_107225_ = random.m_188503_(50) + (heavy ? 220 : 80);
        f_107226_ = 3.0E-6F;
        f_107215_ = 0;
        f_107216_ = 0.07 + random.m_188501_() / 500.0F;
        f_107217_ = 0;
        // see-through enough to stay soft: shaders only thin out smoke as dark as a campfire's
        float alpha = heavy ? 0.55F : 0.45F;
        m_107271_(alpha);
        fade = alpha / 60.0F;
        TextureAtlas atlas = (TextureAtlas) Minecraft.m_91087_().m_91097_().m_118506_(TextureAtlas.f_118260_);
        m_108337_(atlas.m_118316_(new ResourceLocation("fotfmail", "chimney_smoke_" + random.m_188503_(SPRITES))));
    }

    /** One client tick of a pot, at a campfire's rate. */
    public static void tick(Level level, BlockPos pos, BlockState state) {
        RandomSource random = level.f_46441_;
        String type = state.m_61143_(ChimneyBlock.SMOKE_TYPE).m_7912_();
        if (type.equals("no_smoke") || random.m_188501_() >= 0.11F || !(level instanceof ClientLevel client)) {
            return;
        }
        for (int n = random.m_188503_(2) + 2; n > 0; n--) {
            Minecraft.m_91087_().f_91061_.m_107344_(new ChimneySmoke(client,
                    pos.m_123341_() + 0.5 + (random.m_188500_() - 0.5) / 3,
                    pos.m_123342_() + 0.8 + random.m_188500_(),
                    pos.m_123343_() + 0.5 + (random.m_188500_() - 0.5) / 3, type.equals("heavy_smoke")));
        }
    }

    @Override
    public void m_5989_() {
        f_107209_ = f_107212_;
        f_107210_ = f_107213_;
        f_107211_ = f_107214_;
        if (f_107224_++ >= f_107225_ || f_107230_ <= 0) {
            m_107274_();
            return;
        }
        f_107215_ += (f_107223_.m_188501_() - 0.5F) / 2500.0F;
        f_107217_ += (f_107223_.m_188501_() - 0.5F) / 2500.0F;
        f_107216_ -= f_107226_;
        m_6257_(f_107215_, f_107216_, f_107217_);
        if (f_107224_ >= f_107225_ - 60) {
            f_107230_ = Math.max(0, f_107230_ - fade);
        }
    }

    @Override
    public ParticleRenderType m_7556_() {
        return ParticleRenderType.f_107431_;
    }
}
