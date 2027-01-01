package fotfmail;

import com.talhanation.workers.entities.workarea.AbstractWorkAreaEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.player.Player;

/** Client only, see WorkAreaMarkerMixin. */
public final class WorkAreaMarkers {
    private WorkAreaMarkers() {
    }

    /** Whether the player at this screen may manage it: its owner, their team, or an operator in creative. */
    public static boolean shows(AbstractWorkAreaEntity area) {
        Player player = Minecraft.m_91087_().f_91074_;
        return player != null && area.canPlayerSee(player);
    }
}
