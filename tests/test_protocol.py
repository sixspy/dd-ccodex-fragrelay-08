import pytest

from backend.fragrelay.protocol import mesh_frame


def test_chunk_message():
    parts = mesh_frame.chunk_message("abcdefghi", chunk_size=4)
    assert parts == ["abcd", "efgh", "i"]


def test_validate_seq_window():
    mesh_frame.validate_seq_window(1, 5, 1024)
    with pytest.raises(ValueError):
        mesh_frame.validate_seq_window(9, 5, 1024)


def test_describe_bitmap_hex():
    info = mesh_frame.describe_bitmap_hex("05", 4)
    assert info["have"] == 2
    assert 0 in info["missing"] or 1 in info["missing"]