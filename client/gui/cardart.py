"""本地卡图适配：引擎数据生成 BWPDIY 负载，缺插画时仍合成完整卡框。"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
import tempfile
import threading
from contextvars import ContextVar
from functools import lru_cache, wraps
from io import BytesIO
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QApplication

from client.gui import portrait
from client.gui.card_appearance import definition_appearance, entity_appearance
from client.gui.portrait import library_root
from client.gui.renderlog import (
    clear_render_log_dedup, log_cache_failure, log_render_failure)
from core.yamlio import safe_load

__all__ = ["library_root", "default_cache_dir", "card_pixmap", "field_pixmap",
           "shikigami_pixmap", "entity_pixmap", "seat_level_color", "clear_cardart_caches"]


def default_cache_dir() -> Path:
    return Path.home() / ".bwpro" / "cardart"


class CardArtPixmap(QPixmap):
    """附带无状态标框高的卡图；外扩标记不改变牌框的显示尺寸。"""

    def __init__(self, source, base_height: int):
        super().__init__(source)
        self.base_height = int(base_height)


_TYPE_NAMES = {"combat": "战斗", "spell": "法术", "form": "形态",
               "field": "幻境", "reinforce": "协战"}
_ICON_NAMES = {"力量": "ll", "生命": "sm", "护甲": "hj", "破甲": "pj",
               "能量": "nl", "耐久": "nj", "战力": "zl", "乏力": "fl", "赏金": "sj",
               "红莲": "hl", "紫岩": "zy", "青岚": "ql", "苍叶": "cy"}
_KEYWORD_RE = re.compile(r"(?<!\[)\[([^\[\]\n]+)\](?!\])")
_ICON_RE = re.compile("|".join(_ICON_NAMES))
_RENDER_LOCK = threading.RLock()  # 仅保护兼容包装的一次性安装
_FONT_LOAD_LOCK = threading.Lock()
_THREAD_FONTS = threading.local()
_RENDER_LIBRARY = ContextVar("bwpro_render_library", default=None)
_RENDER_COMPAT_READY = False
_TRANSPARENT_ART = "__BWPRO_TRANSPARENT__"
_SEAT_LEVEL_COLORS = ("yellow", "cyan", "purple", "red")


def _placeholder_color() -> str:
    from client.gui.app import THEMES
    app = QApplication.instance()
    theme = app.property("bwpro_theme") if app is not None else "light"
    return THEMES[theme if theme in THEMES else "light"]["text"]


def _grayscale_artwork(image: Image.Image) -> Image.Image:
    """仅灰白化插画，保留透明度，不改变牌框和数值组件。"""
    source = image.convert("RGBA")
    gray = ImageOps.grayscale(source)
    gray = Image.blend(gray, Image.new("L", source.size, 235), 0.35)
    result = gray.convert("RGBA")
    result.putalpha(source.getchannel("A"))
    return result


def _overlay_unyielding(image: Image.Image, root: Path) -> Image.Image:
    """将“不屈”素材按非透明紧边界覆盖到小卡中心。"""
    path = root / "assets" / "misc" / "unyielding.png"
    if not path.is_file():
        return image
    overlay = Image.open(path).convert("RGBA")
    bbox = overlay.getchannel("A").getbbox()
    if bbox:
        overlay = overlay.crop(bbox)
    scale = max(image.width / overlay.width, image.height / overlay.height)
    size = (max(1, round(overlay.width * scale)),
            max(1, round(overlay.height * scale)))
    overlay = overlay.resize(size, Image.Resampling.LANCZOS)
    result = image.convert("RGBA")
    result.alpha_composite(overlay, ((image.width - size[0]) // 2,
                                     (image.height - size[1]) // 2))
    return result


def _bottom_frame_center(pixmap) -> float:
    """底部牌框主非透明段的水平中心；忽略上方等级等角标。"""
    image = pixmap.toImage() if isinstance(pixmap, QPixmap) else pixmap
    min_width = max(2, round(image.width() * 0.20))
    for y in range(image.height() - 1, -1, -1):
        runs = []
        start = -1
        for x in range(image.width() + 1):
            opaque = x < image.width() and image.pixelColor(x, y).alpha() > 0
            if opaque and start < 0:
                start = x
            elif not opaque and start >= 0:
                runs.append((start, x))
                start = -1
        if runs:
            left, right = max(runs, key=lambda run: run[1] - run[0])
            if right - left >= min_width:
                return (left + right - 1) / 2
    return image.width() / 2


def _paint_placeholder_name(pixmap: QPixmap, name: str, color: str, *, entity: bool,
                            width_ratio: float | None = None) -> None:
    """缺卡图配置时，在透明插画内按底部牌框中线补上名称。"""
    pixmap.placeholder = True
    ratio = width_ratio if width_ratio is not None else (0.80 if entity else 0.70)
    width = pixmap.width() * ratio
    left = min(max(0.0, _bottom_frame_center(pixmap) - width / 2),
               pixmap.width() - width)
    rect = (QRectF(left, pixmap.height() * 0.12,
                   width, pixmap.height() * 0.58) if entity else
            QRectF(left, pixmap.height() * 0.18,
                   width, pixmap.height() * 0.40))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)
    font = QFont("Microsoft YaHei", max(12, round(rect.height() / 5)), QFont.Normal)
    painter.setFont(font)
    metrics = painter.fontMetrics()
    while metrics.horizontalAdvance(name) > rect.width() and font.pointSize() > 8:
        font.setPointSize(font.pointSize() - 1)
        painter.setFont(font)
        metrics = painter.fontMetrics()
    painter.setPen(QColor(color))
    painter.drawText(rect, Qt.AlignCenter | Qt.TextWordWrap, name)
    painter.end()


def _placeholder_artwork(card: dict, *, entity: bool) -> Image.Image:
    """先生成透明卡名插画，再由 BWPDIY 把牌框与组件绘制在其上层。"""
    image = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    left, top = 128, 62 if entity else 92
    width, height = 256, 296 if entity else 205
    font_path = (portrait.bwpdiy_root() / "assets" / "fonts" / "方正北魏楷书.ttf")
    font_size = max(12, round(height / 5))
    name = card["name"]
    while True:
        with _FONT_LOAD_LOCK:
            font = ImageFont.truetype(str(font_path), font_size)
        bounds = draw.textbbox((0, 0), name, font=font)
        text_width = bounds[2] - bounds[0]
        if text_width <= width or font_size <= 8:
            break
        font_size -= 1
    text_height = bounds[3] - bounds[1]
    position = (left + (width - text_width) / 2 - bounds[0],
                top + (height - text_height) / 2 - bounds[1])
    draw.text(position, name, font=font, fill=card.get("_placeholder_color", "#26221c"))
    return image


def seat_level_color(seat: int | None) -> str:
    """准备区 1-4 对应的 DIY 勾玉颜色；无座次使用默认黄色。"""
    return _SEAT_LEVEL_COLORS[seat] if isinstance(seat, int) and 0 <= seat < 4 else "yellow"


def _highlight_named_quotes(text: str, db) -> str:
    names = {definition.name for definition in db.cards.values()}
    names.update(definition.name for definition in db.shikigami.values()
                 if getattr(definition, "kind", "shikigami") != "shikigami")
    names.update(getattr(definition, "name", key)
                 for key, definition in db.invocations.items())
    names.update(definition.name.rsplit("·", 1)[-1] for definition in db.cards.values()
                 if getattr(definition, "token", False) and "·" in definition.name)

    def replace(match):
        content = match.group(1) if match.group(1) is not None else match.group(2)
        if content not in names or "[[" in content or "]]" in content:
            return match.group(0)
        opening, closing = match.group(0)[0], match.group(0)[-1]
        return f"{opening}[[{content}]]{closing}"

    for pattern in (r"「([^「」]*)」", r"『([^『』]*)』"):
        text = re.sub(pattern, replace, text)
    return text


def _description(text: str, db=None) -> str:
    text = text.replace("{", "").replace("}", "")
    text = re.sub(r"‘([^’]*)’", r"「\1」", text)
    text = re.sub(r"『([^『』]*)』",
                  lambda match: (match.group(0) if "「" in match.group(1)
                                 else f"「{match.group(1)}」"), text)
    text = _KEYWORD_RE.sub(r"[[\1]]", text)
    if db is not None:
        text = _highlight_named_quotes(text, db)
    return _ICON_RE.sub(lambda match: f"#{_ICON_NAMES[match.group(0)]}", text)


def _shikigami_name(db, sid: int | None) -> str | None:
    definition = db.shikigami.get(sid) if sid is not None else None
    return definition.name if definition is not None else None


_DISPLAY_STAT_KEYS = {"power+", "health+", "shield+", "power", "health", "durability"}


def _display_stats(display: dict[str, int] | None) -> dict[str, int]:
    if not display:
        return {}
    return {key: value for key, value in display.items()
            if key in _DISPLAY_STAT_KEYS and type(value) is int}


def _card_data(cdef, db, config: dict) -> dict:
    card_type = getattr(cdef, "card_type", None)
    if card_type is None:
        data = {"type": "式神", "power": cdef.power, "health": cdef.health,
                "faction": cdef.faction}
    else:
        data = {"type": _TYPE_NAMES[card_type]}
        primary = db.shikigami.get(cdef.shikigami)
        if primary is not None:
            data["faction"] = primary.faction
        if card_type == "reinforce":
            data["shikigami1"] = _shikigami_name(db, cdef.shikigami)
            data["shikigami2"] = _shikigami_name(db, cdef.shikigami2)
        else:
            data["shikigami"] = _shikigami_name(db, cdef.shikigami)
    description = config.get("description") or cdef.text
    data.update(name=cdef.name, description=_description(description, db))
    if getattr(cdef, "level", None) is not None:
        data["level"] = cdef.level
    if getattr(cdef, "rarity", None) is not None:
        data["rarity"] = cdef.rarity
    if card_type == "form":
        data["power"] = cdef.form_power
        data["health"] = cdef.form_health
    elif card_type == "field":
        data["durability"] = cdef.intensity
    elif card_type == "combat":
        power = shield = 0
        for step in cdef.effects.steps:
            extra = step.model_extra or {}
            if step.target is not None and step.target.kind != "self":
                continue
            if step.condition or extra.get("no_extract"):
                continue
            amount = extra.get("amount")
            if isinstance(amount, dict):
                amount = amount.get("base")
            if not isinstance(amount, int) or isinstance(amount, bool):
                continue
            if step.op == "buff_power":
                if extra.get("perm") or extra.get("scope") == "turn":
                    continue
                power += amount
            elif step.op == "gain_shield":
                shield += amount
        data["power+"] = power
        data["shield+"] = shield
    if card_type is not None and (cdef.subtype == "awaken" or "awaken" in cdef.tags):
        data["evolve"] = True
        data["power+"] = cdef.awaken_power
        data["health+"] = cdef.awaken_health
    if "artwork" in config:
        data["artwork"] = config["artwork"]
    if "frame_variant" in config:
        data["frame_variant"] = config["frame_variant"]
    faction_style = config.get("faction_style")
    if isinstance(faction_style, int) and not isinstance(faction_style, bool) \
            and faction_style in (1, 2, 3):
        data["faction_style"] = faction_style
    return data


def _asset_library(assets: Path):
    from bwpdiy.render.assets import AssetLibrary

    library = AssetLibrary(assets)
    if (not (assets / "levels/evolve_circle.png").is_file()
            and (assets / "levels/evolve.png").is_file()):
        library.level_evolve_circle = library.level_star
    return library


@lru_cache(maxsize=4)
def _renderer(root_text: str):
    root = Path(root_text)
    code_root = portrait.bwpdiy_code_root(root)
    if str(code_root) not in sys.path:
        sys.path.insert(0, str(code_root))
    from bwpdiy.render import render_card

    assets = root / "assets"
    return assets, _asset_library(assets), render_card


def _layout_fingerprint(_assets: Path) -> tuple:
    path = portrait.global_layout_path()
    try:
        stat = path.stat()
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return ()
    return stat.st_mtime_ns, stat.st_size, digest


@lru_cache(maxsize=4)
def _layouts(root_text: str, fingerprint: tuple):
    del fingerprint
    _renderer(root_text)
    return portrait.load_global_layouts()


_RESOURCE_DIRS = ("badges", "portraits", "factions", "fonts", "frames", "icons", "levels",
                  "mech", "numbers", "rarity", "signs", "stats")


def _renderer_resource_fingerprint(assets: Path) -> tuple:
    fingerprint = []
    for directory in _RESOURCE_DIRS:
        for path in sorted((assets / directory).rglob("*")):
            if not path.is_file():
                continue
            try:
                stat = path.stat()
            except OSError:
                continue
            fingerprint.append((str(path), stat.st_mtime_ns, stat.st_size))
    return tuple(fingerprint)


def _renderer_resource_digest(root_text: str, fingerprint: tuple) -> str:
    """资源身份只包含 assets 内相对路径与内容，每次读取避免陈旧缓存。"""
    root = Path(root_text)
    digest = hashlib.sha256()
    for path_text, _mtime_ns, _size in fingerprint:
        path = Path(path_text)
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _renderer_resources(assets: Path, cache_context: dict | None = None) -> str:
    if cache_context is not None and "renderer_resources" in cache_context:
        return cache_context["renderer_resources"]
    resources = _renderer_resource_digest(
        str(assets.resolve()), _renderer_resource_fingerprint(assets))
    if cache_context is not None:
        cache_context["renderer_resources"] = resources
    return resources


def _renderer_source_digest(assets: Path) -> str:
    digest = hashlib.sha256()
    source_dir = portrait.bwpdiy_code_root(assets.parent) / "bwpdiy" / "render"
    for path in sorted(source_dir.rglob("*.py")):
        digest.update(path.relative_to(source_dir).as_posix().encode("utf-8"))
        digest.update(b"\0")
        try:
            digest.update(path.read_bytes())
        except OSError:
            digest.update(b"<unreadable>")
        digest.update(b"\0")
    return digest.hexdigest()


def _renderer_resources_with_source(
        assets: Path, cache_context: dict | None, cache_key: str) -> str:
    if cache_context is not None and cache_key in cache_context:
        return cache_context[cache_key]
    resources = hashlib.sha256(
        (_renderer_resources(assets, cache_context)
         + _renderer_source_digest(assets)).encode("ascii")).hexdigest()
    if cache_context is not None:
        cache_context[cache_key] = resources
    return resources


def _card_renderer_resources(assets: Path, cache_context: dict | None = None) -> str:
    return _renderer_resources_with_source(assets, cache_context, "card_renderer_resources")


def _entity_renderer_resources(assets: Path, cache_context: dict | None = None) -> str:
    """小卡跟踪渲染资源与源码。"""
    return _renderer_resources_with_source(assets, cache_context, "entity_renderer_resources")


def _preflight_card_artwork(library, art: dict) -> None:
    with Image.open(art["path"]) as image:
        if image.width * image.height > portrait.MAX_RENDER_PIXELS:
            raise ValueError("卡图原图像素超过安全上限")
    original, rotated = library.artwork(Path(art["path"]), art.get("rotate", 0))
    cover = max(512 / original[0], 512 / original[1]) * art.get("scale", 1.0)
    pixels = max(round(rotated.width * cover), 1) * max(round(rotated.height * cover), 1)
    if pixels > portrait.MAX_RENDER_PIXELS:
        raise ValueError(f"卡图缩放后像素超过安全上限：{pixels}")


def _card_config_fingerprint(library_dir: Path) -> tuple:
    fingerprint = []
    for path in sorted(library_dir.glob("*/*/*.yaml")):
        try:
            stat = path.stat()
            contents = path.read_bytes()
        except OSError:
            continue
        fingerprint.append((str(path), stat.st_mtime_ns, stat.st_size,
                            hashlib.sha256(contents).hexdigest()))
    return tuple(fingerprint)


@lru_cache(maxsize=4)
def _card_config_index(root_text: str, fingerprint: tuple) -> tuple:
    from db.schema import check_version_date

    entries = []
    for path_text, _mtime_ns, size, _sha256 in fingerprint:
        path = Path(path_text)
        try:
            if size > portrait.MAX_YAML_BYTES:
                continue
            contents = path.read_bytes()
            config = safe_load(contents)
            if not isinstance(config, dict):
                continue
            check_version_date(config.get("version_date"))
            entries.append((config, path, hashlib.sha256(contents).hexdigest()))
        except (OSError, yaml.YAMLError, TypeError, ValueError) as error:
            log_render_failure("card-config", path.stem, root_text, error, path)
            continue
    return tuple(entries)


def _card_config_snapshot(library_dir: Path, cdef, fingerprint: tuple | None = None):
    if fingerprint is None:
        fingerprint = _card_config_fingerprint(library_dir)
    entries = _card_config_index(str(library_dir), fingerprint)
    candidates = []
    for config, path, config_sha256 in entries:
        if str(config.get("id", "")) != str(cdef.id) or config.get("name") != cdef.name:
            continue
        if cdef.version is not None and str(config["version_date"]) == str(cdef.version):
            return config, path, config_sha256
        candidates.append((config, path, config_sha256))
    if not candidates:
        return None, None, None
    # 卡图/牌框跨平衡性版本共用；无精确版本时回退最近旧配置，文本仍由当前 cdef 提供。
    if cdef.version is not None:
        older = [entry for entry in candidates
                 if int(entry[0]["version_date"]) <= int(cdef.version)]
        candidates = older or candidates
    return max(candidates, key=lambda entry: int(entry[0]["version_date"]))


def _scale_layout_compat(scale_layout, layout: dict, factor: float) -> dict:
    scaled = scale_layout(layout, factor)
    for element in scaled.get("elements", {}).values():
        if "stroke_width" in element:
            element["stroke_width"] = max(1, round(element["stroke_width"]))
        for key in ("_sign_gap", "_digit_gap"):
            if key in element:
                element[key] = round(element[key])
    return scaled


def _element_compat(element: dict) -> dict:
    element = dict(element)
    if "stroke_width" in element:
        element["stroke_width"] = max(1, round(element["stroke_width"]))
    for key in ("_sign_gap", "_digit_gap"):
        if key in element:
            element[key] = round(element[key])
    return element


def _context_library(original, assets_dir: Path):
    library = _RENDER_LIBRARY.get()
    return library if library is not None else original(assets_dir)


def _transparent_artwork(card: dict) -> bool:
    images = card.get("artwork", {}).get("images") or []
    return bool(images) and images[0].get("path") == _TRANSPARENT_ART


def _load_card_artwork_compat(original, card: dict, library):
    if _transparent_artwork(card):
        return (512, 512), _placeholder_artwork(card, entity=False)
    return original(card, library)


def _load_entity_artwork_compat(original, card: dict, library):
    if _transparent_artwork(card):
        original_size, image = (512, 512), _placeholder_artwork(card, entity=True)
    else:
        original_size, image = original(card, library)
    if card.get("_defeated"):
        image = _grayscale_artwork(image)
    return original_size, image


def _build_art_clip_contour_fast(frame, erode):
    from bwpdiy.render import pipeline

    mask = frame.getchannel("A").point(
        lambda value: 255 if value < pipeline.FRAME_CONTOUR_ALPHA else 0)
    width, height = mask.size
    values = bytearray(mask.tobytes())
    seeds = ([(x, 0) for x in range(width)]
             + [(x, height - 1) for x in range(width)]
             + [(0, y) for y in range(height)]
             + [(width - 1, y) for y in range(height)])
    total = width * height
    for x, y in seeds:
        start = y * width + x
        if values[start] != 255:
            continue
        values[start] = 128
        stack = [start]
        while stack:
            index = stack.pop()
            x = index % width
            neighbors = []
            if index >= width:
                neighbors.append(index - width)
            if index + width < total:
                neighbors.append(index + width)
            if x:
                neighbors.append(index - 1)
            if x + 1 < width:
                neighbors.append(index + 1)
            for neighbor in neighbors:
                if values[neighbor] == 255:
                    values[neighbor] = 128
                    stack.append(neighbor)
    filled = Image.frombytes("L", mask.size, bytes(values))
    shape = filled.point(lambda value: 0 if value == 128 else 255)
    if erode > 0:
        shape = shape.filter(ImageFilter.MinFilter(2 * erode + 1))
    return shape


def _install_render_compat() -> None:
    """安装一次线程本地分派，避免合成期间互换 BWPDIY 模块函数。"""
    global _RENDER_COMPAT_READY
    if _RENDER_COMPAT_READY:
        return
    with _RENDER_LOCK:
        if _RENDER_COMPAT_READY:
            return
        from bwpdiy.render import assets, entity, pipeline

        original_pipeline_get_library = pipeline.get_library
        original_entity_get_library = entity.get_library
        original_pipeline_load = pipeline.load_card_artwork
        original_entity_load = entity.load_card_artwork
        original_scale_layout = pipeline.scale_layout
        original_render_element = pipeline.render_element

        def load_font_locked(path, size):
            cache = getattr(_THREAD_FONTS, "cache", None)
            if cache is None:
                cache = _THREAD_FONTS.cache = {}
            key = (path, size)
            if key not in cache:
                with _FONT_LOAD_LOCK:
                    cache[key] = assets.ImageFont.truetype(path, size)
            return cache[key]

        assets._load_font = load_font_locked
        pipeline.get_library = lambda assets_dir: _context_library(
            original_pipeline_get_library, assets_dir)
        entity.get_library = lambda assets_dir: _context_library(
            original_entity_get_library, assets_dir)
        pipeline.load_card_artwork = lambda card, library: _load_card_artwork_compat(
            original_pipeline_load, card, library)
        entity.load_card_artwork = lambda card, library: _load_entity_artwork_compat(
            original_entity_load, card, library)
        pipeline.scale_layout = lambda layout, factor: _scale_layout_compat(
            original_scale_layout, layout, factor)
        pipeline.render_element = (
            lambda canvas, library, name, element, card, ctx=None, **kwargs:
            original_render_element(
                canvas, library, name, _element_compat(element), card, ctx, **kwargs))
        pipeline._build_art_clip_contour = _build_art_clip_contour_fast
        _RENDER_COMPAT_READY = True


def _render_card_pixmap(payload_json: str, layout_json: str, root_text: str,
                        height: int | None = None, *,
                        cache_path: Path | None = None) -> QImage | None:
    payload = {}
    try:
        payload = json.loads(payload_json)
        layout = json.loads(layout_json)
        assets, _shared_library, render = _renderer(root_text)
        _install_render_compat()
        library = _asset_library(assets)
        art = payload["artwork"]["images"][0]
        transparent = art["path"] == _TRANSPARENT_ART
        token = _RENDER_LIBRARY.set(library)
        try:
            if not transparent:
                _preflight_card_artwork(library, art)
            options = {} if height is None else {"height": height}
            image = render(payload, assets, layout=layout, **options)
        finally:
            _RENDER_LIBRARY.reset(token)
        cache_error = None
        if cache_path is not None:
            try:
                output = _write_pil_png_atomic(image, cache_path)
                if transparent:
                    output.placeholder = True
                return output
            except Exception as error:
                cache_error = error
        buffer = BytesIO()
        image.save(buffer, "PNG")
        output = QImage()
        if not output.loadFromData(buffer.getvalue(), "PNG"):
            raise ValueError("卡面 PNG 解码失败")
        if transparent:
            output.placeholder = True
        if cache_error is not None:
            output.cache_error = cache_error
        return output
    except Exception as error:
        log_render_failure("card", payload.get("name") or "unknown", root_text, error)
        return None


def _render_entity_pixmap(payload_json: str, state_json: str, layout_json: str,
                          root_text: str, height: int | None = None, *,
                          cache_path: Path | None = None) -> QImage | None:
    payload = {}
    try:
        payload = json.loads(payload_json)
        state = json.loads(state_json)
        layout = json.loads(layout_json)
        assets, _shared_library, _render = _renderer(root_text)
        from bwpdiy.render import entity
        _install_render_compat()
        library = _asset_library(assets)
        art = payload["artwork"]["images"][0]
        transparent = art["path"] == _TRANSPARENT_ART
        token = _RENDER_LIBRARY.set(library)
        try:
            if not transparent:
                _preflight_card_artwork(library, art)
                # 普通卡面允许缩放后留白；对局小卡必须覆盖整个内窗。
                original, rotated = library.artwork(Path(art["path"]), art.get("rotate", 0))
                window = layout.get("art_window", entity._DEFAULT_LAYOUT["art_window"])
                window_width, window_height = window["width"], window["height"]
                ratio = window_width / 512
                offset_x = art.get("offset_x", 0) * ratio
                if hasattr(entity, "ENTITY_ART_Y_BIAS"):
                    offset_y = (art.get("offset_y", 0) * ratio + window["offset_y"]
                                + window_height * entity.ENTITY_ART_Y_BIAS)
                else:
                    elements = {} if state["level"] == 0 else (layout.get("elements") or {})
                    badge_heights = [
                        elem["icon_size"] for field in ("power", "health")
                        if (elem := elements.get(field)) is not None
                        and elem.get("enabled", True)
                    ]
                    badge_bias = (sum(badge_heights) / (2 * len(badge_heights))
                                  if badge_heights else 0)
                    offset_y = (art.get("offset_y", 0) * ratio + window["offset_y"]
                                - badge_bias)
                if window["frame_center"]:
                    frame = entity._normalize_frame(library.frame(
                        entity.TYPE_FRAME_CODE[payload["type"]],
                        payload.get("frame_variant", "norm")))
                    _, frame_cy = entity.frame_art_window_center(frame)
                    offset_y += (256 - frame_cy) * ratio
                cover = max(window_width / original[0], window_height / original[1])
                base_width, base_height = rotated.width * cover, rotated.height * cover
                required = max(
                    1.0,
                    (window_width + 2 * abs(offset_x)) / base_width,
                    (window_height + 2 * abs(offset_y)) / base_height,
                )
                state["art_scale"] = max(state["art_scale"], required)
            options = {} if height is None else {"height": height}
            image = entity.render_entity(payload, state, assets, layout=layout, **options)
        finally:
            _RENDER_LIBRARY.reset(token)
        if payload.get("_unyielding"):
            image = _overlay_unyielding(image, Path(root_text))
        cache_error = None
        if cache_path is not None:
            try:
                output = _write_pil_png_atomic(image, cache_path)
                if transparent:
                    output.placeholder = True
                return output
            except Exception as error:
                cache_error = error
        buffer = BytesIO()
        image.save(buffer, "PNG")
        output = QImage()
        if not output.loadFromData(buffer.getvalue(), "PNG"):
            raise ValueError("式神小卡 PNG 解码失败")
        if transparent:
            output.placeholder = True
        if cache_error is not None:
            output.cache_error = cache_error
        return output
    except Exception as error:
        log_render_failure("entity", payload.get("name") or "unknown", root_text, error)
        return None


def _render_field_pixmap(art_json: str, layout_json: str, root_text: str,
                         durability: int, height: int | None = None, *,
                         with_frame: bool = True, with_icon: bool = True,
                         with_number: bool = True, glow: bool = True) -> QImage | None:
    try:
        art = json.loads(art_json)
        layout = json.loads(layout_json)
        assets, _shared_library, _render = _renderer(root_text)
        from bwpdiy.render import portrait as portrait_render
        _install_render_compat()
        library = _asset_library(assets)
        elements = layout["elements"]
        # BWPro 对局队列：横向沿用全局布局，耐久垂直中心与幻境中心对齐。
        elements["durability"]["pos"][1] = 91
        if art is not None:
            portrait._preflight_artwork(library, elements["duo_frame"], art)
        token = _RENDER_LIBRARY.set(library)
        try:
            options = {} if height is None else {"height": height}
            image = portrait_render.render_field_portrait(
                library, elements["duo_frame"], art, durability,
                elements["durability"], with_frame=with_frame,
                with_icon=with_icon, with_number=with_number, glow=glow, **options)
        finally:
            _RENDER_LIBRARY.reset(token)
        buffer = BytesIO()
        image.save(buffer, "PNG")
        output = QImage()
        if not output.loadFromData(buffer.getvalue(), "PNG"):
            raise ValueError("幻境小图 PNG 解码失败")
        return output
    except Exception as error:
        log_render_failure("field", "unknown", root_text, error)
        return None


def _card_cache_key(payload_json: str, layout_json: str, config_sha256: str,
                    art_path: str, renderer_resources: str,
                    root_text: str, cache_context: dict | None = None,
                    height: int | None = None) -> str:
    del root_text
    if art_path == _TRANSPARENT_ART:
        # 占位绘制算法变更时提升版本，避免继续读取旧的覆盖式/底衬缓存。
        image_sha256 = "placeholder-name-art-v1"
    else:
        key = ("art_sha256", art_path)
        if cache_context is not None and key in cache_context:
            image_sha256 = cache_context[key]
        else:
            image_sha256 = hashlib.sha256(Path(art_path).read_bytes()).hexdigest()
            if cache_context is not None:
                cache_context[key] = image_sha256
    payload = json.loads(payload_json)
    payload.pop("_base_dir", None)
    for image in payload.get("artwork", {}).get("images", []):
        image.pop("path", None)
    key_data = {
        "payload": payload,
        "layout": layout_json,
        "config_sha256": config_sha256,
        "image_sha256": image_sha256,
        "renderer_resources": renderer_resources,
        "height": height,
    }
    normalized = json.dumps(key_data, ensure_ascii=False, sort_keys=True,
                            separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _card_cache_path(cache_dir: Path, kind: str, cdef, payload: dict,
                     height: int | None, cache_key: str) -> Path:
    """语义前缀便于识别；内容指纹避免配置或渲染器更新后误读旧图。"""
    frame = payload.get("frame_variant", "norm")
    if frame not in {"norm", "blue", "black", "red"}:
        frame = "custom"
    size = "native" if height is None else height
    identity = f"{cdef.id}" if kind == "entity" else f"{cdef.id}@{cdef.version or 0}"
    stem = f"{kind}-{identity}-{frame}-h{size}-{cache_key}"
    return cache_dir / f"{stem}.png"


def _write_pil_png_atomic(image: Image.Image, path: Path) -> QImage:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temp_name = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.stem}.", suffix=".tmp")
    os.close(descriptor)
    temp_path = Path(temp_name)
    try:
        image.save(str(temp_path), "PNG")
        verified = QImage(str(temp_path))
        if verified.isNull():
            raise ValueError("卡面临时 PNG 校验失败")
        os.replace(temp_path, path)
        family, separator, digest = path.stem.rpartition("-")
        if separator and len(digest) == 64:
            for old_path in path.parent.glob(f"{family}-*.png"):
                if old_path != path:
                    try:
                        old_path.unlink()
                    except OSError:
                        pass
        return verified
    finally:
        temp_path.unlink(missing_ok=True)


class _PixmapRenderFailed(Exception):
    pass


def _cache_successful_pixmap(function):
    @lru_cache(maxsize=256)
    @wraps(function)
    def cached(*args, **kwargs):
        pixmap = function(*args, **kwargs)
        if pixmap is None or pixmap.isNull():
            raise _PixmapRenderFailed
        return pixmap

    @wraps(function)
    def wrapper(*args, **kwargs):
        try:
            return cached(*args, **kwargs)
        except _PixmapRenderFailed:
            return None

    wrapper.cache_clear = cached.cache_clear
    return wrapper


@_cache_successful_pixmap
def _cached_card_pixmap(cache_path_text: str, payload_json: str,
                        layout_json: str, root_text: str,
                        height: int | None = None, *, entity="unknown",
                        config_path=None,
                        native_cache_path: Path | None = None) -> QImage | None:
    cache_path = Path(cache_path_text)
    try:
        cached = QImage(str(cache_path))
        if not cached.isNull():
            return cached
    except Exception as error:
        log_cache_failure("read", "card-cache", entity, root_text, error, config_path)
    if native_cache_path is not None:
        # native 图已由后台预热或先前显示生成时，仅做廉价缩放，避免位移期间重绘。
        native = _cached_card_pixmap(
            str(native_cache_path), payload_json, layout_json, root_text,
            entity=entity, config_path=config_path)
        if native is not None and not native.isNull() and native.height():
            scaled = native.scaled(
                max(1, round(native.width() * height / native.height())), height,
                Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            scaled.placeholder = getattr(native, "placeholder", False)
            return scaled
    image = _render_card_pixmap(
        payload_json, layout_json, root_text, height, cache_path=cache_path)
    cache_error = getattr(image, "cache_error", None)
    if cache_error is not None:
        log_cache_failure("write", "card-cache", entity, root_text, cache_error, config_path)
    return image


@_cache_successful_pixmap
def _cached_runtime_card_pixmap(cache_key: str, payload_json: str,
                                layout_json: str, root_text: str,
                                height: int | None = None) -> QImage | None:
    """运行时变体仅驻留有界内存，避免每种实时数值都永久写盘。"""
    del cache_key  # 仅作为 LRU 的身份键，不映射磁盘文件
    return _render_card_pixmap(payload_json, layout_json, root_text, height)


@_cache_successful_pixmap
def _cached_entity_pixmap(cache_key: str, payload_json: str, state_json: str,
                          layout_json: str, root_text: str,
                          height: int | None = None) -> QImage | None:
    del cache_key
    return _render_entity_pixmap(payload_json, state_json, layout_json, root_text, height)


@_cache_successful_pixmap
def _cached_field_pixmap(cache_key: str, art_json: str, layout_json: str,
                         root_text: str, durability: int,
                         height: int | None = None, *, with_frame: bool = True,
                         with_icon: bool = True, with_number: bool = True,
                         glow: bool = True) -> QImage | None:
    del cache_key
    return _render_field_pixmap(
        art_json, layout_json, root_text, durability, height, with_frame=with_frame,
        with_icon=with_icon, with_number=with_number, glow=glow)


@_cache_successful_pixmap
def _cached_static_entity_pixmap(cache_path_text: str, payload_json: str, state_json: str,
                                 layout_json: str, root_text: str,
                                 height: int | None = None, *, entity="unknown",
                                 config_path=None) -> QImage | None:
    """基础小卡可跨进程复用；运行时小卡仍只使用内存缓存。"""
    cache_path = Path(cache_path_text)
    try:
        cached = QImage(str(cache_path))
        if not cached.isNull():
            return cached
    except Exception as error:
        log_cache_failure("read", "entity-cache", entity, root_text, error, config_path)
    image = _render_entity_pixmap(
        payload_json, state_json, layout_json, root_text, height, cache_path=cache_path)
    cache_error = getattr(image, "cache_error", None)
    if cache_error is not None:
        log_cache_failure("write", "entity-cache", entity, root_text, cache_error, config_path)
    return image


def _validate_layout(layout: dict) -> None:
    elements = layout.get("elements", {})
    if not isinstance(elements, dict) or len(elements) > 64:
        raise ValueError("layout 元素数量超出安全范围")
    if any(not isinstance(element, dict) for element in elements.values()):
        raise ValueError("layout 元素必须为映射")

    def visit(value, key=None):
        if isinstance(value, dict):
            for child_key, child in value.items():
                visit(child, child_key)
            return
        if key == "font_range":
            if not isinstance(value, list) or len(value) != 2:
                raise ValueError("font_range 必须为两个数值")
            maximum, minimum = value
            if any(isinstance(item, bool) or not isinstance(item, (int, float))
                   or not math.isfinite(item) for item in value):
                raise ValueError("font_range 必须为有限数值")
            if not 1 <= minimum <= maximum <= 256:
                raise ValueError("font_range 必须为有序的 1..256")
            return
        if isinstance(value, list):
            for child in value:
                visit(child, key)
            return
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return
        if not math.isfinite(value) or abs(value) > 4096:
            raise ValueError("layout 数值超出安全范围")
        if key is not None and (key == "size" or key.endswith("_size")
                                or key in ("width", "height")) and not 0 < value <= 512:
            raise ValueError("layout 元素尺寸超出 512 画布预算")
        if key == "font_size" and not 1 <= value <= 256:
            raise ValueError("font_size 必须为 1..256")
        if key == "icon_scale" and not 0.01 <= value <= 16:
            raise ValueError("icon_scale 必须为 0.01..16")

    visit(layout)


def _transparent_art() -> dict:
    """内存占位标记：加载时生成透明卡名插画，作为 BWPDIY 的最底层输入。"""
    return {"path": _TRANSPARENT_ART, "offset_x": 0, "offset_y": 0,
            "scale": 1.0, "rotate": 0}


_image_pixmap_cache = {}


def _image_to_pixmap(image: QImage) -> QPixmap:
    key = image.cacheKey()
    if key not in _image_pixmap_cache:
        if len(_image_pixmap_cache) >= 256:
            _image_pixmap_cache.pop(next(iter(_image_pixmap_cache)))
        pixmap = QPixmap.fromImage(image)
        for attr in ("base_height", "placeholder"):
            if hasattr(image, attr):
                setattr(pixmap, attr, getattr(image, attr))
        _image_pixmap_cache[key] = pixmap
    return _image_pixmap_cache[key]


def _as_pixmap(image):
    """仅在 GUI 调用边界转换，并复用同一 QImage 对应的 QPixmap。"""
    if image is None or isinstance(image, QPixmap):
        return image
    return _image_to_pixmap(image)


def _card_pixmap_impl(cdef, db, library_dir: Path, cache_dir: Path,
                      display: dict[str, int] | None,
                      payload_overrides: dict | None = None,
                      drop_keys: tuple[str, ...] = (),
                      cache_context: dict | None = None,
                      height: int | None = None,
                      description_suffix: str | None = None,
                      image_only: bool = False,
                      appearance_source: int | None = None) -> QPixmap | QImage | None:
    path = None
    try:
        if cache_context is None:
            fingerprint = _card_config_fingerprint(library_dir)
        elif "config_fingerprint" not in cache_context:
            cache_context["config_fingerprint"] = _card_config_fingerprint(library_dir)
        fingerprint = (cache_context["config_fingerprint"] if cache_context is not None
                       else fingerprint)
        config, path, config_sha256 = _card_config_snapshot(
            library_dir, cdef, fingerprint)
        config = config or {}
        art, faction_style = (portrait._artwork_from_config(config, path, cdef.name)
                              if config else (None, None))
        fallback_art = art is None
        art = art or _transparent_art()
        selected = {"artwork": {"images": [art]}}
        if config:
            selected["frame_variant"] = config.get("frame_variant", "norm")
            if cdef.version is None or str(config["version_date"]) == str(cdef.version):
                selected["description"] = config.get("description")
        appearance_def = cdef
        if appearance_source is not None:
            appearance_def = (db.cards.get(appearance_source)
                              or db.shikigami.get(appearance_source) or cdef)
        preference = definition_appearance(appearance_def)
        if appearance_source is not None or preference["frame_variant"] != "norm":
            selected["frame_variant"] = preference["frame_variant"]
        if faction_style is not None:
            selected["faction_style"] = faction_style
        payload = _card_data(cdef, db, selected)
        if fallback_art:
            payload["_placeholder_color"] = _placeholder_color()
        if payload_overrides:
            payload.update(payload_overrides)
        if description_suffix:
            payload["description"] = str(payload.get("description", "")) + description_suffix
        for key in drop_keys:
            payload.pop(key, None)
        display_stats = _display_stats(display)
        original_stats = {key: payload.get(key) for key in display_stats}
        payload.update(display_stats)
        for key, original in original_stats.items():
            current = payload.get(key)
            if type(original) is int and type(current) is int and current != original:
                payload[f"{key}_color"] = "red" if current < original else "green"
        payload["_base_dir"] = (str(cache_dir) if fallback_art or not path
                                else str(path.parent.parent / "images"))
        root_text = str(portrait.bwpdiy_root().resolve())
        assets, _library, _render = _renderer(root_text)
        from bwpdiy.render.layout import get_type_layout, merge_card_layout

        base_layout = get_type_layout(
            _layouts(root_text, _layout_fingerprint(assets)),
            payload["type"], payload.get("frame_variant", "norm"))
        layout = merge_card_layout(base_layout, config.get("layout"))
        _validate_layout(layout)
        resources = _card_renderer_resources(assets, cache_context)
        payload_json = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                                  separators=(",", ":"), allow_nan=False)
        layout_json = json.dumps(layout, ensure_ascii=False, sort_keys=True,
                                 separators=(",", ":"), allow_nan=False)
        cache_key = _card_cache_key(
            payload_json, layout_json, config_sha256 or "fallback", art["path"],
            resources, root_text, cache_context, height)
        size_args = () if height is None else (height,)
        display_changed = any(payload.get(key) != original
                              for key, original in original_stats.items())
        if display_changed or description_suffix:
            image = _cached_runtime_card_pixmap(
                cache_key, payload_json, layout_json, root_text, *size_args)
        else:
            cache_path = _card_cache_path(
                cache_dir, "card", cdef, payload, height, cache_key)
            native_cache_path = None
            if height is not None:
                native_key = _card_cache_key(
                    payload_json, layout_json, config_sha256 or "fallback", art["path"],
                    resources, root_text, cache_context)
                native_cache_path = _card_cache_path(
                    cache_dir, "card", cdef, payload, None, native_key)
            image = _cached_card_pixmap(
                str(cache_path), payload_json, layout_json, root_text, *size_args,
                entity=cdef.id, config_path=path, native_cache_path=native_cache_path)
        return image if image_only else _as_pixmap(image)
    except Exception as error:
        log_render_failure("card", cdef.id, portrait.bwpdiy_root(), error, path)
        pixmap_height = 504 if height is None else height
        pixmap_width = 360 if height is None else round(pixmap_height * 5 / 7)
        surface = QImage(pixmap_width, pixmap_height) if image_only else QPixmap(
            pixmap_width, pixmap_height)
        surface.fill(Qt.transparent)
        _paint_placeholder_name(surface, cdef.name, _placeholder_color(), entity=False)
        return surface


def card_pixmap(cdef, db, *, library_dir: Path | None = None,
                cache_dir: Path | None = None,
                display: dict[str, int] | None = None,
                level_color: str | None = None, burst: int | None = None,
                status: str | None = None, cache_context: dict | None = None,
                height: int | None = None, frame_variant: str | None = None,
                description_suffix: str | None = None,
                description_override: str | None = None,
                image_only: bool = False,
                appearance_source: int | None = None) -> QPixmap | QImage | None:
    """按无状态标框高合成；静态卡面使用磁盘缓存，后台任务可取 QImage。"""
    # BWPDIY 的原生卡图高度即 512，显式请求该尺寸时复用同一份缓存。
    target_height = None if height == 512 else height
    overrides = {"level_color": level_color} if level_color is not None else {}
    if description_override is not None:
        overrides["description"] = _description(description_override, db)
    if burst is not None:
        overrides["burst"] = burst
    if status is not None:
        overrides["status"] = status
    if frame_variant is not None:
        overrides["frame_variant"] = frame_variant
    if status is not None and target_height is not None:
        common = (cdef, db, library_dir or library_root(),
                  cache_dir if cache_dir is not None else default_cache_dir(), display)
        plain_overrides = {key: value for key, value in overrides.items() if key != "status"}
        plain = _card_pixmap_impl(
            *common, plain_overrides, cache_context=cache_context, height=None,
            description_suffix=description_suffix, appearance_source=appearance_source)
        marked = _card_pixmap_impl(
            *common, overrides, cache_context=cache_context, height=None,
            description_suffix=description_suffix, image_only=image_only,
            appearance_source=appearance_source)
        if marked is None or marked.isNull():
            return marked
        base_height = plain.height() if plain is not None and not plain.isNull() else 512
        placeholder = getattr(marked, "placeholder", False)
        scale = target_height / base_height
        marked = marked.scaled(
            max(1, round(marked.width() * scale)),
            max(1, round(marked.height() * scale)),
            Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        marked.placeholder = placeholder
        if image_only:
            return marked
        result = CardArtPixmap(marked, target_height)
        result.placeholder = placeholder
        return result
    return _card_pixmap_impl(
        cdef, db, library_dir or library_root(),
        cache_dir if cache_dir is not None else default_cache_dir(), display, overrides,
        cache_context=cache_context, height=target_height, description_suffix=description_suffix,
        image_only=image_only, appearance_source=appearance_source)


def field_pixmap(field, db, *, library_dir: Path | None = None,
                 cache_dir: Path | None = None,
                 cache_context: dict | None = None, height: int | None = None,
                 image_only: bool = False, with_icon: bool = True,
                 with_number: bool = True, glow: bool = True) -> QPixmap | QImage | None:
    """以 FieldState 当前耐久/层数合成小图；组件开关仅影响临时绘制。"""
    del cache_dir
    path = None
    try:
        cdef = db.cards[field.card.id]
        library_dir = library_dir or library_root()
        if cache_context is None:
            fingerprint = _card_config_fingerprint(library_dir)
        elif "config_fingerprint" not in cache_context:
            cache_context["config_fingerprint"] = _card_config_fingerprint(library_dir)
            fingerprint = cache_context["config_fingerprint"]
        else:
            fingerprint = cache_context["config_fingerprint"]
        config, path, config_sha256 = _card_config_snapshot(
            library_dir, cdef, fingerprint)
        config = config or {}
        art, _faction_style = (portrait._artwork_from_config(
            config, path, cdef.name, use_portrait=True) if config else (None, None))
        portrait_config = config.get("portrait")
        portrait_config = portrait_config if isinstance(portrait_config, dict) else {}
        if art is not None and "scale" not in portrait_config:
            art["scale"] = 2.0
        with_frame = portrait_config.get("frame", True) is not False
        appearance_def = cdef
        if field.card.appearance_source is not None:
            appearance_def = (db.cards.get(field.card.appearance_source)
                              or db.shikigami.get(field.card.appearance_source) or cdef)
        appearance = definition_appearance(appearance_def)
        cache_art = art or _transparent_art()
        payload = {
            "id": cdef.id,
            "appearance": appearance,
            "artwork": {"images": [cache_art]},
            "durability": field.intensity,
            "with_frame": with_frame,
            "with_icon": with_icon,
            "with_number": with_number,
            "glow": glow,
        }
        root_text = str(portrait.bwpdiy_root().resolve())
        assets, _library, _render = _renderer(root_text)
        layout = _layouts(root_text, _layout_fingerprint(assets))["幻境小图"]
        _validate_layout(layout)
        resources = _entity_renderer_resources(assets, cache_context)
        payload_json = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                                  separators=(",", ":"), allow_nan=False)
        layout_json = json.dumps(layout, ensure_ascii=False, sort_keys=True,
                                 separators=(",", ":"), allow_nan=False)
        art_json = json.dumps(art, ensure_ascii=False, sort_keys=True,
                              separators=(",", ":"), allow_nan=False)
        cache_key = _card_cache_key(
            payload_json, layout_json, config_sha256 or "fallback", cache_art["path"],
            resources, root_text, cache_context, height)
        size_args = () if height is None else (height,)
        image = _cached_field_pixmap(
            cache_key, art_json, layout_json, root_text, field.intensity, *size_args,
            with_frame=with_frame, with_icon=with_icon,
            with_number=with_number, glow=glow)
        return image if image_only else _as_pixmap(image)
    except Exception as error:
        log_render_failure("field", field.card.id, portrait.bwpdiy_root(), error, path)
        return None


def entity_pixmap(shiki, db, *, seat: int | None = None, form=None,
                  library_dir: Path | None = None, cache_dir: Path | None = None,
                  cache_context: dict | None = None, height: int | None = None,
                  disk_cache: bool = False, show_defeated_countdown: bool = True,
                  snapshot: dict | None = None,
                  image_only: bool = False,
                  appearance_source: int | None = None) -> QPixmap | QImage | None:
    """以 BWPDIY render_entity 绘制对局小卡；snapshot 固定动画时点的数值。"""
    snapshot = dict(snapshot or {})
    for key in ("power", "health"):
        value = snapshot.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            snapshot[key] = max(0, value)
    path = None
    try:
        awakened = shiki.awakened is not None
        source = form or (db.cards[shiki.awakened] if awakened else db.shikigami[shiki.id])
        library_dir = library_dir or library_root()
        cache_dir = cache_dir if cache_dir is not None else default_cache_dir()
        if form is None and not awakened:
            fingerprint = None
            if cache_context is not None:
                if "portrait_config_fingerprint" not in cache_context:
                    cache_context["portrait_config_fingerprint"] = \
                        portrait._config_fingerprint(library_dir)
                fingerprint = cache_context["portrait_config_fingerprint"]
            # 主式神配置在 shikigami/；召唤物、变形物等实体配置与卡牌同在 cards/。
            config_kind = "shikigami" if source.kind == "shikigami" else "cards"
            config, path = portrait._project_config(
                library_dir, config_kind, source.id, source.name, source.version,
                fingerprint=fingerprint)
            config_sha256 = (hashlib.sha256(path.read_bytes()).hexdigest()
                             if config is not None else None)
        else:
            config, path, config_sha256 = _card_config_snapshot(library_dir, source)
        config = config or {}
        art, faction_style = (portrait._artwork_from_config(config, path, source.name)
                              if config else (None, None))
        fallback_art = art is None
        art = art or _transparent_art()
        selected = {"artwork": {"images": [art]}}
        if config:
            selected["frame_variant"] = config.get("frame_variant", "norm")
        if appearance_source is not None:
            appearance_def = (db.cards.get(appearance_source)
                              or db.shikigami.get(appearance_source) or source)
            preference = definition_appearance(appearance_def)
        else:
            preference = entity_appearance(shiki, db)
        if appearance_source is not None or preference["frame_variant"] != "norm":
            selected["frame_variant"] = preference["frame_variant"]
        if faction_style is not None:
            selected["faction_style"] = faction_style
        payload = _card_data(source, db, selected)
        if fallback_art:
            payload["_placeholder_color"] = "#f3efe8"
        payload["type"] = "形态" if form is not None else "式神"
        payload["evolve"] = awakened
        payload["_base_dir"] = (str(cache_dir) if fallback_art or not path
                                else str(path.parent.parent / "images"))
        defeated = bool(snapshot.get("defeated", getattr(shiki, "defeated", False))
                        if snapshot else getattr(shiki, "defeated", False))
        payload["_defeated"] = defeated
        definition = db.shikigami[shiki.id]
        base_power = (form.form_power if form is not None and form.form_power is not None
                      else definition.power) + getattr(shiki, "perm_power", 0)
        base_health = (form.form_health if form is not None and form.form_health is not None
                       else definition.health) + getattr(shiki, "perm_health", 0)
        if snapshot:
            base_power = snapshot.get("base_power", base_power)
            base_health = snapshot.get("base_health", base_health)
        if snapshot:
            power = snapshot["power"]
            health = snapshot["health"]
        elif defeated:
            power = max(0, base_power)
            health = max(0, base_health)
        else:
            power = (shiki.eff_power if shiki.ext.get("power_zero")
                     else shiki.eff_power - shiki.combat_power)
            health = shiki.health
        power = max(0, power)  # 负力量保留在运行时账本中，小卡渲染最低显示 0
        power_color = "red" if power < base_power else "green" if power > base_power else None
        current_max_health = snapshot["max_health"] if snapshot else (
            health if defeated else getattr(shiki, "max_health", health))
        health_color = ("red" if health < current_max_health else
                        None if current_max_health <= base_health else "green")
        energy = int(snapshot.get("energy", getattr(shiki, "energy", 0))
                     if snapshot else getattr(shiki, "energy", 0))
        has_energy = "charge" in definition.keywords or any(
            "charge" in getattr(shiki, field, [])
            for field in ("keywords", "one_shot_keywords", "perm_keywords"))
        countdown = (snapshot.get("countdown", getattr(shiki, "countdown", None))
                     if snapshot else getattr(shiki, "countdown", None))
        # 能量与普通倒计时可共存；气绝时仅隐藏普通倒计时。
        state_energy = energy if has_energy else None
        state_countdown = countdown if not defeated else None
        revive = int(snapshot.get("revive_countdown", 0) if snapshot
                     else getattr(shiki, "revive_countdown", 0))
        revive_pending = bool(snapshot and snapshot.get("revive_pending", False))
        no_revive = any(
            "no_revive" in getattr(shiki, field, ())
            for field in ("keywords", "one_shot_keywords", "perm_keywords"))
        revive_display = ("infinity" if no_revive else
                          revive if revive > 0 else
                          0 if revive_pending else "infinity")
        state = {
            "level": shiki.level,
            "level_color": seat_level_color(seat),
            "frame_variant": payload.get("frame_variant", "norm"),
            "power": power,
            "health": health,
            "combat_power": snapshot["combat_power"] if snapshot else (
                0 if defeated else shiki.combat_power),
            "shield": snapshot["shield"] if snapshot else shiki.shield,
            "energy": state_energy,
            "countdown": state_countdown,
            "defeated_countdown": (revive_display
                                   if defeated and show_defeated_countdown else None),
            "power_color": power_color,
            "health_color": health_color,
            "combat_power_color": None,
            "shield_color": None,
            "art_scale": art.get("scale", 1.0),
        }
        payload["_unyielding"] = any(
            "unyielding" in getattr(shiki, field, ())
            for field in ("keywords", "one_shot_keywords", "perm_keywords"))
        payload["_entity_state"] = state
        root_text = str(portrait.bwpdiy_root().resolve())
        assets, _library, _render = _renderer(root_text)

        layout = _layouts(root_text, _layout_fingerprint(assets))["对局式神"]
        resources = _entity_renderer_resources(assets, cache_context)
        payload_json = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                                  separators=(",", ":"), allow_nan=False)
        state_json = json.dumps(state, ensure_ascii=False, sort_keys=True,
                                separators=(",", ":"), allow_nan=False)
        layout_json = json.dumps(layout, ensure_ascii=False, sort_keys=True,
                                 separators=(",", ":"), allow_nan=False)
        cache_key = _card_cache_key(
            payload_json, layout_json, config_sha256 or "fallback", art["path"],
            resources, root_text, cache_context, height)
        size_args = () if height is None else (height,)
        if disk_cache:
            cache_path = _card_cache_path(
                cache_dir, "entity", source, payload, height, cache_key)
            image = _cached_static_entity_pixmap(
                str(cache_path), payload_json, state_json,
                layout_json, root_text, *size_args, entity=shiki.id, config_path=path)
        else:
            image = _cached_entity_pixmap(
                cache_key, payload_json, state_json, layout_json, root_text, *size_args)
        return image if image_only else _as_pixmap(image)
    except Exception as error:
        log_render_failure("entity", shiki.id, portrait.bwpdiy_root(), error, path)
        return None


def shikigami_pixmap(shiki, db, *, current: bool = False, seat: int | None = None,
                     library_dir: Path | None = None, cache_dir: Path | None = None,
                     height: int | None = None,
                     description_suffix: str | None = None) -> QPixmap | None:
    """以 DIY 路线绘制基础/觉醒式神；详情用永久值，场上可用当前值。"""
    definition = db.shikigami[shiki.id]
    awakened = shiki.awakened is not None
    source = db.cards[shiki.awakened] if awakened else definition
    power = max(0, shiki.eff_power) if current else definition.power + (
        shiki.perm_power if awakened else 0)
    health = shiki.health if current else definition.health + (
        shiki.perm_health if awakened else 0)
    overrides = {
        "type": "式神", "name": source.name, "faction": shiki.faction,
        "power": power, "health": health, "evolve": awakened,
        "level": shiki.level or None,
        "level_color": seat_level_color(seat),
    }
    render_kwargs = {} if height is None else {"height": height}
    if description_suffix is not None:
        render_kwargs["description_suffix"] = description_suffix
    return _card_pixmap_impl(
        source, db, library_dir or library_root(),
        cache_dir if cache_dir is not None else default_cache_dir(),
        {"power": power, "health": health}, overrides,
        ("rarity", "shikigami", "power+", "health+"), **render_kwargs)


def clear_cardart_caches() -> None:
    _image_pixmap_cache.clear()
    _cached_card_pixmap.cache_clear()
    _cached_runtime_card_pixmap.cache_clear()
    _cached_entity_pixmap.cache_clear()
    _cached_field_pixmap.cache_clear()
    _cached_static_entity_pixmap.cache_clear()
    _card_config_index.cache_clear()
    _layouts.cache_clear()
    _renderer.cache_clear()
    portrait._config_index.cache_clear()
    portrait._portrait_pixmap.cache_clear()
    portrait._renderer.cache_clear()
    clear_render_log_dedup()
