import sys
from plan import mj, plan, initial, model, rollout, np


def batch(m, params, h, data):
    cs = [plan(h, **p) for p in params]
    n = max(map(len, cs))
    c = np.stack([np.pad(x, ((0, n - len(x)), (0, 0)), mode="edge") for x in cs])
    initial_s = np.array([initial(m, x) for x in cs])
    r, _ = rollout.rollout(m, data, initial_s, c, persistent_pool=True)
    return [r[i, : len(cs[i]), 1:] for i in range(len(cs))]


def score(r, h):
    x, y, z = r[:, :3].T
    tilt = 2 * (r[:, 4] ** 2 + r[:, 5] ** 2)
    return (
        min(x[-1], 2.1)
        + 0.45 * min(x.max(), 2.1)
        + 2 * z[-1]
        - 1.25 * abs(y[-1])
        - 0.5 * abs(y).max()
        - tilt.max() * 0.85
        - abs(r[-1, 6])
        - 0.5 * np.mean(np.abs(y))
        - 0.2 * np.max(np.abs(r[:, 6]))
        - 0.3 * max(0, x[-1] - 2.15)
    )


ranges = dict(
    period=(0.36, 0.68),
    clear=(0.025, 0.11),
    H=(0.285, 0.35),
    stride=(1.0, 1.55),
    lean=(-0.03, 0.035),
    tilt=(-0.4, 0.85),
    wide=(-0.01, 0.037),
    duty=(0.65, 1.03),
    advance=(-0.35, 0.45),
    rise=(0.33, 0.62),
)


def search(folder, h, seed, N=56, g=12, selector=None):
    m = model(folder, h, False)
    data = [mj.MjData(m) for _ in range(4)]
    rng = np.random.default_rng(seed)
    lo, hi = np.array(list(ranges.values())).T
    if selector:
        lo[1], hi[1] = selector.bounds
    a = (lo + hi) / 2
    b = (hi - lo) / 3
    best = -1e3
    records = []
    for epoch in range(g):
        p = np.clip(rng.normal(a, b, (N, len(b))), lo, hi)
        params = [dict(zip(ranges, v)) for v in p]
        rs = batch(m, params, h, data)
        scores = np.array([score(r, h) for r in rs])
        order = np.argsort(-scores)
        top = selector.elite(scores) if selector else order[:8]
        a = p[top].mean(0)
        b = p[top].std(0) + 0.015 * (hi - lo)
        i = order[0]
        print(
            epoch,
            round(scores.mean(), 2),
            round(scores[i], 2),
            rs[i][-1, :3].round(3),
            np.round(p[i], 4),
            flush=True,
        )
        records.extend([[epoch, scores[j], *rs[j][-1, :7], *p[j]] for j in range(N)])
        if scores[i] > best:
            best = scores[i]
            print(params[i], flush=True)
    np.savetxt(sys.argv[3], records, delimiter=",")


if __name__ == "__main__":
    import rank

    search(sys.argv[1], float(sys.argv[2]), 43, selector=rank)
