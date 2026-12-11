"""Synthetic parser fixtures test format handling, never simulation evidence."""
import importlib.util
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location("parse_stats",Path(__file__).resolve().parents[1]/"scripts/analysis/parse_stats.py")
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

def dump(body):
    return module.BEGIN+"\n"+body+"\n"+module.END+"\n"

def test_multiple_dumps_and_numeric_types(tmp_path):
    p=tmp_path/"stats.txt"
    p.write_text(dump("counter 9007199254740993 # exact integer\nratio 1.25\nempty nan")+dump("counter 7"))
    blocks=module.read_stats(p)
    assert blocks == [{"counter":9007199254740993,"ratio":1.25,"empty":None},{"counter":7}]

@pytest.mark.parametrize("text",["",module.BEGIN+"\nx 1\n",dump("x 1\nx 2"),module.END])
def test_corrupt_or_incomplete_dumps_rejected(tmp_path,text):
    p=tmp_path/"stats.txt"
    p.write_text(text)
    with pytest.raises(ValueError):
        module.read_stats(p)
