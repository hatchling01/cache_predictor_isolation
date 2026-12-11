# Baseline intent and explicit parameters

`baseline.py` uses gem5 v26 SimObjects and does not modify simulator internals. One X86 O3 hardware thread, 4-wide fetch/decode/rename/dispatch/issue/writeback/commit, ROB 192, load/store queues 32 each, coupled front end, 64-byte fetch buffer. Other O3 timing/functional-unit defaults are release-pinned and fully emitted in generated config.json/config.ini; this is an initial baseline, not a calibrated commercial CPU.

Classic cache sizes: L1I/L1D 32 KiB each, L2 unified 512 KiB; all 8-way, 64-byte lines, LRU. Tag/data/response latencies each 2 cycles at L1 and 12 at L2. MSHRs 4/8/16; 20 targets per MSHR and 8 write buffers. No prefetchers. Walker requests share the L2 bus. Crossbar widths are 32 bytes (L2) and 16 bytes (memory). Crossbar timing parameters retain the pinned release defaults, which are captured in generated configs.

Memory: one DDR4_2400_16x4 channel, one rank, 16 GiB address range, matching sixteen 1-GiB devices in the selected model; the named interface supplies published gem5 timing defaults. Backing memory is host virtual memory and only the validation workload's touched pages are expected to consume physical memory. Voltage 1 V, requested CPU/system clock 3 GHz; integer picosecond ticks yield a 333 ps period, approximately 3.003 GHz. Report cycles directly rather than multiplying seconds by an assumed exact 3 GHz.

BPU wrapper: speculative history updates enabled, `instShiftAmt=0` for variable-length X86 instructions, Tournament conditional predictor (2048 local counters, 2048 local history entries, 8192 global and chooser counters, all counters 2-bit); 4096-entry direct-mapped 16-bit-tag SimpleBTB; 16-entry RAS; default pinned SimpleIndirectPredictor. BTB updates at squash enabled; no isolation or custom replacement changes. Exact subordinate parameters are retained in raw config files.

Test A uses TimingSimpleCPU with the same hierarchy as a basic execution check. All later tests use O3. Process output, whole-process statistics and host runtime are preserved separately per run. Run names must be new; scripts refuse to overwrite experimental evidence.
