"""Deterministic checks for angular routing across small and highly unequal slices."""
from random import Random

from composition_panel import layout, orientation


def test_routes():
    rng = Random(91)
    for n in range(4,13):
        for _ in range(100):
            cuts = [0] + sorted(rng.sample(range(1,100),n-1)) + [100]
            for shares in [[y-x for x,y in zip(cuts,cuts[1:])], [101-n]+[1]*(n-1)]:
                placed = layout(shares, 150, orientation(shares))
                assert sorted(k for k, *_ in placed) == list(range(n))
                for side in (-1,1):
                    labels = [(y,v) for _,x,y,v in placed if x*side>0]
                    assert labels == sorted(labels)
                    assert all(-190 <= v <= 190 for _,v in labels)
                    assert all(b[1]-a[1]>=32 for a,b in zip(labels,labels[1:]))


if __name__ == '__main__':
    test_routes()
    print('1,800 deterministic routing cases passed')
