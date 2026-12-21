"""项目内安全 YAML 解析；有 libyaml 时使用等价的 C 实现。"""
from __future__ import annotations

import yaml


def safe_load(stream):
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return yaml.load(stream, Loader=loader)
