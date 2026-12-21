from pathlib import Path
import sys

import pytest

from client.gui import cardart
from client.gui.portrait import bwpdiy_code_root, bwpdiy_root
from tests import factories

# 测试可直接导入 BWPDIY；运行时也允许经适配层懒加载同一源码根。
_BWPDIY_CODE_ROOT = bwpdiy_code_root(bwpdiy_root())
if str(_BWPDIY_CODE_ROOT) not in sys.path:
    sys.path.insert(0, str(_BWPDIY_CODE_ROOT))


@pytest.fixture(scope="session")
def shared_cardart_cache(tmp_path_factory):
    return tmp_path_factory.mktemp("cardart-cache")


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch, shared_cardart_cache):
    """各用例隔离 HOME；同一 xdist worker 共享临时静态卡图缓存。"""
    home = tmp_path / "home"
    monkeypatch.setattr(Path, "home", classmethod(lambda _cls: home))
    monkeypatch.setattr(cardart, "default_cache_dir", lambda: shared_cardart_cache)


@pytest.fixture
def db():
    """基础数据库：4 个无效果式神 + 空白卡。机制测试可自由往里加自定义数据。"""
    return factories.base_db()


@pytest.fixture
def make_game(db):
    def _make(seed: int = 1, **kw):
        return factories.mk_game(db, seed=seed, **kw)

    return _make
@pytest.fixture
def gdb():
    """真实卡牌数据库（db/ 目录 YAML，strict 校验加载）——数据端到端测试用。"""
    from db.loader import CardDatabase
    return CardDatabase.load()


@pytest.fixture
def real_game(gdb):
    """真实数据库对局工厂：team 必传（主力式神放 0 号位）。"""
    def _make(team, seed: int = 1, **kw):
        return factories.mk_game(gdb, seed=seed, team=team, **kw)

    return _make
