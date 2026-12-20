# Check Java Mixin strings after a Yarn → Mojang port

1. Verify you have permission to use the mappings locally. Use **one combined Tiny v2.0 file** with Yarn and Mojang columns for the same Minecraft version as the source. Check the header for the actual column names. The script cannot check versions or rights; keep mappings and output private unless redistribution is permitted.
2. From this skill folder, substitute the Java source file or directory, local mapping file and column names:

   ```sh
   python -I scripts/yarn2moj.py example/src --mappings example/names.tiny --from yarn --to moj
   ```

   The script reads UTF-8 files, scans directories recursively for `.java`, downloads nothing and edits nothing. Example finding (invented names):

   ```text
   Example.java:3: step(I)V -> candidate tick(I)V
   ```

3. Exit **2**: fix the input or invocation (including inaccessible directories or contradictory rows for the same first-namespace member); discard partial results. Exit **1**: inspect each finding against the target class and descriptor. A `candidate` is a mapping match, not a replacement instruction. For `manual review`, resolve the owner, overload and remapping policy by hand. Keep intentional external or `remap=false` names where appropriate. Exit **0**: no findings in the supported subset, **not proof of a clean migration**.
4. After reviewing changes, build the port and exercise each affected injection in game. Confirm the intended behaviour and check the log for Mixin failures.

## Coverage

- Literal `method` names or arrays on `Inject`, `Redirect`, `ModifyArg`, `ModifyArgs`, `ModifyVariable` and `ModifyConstant`; explicit `Accessor` and `Invoker` names; `At` targets such as `Lnet/minecraft/Old;step(I)V` (`INVOKE`) or `Lnet/minecraft/Old;items:[Lnet/minecraft/Item;` (`FIELD`). Bare overloads need manual review.
- For injector methods, accessors and invokers, use one mixin per file with a single `@Mixin` class literal, fully qualified or explicitly imported. Qualified injector owners must match that class; `At` resolves its own owner independently. Only mapped owners under `net/minecraft/` in the destination get candidates. Verify the owner yourself: this token scan matches annotation names, not Java symbols, scopes or inherited members.
- Descriptors in Tiny use its first namespace. Supply complete class and member rows; unlisted descriptor classes are treated as unchanged. Escaped-name Tiny files are unsupported.
- Check other annotations, implicit names, generated code, Unicode escapes, computed selectors and non-Java sources separately. The scanner does not validate Java or every Tiny record.
