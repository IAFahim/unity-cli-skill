# One engine library, two hosts: plain .NET and Unity's Burst

How to make a whole engine-free library (threads, allocator, SIMD) run under Burst without a second copy of its logic. Verified with a physics engine on Unity 7000.0.0a22, Burst 2.0.0, Linux CoreCLR and IL2CPP x64 players, 2026-12-18.

## The rule

**Inside Unity use Unity's own stack: the job system, its allocator, Burst. Outside Unity use your own. The logic is the same source for both.** When Unity has no equivalent, write it yourself. Read how Unity does it by decompiling (`headless-editor-driving.md`), and do not copy its code into a public repo.

- Put everything that differs in one `Host/` folder: here two files, memory and worker threads. Each side has its own copy of that folder with the same type and method names. A test fails if any file outside `Host/` names Unity, or if the two `Host/` folders hold different file names.
- Unity side: `UnsafeUtility.MallocTracked`/`FreeTracked` with `Allocator.Persistent`, a Burst `IJobParallelFor` for threads, `SharedStatic<T>` for the few statics.
- Keep the step callable three ways: from the main thread borrowing job threads, wholly as scheduled jobs, and alone inside a job.

## Threads: no barriers inside a job

- `IJobParallelFor` hands out indices by work stealing, so one thread can run several indices one after another (read in the decompiled loop). Workers that wait for each other at a barrier can then hang for ever.
- What works: the leader publishes a phase by clearing a 64-bit mask of worker ids. Any thread claims an id with one compare-exchange and runs that id's range. The leader runs every id nobody claimed, then waits only for the claimed ones. It finishes whether 1 thread shows up or 64, with the same bits.
- Ordering on ARM64, read in the disassembly: Burst compiles `Volatile.Read` to `ldar`, `Volatile.Write` to `stlr`, `Interlocked.CompareExchange` to `ldaxr`/`stlxr`. Hand-off code written for .NET keeps its meaning.
- More workers can be slower: a step over 1,000 bodies took 0.31 ms on 4 workers and 0.44 ms on 12. Choose the count from the amount of work.

## What Burst rejects or gets wrong here

- `Avx512F.*` is BC1306 even behind `Avx512F.IsSupported`. Put that body behind `#if !UNITY_5_3_OR_NEWER`.
- A method that takes or returns `Vector128` and uses `AdvSimd` breaks x64 builds with "Error while verifying module", even when the call is guarded by `AdvSimd.IsSupported`. Same fix.
- `~v` on a vector compiles to all ones with no error (`ecs-and-tl-facts.md`). Make it a test: read the built dll with `System.Reflection.Metadata` and fail on any call to `op_OnesComplement`, `OnesComplement`, or vector `op_Inequality`. It found 5 uses a text search had missed.
- **A clean Burst compile can still be a method that only aborts.** `Vector256<int>.Indices`, `BitOperations.PopCount`, `BitOperations.TrailingZeroCount` and `ulong.PopCount` give no error, but Burst replaces the whole method that calls them with `InvalidOperationException` plus `burst_abort` (7000.0.0b2, bcl.exe, AVX2 and SSE2). Use `Vector256.Create(0, 1, 2, ...)`, `Unity.Mathematics.math.countbits`/`tzcnt`, or plain bit arithmetic. To catch it, link the bcl output into a dll, load it from a .NET program with `NativeLibrary`, call each export (its name is the hash after `--` in the `.txt` next to it, `delegate* unmanaged[Cdecl]`) and compare the bits with the same method on .NET. An aborting export dies with 0xC0000005 on its first call.
- **Ask `X86.Avx2.IsAvx2Supported` before a loop, never inside it.** `for (...) { if (IsAvx2Supported) ...; else for (...) ...; }` compiles without an error, but where the target has no AVX2 (`ARMV8A_AARCH64`, `X64_SSE4`) the whole method only aborts: an ARM64 player died with an `InvalidOperationException` without a message, then SIGTRAP, while every x64 test on an AVX2 PC passed (Burst 2.0.0, 7000.0.0a23). An AVX2 loop with `return`, then the plain loop, is fine on all three, and so is .NET's own `Avx2.IsSupported` in the same place. To check a built app, disassemble `lib/arm64-v8a/lib_burst_generated.so` with the NDK's `llvm-objdump -d` and look at each `blr` followed by `brk #0xf000`: `x0` and `x1` point to the exception's name and message, and an empty message is this fault.
- Use `[BurstCompile(FloatPrecision.High, FloatMode.Strict)]` for bit-equal results with .NET: 0 fused multiply-adds and 0 reciprocal estimates on both AVX2 and ARMv8, and tiny (denormal) numbers survive in jobs.

