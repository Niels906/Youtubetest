import os, re, sys
import numpy as np
from PIL import Image
import pytest

sys.path.insert(0, os.path.dirname(__file__))
import make_assets as ma  # noqa: E402


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    d = tmp_path_factory.mktemp("assets")
    ma.build(str(d), sizes=[360, 454])
    return d


@pytest.mark.parametrize("n", [360, 454])
def test_textures(out, n):
    base = out / f"resources-round-{n}x{n}" / "drawables"
    dark = np.asarray(Image.open(base / "dial_dark.png").convert("RGB")).astype(int)
    sand = np.asarray(Image.open(base / "dial_sand.png").convert("RGB")).astype(int)
    assert dark.shape == (n, n, 3) and sand.shape == (n, n, 3)
    assert (dark[..., 0] == dark[..., 1]).all() and (dark[..., 1] == dark[..., 2]).all()
    # subdial disc is visibly different from the dial next to it
    s = n / 454
    cy = int(n / 2 - 85 * s)
    disc = dark[cy - 5:cy + 5, n // 2 - 5:n // 2 + 5].mean()
    beside = dark[cy - 5:cy + 5, int(n / 2 + 90 * s):int(n / 2 + 100 * s)].mean()
    assert abs(disc - beside) > 3
    assert (base / "drawables.xml").exists()


@pytest.mark.parametrize("n", [360, 454])
def test_fonts(out, n):
    fdir = out / f"resources-round-{n}x{n}" / "fonts"
    xml = (fdir / "fonts.xml").read_text()
    for fid, charset in ma.FONT_CHARSETS.items():
        assert f'id="{fid}"' in xml
        fnt = (fdir / f"{fid.lower()}.fnt").read_text()
        page = re.search(r'file="([^"]+)"', fnt).group(1)
        w, h = Image.open(fdir / page).size
        ids = set()
        for m in re.finditer(r"char id=(\d+) x=(\d+) y=(\d+) width=(\d+) height=(\d+)", fnt):
            cid, x, y, cw, ch = map(int, m.groups())
            ids.add(cid)
            assert x + cw <= w and y + ch <= h
        assert ids == {ord(c) for c in charset}


def test_icon(out):
    assert Image.open(out / "resources" / "drawables" / "launcher_icon.png").size == (80, 80)
