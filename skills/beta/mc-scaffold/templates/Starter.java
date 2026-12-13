package @PACKAGE@;

import net.fabricmc.api.ModInitializer;

public final class Starter implements ModInitializer {
    public static final String ID = "@ID@";

    @Override
    public void onInitialize() {
        System.getLogger(ID).log(System.Logger.Level.INFO, ID + " initialized");
    }
}
