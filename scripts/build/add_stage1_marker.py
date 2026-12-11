from pathlib import Path
src=Path.home()/"cache_predictor_isolation/simulator/gem5-stage1/src/python/pybind11/core.cc"
ref=Path.home()/"cache_predictor_isolation/simulator/gem5/src/python/pybind11/core.cc"
text=ref.read_text().replace('namespace gem5\n','#include "base/stage1_trace.hh"\n\nnamespace gem5\n',1)
old='.def("seedRandom", [](uint64_t seed) { Random::reseedAll(seed); })'
assert text.count(old)==1
text=text.replace(old,old+'\n        .def("stage1Marker", [](uint64_t phase) {\n            if (stage1::on()) stage1::recorder().event("roi_marker","cpu",{{"phase",phase}});\n        })')
src.write_text(text)
