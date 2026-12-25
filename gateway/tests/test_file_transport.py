from hashlib import sha256

import pytest

from gateway.file_transport import FileTransport


BODY = b"request\x00body\n"
DIGEST = sha256(BODY).hexdigest()


def test_live_p59_live_p60_verified_round_trip(tmp_path):
    """LIVE-P59 · LIVE-P60 record and return the exact verified bytes."""
    (tmp_path / "nested").mkdir()
    transport = FileTransport(tmp_path)
    transport.write("nested/request", BODY, DIGEST)
    assert (tmp_path / "nested/request").read_bytes() == BODY
    assert transport.read("nested/request", DIGEST) == BODY


def test_live_p59_live_p60_write_hash_mismatch(tmp_path):
    """LIVE-P59 · LIVE-P60 reject an invalid write before creating or replacing a file."""
    transport = FileTransport(tmp_path)
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        transport.write("request", b"changed", DIGEST)
    assert list(tmp_path.iterdir()) == []

    transport.write("request", BODY, DIGEST)
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        transport.write("request", b"changed", DIGEST)
    assert list(tmp_path.iterdir()) == [tmp_path / "request"]
    assert transport.read("request", DIGEST) == BODY


def test_live_p59_live_p60_read_hash_mismatch(tmp_path):
    """LIVE-P59 · LIVE-P60 reject a wrong digest or a modified stored body."""
    transport = FileTransport(tmp_path)
    transport.write("request", BODY, DIGEST)
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        transport.read("request", sha256(b"changed").hexdigest())

    (tmp_path / "request").write_bytes(b"changed")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        transport.read("request", DIGEST)
    assert (tmp_path / "request").read_bytes() == b"changed"


@pytest.mark.parametrize("absolute", [False, True], ids=["parent", "absolute"])
def test_live_p59_live_p60_outside_path(tmp_path, absolute):
    """LIVE-P59 · LIVE-P60 reject absolute paths and parent traversal."""
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "request"
    name = outside if absolute else "../request"
    transport = FileTransport(root)

    with pytest.raises(ValueError):
        transport.write(name, BODY, DIGEST)
    assert not outside.exists()
    assert list(root.iterdir()) == []

    outside.write_bytes(BODY)
    with pytest.raises(ValueError):
        transport.read(name, DIGEST)


@pytest.mark.parametrize("directory_link", [False, True], ids=["file", "directory"])
def test_live_p59_live_p60_outside_symlink(tmp_path, directory_link):
    """LIVE-P59 · LIVE-P60 reject symlinks in the leaf and parent components."""
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    target = outside / "request"
    link = root / "link"
    link.symlink_to(outside if directory_link else target, target_is_directory=directory_link)
    name = "link/request" if directory_link else "link"
    transport = FileTransport(root)

    with pytest.raises((OSError, ValueError)):
        transport.write(name, BODY, DIGEST)
    assert not target.exists()
    assert list(root.iterdir()) == [link]
    assert link.is_symlink()

    target.write_bytes(BODY)
    with pytest.raises((OSError, ValueError)):
        transport.read(name, DIGEST)
