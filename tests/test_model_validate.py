import pytest
import pathlib

from flashcontainer import pargen
from flashcontainer.model import datamodel as DM
from flashcontainer.model import xmlparser as XP
from flashcontainer.writer.cfilewriter import CFileWriter

DUPLICATE_XML = pathlib.Path(__file__).parent / "collateral" / "duplicate_parameter.xml"

@pytest.fixture
def example_model():
    """Load example model"""
    sandbox_dir = pathlib.Path(__file__).resolve().parent
    example_xml = pathlib.Path.joinpath(sandbox_dir, "example", "example.xml")

    return XP.XmlParser.from_file(example_xml)

def test_load_example(example_model):
    """Test that example is loadable."""
    assert example_model.validate(None) is True
    assert [block.parameter[-1].name for block in example_model.container[0].blocks] == [
        "crcQm", "crcSafety"
    ]

def test_dublicate_block_name(example_model):
    """Trigger dublicate block name error"""
    name = example_model.container[0].blocks[0].name
    example_model.container[0].blocks[1].name = name
    assert example_model.validate(None) is False

def test_overlapping_block(example_model):
    """Trigger overlapping blocks error"""
    addr = example_model.container[0].blocks[1].addr
    example_model.container[0].blocks[0].addr = addr - 0x99
    assert example_model.validate(None) is False

def test_dublicate_parameter_name(example_model):
    """Trigger dublicate parameter name error"""
    name = example_model.container[0].blocks[0].parameter[0].name
    example_model.container[0].blocks[0].parameter[1].name  = name
    assert example_model.validate(None) is False

def test_duplicate_parameter_across_blocks(tmp_path, caplog):
    """Reject duplicate symbols before generating any files."""
    result = pargen.pargen(DUPLICATE_XML, None, tmp_path, True, [CFileWriter])
    assert result == pargen.Error.ERROR_VALIDATION_FAIL.value
    assert "parameter with name gain already exists" in caplog.text
    assert not list(tmp_path.iterdir())

def test_duplicate_parameter_across_containers(caplog):
    """Moving the second block into its own container does not isolate its symbols."""
    model = XP.XmlParser.from_file(DUPLICATE_XML)
    block = model.container[0].blocks.pop()
    second = DM.Container("DataFlash", block.addr)
    second.add_block(block)
    model.add_container(second)
    assert model.validate(None) is False
    assert "parameter with name gain already exists" in caplog.text

def test_overlapping_parameter(example_model):
    """Trigger overlapping parameter error"""
    example_model.container[0].blocks[0].parameter[1].offset -= 1
    assert example_model.validate(None) is False

def test_parameter_exceed_range(example_model):
    """Trigger parameter exceeds block range error"""
    crc_idx = len(example_model.container[0].blocks[0].parameter) - 1
    example_model.container[0].blocks[0].parameter[crc_idx].offset += 1
    assert example_model.validate(None) is False

def test_parameter_outofrange(example_model):
    """Trigger parameter out of block range error"""
    crc_idx = len(example_model.container[0].blocks[0].parameter) - 1
    example_model.container[0].blocks[0].parameter[crc_idx].offset += 4
    assert example_model.validate(None) is False

def test_parameter_header_overlap(example_model):
    """Trigger parameter overlaps header error"""
    example_model.container[0].blocks[0].parameter[0].offset -= 1
    assert example_model.validate(None) is False
