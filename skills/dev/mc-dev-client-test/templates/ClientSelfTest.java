import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.Duration;
import java.util.HashSet;
import java.util.Optional;
import java.util.function.BooleanSupplier;

/** Test sources only. Start once and drive on the client thread. */
public final class ClientSelfTest {
    public record Check(String name, BooleanSupplier ready, BooleanSupplier passed) {}

    private final String prefix;
    private final Path results;
    private final long deadline;
    private final Runnable requestClose;
    private final Check[] checks;
    private final StringBuilder lines = new StringBuilder();
    private int next;
    private boolean finished;

    public static Optional<ClientSelfTest> start(Path gameDir, Duration timeout, Runnable requestClose,
                                                 Check... checks) throws IOException {
        var env = System.getenv();
        String run = env.get("MC_TEST_RUN");
        String side = env.get("MC_TEST_SIDE");
        String dir = env.get("MC_TEST_GAME_DIR");
        String file = env.get("MC_TEST_RESULTS");
        if (run == null && side == null && dir == null && file == null) return Optional.empty();
        if (run == null || !run.matches("[0-9a-f]{32}") || !"client".equals(side) || dir == null || file == null)
            throw new IllegalArgumentException("Invalid client attempt");
        // Reserve across client class loaders, even if startup or a later tick fails.
        if (System.getProperties().putIfAbsent("mc.selftest.started." + run, "true") != null)
            throw new IllegalStateException("client attempt already started");
        Path expected = Path.of(dir);
        Path results = Path.of(file);
        if (!expected.isAbsolute() || !Files.isDirectory(expected) || !Files.isSameFile(expected, gameDir)
                || !results.isAbsolute() || results.getParent() == null || !Files.isDirectory(results.getParent())
                || !Files.notExists(results, LinkOption.NOFOLLOW_LINKS))
            throw new IllegalArgumentException("Check the game directory and fresh results path");
        if (timeout.isNegative() || timeout.isZero() || checks.length < 1 || checks.length > 128)
            throw new IllegalArgumentException("Supply a positive timeout and 1-128 checks");
        var names = new HashSet<String>();
        for (Check check : checks) {
            if (!check.name().matches("[a-z][a-z0-9_-]{0,63}") || !names.add(check.name()))
                throw new IllegalArgumentException("Invalid or duplicate check name");
        }
        return Optional.of(new ClientSelfTest(run, results, timeout, requestClose, checks));
    }

    private ClientSelfTest(String run, Path results, Duration timeout, Runnable requestClose, Check[] checks) {
        this.prefix = "MC_TEST " + run + " client ";
        this.results = results;
        this.deadline = System.nanoTime() + timeout.toNanos();
        this.requestClose = requestClose;
        this.checks = checks.clone();
    }

    private void requireTime(Check check) {
        if (System.nanoTime() - deadline >= 0) throw new AssertionError("timeout: " + check.name());
    }

    public void tick() throws IOException {
        if (finished) return;
        // Only a normal wait or a successful intermediate check permits another tick.
        finished = true;
        Check check = checks[next];
        try {
            requireTime(check);
            boolean ready = check.ready().getAsBoolean();
            requireTime(check);
            if (!ready) {
                finished = false;
                return;
            }
            boolean passed = check.passed().getAsBoolean();
            requireTime(check);
            if (!passed) throw new AssertionError(check.name());
            lines.append(prefix).append(check.name()).append(" PASS\n");
            finished = ++next == checks.length;
        } finally {
            if (finished) requestClose.run();
        }
        if (finished) {
            lines.append(prefix).append(next).append('/').append(next).append(" PASS\n");
            requireTime(check); // The shutdown callback also consumes the shared budget.
            Files.writeString(results, lines, StandardOpenOption.CREATE_NEW);
        }
    }
}
