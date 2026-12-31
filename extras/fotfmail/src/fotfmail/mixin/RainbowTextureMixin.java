package fotfmail.mixin;

import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.resources.ResourceLocation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/**
 * Rainbows draws its rainbow as one particle among all see-through ones and, halfway through, swaps the texture of the
 * whole batch for its own white.png: for minutes after every rain, chimney and campfire smoke came out as white squares.
 * The rainbow now takes its white from the particle atlas (textures/particle/rainbow_white.png), so nothing is swapped.
 */
@Mixin(targets = "rainbows.util.RainbowsRendererParticle", remap = false)
public abstract class RainbowTextureMixin {
    @Unique
    private TextureAtlasSprite fotfmail$white;

    @Redirect(method = "renderRainbow", remap = false, at = @At(value = "INVOKE", remap = false,
            target = "Lcom/mojang/blaze3d/systems/RenderSystem;setShaderTexture(ILnet/minecraft/resources/ResourceLocation;)V"))
    private void fotfmail$keepAtlas(int unit, ResourceLocation texture) {
        TextureAtlas atlas = (TextureAtlas) Minecraft.m_91087_().m_91097_().m_118506_(TextureAtlas.f_118260_);
        fotfmail$white = atlas.m_118316_(new ResourceLocation("fotfmail", "rainbow_white"));
    }

    @Redirect(method = "renderRainbowBand", remap = false, at = @At(value = "INVOKE", remap = false,
            target = "Lcom/mojang/blaze3d/vertex/VertexConsumer;m_7421_(FF)Lcom/mojang/blaze3d/vertex/VertexConsumer;"))
    private VertexConsumer fotfmail$whiteFromAtlas(VertexConsumer buffer, float u, float v) {
        // 0..1 across the band becomes the middle half of the sprite, clear of its neighbours
        return buffer.m_7421_(fotfmail$white.m_118367_(4 + 8 * u), fotfmail$white.m_118393_(4 + 8 * v));
    }
}
