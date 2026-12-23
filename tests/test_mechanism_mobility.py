"""Instantaneous mobility depends on the declared coupling, not a stored assembly."""
import numpy as np
import pytest

from ldraw_tools.mechanism import Groups, mobility


@pytest.mark.parametrize('coupled', [False, True])
def test_coupled_and_independent_outputs(coupled):
    groups = Groups(range(3))
    axis = np.array([0.0, 0.0, 1.0])
    graph = dict(groups=groups, frame=0, members={i: [i] for i in range(3)},
                 roles={0: 'member', 1: 'gear', 2: 'gear'}, racks=[],
                 joints=[dict(a=i, b=0, kind='bearing', point=np.zeros(3), axis=axis) for i in (1, 2)],
                 gears=[dict(index=i, axis=axis, row=dict(teeth=12)) for i in (1, 2)],
                 meshes=[dict(a=1, b=2, kind='parallel')] if coupled else [])
    result = mobility(graph, inputs=[1], outputs=[2])
    assert result['degrees_of_freedom'] == (1 if coupled else 2)
    assert result['inputs'] == {1: True}
    assert result['outputs'] == {2: coupled}
    assert result['independent'] == {2: not coupled}
