# Common causes and fixes

From profiling real client mods. Check each against the profile before changing code: fix what the profile names, not what looks slow.

## Render and HUD code (runs every frame)

- **Work that could be done on change, done every frame:** text widths, wrapped lines, layout, sorted lists, formatted numbers. Cache them and rebuild only when the input changes (a new value, a resize, a language switch).
- **Allocations in the frame:** new `Component`/`Text` objects, `String.format`, string concatenation, boxing in collections, streams and capturing lambdas, iterators over small lists. Each is cheap; thousands per frame are GC stutter. `--alloc` profiles show them.
- **Lookups per frame:** registry and config lookups by string, reflection, reading files or resources, JSON parsing. Do them once, or on reload.
- **Many small draws:** one fill or blit per pixel row or per icon, state changes between each. Batch them into one buffer, sort by texture, and draw text in one pass.
- **Drawing what can't be seen:** entities, block entities or HUD parts off screen or covered. Cull before building the geometry.
- **Renderer mods change the rules:** with Sodium/Embeddium/Iris installed, some vanilla paths don't run and others cost more. Profile with them installed if players will have them.

## Tick code (client or server, 20 per second)

- **Scanning everything every tick:** all entities, all loaded block entities, all players' inventories. Keep an index, react to events, or spread the work over ticks.
- **Throttle what doesn't need 20 Hz:** a HUD value read from the server, a nearby-block search. Every 5–20 ticks is usually enough.
- **Chunk access off the main thread** is a crash risk, not a speed-up. Do the expensive pure computation elsewhere and apply the result on the main thread.

## Waiting

- **File, network or database work on the render or server thread** shows as a long single frame or tick. Move it to a worker thread or `CompletableFuture`, and hand results back with the game's own main-thread executor.
- **First-use costs:** class loading, shader compiles and texture uploads the first time something is shown. Warm them at load time if they spike in play, and leave them out of the measurement window (that's what the warm-up is for).

## Memory

- A heap that grows run after run is a leak: caches without a bound, listeners never removed, world or entity references kept after leaving. Use `/spark heapsummary`, or a heap dump compared between two points in time.
- More heap isn't faster. Too large a heap on a low-RAM PC makes the OS swap. Measure with the heap size players will actually use.
