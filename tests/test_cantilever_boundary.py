"""A reduction is valid only for the stated fixture, never a graph-radius clamp."""
import pytest

from ldraw_tools.cantilever_fixture import local_branch


def edge(a, b):
    return dict(stud=a, socket=b)


@pytest.mark.parametrize('size', [200, 2000, 10000])
def test_backing_cut_preserves_parallel_paths_and_rejects_bypass(size):
    # Two support paths, a load on the tip and an arbitrarily large structure behind deck 0.
    links = [edge(0, 1), edge(0, 2), edge(1, 3), edge(2, 3), edge(3, 4), edge(0, 5)]
    links.extend(edge(i, i+1) for i in range(5, size-1))
    assert local_branch(links, 3, 0) == ({0, 1, 2, 3, 4}, size)
    with pytest.raises(ValueError, match='bypass'):
        local_branch(links + [edge(4, size-1)], 3, 0)


def test_no_invented_boundary():
    for deck in (1, 2):
        with pytest.raises(ValueError, match='distinct member'):
            local_branch([edge(0, 1), edge(2, 3)], 1, deck)