## Every Burst error in seconds, without opening Unity

Compile the library into a plain net10 dll with a static `[BurstCompile]` class whose `[BurstCompile]` methods call the entry points. Reference `UnityEngine.BurstModule`, `ManagedKernelModule`, `ScriptingModule` and `CoreModule` from `Editor/Data/Managed/UnityEngine`, then:

```bash
E=<editor>/Editor/Data
$E/DotNetSdk/dotnet $E/Tools/Burst/Client/bcl/bcl.dll --platform=Linux --target=AVX2 \
  --root-assembly=$P/Probe.dll --assembly-folder=$P --assembly-folder=$E/Managed/UnityEngine \
  --assembly-folder=$(ls -d $E/DotNetSdk/shared/Microsoft.NETCore.App/* | tail -1) \
  --target-framework=CoreClr --float-mode=Strict --float-precision=High --no-cache --keep-intermediate-files --output=$P/out/lib
```

- Point `--assembly-folder` at the runtime (`DotNetSdk/shared/Microsoft.NETCore.App/<version>`), not at the reference pack (`packs/Microsoft.NETCore.App.Ref`). The method bodies there only throw, so every method that calls `MathF.Sqrt` or `MathF.Exp` compiled without an error and crashed on its first call (Burst 2.0.0, 7000.0.0a23).
- ARM64 without a phone: `--platform=Android --target=ARMV8A_AARCH64 --nolink --keep-intermediate-files`. It leaves one `lib_burst_generated_part_<hash>.o` per method, and `lib.txt` maps each method to its symbol. **To get the real ARM64 results on an x64 Linux PC**, link all of those `.o` files with `aarch64-linux-gnu-gcc -shared -o libburst.so *.o -lm`, publish a small .NET program with `-r linux-arm64 --self-contained`, load the library with `NativeLibrary`, and run it with `QEMU_LD_PREFIX=/usr/aarch64-linux-gnu` (needs `qemu-user-static` and its binfmt entry). 27 results matched a real phone to three digits. Speed measured this way means nothing.
- **NEON code never runs in the Editor on an x64 PC, so a wrong operand order stays hidden until a phone runs it.** `Arm.Neon.vfmaq_f32(a, b, c)` is `a + b * c`, but `X86.Fma.mm256_fmadd_ps(a, b, c)` is `a * b + c`; three kernels that mixed the two up gave `exp(0) = 0.0002` on ARM64 for eight weeks while every x64 test passed. `vcvtnq_u32_f32` also turns every negative number into 0. Compile the NEON methods in a normal .NET test against a small software version of the intrinsics and compare them with the scalar code.
- Check the built player the same way: `unzip` the APK, run `llvm-objdump -d --no-show-raw-insn` on `lib/arm64-v8a/lib_burst_generated.so`, and group by function. The labels hold the managed type names, so you can tell your code from Unity's. In one app all 29 `fmla`/`fmls` sat in the `pow` that only Unity Physics calls; the 308 functions of the library had none, and called nothing outside themselves but `memset`, `memmove` and `memcpy`.
- It stops at the first error, so fix and rerun. A run takes about 3 seconds.

## Proof that it really ran under Burst

- A `[BurstDiscard]` method that counts, called from the job next to the real work. Assert the count is 0.
- Then run the same tests once with the Editor flag `--burst-disable-compilation`. Exactly the tests with a counter must fail. If they pass, the counter proves nothing.

## What it buys

A settled pile, median ms per step, one thread: IL2CPP went from 19.55 to 6.59 ms for 10,000 bodies and from 1.93 to 0.64 ms for 1,000. On CoreCLR, Burst and the plain C# SIMD code are within about 7 % of each other. So Burst matters most for IL2CPP players.
