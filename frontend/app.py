"""
TRAVELMATE AI - GIAO DIEN THUAN STREAMLIT (1.66.1)
He thong Lap ke hoach Du lich Thong minh & Bao ve An toan Y te:
- Thanh vien 1: Che do du lich (family, couple, solo, random), 21 nhan chuan, user_text (<= 30 tu), POST /api/input/validate & /api/input/preferences
- Thanh vien 2: Cat tia an toan di ung & ngan sach (POST /api/restaurants/prune-safe), dac san dia phuong (/api/foods/by-destination)
- Thanh vien 3: Goi y diem den AI Weighted Cosine Similarity (POST /api/places/recommend), GET /api/places/destinations & GET /api/places/
- Thanh vien 4: Random Challenge (/api/random-challenge/), Scheduler (/api/scheduler/), Search History (/api/search-history/) & Google Maps
"""

import csv
import html
import importlib
import io
import json
import math
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import streamlit as st

st.set_page_config(
    page_title="TravelMate AI - Trợ lý Hành trình & An toàn Ẩm thực",
    layout="wide",
    initial_sidebar_state="expanded",
)

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

_LOGO_SVG_PATH = CURRENT_DIR / "assets" / "travelmate_logo.svg"
if _LOGO_SVG_PATH.exists():
    st.logo(str(_LOGO_SVG_PATH), icon_image=str(_LOGO_SVG_PATH), size="large")

import services.api_client as _api_mod
import services.input_service as _input_mod
import services.places_service as _places_mod


def _ensure_latest_services() -> None:
    """Chi reload submodule khi file tren dia thay doi hoac phien ban trong bo nho da cu."""
    required_symbols = {
        _api_mod: (
            "validate_travel_input",
            "save_user_preferences",
            "fetch_foods_by_destination",
            "fetch_random_challenge",
            "create_travel_schedule",
            "save_search_history",
            "fetch_search_history",
            "fetch_search_history_detail",
            "build_google_maps_url",
        ),
        _input_mod: ("SUPPORTED_TAGS_GROUPED", "MODE_TAG_WEIGHT"),
        _places_mod: (
            "get_showcase_landmarks",
            "get_offline_destinations",
            "get_place_image",
            "get_card_thumbnail_src",
            "get_destinations_by_region",
            "rank_candidate_destinations",
            "load_all_places",
            "filter_catalog_places",
        ),
    }
    for mod, syms in required_symbols.items():
        mod_file = getattr(mod, "__file__", None)
        cur_mtime = os.path.getmtime(mod_file) if mod_file and os.path.exists(mod_file) else None
        prev_mtime = getattr(mod, "__tm_mtime__", None)
        missing_sym = any(not hasattr(mod, s) for s in syms)
        if missing_sym or (prev_mtime is not None and cur_mtime is not None and cur_mtime != prev_mtime):
            importlib.reload(mod)
        if cur_mtime is not None:
            setattr(mod, "__tm_mtime__", cur_mtime)


if os.getenv("APP_ENV", "dev").strip().lower() != "production":
    _ensure_latest_services()

from services.api_client import (
    build_google_maps_url,
    check_backend_connection,
    create_travel_schedule,
    fetch_destinations,
    fetch_foods_by_destination,
    fetch_places_by_destination,
    fetch_random_challenge,
    fetch_recommended_places,
    fetch_safe_restaurants,
    fetch_search_history,
    fetch_search_history_detail,
    save_search_history,
    save_user_preferences,
    validate_travel_input,
)
from services.input_service import (
    MODE_DESCRIPTIONS,
    MODE_LABELS_BY_KEY,
    MODE_OPTIONS,
    MODE_TAG_WEIGHT,
    RANDOM_DISCOVERY_TAGS,
    SUPPORTED_TAGS,
    SUPPORTED_TAGS_GROUPED,
    TAG_DISPLAY_LABELS,
    calculate_tag_weights,
    count_words,
    format_mode_weights_summary,
    parse_user_preferences,
)
from services.catalog_grid_component import get_catalog_grid_component
from services.places_service import (
    filter_catalog_places,
    get_destinations_by_region,
    get_offline_destinations,
    get_place_image,
    get_place_metadata,
    get_showcase_landmarks,
    load_all_places,
    rank_candidate_destinations,
)


# ==============================================================================
# CSS TOI THIEU PHAM VI CHUẨN STREAMLIT 1.66 (COASTAL SLATE & SAFE LAGOON)
# ==============================================================================
st.markdown(
    "<style>"
    "section[data-testid='stSidebar'] { transition: width 260ms cubic-bezier(0.22, 1, 0.36, 1), min-width 260ms cubic-bezier(0.22, 1, 0.36, 1), max-width 260ms cubic-bezier(0.22, 1, 0.36, 1), transform 260ms cubic-bezier(0.22, 1, 0.36, 1), opacity 200ms ease !important; }"
    "@media (min-width: 992px) { section[data-testid='stSidebar'][aria-expanded='true'] { min-width: 340px; max-width: 380px; } section[data-testid='stSidebar'][aria-expanded='false'] { min-width: 0 !important; max-width: 0 !important; width: 0 !important; overflow: hidden !important; border-right: none !important; transform: translateX(-100%) !important; } }"
    "section[data-testid='stSidebar'][aria-expanded='false'] { opacity: 0 !important; pointer-events: none !important; }"
    "img[data-testid='stLogo'] { height: 2rem !important; width: auto !important; max-width: 210px !important; object-fit: contain !important; }"
    "[data-testid='stSidebarHeader'] { padding-bottom: 0.5rem !important; }"
    ".tabular-num, [data-testid='stMetricValue'] { font-variant-numeric: tabular-nums; }"
    "[data-testid='stMetricValue'] { font-size: 1.35rem !important; white-space: normal !important; line-height: 1.25 !important; overflow-wrap: break-word !important; }"
    ".stTabs [data-baseweb='tab-list'] { gap: 10px; border-bottom: 1px solid #CBD5E1; margin-bottom: 18px; }"
    ".stTabs [data-baseweb='tab'] { font-size: 0.94rem; font-weight: 600; padding: 10px 18px; color: #475569; }"
    ".stTabs [aria-selected='true'] { color: #0F2B48 !important; font-weight: 700; }"
    ".stTabs [data-baseweb='tab-highlight'] { background-color: #0F766E !important; height: 3px !important; }"
    "[class*='interest_tags'] div[data-testid='stMultiSelect'] [data-baseweb='tag'], [class*='interest_tags'] [data-baseweb='tag'] { background-color: #CCFBF1 !important; color: #115E59 !important; border: 1px solid #5EEAD4 !important; }"
    "[class*='interest_tags'] div[data-testid='stMultiSelect'] [data-baseweb='tag'] span, [class*='interest_tags'] div[data-testid='stMultiSelect'] [data-baseweb='tag'] svg, [class*='interest_tags'] [data-baseweb='tag'] span, [class*='interest_tags'] [data-baseweb='tag'] svg { color: #115E59 !important; fill: #115E59 !important; }"
    "[class*='allergen_tags'] div[data-testid='stMultiSelect'] [data-baseweb='tag'], [class*='allergen_tags'] [data-baseweb='tag'] { background-color: #DC2626 !important; color: #FFFFFF !important; border: 1px solid #B91C1C !important; }"
    "[class*='allergen_tags'] div[data-testid='stMultiSelect'] [data-baseweb='tag'] span, [class*='allergen_tags'] div[data-testid='stMultiSelect'] [data-baseweb='tag'] svg, [class*='allergen_tags'] [data-baseweb='tag'] span, [class*='allergen_tags'] [data-baseweb='tag'] svg { color: #FFFFFF !important; fill: #FFFFFF !important; }"
    "[class*='st-key-selected_card_'] { background-color: #F0FDFA !important; border: 2px solid #0F766E !important; border-radius: 0.625rem !important; }"
    "div[data-testid='stVerticalBlockBorderWrapper'] { transition: border-color 0.2s ease, box-shadow 0.2s ease; }"
    "div[data-testid='stVerticalBlockBorderWrapper']:hover { border-color: #94A3B8; box-shadow: 0 8px 20px -6px rgba(15, 43, 72, 0.08); }"
    "button:focus-visible, input:focus-visible, textarea:focus-visible, select:focus-visible { outline: 2px solid #0F766E !important; outline-offset: 2px !important; }"
    ".tm-hero { position: relative; border-radius: 12px; overflow: hidden; min-height: 158px; display: flex; align-items: flex-end; margin-bottom: 16px; background: linear-gradient(120deg, #0F2B48 0%, #0F766E 100%); border: 1px solid #CBD5E1; }"
    ".tm-hero img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }"
    ".tm-hero-scrim { position: relative; z-index: 2; width: 100%; padding: 22px 26px; background: linear-gradient(95deg, rgba(15,43,72,0.92) 0%, rgba(15,43,72,0.78) 58%, rgba(15,43,72,0.42) 100%); }"
    "[data-testid='stMarkdownContainer'] .tm-hero-eyebrow, .tm-hero-eyebrow { font-size: 0.74rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: #99F6E4 !important; margin-bottom: 6px; }"
    "[data-testid='stMarkdownContainer'] .tm-hero-title, .tm-hero-title { font-size: 1.75rem; font-weight: 800; color: #FFFFFF !important; margin: 0 0 6px 0; line-height: 1.22; letter-spacing: -0.02em; }"
    "[data-testid='stMarkdownContainer'] .tm-hero-sub, .tm-hero-sub { font-size: 0.93rem; color: #F1F5F9 !important; margin: 0; max-width: 72ch; line-height: 1.5; }"
    ".tm-mode-desc { font-size: 0.84rem; color: #475569; line-height: 1.45; min-height: 3.8em; margin-bottom: 10px; }"
    ".place-photo-box { position: relative; height: 176px; border-radius: 8px; overflow: hidden; margin-bottom: 10px; background: linear-gradient(135deg, #0F2B48 0%, #0F766E 100%); display: flex; align-items: center; justify-content: center; text-align: center; }"
    ".place-photo-fallback { padding: 12px; color: #F8FAFC; font-weight: 700; font-size: 0.96rem; line-height: 1.35; }"
    ".place-photo-box img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; transition: transform 0.35s ease; }"
    ".place-photo-box:hover img { transform: scale(1.04); }"
    ".place-card-title { font-size: 1.02rem; font-weight: 700; color: #0F172A; line-height: 1.38; min-height: 2.76em; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; margin-bottom: 4px; }"
    ".place-card-desc { font-size: 0.87rem; color: #475569; line-height: 1.48; min-height: 4.44em; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; margin-bottom: 8px; }"
    ".tm-warn-box { background-color: #FFFBEB; border: 1px solid #FCD34D; border-radius: 8px; padding: 10px 14px; font-size: 0.86rem; color: #78350F; line-height: 1.5; margin: 8px 0; }"
    ".tm-empty-box { background-color: #FEF2F2; border: 1px solid #FECACA; border-radius: 10px; padding: 16px 20px; font-size: 0.9rem; color: #7F1D1D; line-height: 1.6; margin: 10px 0; }"
    ".tm-meta-box { background-color: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 8px; padding: 12px 14px; font-size: 0.87rem; color: #1E293B; line-height: 1.65; }"
    ".tm-badge-row { display: flex; flex-wrap: wrap; gap: 6px; margin: 6px 0 8px 0; }"
    ".tm-pill { display: inline-flex; align-items: center; padding: 2px 8px; border-radius: 6px; font-size: 0.78rem; font-weight: 600; line-height: 1.4; }"
    ".tm-pill-blue { background: #E0F2FE; color: #0369A1; }"
    ".tm-pill-orange { background: #FFEDD5; color: #C2410C; }"
    ".tm-pill-green { background: #DCFCE7; color: #15803D; }"
    ".tm-pill-primary { background: #CCFBF1; color: #0F766E; }"
    ".tm-pill-gray { background: #F1F5F9; color: #475569; }"
    ".tm-score-track { width: 100%; height: 6px; background: #E2E8F0; border-radius: 999px; overflow: hidden; margin: 4px 0 8px 0; }"
    ".tm-score-fill { height: 100%; background: #0F766E; border-radius: 999px; }"
    ".tm-inline-ctx { background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 8px 10px; font-size: 0.8rem; color: #475569; line-height: 1.48; margin: 6px 0 10px 0; }"
    "</style>",
    unsafe_allow_html=True,
)


# ==============================================================================
# HANG SO VA CAU HINH DU LIEU DUNG CHUNG
# ==============================================================================
TAB_CATALOG: str = "Kho 315 điểm đến"
TAB_LABELS: List[str] = ["Trang chủ", TAB_CATALOG, "Lịch trình chi tiết", "Lịch sử chuyến đi"]

COMMON_ALLERGENS: List[str] = [
    "tôm",
    "cua",
    "hải sản",
    "cá",
    "đậu phộng",
    "trứng",
    "sữa",
    "gluten",
    "đậu nành",
    "mè (vừng)",
    "thịt bò",
]

QUICK_PRESETS: List[Dict[str, Any]] = [
    {
        "id": "danang_family",
        "title": "Đà Nẵng · Gia đình 3 ngày",
        "desc": "Ưu tiên vui chơi biển đảo, ăn uống tránh dị ứng tôm, trần 150.000đ/bữa.",
        "destination": "Đà Nẵng",
        "mode_label": "Đi du lịch cùng gia đình",
        "tags": ["biển đảo", "vui chơi giải trí"],
        "duration": 3,
        "budget": 8000000,
        "group_size": 4,
        "allergens": ["tôm"],
        "meal_cap": 150000,
    },
    {
        "id": "lamdong_couple",
        "title": "Đà Lạt (Lâm Đồng) · Cặp đôi 3 ngày",
        "desc": "Nghỉ dưỡng nhẹ nhàng, cà phê trà và ngắm hoàng hôn cao nguyên.",
        "destination": "Lâm Đồng",
        "mode_label": "Đi du lịch cùng người yêu",
        "tags": ["cà phê & trà", "nghỉ dưỡng", "ngắm hoàng hôn & bình minh"],
        "duration": 3,
        "budget": 6000000,
        "group_size": 2,
        "allergens": [],
        "meal_cap": 200000,
    },
    {
        "id": "ninhbinh_solo",
        "title": "Ninh Bình · Khám phá 2 ngày",
        "desc": "Thiên nhiên non nước, văn hóa cố đô và kiểm soát dị ứng đậu phộng.",
        "destination": "Ninh Bình",
        "mode_label": "Đi du lịch một mình",
        "tags": ["thiên nhiên", "núi rừng", "văn hóa - lịch sử"],
        "duration": 2,
        "budget": 3500000,
        "group_size": 1,
        "allergens": ["đậu phộng"],
        "meal_cap": 150000,
    },
]

GROUP_TAG_LIST: List[tuple] = list(SUPPORTED_TAGS_GROUPED.items())

SIDEBAR_VIBE_OPTIONS: List[str] = [
    "biển đảo",
    "núi rừng",
    "văn hóa - lịch sử",
    "nghỉ dưỡng",
    "ẩm thực",
    "vui chơi giải trí",
]

MODE_CARDS: List[Dict[str, Any]] = [
    {
        "key": "solo",
        "badge": "SOLO",
        "title": "Đi du lịch một mình",
        "mode_label": "Đi du lịch một mình",
        "default_group": 1,
        "desc": "Ưu tiên leo núi & trekking, thiên nhiên và khám phá núi rừng tự do.",
    },
    {
        "key": "couple",
        "badge": "COUPLE",
        "title": "Cùng người yêu",
        "mode_label": "Đi du lịch cùng người yêu",
        "default_group": 2,
        "desc": "Ưu tiên ngắm hoàng hôn & bình minh, nghỉ dưỡng, cà phê & trà.",
    },
    {
        "key": "family",
        "badge": "FAMILY",
        "title": "Cùng gia đình",
        "mode_label": "Đi du lịch cùng gia đình",
        "default_group": 4,
        "desc": "Ưu tiên vui chơi giải trí, nghỉ dưỡng và văn hóa - lịch sử nhiều thế hệ.",
    },
    {
        "key": "random",
        "badge": "RANDOM",
        "title": "Thử thách ngẫu nhiên",
        "mode_label": "Để AI tự do lựa chọn",
        "default_group": 2,
        "desc": "Hệ thống tự bốc thăm ngẫu nhiên tỉnh thành trên toàn quốc & trải nghiệm bất ngờ — không cần chọn điểm đến.",
    },
]

# 3 cach chon diem den giup nguoi dung linh hoat khi chua chot 1 tinh co dinh
DEST_SCOPE_FIXED = "Chọn 1 tỉnh cố định"
DEST_SCOPE_MULTI = "So sánh nhiều tỉnh (tối đa 3)"
DEST_SCOPE_AUTO = "Chưa quyết định (AI gợi ý)"
DEST_SCOPE_OPTIONS: List[str] = [
    DEST_SCOPE_FIXED,
    DEST_SCOPE_MULTI,
    DEST_SCOPE_AUTO,
]
REGION_FILTER_OPTIONS: List[str] = [
    "Toàn quốc (Cả 3 miền)",
    "Miền Bắc",
    "Miền Trung & Tây Nguyên",
    "Miền Nam",
]


# ==============================================================================
# HAM HO TRO CACHE, TRANG THAI VA CALLBACK WIDGET
# ==============================================================================
def load_destinations_safe() -> List[str]:
    """
    Tai danh sach tinh/thanh tu Backend API (GET /api/places/destinations).
    Chi cache khi API thanh cong; fallback 64 tinh/thanh chuan khi Backend chua bat.
    """
    if st.session_state.get("cached_destinations"):
        return st.session_state.cached_destinations

    res = fetch_destinations(timeout=3)
    if res["success"] and res["data"]:
        st.session_state.cached_destinations = res["data"]
        return res["data"]

    return get_offline_destinations()


def _sync_quick_groups_from_interests() -> None:
    selected_set = set(st.session_state.get("dlg_interest_tags", []))
    for idx, (_, group_tags) in enumerate(GROUP_TAG_LIST):
        st.session_state[f"dlg_quick_group_{idx}"] = [t for t in group_tags if t in selected_set]


def _sync_interests_from_quick_group(group_idx: int, group_tags: List[str]) -> None:
    chosen_in_group = set(st.session_state.get(f"dlg_quick_group_{group_idx}", []))
    current = list(st.session_state.get("dlg_interest_tags", []))
    group_set = set(group_tags)
    updated = [t for t in current if t not in group_set]
    for tag in group_tags:
        if tag in chosen_in_group and tag not in updated:
            updated.append(tag)
    st.session_state["dlg_interest_tags"] = updated


def _seed_dialog_from_trip_cfg(destinations: List[str]) -> None:
    """Nap cau hinh goc tu trip_cfg vao cac widget dlg_* truoc khi mo hop thoai."""
    cfg = dict(st.session_state.get("trip_cfg", {}))
    default_dest = "Đà Nẵng" if "Đà Nẵng" in destinations else (destinations[0] if destinations else "Đà Nẵng")
    dest_val = cfg.get("destination", default_dest)
    if dest_val not in destinations and destinations:
        dest_val = default_dest

    scope_val = cfg.get("dest_scope", DEST_SCOPE_FIXED)
    if scope_val not in DEST_SCOPE_OPTIONS:
        scope_val = DEST_SCOPE_FIXED

    candidates_val = [d for d in cfg.get("dest_candidates", []) if d in destinations][:3]
    region_val = cfg.get("dest_region", REGION_FILTER_OPTIONS[0])
    if region_val not in REGION_FILTER_OPTIONS:
        region_val = REGION_FILTER_OPTIONS[0]

    st.session_state["dlg_mode_label"] = cfg.get("mode_label", list(MODE_OPTIONS.keys())[0])
    st.session_state["dlg_dest_scope"] = scope_val
    st.session_state["dlg_destination"] = dest_val
    st.session_state["dlg_dest_candidates"] = candidates_val
    st.session_state["dlg_dest_region"] = region_val
    st.session_state["dlg_interest_tags"] = [t for t in cfg.get("interest_tags", []) if t in SUPPORTED_TAGS]
    st.session_state["dlg_user_text"] = cfg.get("user_text", "")
    st.session_state["dlg_duration"] = int(cfg.get("duration", 3))
    st.session_state["dlg_budget"] = int(cfg.get("budget", 6000000))
    st.session_state["dlg_top_k"] = int(cfg.get("top_k", 6))
    st.session_state["dlg_group_size"] = int(cfg.get("group_size", 4))
    st.session_state["dlg_allergen_tags"] = list(cfg.get("allergen_tags", []))
    st.session_state["dlg_custom_allergens"] = cfg.get("custom_allergens", "")
    st.session_state["dlg_use_auto_budget"] = bool(cfg.get("use_auto_budget", False))
    st.session_state["dlg_max_meal_budget"] = int(cfg.get("max_meal_budget", 150000))
    _sync_quick_groups_from_interests()


def _save_dialog_vals_to_trip_cfg(vals: Dict[str, Any]) -> None:
    st.session_state["trip_cfg"] = {
        "mode_label": vals["mode_label"],
        "dest_scope": vals.get("dest_scope", DEST_SCOPE_FIXED),
        "destination": vals["destination"],
        "dest_candidates": list(vals.get("dest_candidates", [])),
        "dest_region": vals.get("dest_region", REGION_FILTER_OPTIONS[0]),
        "interest_tags": list(vals["selected_tags"]),
        "user_text": vals["user_text"],
        "duration": int(vals["duration_days"]),
        "budget": int(vals["total_budget"]),
        "top_k": int(vals["top_k"]),
        "group_size": int(vals["group_size"]),
        "allergen_tags": list(vals["group_allergens"]),
        "custom_allergens": vals["custom_allergens_text"],
        "use_auto_budget": bool(vals["use_auto_budget"]),
        "max_meal_budget": int(vals["max_budget_per_meal"]),
    }


def reset_live_filters(meal_cap: int = 150000) -> None:
    """Dat lai cac bo loc nhanh o Sidebar khop voi muc tran hien tai."""
    slider_max = max(500000, int(meal_cap))
    st.session_state["flt_meal_cap"] = min(max(int(meal_cap), 30000), slider_max)
    st.session_state["flt_min_rating"] = 0.0
    st.session_state["flt_only_100_safe"] = False
    st.session_state["flt_vibe_tags"] = []


def init_session_state(destinations: List[str]) -> None:
    default_dest = "Đà Nẵng" if "Đà Nẵng" in destinations else (destinations[0] if destinations else "Đà Nẵng")
    default_cfg: Dict[str, Any] = {
        "mode_label": list(MODE_OPTIONS.keys())[0],
        "dest_scope": DEST_SCOPE_FIXED,
        "destination": default_dest,
        "dest_candidates": [],
        "dest_region": REGION_FILTER_OPTIONS[0],
        "interest_tags": ["biển đảo", "vui chơi giải trí"],
        "user_text": "",
        "duration": 3,
        "budget": 6000000,
        "top_k": 6,
        "group_size": 4,
        "allergen_tags": ["tôm"],
        "custom_allergens": "",
        "use_auto_budget": False,
        "max_meal_budget": 150000,
    }
    defaults: Dict[str, Any] = {
        "main_tab": "Trang chủ",
        "is_submitted": False,
        "auto_run_pending": False,
        "active_dialog_open": False,
        "cached_destinations": None,
        "validated_context": None,
        "parsed_tags": [],
        "parsed_from_text": [],
        "excluded_from_text": [],
        "tag_weights": {},
        "used_random_fallback": False,
        "rec_places": [],
        "all_dest_places": [],
        "safe_restaurants": [],
        "restaurant_stats": {},
        "local_foods": [],
        "multi_dest_results": {},
        "ranked_dest_cards": [],
        "preview_dest": default_dest,
        "selected_places": {},
        "selected_restaurants": {},
        "trip_history": [],
        "api_errors": {},
        "last_params": {},
        "trip_cfg": dict(default_cfg),
        "sb_tech_mode": False,
        "flt_meal_cap": 150000,
        "flt_min_rating": 0.0,
        "flt_only_100_safe": False,
        "flt_vibe_tags": [],
        "place_sort_mode": "Độ phù hợp AI",
        "place_only_selected": False,
        "cat_page_size": 12,
        "cat_page_num": 1,
        "cat_view_mode": "Thẻ trực quan (Kèm ảnh)",
        "cat_inline_content": False,
        "is_random_challenge": False,
        "random_challenge_result": None,
        "random_challenge_meta": None,
        "generated_schedule": None,
        "cloud_history_items": [],
        "cloud_history_loaded": False,
        "cloud_history_detail": None,
        "last_saved_preference_id": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

    if st.session_state["trip_cfg"].get("destination") not in destinations and destinations:
        st.session_state["trip_cfg"]["destination"] = default_dest

    if "dlg_destination" not in st.session_state:
        _seed_dialog_from_trip_cfg(destinations)


def switch_tab_callback(target_tab: str) -> None:
    if target_tab in TAB_LABELS:
        st.session_state["main_tab"] = target_tab


def _reset_catalog_page_callback() -> None:
    st.session_state["cat_page_num"] = 1


def _reset_catalog_province_callback() -> None:
    st.session_state["cat_province"] = "Tất cả tỉnh thành"
    st.session_state["cat_page_num"] = 1


def _set_catalog_page_callback(target_page: int) -> None:
    st.session_state["cat_page_num"] = max(1, int(target_page))


def _on_preferences_dialog_dismiss() -> None:
    st.session_state["active_dialog_open"] = False


def prepare_mode_dialog_callback(mode_label: str, default_group: int, available_dests: List[str]) -> None:
    """Chon che do (Solo/Couple/Family/Random), giu nguyen so thich cua nguoi dung va mo hop thoai."""
    # Cap nhat ngay mode + quy mo mac dinh vao trip_cfg de card doi sang "Dang chon" tuc thi.
    # Khong tu dong ghi de so thich (interest_tags), tranh ep nguoi di Solo phai chon leo nui.
    st.session_state["trip_cfg"]["mode_label"] = mode_label
    st.session_state["trip_cfg"]["group_size"] = default_group
    _seed_dialog_from_trip_cfg(available_dests)
    st.session_state["active_dialog_open"] = True


def reopen_dialog_callback(available_dests: List[str]) -> None:
    """Mo lai hop thoai chinh sua thiet lap tu Sidebar."""
    _seed_dialog_from_trip_cfg(available_dests)
    st.session_state["active_dialog_open"] = True


def _trigger_respin_random_callback(exclude_dest: str) -> None:
    """Dat co quay lai tinh ngau nhien moi (truoc khi Sidebar widgets duoc khoi tao)."""
    st.session_state["trip_cfg"]["mode_label"] = "Để AI tự do lựa chọn"
    st.session_state["_random_exclude_dest"] = exclude_dest
    st.session_state["auto_run_pending"] = True


def reset_trip_callback(available_dests: List[str]) -> None:
    """Lam moi trang thai de tao chuyen di moi tu dau."""
    default_dest = "Đà Nẵng" if "Đà Nẵng" in available_dests else (available_dests[0] if available_dests else "Đà Nẵng")
    st.session_state["is_submitted"] = False
    st.session_state["active_dialog_open"] = False
    st.session_state["selected_places"] = {}
    st.session_state["selected_restaurants"] = {}
    st.session_state["rec_places"] = []
    st.session_state["all_dest_places"] = []
    st.session_state["safe_restaurants"] = []
    st.session_state["restaurant_stats"] = {}
    st.session_state["local_foods"] = []
    st.session_state["multi_dest_results"] = {}
    st.session_state["ranked_dest_cards"] = []
    st.session_state["preview_dest"] = default_dest
    st.session_state["last_params"] = {}
    st.session_state["api_errors"] = {}
    st.session_state["generated_schedule"] = None
    st.session_state["is_random_challenge"] = False
    st.session_state["random_challenge_result"] = None
    st.session_state["random_challenge_meta"] = None
    st.session_state["last_saved_preference_id"] = None
    st.session_state["trip_cfg"]["destination"] = default_dest
    st.session_state["trip_cfg"]["dest_scope"] = DEST_SCOPE_FIXED
    st.session_state["trip_cfg"]["dest_candidates"] = []
    st.session_state["trip_cfg"]["dest_region"] = REGION_FILTER_OPTIONS[0]
    _seed_dialog_from_trip_cfg(available_dests)
    reset_live_filters(int(st.session_state["trip_cfg"].get("max_meal_budget", 150000)))
    st.session_state["main_tab"] = "Trang chủ"
    st.toast("Đã làm mới phiên lập kế hoạch.")


def _apply_preview_dest(dest_name: str) -> None:
    """Nap ket qua da tai cua mot tinh trong Top goi y len giao dien xem truoc."""
    bundle = st.session_state.get("multi_dest_results", {}).get(dest_name)
    if not bundle:
        return

    st.session_state["preview_dest"] = dest_name
    st.session_state["validated_context"] = bundle.get("validated_context")
    st.session_state["rec_places"] = list(bundle.get("rec_places", []))
    st.session_state["all_dest_places"] = list(bundle.get("all_dest_places", []))
    st.session_state["safe_restaurants"] = list(bundle.get("safe_restaurants", []))
    st.session_state["restaurant_stats"] = dict(bundle.get("restaurant_stats", {}))
    st.session_state["local_foods"] = list(bundle.get("local_foods", []))
    st.session_state["api_errors"] = dict(bundle.get("errors", {}))
    if isinstance(bundle.get("validated_context"), dict):
        v_ctx = bundle["validated_context"]
        if v_ctx.get("tags"):
            st.session_state["parsed_tags"] = list(v_ctx["tags"])
        if v_ctx.get("tag_weights"):
            st.session_state["tag_weights"] = dict(v_ctx["tag_weights"])

    if st.session_state.get("last_params"):
        st.session_state["last_params"]["destination"] = dest_name
    st.session_state["trip_cfg"]["destination"] = dest_name
    meal_cap = int(st.session_state.get("last_params", {}).get("max_budget_per_meal", 150000))
    reset_live_filters(meal_cap)


def switch_preview_dest_callback(dest_name: str) -> None:
    """Chuyen nhanh sang tinh khac trong danh sach goi y ngay tai Trang chu."""
    _apply_preview_dest(dest_name)
    bundle = st.session_state.get("multi_dest_results", {}).get(dest_name, {})
    if isinstance(bundle, dict) and bundle.get("generated_schedule"):
        st.session_state["selected_places"] = dict(bundle.get("selected_places") or {})
        st.session_state["selected_restaurants"] = dict(bundle.get("selected_restaurants") or {})
        st.session_state["generated_schedule"] = bundle.get("generated_schedule")
    else:
        duration_days = int((st.session_state.get("last_params") or {}).get("duration_days", 3))
        _auto_seed_trip_selections(
            st.session_state.rec_places,
            st.session_state.safe_restaurants,
            duration_days,
        )
        sched_data = _generate_official_schedule_for_current_selection(
            save_history=False,
            show_toast=False,
        )
        if isinstance(bundle, dict):
            bundle["selected_places"] = dict(st.session_state.selected_places)
            bundle["selected_restaurants"] = dict(st.session_state.selected_restaurants)
            bundle["generated_schedule"] = sched_data
    st.session_state["place_only_selected"] = False
    st.toast(f"Đang xem trước gợi ý & lịch trình tại {dest_name}.")


def launch_landmark_schedule_callback(landmark: Dict[str, Any], available_dests: List[str]) -> None:
    """Chay luong goi y + an toan am thuc + lap lich trinh cho 1 diem den noi bat."""
    p_id = str(landmark.get("poi_id") or landmark.get("id") or "").strip()
    p_name = str(landmark.get("name") or "").strip()
    meta = get_place_metadata(poi_id=p_id, name=p_name)

    dest_target = str(landmark.get("destination") or meta.get("destination") or "Đà Nẵng").strip()
    if dest_target not in available_dests and available_dests:
        dest_target = available_dests[0]

    raw_tags = meta.get("tags") or landmark.get("tags") or []
    valid_tags = [t for t in raw_tags if t in SUPPORTED_TAGS]
    if not valid_tags:
        valid_tags = ["thiên nhiên", "văn hóa - lịch sử"]

    cur_cfg = dict(st.session_state.get("trip_cfg", {}))
    cur_mode_label = cur_cfg.get("mode_label", list(MODE_OPTIONS.keys())[0])
    if MODE_OPTIONS.get(cur_mode_label) == "random" or cur_mode_label not in MODE_OPTIONS:
        cur_mode_label = "Đi du lịch cùng gia đình"

    cur_cfg.update(
        {
            "mode_label": cur_mode_label,
            "dest_scope": DEST_SCOPE_FIXED,
            "destination": dest_target,
            "dest_candidates": [],
            "interest_tags": valid_tags[:4],
            "user_text": "",
        }
    )
    st.session_state["trip_cfg"] = cur_cfg

    clean_priority = dict(meta) if meta else {
        k: v for k, v in landmark.items() if k not in ("image_obj", "image_src", "image_path")
    }
    if p_id and not clean_priority.get("id"):
        clean_priority["id"] = p_id
    st.session_state["_priority_landmark"] = clean_priority

    _seed_dialog_from_trip_cfg(available_dests)
    reset_live_filters(int(cur_cfg.get("max_meal_budget", 150000)))
    st.session_state["active_dialog_open"] = False
    st.session_state["is_random_challenge"] = False
    st.session_state["random_challenge_meta"] = None
    st.session_state["auto_run_pending"] = True
    st.session_state["main_tab"] = "Trang chủ"


def apply_preset_callback(preset: Dict[str, Any], available_dests: List[str]) -> None:
    dest_target = preset["destination"]
    if dest_target not in available_dests and available_dests:
        dest_target = available_dests[0]
    st.session_state["trip_cfg"] = {
        "mode_label": preset["mode_label"],
        "dest_scope": DEST_SCOPE_FIXED,
        "destination": dest_target,
        "dest_candidates": [],
        "dest_region": REGION_FILTER_OPTIONS[0],
        "interest_tags": [t for t in preset["tags"] if t in SUPPORTED_TAGS],
        "user_text": "",
        "duration": preset["duration"],
        "budget": preset["budget"],
        "top_k": int(st.session_state["trip_cfg"].get("top_k", 6)),
        "group_size": preset["group_size"],
        "allergen_tags": list(preset["allergens"]),
        "custom_allergens": "",
        "use_auto_budget": False,
        "max_meal_budget": preset["meal_cap"],
    }
    _seed_dialog_from_trip_cfg(available_dests)
    reset_live_filters(preset["meal_cap"])
    st.session_state["active_dialog_open"] = False
    st.session_state["is_random_challenge"] = False
    st.session_state["random_challenge_meta"] = None
    st.session_state["auto_run_pending"] = True
    st.session_state["main_tab"] = "Trang chủ"


def restore_history_callback(history_item: Dict[str, Any], available_dests: List[str]) -> None:
    hp = history_item["params"]
    st.session_state["is_submitted"] = True
    st.session_state["last_params"] = dict(hp)
    st.session_state["parsed_tags"] = list(history_item["parsed_tags"])
    st.session_state["parsed_from_text"] = list(history_item["parsed_from_text"])
    st.session_state["excluded_from_text"] = list(history_item["excluded_from_text"])
    st.session_state["tag_weights"] = dict(history_item["tag_weights"])
    st.session_state["used_random_fallback"] = history_item["used_random_fallback"]
    st.session_state["validated_context"] = history_item["validated_context"]
    st.session_state["rec_places"] = list(history_item["rec_places"])
    st.session_state["all_dest_places"] = list(history_item["all_dest_places"])
    st.session_state["safe_restaurants"] = list(history_item["safe_restaurants"])
    st.session_state["restaurant_stats"] = dict(history_item["restaurant_stats"])
    st.session_state["local_foods"] = list(history_item["local_foods"])
    st.session_state["multi_dest_results"] = dict(history_item.get("multi_dest_results", {}))
    st.session_state["ranked_dest_cards"] = list(history_item.get("ranked_dest_cards", []))
    st.session_state["is_random_challenge"] = bool(history_item.get("is_random_challenge", False))
    st.session_state["random_challenge_meta"] = history_item.get("random_challenge_meta")
    st.session_state["api_errors"] = dict(history_item["api_errors"])
    st.session_state["generated_schedule"] = history_item.get("generated_schedule")

    dest_val = hp.get("destination", "")
    if dest_val not in available_dests and available_dests:
        dest_val = available_dests[0]
    st.session_state["preview_dest"] = str(history_item.get("preview_dest") or dest_val)
    mode_lbl = hp.get("mode_label") if hp.get("mode_label") in MODE_OPTIONS else list(MODE_OPTIONS.keys())[0]
    allergens_all = list(hp.get("allergens", []))
    meal_cap_val = int(hp.get("max_budget_per_meal", 150000))
    st.session_state["trip_cfg"] = {
        "mode_label": mode_lbl,
        "dest_scope": hp.get("dest_scope", DEST_SCOPE_FIXED),
        "destination": dest_val,
        "dest_candidates": list(hp.get("dest_candidates", [])),
        "dest_region": hp.get("dest_region", REGION_FILTER_OPTIONS[0]),
        "interest_tags": [t for t in history_item.get("parsed_tags", []) if t in SUPPORTED_TAGS],
        "user_text": hp.get("user_text", ""),
        "duration": int(hp.get("duration_days", 3)),
        "budget": int(hp.get("total_budget", 6000000)),
        "top_k": int(hp.get("top_k", 6)),
        "group_size": int(hp.get("group_size", 4)),
        "allergen_tags": [a for a in allergens_all if a in COMMON_ALLERGENS],
        "custom_allergens": ", ".join(a for a in allergens_all if a not in COMMON_ALLERGENS),
        "use_auto_budget": False,
        "max_meal_budget": meal_cap_val,
    }
    _seed_dialog_from_trip_cfg(available_dests)
    reset_live_filters(meal_cap_val)
    _auto_seed_trip_selections(
        st.session_state.rec_places,
        st.session_state.safe_restaurants,
        int(hp.get("duration_days", 3)),
    )
    if not st.session_state.get("generated_schedule") and (
        st.session_state.selected_places or st.session_state.selected_restaurants
    ):
        _generate_official_schedule_for_current_selection(save_history=False, show_toast=False)
    st.session_state["main_tab"] = "Trang chủ"
    st.toast(f"Đã khôi phục kế hoạch cho {dest_val}.")


def _open_place_detail_callback(place: Dict[str, Any]) -> None:
    st.session_state["_pending_detail_place"] = place


def _handle_catalog_grid_action() -> None:
    comp_state = st.session_state.get("catalog_cards_grid")
    if not isinstance(comp_state, dict):
        return
    action = comp_state.get("action")
    if not isinstance(action, dict):
        return
    action_type = str(action.get("type") or "")
    place_id = str(action.get("id") or "")
    if not place_id:
        return
    place = get_place_metadata(poi_id=place_id, name=place_id)
    if not place:
        return
    if action_type == "detail":
        _open_place_detail_callback(place)
    elif action_type == "toggle":
        toggle_place_selection(place)


def toggle_place_selection(place: Dict[str, Any]) -> None:
    p_id = str(place.get("id") or place.get("name", ""))
    if p_id in st.session_state.selected_places:
        del st.session_state.selected_places[p_id]
        st.toast(f"Đã bỏ '{place.get('name')}' khỏi lịch trình.")
    else:
        st.session_state.selected_places[p_id] = place
        st.toast(f"Đã thêm '{place.get('name')}' vào lịch trình.")


def toggle_restaurant_selection(restaurant: Dict[str, Any]) -> None:
    r_id = str(restaurant.get("id") or restaurant.get("name", ""))
    if r_id in st.session_state.selected_restaurants:
        del st.session_state.selected_restaurants[r_id]
        st.toast(f"Đã bỏ '{restaurant.get('name')}' khỏi danh sách ẩm thực.")
    else:
        st.session_state.selected_restaurants[r_id] = restaurant
        st.toast(f"Đã thêm '{restaurant.get('name')}' vào danh sách ẩm thực.")


def _auto_seed_trip_selections(
    rec_places: List[Dict[str, Any]],
    safe_restaurants: List[Dict[str, Any]],
    duration_days: int,
    priority_place: Optional[Dict[str, Any]] = None,
) -> None:
    """Lam sach gio hanh trinh va tu dong chon diem tham quan + quan an an toan theo tinh hien tai."""
    st.session_state.selected_places = {}
    st.session_state.selected_restaurants = {}

    ordered_places: List[Dict[str, Any]] = []
    seen_place_keys: set[str] = set()

    def _place_identity(item: Dict[str, Any]) -> str:
        return str(item.get("id") or item.get("poi_id") or item.get("name", "")).strip()

    if isinstance(priority_place, dict):
        p_key = _place_identity(priority_place)
        p_name = str(priority_place.get("name", "")).strip().casefold()
        if p_key:
            ordered_places.append(priority_place)
            seen_place_keys.add(p_key)
            if p_name:
                seen_place_keys.add(p_name)

    for rp in rec_places:
        if not isinstance(rp, dict):
            continue
        r_key = _place_identity(rp)
        r_name = str(rp.get("name", "")).strip().casefold()
        if not r_key or r_key in seen_place_keys or (r_name and r_name in seen_place_keys):
            continue
        ordered_places.append(rp)
        seen_place_keys.add(r_key)
        if r_name:
            seen_place_keys.add(r_name)

    max_places = min(len(ordered_places), max(3, int(duration_days or 1) * 2))
    for rp in ordered_places[:max_places]:
        key = _place_identity(rp)
        if key:
            st.session_state.selected_places[key] = rp

    max_rests = min(len(safe_restaurants), max(2, int(duration_days or 1) * 2))
    for rr in safe_restaurants[:max_rests]:
        if not isinstance(rr, dict):
            continue
        key = str(rr.get("id") or rr.get("name", "")).strip()
        if key:
            st.session_state.selected_restaurants[key] = rr


def _generate_official_schedule_for_current_selection(
    save_history: bool = True,
    show_toast: bool = False,
) -> Optional[Dict[str, Any]]:
    """Goi API Scheduler de tao lich trinh de xuat theo ngay cho gio lua chon hien tai."""
    p_info = st.session_state.last_params or _build_active_params_from_cfg()
    sel_places = list(st.session_state.selected_places.values())
    sel_restaurants = list(st.session_state.selected_restaurants.values())

    if not (sel_places or sel_restaurants):
        st.session_state["generated_schedule"] = None
        return None

    days_count = max(1, int(p_info.get("duration_days", 1) or 1))
    sched_ctx = {
        "destination": p_info.get("destination", ""),
        "duration": days_count,
        "mode": p_info.get("mode", "family"),
        "tags": list(st.session_state.parsed_tags or []),
        "tag_weights": dict(st.session_state.tag_weights or {}),
    }
    all_safe_dishes = [
        d
        for r in sel_restaurants
        if isinstance(r, dict)
        for d in r.get("safe_dishes", [])
    ]

    sched_res = create_travel_schedule(
        input_context=sched_ctx,
        places=sel_places,
        tv2_result={"safe_dishes": all_safe_dishes},
        tv3_result={
            "restaurants": sel_restaurants,
            "safe_restaurants": sel_restaurants,
        },
    )

    if sched_res["success"]:
        sched_data = sched_res["data"]
        st.session_state["generated_schedule"] = sched_data
        st.session_state.api_errors.pop("scheduler", None)
        if save_history:
            try:
                save_search_history(
                    keyword=f"Lịch trình {p_info.get('destination', '')} ({days_count}N)",
                    destination=p_info.get("destination", ""),
                    search_type="scheduler",
                    request_data=sched_ctx,
                    result_data=sched_data,
                    timeout=4,
                )
            except Exception:
                pass
        if show_toast:
            st.toast("Đã cập nhật lịch trình chi tiết theo ngày!")
        return sched_data

    st.session_state.api_errors["scheduler"] = (
        sched_res.get("error") or "Không thể tạo lịch trình theo ngày từ Backend."
    )
    return None


def select_top_recommendations_callback() -> None:
    duration_days = int((st.session_state.get("last_params") or {}).get("duration_days", 3))
    _auto_seed_trip_selections(
        st.session_state.rec_places,
        st.session_state.safe_restaurants,
        duration_days,
    )
    _generate_official_schedule_for_current_selection(save_history=False, show_toast=False)
    st.toast("Đã chọn nhanh các điểm tham quan & quán ăn an toàn hàng đầu và cập nhật lịch trình.")


def clear_selections_callback() -> None:
    st.session_state.selected_places = {}
    st.session_state.selected_restaurants = {}
    st.session_state["generated_schedule"] = None
    st.toast("Đã làm trống danh sách điểm đến và quán ăn đang chọn.")


def _fetch_single_destination_bundle(
    destination: str,
    mode: str,
    final_tags: List[str],
    user_text: str,
    duration_days: int,
    total_budget: int,
    top_k: int,
    group_size: int,
    combined_allergens: List[str],
    max_budget_per_meal: int,
    raw_selected_tags: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Goi tron bo API Backend (Module 1, Module 3, Module 2) cho mot tinh/thanh cu the."""
    errors: Dict[str, str] = {}

    # Truyen raw_selected_tags + user_text khi hop le de Module 1 Backend la nguon chuan parse tag & tinh trong so
    validate_interests = raw_selected_tags if raw_selected_tags is not None else final_tags
    val_res = validate_travel_input(
        destination=destination,
        mode=mode,
        interests=validate_interests,
        budget=total_budget,
        duration=duration_days,
        allergies=combined_allergens,
        user_text=user_text,
    )
    validated_context = val_res["data"] if val_res["success"] else None
    if not val_res["success"]:
        errors["input"] = val_res["error"]

    # Neu Backend tra ve tags chuan tu Module 1 thi uu tien su dung, tranh tinh trung hai lan
    effective_tags = (
        list(validated_context.get("tags") or [])
        if isinstance(validated_context, dict) and validated_context.get("tags")
        else list(final_tags)
    )

    rec_res = fetch_recommended_places(
        destination=destination,
        interests=effective_tags,
        mode=mode,
        top_k=top_k,
    )
    rec_places = rec_res["data"] if rec_res["success"] else []
    if not rec_res["success"]:
        errors["places"] = rec_res["error"]

    all_places_res = fetch_places_by_destination(destination=destination)
    all_dest_places = all_places_res["data"] if all_places_res["success"] else []

    safe_res = fetch_safe_restaurants(
        destination=destination,
        group_allergens=combined_allergens,
        max_budget_per_person=max_budget_per_meal,
        group_size=group_size,
    )
    if safe_res["success"]:
        r_data = safe_res["data"]
        safe_restaurants = r_data.get("safe_restaurants", [])
        restaurant_stats = {
            "total_candidates": r_data.get("total_candidates", 0),
            "passed_count": r_data.get("passed_count", 0),
            "pruned_unsafe_count": r_data.get("pruned_unsafe_count", 0),
            "pruned_overbudget_count": r_data.get("pruned_overbudget_count", 0),
        }
    else:
        safe_restaurants = []
        restaurant_stats = {}
        errors["restaurants"] = safe_res["error"]

    foods_res = fetch_foods_by_destination(destination=destination)
    local_foods = foods_res["data"] if foods_res["success"] else []

    return {
        "destination": destination,
        "validated_context": validated_context,
        "rec_places": rec_places,
        "all_dest_places": all_dest_places,
        "safe_restaurants": safe_restaurants,
        "restaurant_stats": restaurant_stats,
        "local_foods": local_foods,
        "errors": errors,
    }


def _resolve_target_destinations(
    dest_scope: str,
    destination: str,
    dest_candidates: Optional[List[str]],
    dest_region: str,
    available_dests: List[str],
    final_tags: List[str],
    mode: str,
) -> tuple[List[str], List[Dict[str, Any]]]:
    """Xac dinh danh sach 1 den 3 tinh can lay du lieu tuy theo cach nguoi dung chon diem den."""
    mode_weights = MODE_TAG_WEIGHT.get(mode, {})

    if dest_scope == DEST_SCOPE_MULTI:
        clean_candidates: List[str] = []
        for cand in (dest_candidates or []):
            if cand and cand not in clean_candidates:
                clean_candidates.append(cand)
        clean_candidates = clean_candidates[:3] or [destination]
        ranked_cards = rank_candidate_destinations(
            candidate_destinations=clean_candidates,
            interests=final_tags,
            mode_weights=mode_weights,
            top_n=len(clean_candidates),
        )
        ordered = [c["destination"] for c in ranked_cards] or clean_candidates
        return ordered, ranked_cards

    if dest_scope == DEST_SCOPE_AUTO:
        pool = get_destinations_by_region(dest_region, available_dests)
        ranked_cards = rank_candidate_destinations(
            candidate_destinations=pool,
            interests=final_tags,
            mode_weights=mode_weights,
            top_n=3,
        )
        ordered = [c["destination"] for c in ranked_cards] or [destination]
        return ordered, ranked_cards

    return [destination], []


def execute_travel_pipeline(
    destination: str,
    mode: str,
    selected_mode_label: str,
    selected_tags: List[str],
    user_text: str,
    duration_days: int,
    total_budget: int,
    top_k: int,
    group_size: int,
    group_allergens: List[str],
    custom_allergens_text: str,
    max_budget_per_meal: int,
    dest_scope: str = DEST_SCOPE_FIXED,
    dest_candidates: Optional[List[str]] = None,
    dest_region: str = REGION_FILTER_OPTIONS[0],
    available_dests: Optional[List[str]] = None,
) -> None:
    """Chay luong tich hop Module 1 -> Module 3 -> Module 2 (1 tinh hoac Top 3 goi y) va luu lich su."""
    if count_words(user_text) > 30:
        st.sidebar.error("Mô tả mong muốn vượt quá 30 từ. Vui lòng rút gọn trước khi gửi.")
        return

    final_tags, new_from_text, excluded_from_text = parse_user_preferences(selected_tags, user_text)
    used_random_fallback = False
    if not final_tags:
        if mode == "random":
            final_tags = [t for t in RANDOM_DISCOVERY_TAGS if t not in excluded_from_text] or ["thiên nhiên"]
            used_random_fallback = True
        else:
            st.sidebar.warning(
                "Vui lòng chọn ít nhất một nhãn sở thích hoặc nhập mong muốn bằng văn bản "
                "(hoặc chọn chế độ 'Để AI tự do lựa chọn')."
            )
            return

    combined_allergens: List[str] = list(group_allergens)
    if custom_allergens_text.strip():
        for raw_item in custom_allergens_text.split(","):
            clean_item = raw_item.strip()
            if clean_item and clean_item not in combined_allergens:
                combined_allergens.append(clean_item)

    dest_pool = available_dests or get_offline_destinations()
    target_dests, ranked_cards = _resolve_target_destinations(
        dest_scope=dest_scope,
        destination=destination,
        dest_candidates=dest_candidates,
        dest_region=dest_region,
        available_dests=dest_pool,
        final_tags=final_tags,
        mode=mode,
    )

    multi_results: Dict[str, Dict[str, Any]] = {}
    spinner_msg = (
        "Đang phân tích sở thích, gợi ý điểm đến và kiểm định thực đơn an toàn..."
        if len(target_dests) == 1
        else f"Đang chấm điểm & kiểm định an toàn cho Top {len(target_dests)} điểm đến phù hợp..."
    )
    with st.spinner(spinner_msg):
        for cand_dest in target_dests:
            multi_results[cand_dest] = _fetch_single_destination_bundle(
                destination=cand_dest,
                mode=mode,
                final_tags=final_tags,
                user_text=user_text,
                duration_days=duration_days,
                total_budget=total_budget,
                top_k=top_k,
                group_size=group_size,
                combined_allergens=combined_allergens,
                max_budget_per_meal=max_budget_per_meal,
                raw_selected_tags=None if used_random_fallback else selected_tags,
            )

    primary_dest = target_dests[0]
    priority_place = st.session_state.pop("_priority_landmark", None)
    matching_priority = None
    if isinstance(priority_place, dict):
        prio_dest = str(priority_place.get("destination", "")).strip().casefold()
        if not prio_dest or prio_dest == primary_dest.strip().casefold():
            matching_priority = priority_place
            primary_bundle = multi_results.get(primary_dest)
            if isinstance(primary_bundle, dict):
                cur_rec = list(primary_bundle.get("rec_places") or [])
                p_id = str(priority_place.get("id") or priority_place.get("poi_id") or "").strip()
                p_name = str(priority_place.get("name", "")).strip().casefold()
                deduped = [
                    rp for rp in cur_rec
                    if str(rp.get("id") or "").strip() != p_id
                    and str(rp.get("name", "")).strip().casefold() != p_name
                ]
                primary_bundle["rec_places"] = [priority_place] + deduped

    st.session_state.is_submitted = True
    st.session_state.parsed_tags = final_tags
    st.session_state.parsed_from_text = new_from_text
    st.session_state.excluded_from_text = excluded_from_text
    st.session_state.tag_weights = calculate_tag_weights(mode, final_tags)
    st.session_state.used_random_fallback = used_random_fallback
    st.session_state.generated_schedule = None
    st.session_state.is_random_challenge = False
    st.session_state.random_challenge_meta = None
    st.session_state.last_saved_preference_id = None
    st.session_state.multi_dest_results = multi_results
    st.session_state.ranked_dest_cards = ranked_cards
    st.session_state.last_params = {
        "destination": primary_dest,
        "dest_scope": dest_scope,
        "dest_candidates": list(dest_candidates or []),
        "dest_region": dest_region,
        "mode": mode,
        "mode_label": selected_mode_label,
        "selected_tags": list(selected_tags),
        "duration_days": duration_days,
        "total_budget": total_budget,
        "group_size": group_size,
        "allergens": combined_allergens,
        "max_budget_per_meal": max_budget_per_meal,
        "user_text": user_text,
        "top_k": top_k,
    }
    _apply_preview_dest(primary_dest)
    _auto_seed_trip_selections(
        st.session_state.rec_places,
        st.session_state.safe_restaurants,
        duration_days,
        priority_place=matching_priority,
    )
    sched_data = _generate_official_schedule_for_current_selection(
        save_history=True,
        show_toast=False,
    )
    if isinstance(multi_results.get(primary_dest), dict):
        multi_results[primary_dest]["selected_places"] = dict(st.session_state.selected_places)
        multi_results[primary_dest]["selected_restaurants"] = dict(st.session_state.selected_restaurants)
        multi_results[primary_dest]["generated_schedule"] = sched_data

    # Dong bo lich su tim kiem len MongoDB (Module 4) khong chan luong chinh neu offline
    try:
        save_search_history(
            keyword=f"{primary_dest} ({selected_mode_label})",
            destination=primary_dest,
            search_type="place_recommendation",
            request_data={
                "destination": primary_dest,
                "mode": mode,
                "interests": st.session_state.parsed_tags,
                "duration_days": duration_days,
                "group_size": group_size,
                "allergies": combined_allergens,
                "max_budget_per_meal": max_budget_per_meal,
            },
            result_data={
                "places_count": len(st.session_state.rec_places),
                "safe_restaurants_count": len(st.session_state.safe_restaurants),
                "places": [p.get("name") for p in st.session_state.rec_places[:10]],
                "restaurants": [r.get("name") for r in st.session_state.safe_restaurants[:10]],
            },
            timeout=4,
        )
    except Exception:
        pass

    history_entry = {
        "timestamp": datetime.now().strftime("%H:%M:%S - %d/%m/%Y"),
        "params": dict(st.session_state.last_params),
        "parsed_tags": list(final_tags),
        "parsed_from_text": list(new_from_text),
        "excluded_from_text": list(excluded_from_text),
        "tag_weights": dict(st.session_state.tag_weights),
        "used_random_fallback": used_random_fallback,
        "validated_context": st.session_state.validated_context,
        "rec_places": list(st.session_state.rec_places),
        "all_dest_places": list(st.session_state.all_dest_places),
        "safe_restaurants": list(st.session_state.safe_restaurants),
        "restaurant_stats": dict(st.session_state.restaurant_stats),
        "local_foods": list(st.session_state.local_foods),
        "multi_dest_results": dict(multi_results),
        "ranked_dest_cards": list(ranked_cards),
        "preview_dest": primary_dest,
        "generated_schedule": sched_data,
        "is_random_challenge": False,
        "random_challenge_meta": None,
        "api_errors": dict(st.session_state.api_errors),
    }
    st.session_state.trip_history.insert(0, history_entry)
    st.session_state.trip_history = st.session_state.trip_history[:10]


def execute_random_challenge_pipeline(
    selected_mode_label: str,
    duration_days: int,
    total_budget: int,
    group_size: int,
    group_allergens: List[str],
    custom_allergens_text: str,
    max_budget_per_meal: int,
    exclude_destination: Optional[str] = None,
) -> None:
    """Chay luong Thu thach Ngau nhien Toan quoc (Module 4 + Module 2 An toan am thuc)."""
    combined_allergens: List[str] = list(group_allergens)
    if custom_allergens_text.strip():
        for raw_item in custom_allergens_text.split(","):
            clean_item = raw_item.strip()
            if clean_item and clean_item not in combined_allergens:
                combined_alg = clean_item
                combined_allergens.append(combined_alg)

    prev_meta = st.session_state.get("random_challenge_meta") or {}
    prev_dest = exclude_destination or prev_meta.get("destination")

    with st.spinner("Đang bốc thăm ngẫu nhiên tỉnh thành trên toàn quốc & kiểm định thực đơn an toàn..."):
        rc_res = fetch_random_challenge(
            destination=None,
            exclude_destination=prev_dest,
        )

        errors: Dict[str, str] = {}
        if rc_res["success"] and isinstance(rc_res.get("data"), dict):
            rc_data = rc_res["data"]
            picked_dest = str(rc_res.get("destination") or "Đà Nẵng").strip()
            rc_tags = list(rc_data.get("tags") or [])
            rc_fitness = float(rc_data.get("fitness") or 0.0)
            rc_places = list(rc_data.get("places") or [])

            all_places_res = fetch_places_by_destination(destination=picked_dest)
            all_dest_places = all_places_res["data"] if all_places_res["success"] else list(rc_places)

            safe_res = fetch_safe_restaurants(
                destination=picked_dest,
                group_allergens=combined_allergens,
                max_budget_per_person=max_budget_per_meal,
                group_size=group_size,
            )
            if safe_res["success"]:
                r_data = safe_res["data"]
                safe_restaurants = r_data.get("safe_restaurants", [])
                restaurant_stats = {
                    "total_candidates": r_data.get("total_candidates", 0),
                    "passed_count": r_data.get("passed_count", 0),
                    "pruned_unsafe_count": r_data.get("pruned_unsafe_count", 0),
                    "pruned_overbudget_count": r_data.get("pruned_overbudget_count", 0),
                }
            else:
                safe_restaurants = []
                restaurant_stats = {}
                errors["restaurants"] = safe_res["error"]

            foods_res = fetch_foods_by_destination(destination=picked_dest)
            local_foods = foods_res["data"] if foods_res["success"] else []
        else:
            picked_dest = str(prev_dest or st.session_state["trip_cfg"].get("destination") or "Đà Nẵng")
            rc_data = None
            rc_tags = []
            rc_fitness = 0.0
            rc_places = []
            all_dest_places = []
            safe_restaurants = []
            restaurant_stats = {}
            local_foods = []
            errors["places"] = rc_res.get("error") or "Không thể thực hiện Thử thách ngẫu nhiên."

    valid_tags = [t for t in rc_tags if t in SUPPORTED_TAGS]
    meta_info = {
        "destination": picked_dest,
        "tags": rc_tags,
        "fitness": rc_fitness,
    }

    st.session_state.is_submitted = True
    st.session_state.is_random_challenge = True
    st.session_state.random_challenge_result = rc_data
    st.session_state.random_challenge_meta = meta_info
    st.session_state.validated_context = None
    st.session_state.parsed_tags = list(rc_tags)
    st.session_state.parsed_from_text = []
    st.session_state.excluded_from_text = []
    st.session_state.tag_weights = {t: 1.0 for t in rc_tags}
    st.session_state.used_random_fallback = False
    st.session_state.rec_places = rc_places
    st.session_state.all_dest_places = all_dest_places
    st.session_state.safe_restaurants = safe_restaurants
    st.session_state.restaurant_stats = restaurant_stats
    st.session_state.local_foods = local_foods
    st.session_state.multi_dest_results = {}
    st.session_state.ranked_dest_cards = []
    st.session_state.preview_dest = picked_dest
    st.session_state.generated_schedule = None
    st.session_state.last_saved_preference_id = None
    st.session_state.api_errors = errors
    st.session_state.place_only_selected = False
    st.session_state.trip_cfg["destination"] = picked_dest
    st.session_state.trip_cfg["dest_scope"] = DEST_SCOPE_FIXED
    st.session_state.last_params = {
        "destination": picked_dest,
        "dest_scope": DEST_SCOPE_FIXED,
        "dest_candidates": [],
        "dest_region": REGION_FILTER_OPTIONS[0],
        "mode": "random",
        "mode_label": selected_mode_label,
        "selected_tags": valid_tags,
        "duration_days": int(duration_days),
        "total_budget": int(total_budget),
        "group_size": int(group_size),
        "allergens": combined_allergens,
        "max_budget_per_meal": int(max_budget_per_meal),
        "user_text": "",
        "top_k": max(5, len(rc_places)),
    }
    reset_live_filters(int(max_budget_per_meal))
    _auto_seed_trip_selections(
        rc_places,
        safe_restaurants,
        duration_days,
    )
    sched_data = None
    if rc_res["success"]:
        sched_data = _generate_official_schedule_for_current_selection(
            save_history=True,
            show_toast=False,
        )
        try:
            save_search_history(
                keyword=f"Random Challenge Toàn quốc: {picked_dest}",
                destination=picked_dest,
                search_type="random_challenge",
                request_data={
                    "destination": None,
                    "picked_destination": picked_dest,
                    "exclude_destination": prev_dest,
                    "allergies": combined_allergens,
                    "max_budget_per_meal": int(max_budget_per_meal),
                },
                result_data=rc_data or {},
                timeout=4,
            )
        except Exception:
            pass

        history_entry = {
            "timestamp": datetime.now().strftime("%H:%M:%S - %d/%m/%Y"),
            "params": dict(st.session_state.last_params),
            "parsed_tags": list(rc_tags),
            "parsed_from_text": [],
            "excluded_from_text": [],
            "tag_weights": dict(st.session_state.tag_weights),
            "used_random_fallback": False,
            "validated_context": None,
            "rec_places": list(rc_places),
            "all_dest_places": list(all_dest_places),
            "safe_restaurants": list(safe_restaurants),
            "restaurant_stats": dict(restaurant_stats),
            "local_foods": list(local_foods),
            "multi_dest_results": {},
            "ranked_dest_cards": [],
            "preview_dest": picked_dest,
            "generated_schedule": sched_data,
            "is_random_challenge": True,
            "random_challenge_meta": dict(meta_info),
            "api_errors": dict(errors),
        }
        st.session_state.trip_history.insert(0, history_entry)
        st.session_state.trip_history = st.session_state.trip_history[:10]
        st.toast(f"Đã quay trúng tỉnh: {picked_dest}!")


# ==============================================================================
# MODAL DIALOGS (CHI TIET DIA DIEM & HO SO AN TOAN Y TE)
# ==============================================================================
@st.dialog("Chi tiết điểm đến tham quan", width="large")
def show_place_detail_dialog(place: Dict[str, Any], tech_mode: bool = False) -> None:
    p_id = str(place.get("id") or place.get("poi_id") or "")
    name = place.get("name", "Điểm đến tham quan")
    dest = place.get("destination", "Việt Nam")
    meta = get_place_metadata(poi_id=p_id, name=name)

    rating = place.get("rating") or meta.get("rating", 0)
    category = str(place.get("category") or meta.get("category") or "sightseeing")
    score = place.get("score")
    matched_tags = place.get("matched_tags", [])
    tags = place.get("tags") or meta.get("tags", [])
    desc = (
        place.get("description")
        or meta.get("description")
        or place.get("subtitle")
        or "Thông tin mô tả đang được cập nhật."
    )
    ref_context = place.get("reference_context") or meta.get("reference_context", "")

    raw_img_src, active_img = get_place_image(
        name=name,
        destination=dest,
        poi_id=p_id,
        remote_url=place.get("image_url") or place.get("image", ""),
    )

    col_img, col_info = st.columns([46, 54], gap="large")
    with col_img:
        detail_img = raw_img_src or active_img
        if detail_img:
            st.image(detail_img, caption=f"{name} ({dest})", width="stretch")
        safe_id = html.escape(p_id or "N/A")
        safe_dest = html.escape(str(dest))
        safe_cat = html.escape(category)
        meta_lines = [
            "<div class='tm-meta-box'>",
            f"<strong>Tỉnh / Thành phố:</strong> {safe_dest}<br/>",
            f"<strong>Phân loại:</strong> {safe_cat}<br/>",
            f"<strong>Đánh giá thực khách:</strong> {html.escape(_format_rating_label(rating))}",
        ]
        if tech_mode:
            meta_lines.append(f"<br/><strong>Mã định danh POI:</strong> <code>{safe_id}</code>")
        meta_lines.append("</div>")
        st.markdown("".join(meta_lines), unsafe_allow_html=True)
        st.link_button(
            "Mở trên Google Maps",
            build_google_maps_url(name, dest),
            width="stretch",
        )

    with col_info:
        if score is not None:
            score_label = (
                f"ĐIỂM AI (COSINE): {score * 100:.1f}%"
                if tech_mode
                else f"Độ phù hợp: {score * 100:.0f}%"
            )
            st.badge(score_label, color="blue")
            st.progress(min(max(float(score), 0.0), 1.0))

        st.markdown(f"### {name}")
        st.markdown("#### Tổng quan trải nghiệm")
        st.write(desc)

        if ref_context and len(ref_context) > 20:
            st.markdown("#### Bối cảnh văn hóa & lịch sử")
            st.info(ref_context)

        if matched_tags:
            st.markdown("#### Lý do phù hợp với lựa chọn của bạn")
            with st.container(horizontal=True, wrap=True):
                for t in matched_tags:
                    st.badge(TAG_DISPLAY_LABELS.get(t, t), color="green")

        other_tags = [t for t in tags if t not in matched_tags]
        if other_tags:
            st.markdown("#### Đặc trưng khác của điểm đến")
            with st.container(horizontal=True, wrap=True):
                for t in other_tags[:8]:
                    st.badge(TAG_DISPLAY_LABELS.get(t, t), color="gray")

    st.divider()
    is_sel = (p_id or name) in st.session_state.selected_places
    btn_label = f"Bỏ chọn '{name}' khỏi lịch trình" if is_sel else f"Chọn '{name}' vào lịch trình"
    if st.button(btn_label, key=f"dlg_place_sel_{p_id or name}", type="primary", width="stretch"):
        toggle_place_selection(place)
        st.rerun()


@st.dialog("Hồ sơ Kiểm định An toàn Ẩm thực & Thực đơn", width="large")
def show_medical_dossier_dialog(restaurant: Dict[str, Any], tech_mode: bool = False) -> None:
    r_id = str(restaurant.get("id", ""))
    name = restaurant.get("name", "Nhà hàng")
    address = restaurant.get("address", "Đang cập nhật địa chỉ")
    rating = restaurant.get("rating", 4.5)
    cost = restaurant.get("avg_cost_per_person", 0)
    is_100 = restaurant.get("is_100_percent_safe", False)
    warning = restaurant.get("warning_note", "")
    source = restaurant.get("source", "") or "Cổng thông tin Du lịch & Ẩm thực địa phương"
    safe_dishes = restaurant.get("safe_dishes", [])
    unsafe_dishes = restaurant.get("unsafe_dishes", [])

    if is_100:
        st.badge("100% AN TOÀN Y TẾ", color="green")
    else:
        st.badge("AN TOÀN CÓ ĐIỀU KIỆN", color="orange")

    st.markdown(f"### {name}")
    st.markdown(
        f"**Địa chỉ:** {address} | **Đánh giá:** {rating} / 5.0 | **Chi phí ước tính:** {cost:,} VNĐ / người"
    )
    if tech_mode:
        st.caption(f"Nguồn dữ liệu kiểm chứng (Module 2): {source} | Mã nhà hàng: {r_id or 'N/A'}")
    else:
        st.caption(f"Nguồn tham khảo: {source}")
    st.link_button(
        "Mở nhà hàng trên Google Maps",
        build_google_maps_url(name, restaurant.get("destination", ""), address),
    )
    st.divider()

    c_cost, c_safe, c_unsafe = st.columns(3)
    with c_cost:
        st.metric("Chi phí bình quân", f"{cost:,} VNĐ", border=True)
    with c_safe:
        st.metric("Món an toàn đề xuất", f"{len(safe_dishes)} món", border=True)
    with c_unsafe:
        st.metric("Món cần kiêng cữ", f"{len(unsafe_dishes)} món", border=True)

    if warning:
        st.warning(f"Lưu ý an toàn thực phẩm: {warning}")

    col_l, col_r = st.columns(2)
    with col_l:
        st.markdown("#### Thực đơn an toàn (Có thể gọi món)")
        if safe_dishes:
            for d in safe_dishes:
                st.markdown(f"- **{d.get('dish_name')}** — `{d.get('price', 0):,} VNĐ`")
        else:
            st.write("Không có món an toàn được ghi nhận.")

    with col_r:
        st.markdown("#### Món cần tránh (Chứa chất gây dị ứng)")
        if unsafe_dishes:
            for d in unsafe_dishes:
                raw_matched = d.get("matched_allergens", [])
                matched_str = (
                    f"chứa: {', '.join(raw_matched)}"
                    if raw_matched
                    else "chứa thành phần dị ứng của đoàn"
                )
                reason_txt = d.get("reason") or ""
                st.markdown(
                    f"- **{d.get('dish_name')}** (`{d.get('price', 0):,} VNĐ`) — *{matched_str}*"
                )
                if reason_txt:
                    st.caption(f"  Chi tiết: {reason_txt}")
        else:
            st.info("Thực đơn hoàn toàn không xung đột với danh mục dị ứng của đoàn.")

    st.divider()
    is_sel = (r_id or name) in st.session_state.selected_restaurants
    btn_txt = f"Bỏ chọn '{name}'" if is_sel else f"Chọn '{name}' cho lịch trình đoàn"
    if st.button(btn_txt, key=f"dlg_rest_sel_{r_id or name}", type="primary", width="stretch"):
        toggle_restaurant_selection(restaurant)
        st.rerun()


# ==============================================================================
# HAM HIEN THI CHI TIET TUNG PHAN GIAO DIEN
# ==============================================================================
def render_hero_banner(
    dest: str,
    tech_mode: bool,
    rec_places: List[Dict[str, Any]],
    is_random_challenge: bool = False,
) -> None:
    """Ve banner diem den bang anh thuc te co scrim toi chuan tuong phan."""
    remote_hint = ""
    poi_hint = ""
    place_hint = ""
    if rec_places:
        poi_hint = str(rec_places[0].get("id", ""))
        place_hint = str(rec_places[0].get("name", ""))
        remote_hint = str(rec_places[0].get("image_url") or rec_places[0].get("image", ""))
    _, hero_src = get_place_image(name=place_hint, destination=dest, poi_id=poi_hint, remote_url=remote_hint)

    safe_dest = html.escape(dest)
    if is_random_challenge:
        eyebrow = (
            "TRAVELMATE AI · THỬ THÁCH NGẪU NHIÊN TOÀN QUỐC (MODULE 4 + MODULE 2)"
            if tech_mode
            else "TRAVELMATE AI · THỬ THÁCH NGẪU NHIÊN TOÀN QUỐC"
        )
        hero_title = f"Thử thách ngẫu nhiên: {safe_dest}"
        subtitle = (
            "Hệ thống vừa bốc thăm ngẫu nhiên điểm đến trên toàn quốc cùng tổ hợp trải nghiệm đa dạng, "
            "kết hợp kiểm định thực đơn tránh dị ứng và giữ trọn ngân sách cho cả đoàn."
        )
    elif tech_mode:
        eyebrow = "TRAVELMATE AI · PIPELINE TÍCH HỢP MODULE 1 + 2 + 3"
        hero_title = f"Kế hoạch du lịch thông minh: {safe_dest}"
        subtitle = (
            "Chuẩn hóa ngữ cảnh theo chế độ (Module 1), chấm điểm Weighted Cosine Similarity (Module 3) "
            "và cắt tỉa an toàn y tế cùng trần ngân sách (Module 2)."
        )
    else:
        eyebrow = "TRAVELMATE AI · TRỢ LÝ DU LỊCH & AN TOÀN ẨM THỰC"
        hero_title = f"Kế hoạch du lịch thông minh: {safe_dest}"
        subtitle = (
            "Gợi ý điểm tham quan phù hợp với phong cách chuyến đi kết hợp kiểm định thực đơn "
            "tránh dị ứng thực phẩm và giữ trọn ngân sách cho cả đoàn."
        )

    img_tag = (
        f"<img src='{html.escape(hero_src)}' onerror=\"this.style.display='none';\" alt='{safe_dest}' />"
        if hero_src
        else ""
    )
    hero_html = (
        f"<div class='tm-hero'>{img_tag}"
        f"<div class='tm-hero-scrim'>"
        f"<div class='tm-hero-eyebrow'>{eyebrow}</div>"
        f"<div class='tm-hero-title' role='heading' aria-level='1'>{hero_title}</div>"
        f"<p class='tm-hero-sub'>{html.escape(subtitle)}</p>"
        f"</div></div>"
    )
    st.markdown(hero_html, unsafe_allow_html=True)


def render_questionnaire_fields(
    destinations: List[str],
    tech_mode: bool,
) -> Dict[str, Any]:
    """Bo cau hoi thiet lap chuyen di day du ben trong hop thoai chon che do."""
    prefix = "dlg"
    st.markdown(
        "#### 1. Ngữ cảnh & Sở thích (Module 1)"
        if tech_mode
        else "#### 1. Phong cách & Sở thích chuyến đi"
    )

    selected_mode_label = st.selectbox(
        "Chế độ du lịch",
        options=list(MODE_OPTIONS.keys()),
        key=f"{prefix}_mode_label",
    )
    mode = MODE_OPTIONS[selected_mode_label]
    if mode == "random":
        st.caption("Hệ thống tự bốc thăm ngẫu nhiên 1 tỉnh/thành trên toàn quốc cùng tổ hợp trải nghiệm bất ngờ (Module 4).")
        st.info(
            "Chế độ Thử thách Ngẫu nhiên Toàn quốc: Bạn không cần chọn trước tỉnh/thành hay sở thích. "
            "Chỉ cần thiết lập thời gian, ngân sách và dị ứng thực phẩm bên dưới để hệ thống quay điểm đến bất ngờ."
        )
        dest_scope = DEST_SCOPE_FIXED
        destination = st.session_state["trip_cfg"].get("destination", destinations[0] if destinations else "Đà Nẵng")
        dest_candidates: List[str] = []
        dest_region: str = REGION_FILTER_OPTIONS[0]
        selected_tags: List[str] = list(st.session_state["trip_cfg"].get("interest_tags", []))
        user_text = ""
        word_count = 0
    else:
        if tech_mode:
            st.caption(f"{MODE_DESCRIPTIONS[mode]} {format_mode_weights_summary(mode)}")
        else:
            st.caption(MODE_DESCRIPTIONS[mode])

        fallback_dest = st.session_state["trip_cfg"].get("destination", "Đà Nẵng")
        if fallback_dest not in destinations and destinations:
            fallback_dest = destinations[0]

        if st.session_state.get(f"{prefix}_dest_scope") not in DEST_SCOPE_OPTIONS:
            st.session_state[f"{prefix}_dest_scope"] = st.session_state["trip_cfg"].get("dest_scope", DEST_SCOPE_FIXED)
        if st.session_state.get(f"{prefix}_dest_scope") not in DEST_SCOPE_OPTIONS:
            st.session_state[f"{prefix}_dest_scope"] = DEST_SCOPE_FIXED

        dest_scope = st.segmented_control(
            "Cách chọn điểm đến",
            options=DEST_SCOPE_OPTIONS,
            key=f"{prefix}_dest_scope",
            help="Chốt 1 tỉnh cố định, so sánh tối đa 3 tỉnh, hoặc để AI tự chấm điểm cả vùng để gợi ý Top 3.",
        ) or DEST_SCOPE_FIXED

        dest_candidates = []
        dest_region = st.session_state["trip_cfg"].get("dest_region", REGION_FILTER_OPTIONS[0])
        if dest_region not in REGION_FILTER_OPTIONS:
            dest_region = REGION_FILTER_OPTIONS[0]

        if dest_scope == DEST_SCOPE_FIXED:
            if f"{prefix}_destination" not in st.session_state or st.session_state[f"{prefix}_destination"] not in destinations:
                st.session_state[f"{prefix}_destination"] = fallback_dest
            destination = st.selectbox(
                "Tỉnh / Thành phố dự kiến",
                options=destinations,
                key=f"{prefix}_destination",
            )
        elif dest_scope == DEST_SCOPE_MULTI:
            if f"{prefix}_dest_candidates" not in st.session_state:
                saved_cands = [d for d in st.session_state["trip_cfg"].get("dest_candidates", []) if d in destinations][:3]
                st.session_state[f"{prefix}_dest_candidates"] = saved_cands
            dest_candidates = st.multiselect(
                "Chọn tối đa 3 tỉnh / thành phố muốn so sánh",
                options=destinations,
                max_selections=3,
                key=f"{prefix}_dest_candidates",
                help="Hệ thống sẽ chấm điểm và tạo bảng chuyển xem nhanh giữa các tỉnh bạn chọn.",
            )
            destination = dest_candidates[0] if dest_candidates else fallback_dest
        else:
            if st.session_state.get(f"{prefix}_dest_region") not in REGION_FILTER_OPTIONS:
                st.session_state[f"{prefix}_dest_region"] = dest_region
            dest_region = st.selectbox(
                "Khu vực muốn AI tìm kiếm",
                options=REGION_FILTER_OPTIONS,
                key=f"{prefix}_dest_region",
                help="AI sẽ lọc theo vùng miền và xếp hạng Top 3 tỉnh hợp sở thích nhất.",
            )
            destination = fallback_dest

        selected_tags = st.multiselect(
            "Sở thích & Trải nghiệm (21 nhãn chuẩn)" if tech_mode else "Sở thích & Trải nghiệm mong muốn",
            options=SUPPORTED_TAGS,
            format_func=lambda tag: TAG_DISPLAY_LABELS.get(tag, tag),
            key=f"{prefix}_interest_tags",
            on_change=_sync_quick_groups_from_interests,
            help="Chọn từ danh mục 21 nhãn du lịch chuẩn để AI xếp hạng điểm đến phù hợp nhất.",
        )

        with st.expander("Chọn nhanh theo nhóm chủ đề (21 nhãn)", expanded=False):
            for g_idx, (group_name, group_tags) in enumerate(GROUP_TAG_LIST):
                st.pills(
                    group_name,
                    options=group_tags,
                    selection_mode="multi",
                    format_func=lambda tag: TAG_DISPLAY_LABELS.get(tag, tag),
                    key=f"{prefix}_quick_group_{g_idx}",
                    on_change=_sync_interests_from_quick_group,
                    args=(g_idx, group_tags),
                )

        user_text = st.text_input(
            "Mô tả thêm mong muốn (tối đa 30 từ)",
            placeholder="VD: đi biển ăn hải sản nhưng không thích leo núi",
            key=f"{prefix}_user_text",
            help="Tự động nhận diện từ khóa đồng nghĩa và loại trừ ý định có cụm 'không thích / ghét'.",
        )
        word_count = count_words(user_text)
        if word_count > 30:
            st.error(f"Mô tả hiện có {word_count}/30 từ (vượt giới hạn 30 từ).")
        elif word_count > 0:
            st.caption(f"Độ dài mô tả: {word_count}/30 từ.")

        if dest_scope == DEST_SCOPE_AUTO:
            region_pool = get_destinations_by_region(dest_region, destinations)
            preview_tags, _, _ = parse_user_preferences(selected_tags, user_text)
            preview_ranked = rank_candidate_destinations(
                candidate_destinations=region_pool,
                interests=preview_tags,
                mode_weights=MODE_TAG_WEIGHT.get(mode, {}),
                top_n=3,
            )
            if preview_ranked:
                preview_summary = " · ".join(
                    f"{item['destination']} ({item['score'] * 100:.0f}%)"
                    for item in preview_ranked
                )
                st.info(
                    f"Xem trước Top 3 tỉnh gợi ý ({len(region_pool)} tỉnh thuộc {dest_region}): "
                    f"{preview_summary}"
                )
                destination = preview_ranked[0]["destination"]

    col_day, col_bud = st.columns([4, 6])
    with col_day:
        duration_days = st.number_input(
            "Số ngày đi",
            min_value=1,
            max_value=30,
            step=1,
            key=f"{prefix}_duration",
        )
    with col_bud:
        total_budget = st.number_input(
            "Tổng ngân sách (VNĐ)",
            min_value=100000,
            max_value=100000000,
            step=500000,
            key=f"{prefix}_budget",
        )

    st.divider()
    st.markdown(
        "#### 2. An toàn Y tế & Ngân sách (Module 2)"
        if tech_mode
        else "#### 2. Bảo vệ Dị ứng & Chi phí ăn uống"
    )

    group_size = st.number_input(
        "Quy mô đoàn (số người)",
        min_value=1,
        max_value=50,
        step=1,
        key=f"{prefix}_group_size",
    )

    group_allergens = st.multiselect(
        "Chất gây dị ứng cần tránh",
        options=COMMON_ALLERGENS,
        key=f"{prefix}_allergen_tags",
    )
    if group_allergens:
        with st.container(horizontal=True, wrap=True):
            for alg in group_allergens:
                st.badge(f"Cảnh báo dị ứng: {alg}", color="red")

    suggested_meal_budget = max(
        30000,
        int(round(total_budget / (max(1, group_size) * max(1, duration_days) * 2.5), -3)),
    )
    use_auto_budget = st.checkbox(
        f"Tự động tính trần bữa ăn (~{suggested_meal_budget:,} VNĐ)",
        key=f"{prefix}_use_auto_budget",
    )
    if use_auto_budget:
        max_budget_per_meal = suggested_meal_budget
        st.caption(f"Trần chi phí bữa ăn: {max_budget_per_meal:,} VNĐ / người.")
    else:
        max_budget_per_meal = st.number_input(
            "Trần chi phí / người / bữa (VNĐ)",
            min_value=30000,
            max_value=2000000,
            step=10000,
            key=f"{prefix}_max_meal_budget",
            help="Các quán có chi phí bình quân cao hơn mức này sẽ được tự động loại trừ.",
        )

    with st.expander("Tùy chọn mở rộng", expanded=False):
        custom_allergens_text = st.text_input(
            "Dị ứng bổ sung (cách nhau dấu phẩy)",
            placeholder="VD: mực, ghẹ, hột vịt",
            key=f"{prefix}_custom_allergens",
        )
        if mode == "random":
            top_k = int(st.session_state["trip_cfg"].get("top_k", 6))
        else:
            top_k = st.slider(
                "Số địa điểm gợi ý tối đa",
                min_value=3,
                max_value=15,
                step=1,
                key=f"{prefix}_top_k",
            )

    return {
        "mode_label": selected_mode_label,
        "mode": mode,
        "dest_scope": dest_scope,
        "destination": destination,
        "dest_candidates": list(dest_candidates),
        "dest_region": dest_region,
        "selected_tags": selected_tags,
        "user_text": user_text,
        "word_count": word_count,
        "duration_days": int(duration_days),
        "total_budget": int(total_budget),
        "group_size": int(group_size),
        "group_allergens": group_allergens,
        "use_auto_budget": bool(use_auto_budget),
        "max_budget_per_meal": int(max_budget_per_meal),
        "custom_allergens_text": custom_allergens_text,
        "top_k": int(top_k),
    }


@st.dialog(
    "Bảng câu hỏi hành trình & An toàn ẩm thực",
    width="large",
    on_dismiss=_on_preferences_dialog_dismiss,
)
def show_preferences_dialog(destinations: List[str]) -> None:
    active_tech = bool(st.session_state.get("sb_tech_mode", False))
    vals = render_questionnaire_fields(destinations=destinations, tech_mode=active_tech)
    st.divider()
    submit_label = (
        "Quay thử thách ngẫu nhiên"
        if vals["mode"] == "random"
        else "Tìm gợi ý & Lọc an toàn"
    )
    if st.button(submit_label, key="dlg_submit_btn", type="primary", width="stretch"):
        if vals["mode"] != "random":
            if vals["word_count"] > 30:
                st.error("Mô tả mong muốn vượt quá 30 từ. Vui lòng rút gọn trước khi gửi.")
                return
            if vals["dest_scope"] == DEST_SCOPE_MULTI and not vals["dest_candidates"]:
                st.warning("Vui lòng chọn ít nhất 1 tỉnh / thành phố muốn so sánh (tối đa 3).")
                return
            final_tags, _, _ = parse_user_preferences(vals["selected_tags"], vals["user_text"])
            if not final_tags:
                st.warning(
                    "Vui lòng chọn ít nhất một nhãn sở thích hoặc nhập mong muốn bằng văn bản "
                    "(hoặc chọn chế độ 'Thử thách ngẫu nhiên')."
                )
                return
        _save_dialog_vals_to_trip_cfg(vals)
        st.session_state["active_dialog_open"] = False
        st.session_state["auto_run_pending"] = True
        st.rerun()


def render_mode_selector_grid(current_mode_key: str, available_dests: List[str]) -> None:
    """Bang 4 che do du lich tuong tac (Solo / Couple / Family / Random) mo hop thoai cau hoi."""
    st.markdown("#### Chọn phong cách chuyến đi của bạn")
    st.caption("Bấm vào một chế độ bên dưới để mở bảng câu hỏi thiết lập hành trình và kiểm định dị ứng.")
    cols = st.columns(4, gap="medium")
    for col, card in zip(cols, MODE_CARDS):
        is_active = current_mode_key == card["key"]
        card_key = f"{'selected_card_' if is_active else 'mode_card_'}{card['key']}"
        with col:
            with st.container(border=True, key=card_key):
                with st.container(horizontal=True, wrap=True):
                    st.badge(card["badge"], color="primary" if is_active else "blue")
                    if is_active:
                        st.badge("Đang chọn", color="green")
                st.markdown(f"**{card['title']}**")
                st.markdown(f"<div class='tm-mode-desc'>{html.escape(card['desc'])}</div>", unsafe_allow_html=True)
                st.button(
                    f"Chọn {card['badge'].title()}",
                    key=f"mode_card_btn_{card['key']}",
                    type="primary" if is_active else "secondary",
                    width="stretch",
                    on_click=prepare_mode_dialog_callback,
                    args=(card["mode_label"], card["default_group"], available_dests),
                )


def render_selection_dock() -> None:
    """Thanh trang thai tom tat diem & quan da chon kem nut chuyen sang Tab 2."""
    n_places = len(st.session_state.selected_places)
    n_rests = len(st.session_state.selected_restaurants)
    with st.container(border=True):
        c_info, c_btn1, c_btn2 = st.columns([6, 2, 2], vertical_alignment="center")
        with c_info:
            if n_places == 0 and n_rests == 0:
                st.markdown(
                    "**Giỏ lịch trình hiện tại:** Chưa chọn địa điểm hoặc quán ăn nào. "
                    "Hãy chọn các thẻ bên dưới để đưa vào lịch trình."
                )
            else:
                st.markdown(
                    f"**Giỏ lịch trình hiện tại:** Đã chọn **{n_places} điểm tham quan** "
                    f"và **{n_rests} quán ăn an toàn**."
                )
        with c_btn1:
            st.button(
                "Chọn nhanh gợi ý đầu",
                key="dock_auto_pick",
                width="stretch",
                on_click=select_top_recommendations_callback,
                disabled=not (st.session_state.rec_places or st.session_state.safe_restaurants),
            )
        with c_btn2:
            st.button(
                "Mở Lịch trình chi tiết",
                key="dock_open_schedule",
                type="primary",
                width="stretch",
                on_click=switch_tab_callback,
                args=("Lịch trình chi tiết",),
            )


def render_destination_preview_strip(active_dest: str, tech_mode: bool = False) -> None:
    """Thanh chuyen xem nhanh giua Top 2-3 tinh/thanh pho da duoc AI cham diem hoac nguoi dung chon."""
    multi_results = st.session_state.get("multi_dest_results", {})
    ranked_cards = st.session_state.get("ranked_dest_cards", [])
    if len(multi_results) <= 1:
        return

    card_by_dest = {c["destination"]: c for c in ranked_cards}
    dest_keys = list(multi_results.keys())
    params = st.session_state.get("last_params", {})
    scope = params.get("dest_scope", DEST_SCOPE_AUTO)

    with st.container(border=True, key="dest_preview_strip"):
        if tech_mode:
            st.markdown(f"#### Bảng chuyển xem nhanh Top {len(dest_keys)} điểm đến (Frontend Ranking + Module 1/2/3)")
        else:
            st.markdown(f"#### So sánh & Xem trước Top {len(dest_keys)} tỉnh phù hợp nhất")

        if scope == DEST_SCOPE_AUTO:
            region_lbl = params.get("dest_region", REGION_FILTER_OPTIONS[0])
            st.caption(
                f"AI đã chấm điểm khu vực '{region_lbl}' theo sở thích và chế độ đi của bạn. "
                "Bấm từng tỉnh để xem trước địa điểm tham quan và quán ăn an toàn ngay lập tức."
            )
        else:
            st.caption("Bấm vào từng tỉnh bạn đã chọn để chuyển xem trước địa điểm và quán ăn an toàn ngay.")

        cols = st.columns(len(dest_keys), gap="medium")
        for idx, (col, d_name) in enumerate(zip(cols, dest_keys), 1):
            is_viewing = d_name == active_dest
            bundle = multi_results.get(d_name, {})
            rank_info = card_by_dest.get(d_name, {})
            score_val = float(rank_info.get("score", 0.0))
            matched_tags = list(rank_info.get("matched_tags", []))
            places_cnt = len(bundle.get("rec_places", []))
            safe_cnt = bundle.get("restaurant_stats", {}).get(
                "passed_count", len(bundle.get("safe_restaurants", []))
            )

            card_key = f"{'selected_card_' if is_viewing else 'dest_card_'}preview_{idx}"
            with col:
                with st.container(border=True, key=card_key):
                    with st.container(horizontal=True, wrap=True):
                        st.badge(f"Hạng {idx}", color="primary" if is_viewing else "blue")
                        if is_viewing:
                            st.badge("Đang xem", color="green")
                    st.markdown(f"**{d_name}**")
                    st.caption(
                        f"Phù hợp: {score_val * 100:.0f}% | {places_cnt} điểm · {safe_cnt} quán an toàn"
                    )
                    if matched_tags:
                        with st.container(horizontal=True, wrap=True):
                            for tag in matched_tags[:2]:
                                st.badge(TAG_DISPLAY_LABELS.get(tag, tag), color="gray")
                    st.button(
                        "Đang hiển thị" if is_viewing else f"Xem trước {d_name}",
                        key=f"preview_switch_btn_{idx}_{d_name}",
                        type="primary" if is_viewing else "secondary",
                        width="stretch",
                        disabled=is_viewing,
                        on_click=switch_preview_dest_callback,
                        args=(d_name,),
                    )


def _format_rating_label(raw_rating: Any) -> str:
    """Chuan hoa chuoi danh gia ve dang '4.6/5.0' tranh bi lap '/5/5.0' hoac nan."""
    clean = str(raw_rating or "").replace("/5.0", "").replace("/5", "").strip()
    if clean.lower() in ("", "nan", "none"):
        return "Đang cập nhật"
    return f"{clean}/5.0"


def render_place_card(
    place: Dict[str, Any],
    idx: int,
    active_dest: str,
    active_mode: str,
    tech_mode: bool,
    is_fallback: bool = False,
    key_prefix: str = "",
    show_dest_badge: bool = False,
    show_inline_content: bool = False,
) -> None:
    p_id = str(place.get("id", f"P_{idx}"))
    p_name = str(place.get("name", "Địa điểm tham quan"))
    p_dest = str(place.get("destination", active_dest))
    p_rating_str = _format_rating_label(place.get("rating", 0))
    p_desc = str(place.get("description") or "Chưa có mô tả chi tiết cho địa điểm này.")
    p_ref = str(place.get("reference_context") or "").strip()
    p_score = place.get("score")
    matched_tags = place.get("matched_tags", [])
    all_tags = place.get("tags", [])

    sel_key = p_id or p_name
    is_sel = sel_key in st.session_state.selected_places
    prefix = "selected_card_" if is_sel else "place_card_"
    scope_tag = key_prefix or ("fb" if is_fallback else "rec")
    card_key = f"{prefix}{scope_tag}_{idx}_{sel_key}"

    with st.container(border=True, key=card_key):
        _, active_img = get_place_image(
            name=p_name,
            destination=p_dest,
            poi_id=p_id,
            remote_url=place.get("image_url") or place.get("image", ""),
            use_thumbnail=True,
        )
        safe_name = html.escape(p_name)
        safe_dest = html.escape(p_dest)
        img_tag = (
            f"<img src='{html.escape(active_img)}' onerror=\"this.style.display='none';\" alt='{safe_name}' />"
            if active_img
            else ""
        )

        top_pills: List[str] = []
        if show_dest_badge:
            top_pills.append(f"<span class='tm-pill tm-pill-blue'>{safe_dest}</span>")
        if p_score is not None:
            score_lbl = f"Điểm AI: {p_score * 100:.1f}%" if tech_mode else f"Phù hợp {p_score * 100:.0f}%"
            top_pills.append(f"<span class='tm-pill tm-pill-primary'>{html.escape(score_lbl)}</span>")
        rating_pill = p_rating_str if p_rating_str == "Đang cập nhật" else f"Đánh giá {p_rating_str}"
        top_pills.append(f"<span class='tm-pill tm-pill-orange'>{html.escape(rating_pill)}</span>")
        if is_sel:
            top_pills.append("<span class='tm-pill tm-pill-green'>Đã chọn</span>")

        score_bar_html = ""
        if p_score is not None:
            pct = min(max(float(p_score), 0.0), 1.0) * 100.0
            score_bar_html = (
                f"<div class='tm-score-track'>"
                f"<div class='tm-score-fill' style='width:{pct:.1f}%;'></div>"
                f"</div>"
            )

        tag_pills: List[str] = []
        if not is_fallback:
            mode_boost_keys = set(MODE_TAG_WEIGHT.get(active_mode, {}).keys())
            matched_set = set(matched_tags)
            mode_matched = [t for t in all_tags if t in mode_boost_keys and t not in matched_set]
            other_tags = [t for t in all_tags if t not in matched_set and t not in mode_matched]

            for t in matched_tags[:2]:
                lbl = f"Khớp: {TAG_DISPLAY_LABELS.get(t, t)}"
                tag_pills.append(f"<span class='tm-pill tm-pill-green'>{html.escape(lbl)}</span>")
            for t in mode_matched[:2]:
                lbl = f"Theo chế độ: {TAG_DISPLAY_LABELS.get(t, t)}"
                tag_pills.append(f"<span class='tm-pill tm-pill-blue'>{html.escape(lbl)}</span>")
            if not matched_tags and not mode_matched:
                for t in other_tags[:2]:
                    lbl = TAG_DISPLAY_LABELS.get(t, t)
                    tag_pills.append(f"<span class='tm-pill tm-pill-gray'>{html.escape(lbl)}</span>")
            elif other_tags:
                lbl = TAG_DISPLAY_LABELS.get(other_tags[0], other_tags[0])
                tag_pills.append(f"<span class='tm-pill tm-pill-gray'>{html.escape(lbl)}</span>")

        tag_row_html = f"<div class='tm-badge-row'>{''.join(tag_pills)}</div>" if tag_pills else ""
        inline_ctx_html = (
            f"<div class='tm-inline-ctx'><strong>Bối cảnh văn hóa &amp; lịch sử:</strong> {html.escape(p_ref)}</div>"
            if show_inline_content and p_ref
            else ""
        )

        card_html = (
            f"<div class='place-photo-box'>"
            f"<div class='place-photo-fallback'>{safe_name}<br/><span style='font-weight:500;font-size:0.8rem;opacity:0.88;'>{safe_dest}</span></div>"
            f"{img_tag}</div>"
            f"<div class='tm-badge-row'>{''.join(top_pills)}</div>"
            f"<div class='place-card-title'>{safe_name}</div>"
            f"{score_bar_html}"
            f"<div class='place-card-desc'>{html.escape(p_desc)}</div>"
            f"{tag_row_html}"
            f"{inline_ctx_html}"
        )
        st.markdown(card_html, unsafe_allow_html=True)

        btn_p1, btn_p2 = st.columns(2)
        with btn_p1:
            st.button(
                "Xem chi tiết",
                key=f"p_det_{scope_tag}_{p_id}_{idx}",
                width="stretch",
                on_click=_open_place_detail_callback,
                args=(place,),
            )
        with btn_p2:
            sel_lbl = "Bỏ khỏi lịch trình" if is_sel else "Chọn điểm này"
            sel_type = "secondary" if is_sel else "primary"
            st.button(
                sel_lbl,
                key=f"p_sel_{scope_tag}_{p_id}_{idx}",
                type=sel_type,
                width="stretch",
                on_click=toggle_place_selection,
                args=(place,),
            )


def render_all_places_catalog_tab(
    all_places: List[Dict[str, Any]],
    active_mode: str,
    tech_mode: bool,
) -> None:
    """Tab tra cuu toan bo 315 diem den cung day du thong tin, anh, mo ta va boi canh van hoa."""
    total_count = len(all_places)
    total_provinces = len({str(p.get("destination", "")).strip() for p in all_places if p.get("destination")})
    full_content_count = sum(1 for p in all_places if p.get("description") and p.get("reference_context"))

    st.markdown(f"### Kho {total_count} điểm đến Việt Nam")
    if tech_mode:
        st.caption(
            "Nguồn dữ liệu: backend/data/places_enriched.json (315 POI đã chuẩn hóa 21 nhãn, đánh giá, mô tả và bối cảnh văn hóa)."
        )
    else:
        st.caption(
            "Tra cứu đầy đủ toàn bộ các điểm tham quan trên 64 tỉnh/thành — xem ảnh, mô tả, nội dung bối cảnh hoặc thêm trực tiếp vào lịch trình."
        )

    m1, m2, m3 = st.columns(3)
    with m1:
        st.metric("Tổng số địa danh", f"{total_count} điểm", border=True)
    with m2:
        st.metric("Phạm vi phủ sóng", f"{total_provinces} tỉnh / thành", border=True)
    with m3:
        st.metric("Có đầy đủ thông tin & nội dung", f"{full_content_count}/{total_count}", border=True)

    with st.container(border=True, key="catalog_filter_bar"):
        f_col1, f_col2, f_col3, f_col4 = st.columns([3, 2, 2, 2])
        with f_col1:
            cat_query = st.text_input(
                "Tìm kiếm từ khóa",
                placeholder="VD: Tràng An, Hội An, biển đảo, di tích...",
                key="cat_query",
                on_change=_reset_catalog_page_callback,
            )
        with f_col2:
            if st.session_state.get("cat_region") not in REGION_FILTER_OPTIONS:
                st.session_state["cat_region"] = REGION_FILTER_OPTIONS[0]
            cat_region = st.selectbox(
                "Khu vực",
                options=REGION_FILTER_OPTIONS,
                key="cat_region",
                on_change=_reset_catalog_province_callback,
            )
        with f_col3:
            region_base = filter_catalog_places(all_places, region_name=cat_region)
            province_options = ["Tất cả tỉnh thành"] + sorted(
                {str(p.get("destination", "")).strip() for p in region_base if p.get("destination")},
                key=str.casefold,
            )
            if st.session_state.get("cat_province") not in province_options:
                st.session_state["cat_province"] = "Tất cả tỉnh thành"
            cat_province = st.selectbox(
                "Tỉnh / Thành phố",
                options=province_options,
                key="cat_province",
                on_change=_reset_catalog_page_callback,
            )
        with f_col4:
            tag_options = ["Tất cả chủ đề"] + SUPPORTED_TAGS
            if st.session_state.get("cat_tag") not in tag_options:
                st.session_state["cat_tag"] = "Tất cả chủ đề"
            cat_tag = st.selectbox(
                "Chủ đề (21 nhãn)",
                options=tag_options,
                format_func=lambda t: t if t == "Tất cả chủ đề" else TAG_DISPLAY_LABELS.get(t, t),
                key="cat_tag",
                on_change=_reset_catalog_page_callback,
            )

    filtered = filter_catalog_places(
        places=all_places,
        search_query=cat_query,
        region_name=cat_region,
        province_name=cat_province,
        tag_filter=cat_tag,
        sort_mode=str(st.session_state.get("cat_sort", "Mặc định (P001–P315)")),
    )

    view_opts = ["Thẻ trực quan (Kèm ảnh)", "Bảng tổng hợp đầy đủ"]
    if st.session_state.get("cat_view_mode") not in view_opts:
        st.session_state["cat_view_mode"] = view_opts[0]
    sort_opts = ["Mặc định (P001–P315)", "Đánh giá cao nhất", "Tên A -> Z", "Theo tỉnh thành"]
    if st.session_state.get("cat_sort") not in sort_opts:
        st.session_state["cat_sort"] = sort_opts[0]

    v_col1, v_col2, v_col3 = st.columns([4, 3, 3], vertical_alignment="bottom")
    with v_col1:
        view_mode = st.segmented_control(
            "Kiểu hiển thị",
            options=view_opts,
            key="cat_view_mode",
        ) or view_opts[0]
    with v_col2:
        st.selectbox(
            "Sắp xếp kết quả",
            options=sort_opts,
            key="cat_sort",
            on_change=_reset_catalog_page_callback,
        )
    with v_col3:
        st.metric("Kết quả phù hợp", f"{len(filtered)} / {total_count} điểm")

    if not filtered:
        st.info("Không có địa điểm nào khớp bộ lọc hiện tại. Hãy thử đổi từ khóa hoặc chọn 'Toàn quốc (Cả 3 miền)'.")
        return

    if view_mode == view_opts[0]:
        opt_col1, opt_col2 = st.columns([3, 7], vertical_alignment="center")
        with opt_col1:
            page_size_opt = st.selectbox(
                "Số thẻ mỗi trang",
                options=[12, 24, 60, "Tất cả (toàn bộ)"],
                format_func=lambda v: f"{v} điểm / trang" if isinstance(v, int) else str(v),
                key="cat_page_size",
                on_change=_reset_catalog_page_callback,
            )
        with opt_col2:
            show_inline = st.checkbox(
                "Hiện sẵn toàn bộ nội dung văn hóa & lịch sử ngay trên từng thẻ",
                key="cat_inline_content",
                help="Bật nếu muốn đọc liền nội dung chi tiết trên danh sách mà không cần bấm mở hộp thoại.",
            )

        if isinstance(page_size_opt, int):
            total_pages = max(1, math.ceil(len(filtered) / page_size_opt))
            cur_page = min(max(1, int(st.session_state.get("cat_page_num", 1))), total_pages)
            st.session_state["cat_page_num"] = cur_page
            start_idx = (cur_page - 1) * page_size_opt
            end_idx = min(len(filtered), start_idx + page_size_opt)
            page_items = filtered[start_idx:end_idx]
        else:
            total_pages = 1
            cur_page = 1
            start_idx = 0
            end_idx = len(filtered)
            page_items = filtered

        st.caption(f"Đang hiển thị {start_idx + 1}–{end_idx} trên tổng {len(filtered)} điểm đến.")

        mode_boost_keys = set(MODE_TAG_WEIGHT.get(active_mode, {}).keys())
        selected_keys = set(st.session_state.selected_places.keys())
        card_payloads: List[Dict[str, Any]] = []
        for idx_offset, place_item in enumerate(page_items):
            p_id = str(place_item.get("id") or place_item.get("name") or f"P_{start_idx + idx_offset}")
            p_name = str(place_item.get("name", "Địa điểm tham quan"))
            p_dest = str(place_item.get("destination", ""))
            p_rating_str = _format_rating_label(place_item.get("rating", 0))
            rating_pill = p_rating_str if p_rating_str == "Đang cập nhật" else f"Đánh giá {p_rating_str}"
            p_desc = str(place_item.get("description") or "Chưa có mô tả chi tiết cho địa điểm này.")
            p_ref = str(place_item.get("reference_context") or "").strip()
            _, active_img = get_place_image(
                name=p_name,
                destination=p_dest,
                poi_id=p_id,
                remote_url=place_item.get("image_url") or place_item.get("image", ""),
                use_thumbnail=True,
            )
            all_tags = place_item.get("tags", []) or []
            mode_matched = [t for t in all_tags if t in mode_boost_keys]
            other_tags = [t for t in all_tags if t not in mode_boost_keys]
            tag_items: List[Dict[str, str]] = []
            for t in mode_matched[:2]:
                tag_items.append({"label": f"Theo chế độ: {TAG_DISPLAY_LABELS.get(t, t)}", "tone": "blue"})
            if not mode_matched:
                for t in other_tags[:2]:
                    tag_items.append({"label": TAG_DISPLAY_LABELS.get(t, t), "tone": "gray"})
            elif other_tags:
                tag_items.append({"label": TAG_DISPLAY_LABELS.get(other_tags[0], other_tags[0]), "tone": "gray"})
            card_payloads.append(
                {
                    "id": p_id,
                    "name": p_name,
                    "dest": p_dest,
                    "rating_pill": rating_pill,
                    "desc": p_desc,
                    "ref": p_ref,
                    "img_src": active_img,
                    "is_selected": p_id in selected_keys,
                    "tags": tag_items,
                }
            )

        catalog_grid = get_catalog_grid_component()
        catalog_grid(
            key="catalog_cards_grid",
            data={
                "cards": card_payloads,
                "show_inline": bool(show_inline),
                "mode": active_mode,
            },
            width="stretch",
            height="content",
            on_action_change=_handle_catalog_grid_action,
        )

        if total_pages > 1:
            p_prev, p_info, p_next = st.columns([2, 6, 2], vertical_alignment="center")
            with p_prev:
                st.button(
                    "Trang trước",
                    key="cat_prev_page_btn",
                    width="stretch",
                    disabled=cur_page <= 1,
                    on_click=_set_catalog_page_callback,
                    args=(cur_page - 1,),
                )
            with p_info:
                st.caption(f"Trang {cur_page} / {total_pages} ({len(filtered)} điểm đến)")
            with p_next:
                st.button(
                    "Trang sau",
                    key="cat_next_page_btn",
                    type="primary",
                    width="stretch",
                    disabled=cur_page >= total_pages,
                    on_click=_set_catalog_page_callback,
                    args=(cur_page + 1,),
                )
    else:
        table_rows = [
            {
                "Mã POI": p.get("id", ""),
                "Tên điểm đến": p.get("name", ""),
                "Tỉnh / Thành phố": p.get("destination", ""),
                "Đánh giá": _format_rating_label(p.get("rating", 0)),
                "Chủ đề": ", ".join(TAG_DISPLAY_LABELS.get(t, t) for t in p.get("tags", [])),
                "Mô tả ngắn": p.get("description", ""),
                "Nội dung chi tiết & Bối cảnh": p.get("reference_context", ""),
            }
            for p in filtered
        ]
        st.dataframe(table_rows, width="stretch", height=520, hide_index=True)

        csv_buf = io.StringIO()
        writer = csv.DictWriter(csv_buf, fieldnames=list(table_rows[0].keys()))
        writer.writeheader()
        writer.writerows(table_rows)

        pick_c1, pick_c2, pick_c3 = st.columns([5, 3, 2], vertical_alignment="bottom")
        with pick_c1:
            pick_indices = list(range(len(filtered)))
            picked_idx = st.selectbox(
                "Chọn nhanh điểm đến để xem ảnh & thêm vào lịch trình",
                options=pick_indices,
                format_func=lambda i: f"{filtered[i].get('id', '')} — {filtered[i].get('name', '')} ({filtered[i].get('destination', '')})",
                key="cat_table_pick_idx",
            )
        with pick_c2:
            if st.button("Mở thông tin & nội dung", key="cat_table_detail_btn", type="primary", width="stretch"):
                show_place_detail_dialog(filtered[picked_idx], tech_mode=tech_mode)
        with pick_c3:
            st.download_button(
                "Tải CSV",
                data=("\ufeff" + csv_buf.getvalue()).encode("utf-8"),
                file_name=f"travelmate_{len(filtered)}_diem_den.csv",
                mime="text/csv",
                width="stretch",
            )


def render_restaurant_card(
    restaurant: Dict[str, Any],
    idx: int,
    max_budget_per_meal: int,
    tech_mode: bool,
) -> None:
    r_id = str(restaurant.get("id", f"R_{idx}"))
    r_name = str(restaurant.get("name", "Nhà hàng"))
    r_addr = str(restaurant.get("address", "Đang cập nhật địa chỉ"))
    r_rating = restaurant.get("rating", 4.5)
    r_cost = int(restaurant.get("avg_cost_per_person", 0) or 0)
    is_100 = bool(restaurant.get("is_100_percent_safe", False))
    safe_dishes = restaurant.get("safe_dishes", [])
    unsafe_dishes = restaurant.get("unsafe_dishes", [])
    warning = str(restaurant.get("warning_note", "") or "")
    source = str(restaurant.get("source", "") or "Cổng thông tin Du lịch & Ẩm thực địa phương")

    sel_key = r_id or r_name
    is_sel = sel_key in st.session_state.selected_restaurants
    card_key = f"{'selected_card_' if is_sel else 'rest_card_'}{idx}_{sel_key}"

    with st.container(border=True, key=card_key):
        with st.container(horizontal=True, wrap=True):
            if is_100:
                st.badge("100% AN TOÀN Y TẾ", color="green")
            else:
                st.badge("AN TOÀN CÓ ĐIỀU KIỆN", color="orange")
            if max_budget_per_meal > 0 and r_cost <= max_budget_per_meal:
                saving_pct = round((1 - (r_cost / max_budget_per_meal)) * 100)
                if saving_pct >= 5:
                    st.badge(f"Thấp hơn trần {saving_pct}%", color="blue")
            if is_sel:
                st.badge("Đã chọn", color="green")

        st.markdown(f"#### {r_name}")
        st.caption(f"{r_addr} | {r_cost:,} VNĐ / người | Đánh giá: {r_rating} / 5.0")

        if tech_mode:
            st.caption(f"Nguồn kiểm chứng (Module 2): {source}")

        # Xem nhanh so mon an toan & 2 mon tieu bieu ngay tren the
        with st.container(horizontal=True, wrap=True):
            st.badge(f"{len(safe_dishes)} món an toàn", color="green")
            if unsafe_dishes:
                st.badge(f"{len(unsafe_dishes)} món cần tránh", color="red")
            for d in safe_dishes[:2]:
                d_name = d.get("dish_name", "")
                if d_name:
                    st.badge(d_name, color="gray")

        if warning:
            st.markdown(
                f"<div class='tm-warn-box'><strong>Lưu ý y tế:</strong> {html.escape(warning)}</div>",
                unsafe_allow_html=True,
            )

        with st.expander(f"Xem thực đơn đầy đủ ({len(safe_dishes)} món an toàn)"):
            col_s, col_u = st.columns(2)
            with col_s:
                st.markdown("**Món ăn an toàn cho đoàn:**")
                for d in safe_dishes:
                    st.write(f"- **{d.get('dish_name')}** — {d.get('price', 0):,} VNĐ")
            with col_u:
                if unsafe_dishes:
                    st.markdown("**Món cần kiêng (Chứa chất dị ứng):**")
                    for d in unsafe_dishes:
                        raw_matched = d.get("matched_allergens", [])
                        matched_text = (
                            f"chứa: {', '.join(raw_matched)}"
                            if raw_matched
                            else "chứa thành phần dị ứng của đoàn"
                        )
                        st.markdown(f"- **{d.get('dish_name')}** (*{matched_text}*)")
                else:
                    st.write("- Không có món xung đột với danh mục dị ứng.")

        btn_r1, btn_r2 = st.columns(2)
        with btn_r1:
            if st.button("Hồ sơ an toàn & Thực đơn", key=f"dossier_{r_id}_{idx}", width="stretch"):
                show_medical_dossier_dialog(restaurant, tech_mode=tech_mode)
        with btn_r2:
            select_label = "Bỏ khỏi danh sách" if is_sel else "Chọn quán ăn này"
            btn_type = "secondary" if is_sel else "primary"
            if st.button(select_label, key=f"sel_{r_id}_{idx}", type=btn_type, width="stretch"):
                toggle_restaurant_selection(restaurant)
                st.rerun()


def build_itinerary_text_summary(
    p_info: Dict[str, Any],
    sel_places: List[Dict[str, Any]],
    sel_restaurants: List[Dict[str, Any]],
) -> str:
    days = max(1, int(p_info.get("duration_days", 1)))
    lines = [
        f"KE HOACH DU LICH THONG MINH - {p_info.get('destination', '')}",
        f"Che do: {p_info.get('mode_label', '')} | Thoi gian: {days} ngay | Quy mo: {p_info.get('group_size', 1)} nguoi",
        f"Tong ngan sach: {p_info.get('total_budget', 0):,} VND | Tran bua an: {p_info.get('max_budget_per_meal', 0):,} VND/nguoi",
        f"Di ung phong ngua: {', '.join(p_info.get('allergens', [])) or 'Khong co'}",
        "",
        "=== DIEM THAM QUAN DA CHON ===",
    ]
    if sel_places:
        for idx, p in enumerate(sel_places, 1):
            lines.append(f"{idx}. {p.get('name')} ({p.get('destination')}) - Danh gia: {p.get('rating', 0)}/5.0")
    else:
        lines.append("(Chua chon diem tham quan)")

    lines.append("")
    lines.append("=== QUAN AN AN TOAN DA CHON ===")
    if sel_restaurants:
        for idx, r in enumerate(sel_restaurants, 1):
            safe_str = ", ".join(str(d.get("dish_name", "")) for d in r.get("safe_dishes", [])[:4])
            lines.append(
                f"{idx}. {r.get('name')} - {r.get('address')} | {r.get('avg_cost_per_person', 0):,} VND/nguoi | Mon an toan: {safe_str}"
            )
    else:
        lines.append("(Chua chon quan an)")

    return "\n".join(lines)


def render_official_schedule_section(
    p_info: Dict[str, Any],
    sel_places: List[Dict[str, Any]],
    sel_restaurants: List[Dict[str, Any]],
    tech_mode: bool,
    key_prefix: str,
    show_open_schedule_tab_btn: bool = False,
) -> None:
    """Hien thi khoi Lich trinh de xuat theo ngay (tich hop du lieu Module 1, 2, 3, 4) dung chung."""
    dest_name = str(p_info.get("destination", "") or "Việt Nam")
    mode_key = str(p_info.get("mode", "family") or "family")
    days_count = max(1, int(p_info.get("duration_days", 1) or 1))
    group_cnt = max(1, int(p_info.get("group_size", 1) or 1))
    allergens_list = [str(a) for a in (p_info.get("allergens") or []) if str(a).strip()]

    st.markdown(
        "#### Lịch trình đề xuất theo ngày (Tích hợp Module 1 · 2 · 3 · 4 Scheduler)"
        if tech_mode
        else "#### Lịch trình đề xuất theo ngày"
    )

    with st.container(horizontal=True, wrap=True):
        st.badge(f"Chế độ: {mode_key.upper()}", color="blue")
        st.badge(f"Điểm đến: {dest_name}", color="primary")
        st.badge(f"{days_count} ngày · {group_cnt} khách", color="gray")
        if allergens_list:
            st.badge(f"Tránh dị ứng: {', '.join(allergens_list)}", color="red")

    if show_open_schedule_tab_btn:
        b1, b2, b3 = st.columns([4, 3, 3], vertical_alignment="center")
    else:
        b1, b2 = st.columns([5, 5], vertical_alignment="center")
        b3 = None

    with b1:
        if st.button(
            "Cập nhật lịch trình theo lựa chọn",
            key=f"{key_prefix}_regen_btn",
            type="primary",
            width="stretch",
            disabled=not (sel_places or sel_restaurants),
        ):
            with st.spinner("Đang tạo / cập nhật lịch trình chi tiết theo ngày..."):
                _generate_official_schedule_for_current_selection(
                    save_history=True,
                    show_toast=True,
                )
            st.rerun()

    with b2:
        summary_txt = build_itinerary_text_summary(p_info, sel_places, sel_restaurants)
        st.download_button(
            "Tải tóm tắt (.txt)",
            data=summary_txt.encode("utf-8"),
            file_name=f"lich_trinh_{dest_name.lower().replace(' ', '_')}.txt",
            mime="text/plain",
            key=f"{key_prefix}_dl_txt_btn",
            width="stretch",
        )

    if b3 is not None:
        with b3:
            st.button(
                "Tùy chỉnh chi tiết lịch trình",
                key=f"{key_prefix}_open_tab_btn",
                type="secondary",
                width="stretch",
                on_click=switch_tab_callback,
                args=("Lịch trình chi tiết",),
            )

    sched_err = (st.session_state.get("api_errors") or {}).get("scheduler")
    if sched_err:
        st.error(
            f"Không thể tạo lịch trình theo ngày từ Backend: {sched_err}. "
            "Vui lòng thử bấm 'Cập nhật lịch trình theo lựa chọn'."
        )

    gen_sched = st.session_state.get("generated_schedule")
    if isinstance(gen_sched, dict) and gen_sched.get("schedule"):
        st.caption(
            f"Tổng số ngày: {gen_sched.get('total_days', days_count)} | "
            f"Tổng hoạt động đã xếp: {gen_sched.get('total_activities', 0)}"
        )
        for day_item in gen_sched.get("schedule", []):
            day_num = day_item.get("day", 1)
            activities = day_item.get("activities", [])
            with st.container(border=True):
                st.markdown(f"**Ngày {day_num}** ({len(activities)} hoạt động)")
                if not activities:
                    st.caption("Tự do nghỉ ngơi hoặc khám phá ẩm thực địa phương.")
                for act_idx, act in enumerate(activities, start=1):
                    act_type = act.get("type", "place")
                    act_name = act.get("name", "Hoạt động")
                    act_dest = act.get("destination") or dest_name
                    act_addr = act.get("address", "")
                    ac1, ac2 = st.columns([8, 2], vertical_alignment="center")
                    with ac1:
                        if act_type == "restaurant":
                            safe_dishes_list = act.get("safe_dishes", [])
                            dish_names = ", ".join(
                                d.get("dish_name", "") for d in safe_dishes_list[:4] if isinstance(d, dict)
                            )
                            st.markdown(f"{act_idx}. **Nhà hàng an toàn:** {act_name}")
                            st.caption(
                                f"{act_addr or act_dest} · {int(act.get('avg_cost_per_person', 0) or 0):,}đ/người"
                                + (f" · Món an toàn: {dish_names}" if dish_names else "")
                            )
                        else:
                            st.markdown(f"{act_idx}. **Tham quan:** {act_name}")
                            st.caption(
                                f"{act_dest} · Đánh giá: {_format_rating_label(act.get('rating', 0))}"
                            )
                    with ac2:
                        st.link_button(
                            "Google Maps",
                            build_google_maps_url(act_name, act_dest, act_addr),
                            width="stretch",
                        )

        rem_places = gen_sched.get("remaining_places", [])
        if rem_places:
            with st.expander(f"Địa điểm dự phòng chưa xếp lịch ({len(rem_places)} điểm)"):
                for rp in rem_places:
                    st.write(f"- {rp.get('name')} ({rp.get('destination', dest_name)})")
    else:
        if not sel_places and not sel_restaurants:
            st.info(
                "Hãy chọn ít nhất 1 địa điểm hoặc quán ăn để hệ thống lên lịch trình theo ngày."
            )
        else:
            st.caption(
                "Bản phân bổ nháp. Nhấn 'Cập nhật lịch trình theo lựa chọn' ở trên để xếp lịch chính thức từ Backend."
            )
            preview_days = min(days_count, 5)
            for d_idx in range(preview_days):
                morning_p = sel_places[(d_idx * 2) % len(sel_places)] if sel_places else None
                afternoon_p = sel_places[(d_idx * 2 + 1) % len(sel_places)] if len(sel_places) > 1 else None
                lunch_r = sel_restaurants[d_idx % len(sel_restaurants)] if sel_restaurants else None
                dinner_r = sel_restaurants[(d_idx + 1) % len(sel_restaurants)] if len(sel_restaurants) > 1 else lunch_r

                with st.container(border=True):
                    st.markdown(f"**Ngày {d_idx + 1}**")
                    dc1, dc2, dc3, dc4 = st.columns(4)
                    with dc1:
                        st.caption("Sáng (Tham quan)")
                        st.write(morning_p.get("name") if morning_p else "Tự do nghỉ ngơi")
                    with dc2:
                        st.caption("Trưa (Ẩm thực an toàn)")
                        st.write(lunch_r.get("name") if lunch_r else "Chưa gán quán")
                    with dc3:
                        st.caption("Chiều (Tham quan)")
                        st.write(afternoon_p.get("name") if afternoon_p else "Khám phá tự do")
                    with dc4:
                        st.caption("Tối (Ẩm thực an toàn)")
                        st.write(dinner_r.get("name") if dinner_r else "Chưa gán quán")


# ==============================================================================
# KHOI TAO TRANG THAI & SIDEBAR DIEU KHIEN NHANH (LIVE CONTROL RAIL)
# ==============================================================================
destinations_list = load_destinations_safe()
init_session_state(destinations_list)
backend_online = check_backend_connection()
trip_cfg = dict(st.session_state["trip_cfg"])


def _build_active_params_from_cfg() -> Dict[str, Any]:
    cfg = st.session_state["trip_cfg"]
    mode_lbl = cfg.get("mode_label", list(MODE_OPTIONS.keys())[0])
    combined_alg: List[str] = list(cfg.get("allergen_tags", []))
    raw_custom = str(cfg.get("custom_allergens", "") or "")
    for item in raw_custom.split(","):
        clean = item.strip()
        if clean and clean not in combined_alg:
            combined_alg.append(clean)
    return {
        "destination": cfg.get("destination", destinations_list[0] if destinations_list else "Đà Nẵng"),
        "dest_scope": cfg.get("dest_scope", DEST_SCOPE_FIXED),
        "dest_candidates": list(cfg.get("dest_candidates", [])),
        "dest_region": cfg.get("dest_region", REGION_FILTER_OPTIONS[0]),
        "mode": MODE_OPTIONS.get(mode_lbl, "family"),
        "mode_label": mode_lbl,
        "duration_days": int(cfg.get("duration", 3)),
        "total_budget": int(cfg.get("budget", 6000000)),
        "group_size": int(cfg.get("group_size", 4)),
        "allergens": combined_alg,
        "max_budget_per_meal": int(cfg.get("max_meal_budget", 150000)),
        "user_text": cfg.get("user_text", ""),
        "top_k": int(cfg.get("top_k", 6)),
    }


# ------------------------------------------------------------------------------
# THUC THI PIPELINE KHI CHON PRESET HOAC SUBMIT TU HOP THOAI CAU HOI
# ------------------------------------------------------------------------------
auto_run = bool(st.session_state.get("auto_run_pending", False))
st.session_state["auto_run_pending"] = False
if auto_run:
    st.session_state["main_tab"] = "Trang chủ"
    cur_cfg = st.session_state["trip_cfg"]
    cur_mode_label = cur_cfg.get("mode_label", list(MODE_OPTIONS.keys())[0])
    cur_mode_key = MODE_OPTIONS.get(cur_mode_label, "family")
    if cur_mode_key == "random":
        excl_dest = st.session_state.pop("_random_exclude_dest", None)
        execute_random_challenge_pipeline(
            selected_mode_label=cur_mode_label,
            duration_days=int(cur_cfg.get("duration", 3)),
            total_budget=int(cur_cfg.get("budget", 6000000)),
            group_size=int(cur_cfg.get("group_size", 2)),
            group_allergens=list(cur_cfg.get("allergen_tags", [])),
            custom_allergens_text=str(cur_cfg.get("custom_allergens", "") or ""),
            max_budget_per_meal=int(cur_cfg.get("max_meal_budget", 150000)),
            exclude_destination=excl_dest,
        )
    else:
        execute_travel_pipeline(
            destination=cur_cfg["destination"],
            mode=cur_mode_key,
            selected_mode_label=cur_mode_label,
            selected_tags=list(cur_cfg.get("interest_tags", [])),
            user_text=cur_cfg.get("user_text", ""),
            duration_days=int(cur_cfg.get("duration", 3)),
            total_budget=int(cur_cfg.get("budget", 6000000)),
            top_k=int(cur_cfg.get("top_k", 6)),
            group_size=int(cur_cfg.get("group_size", 4)),
            group_allergens=list(cur_cfg.get("allergen_tags", [])),
            custom_allergens_text=str(cur_cfg.get("custom_allergens", "") or ""),
            max_budget_per_meal=int(cur_cfg.get("max_meal_budget", 150000)),
            dest_scope=cur_cfg.get("dest_scope", DEST_SCOPE_FIXED),
            dest_candidates=list(cur_cfg.get("dest_candidates", [])),
            dest_region=cur_cfg.get("dest_region", REGION_FILTER_OPTIONS[0]),
            available_dests=destinations_list,
        )


with st.sidebar:
    if not _LOGO_SVG_PATH.exists():
        st.markdown("### TravelMate AI")
    tech_mode = bool(st.session_state.get("sb_tech_mode", False))
    if backend_online:
        st.badge("Backend API: Sẵn sàng (8000)" if tech_mode else "Hệ thống sẵn sàng", color="green")
    else:
        st.badge("Backend API: Mất kết nối (8000)" if tech_mode else "Chưa kết nối máy chủ", color="red")

    active_sb_params = st.session_state.last_params or _build_active_params_from_cfg()
    sb_dest = active_sb_params["destination"]
    sb_mode_lbl = active_sb_params.get("mode_label", MODE_LABELS_BY_KEY.get(active_sb_params["mode"], ""))
    sb_days = int(active_sb_params.get("duration_days", 3))
    sb_group = int(active_sb_params.get("group_size", 4))
    sb_budget = int(active_sb_params.get("total_budget", 6000000))
    sb_meal_cap = int(active_sb_params.get("max_budget_per_meal", 150000))
    sb_allergens = list(active_sb_params.get("allergens", []))
    sb_multi_count = len(st.session_state.get("multi_dest_results", {}))

    # Khoi 1: Ho so chuyen di dang ap dung + Canh bao di ung bang st.badge do chuan Streamlit
    with st.container(border=True):
        st.markdown("**Hồ sơ chuyến đi hiện tại**")
        if st.session_state.is_submitted and st.session_state.get("is_random_challenge"):
            st.caption(f"Trúng thưởng ngẫu nhiên: {sb_dest} · Thử thách toàn quốc")
        elif not st.session_state.is_submitted and active_sb_params.get("mode") == "random":
            st.caption("Ngẫu nhiên toàn quốc · Thử thách ngẫu nhiên")
        elif st.session_state.is_submitted and sb_multi_count > 1:
            st.caption(f"Đang xem: {sb_dest} (1/{sb_multi_count} nơi gợi ý) · {sb_mode_lbl}")
        else:
            st.caption(f"{sb_dest} · {sb_mode_lbl}")
        st.caption(f"{sb_days} ngày · {sb_group} khách | Tổng: {sb_budget:,}đ")
        if sb_allergens:
            with st.container(horizontal=True, wrap=True):
                for alg in sb_allergens:
                    st.badge(f"Dị ứng: {alg}", color="red")
        else:
            st.badge("Không có dị ứng", color="gray")

        st.button(
            "Chỉnh sửa thiết lập chuyến đi",
            key="sb_edit_setup_btn",
            type="secondary",
            width="stretch",
            on_click=reopen_dialog_callback,
            args=(destinations_list,),
        )

    # Khoi 2: Bo loc nhanh ket qua truc tiep (Live Post-Filters)
    with st.container(border=True):
        st.markdown("**Bộ lọc nhanh kết quả**")
        if not st.session_state.is_submitted:
            st.caption("Các bộ lọc nhanh theo giá bữa, đánh giá và Vibe sẽ tự mở ngay sau khi tìm kiếm.")
        else:
            slider_upper = max(500000, sb_meal_cap)
            if int(st.session_state.get("flt_meal_cap", sb_meal_cap)) > slider_upper:
                st.session_state["flt_meal_cap"] = slider_upper

            st.slider(
                "Trần chi phí bữa ăn (VNĐ)",
                min_value=30000,
                max_value=slider_upper,
                step=10000,
                key="flt_meal_cap",
                help="Thu hẹp nhanh các quán ăn theo ngân sách mỗi người.",
            )
            st.segmented_control(
                "Đánh giá tối thiểu",
                options=[0.0, 4.0, 4.5],
                format_func=lambda v: "Tất cả" if v == 0.0 else f">= {v:.1f}",
                key="flt_min_rating",
            )
            st.checkbox(
                "Chỉ hiện quán 100% an toàn tuyệt đối",
                key="flt_only_100_safe",
            )
            st.pills(
                "Lọc nhanh theo Vibe",
                options=SIDEBAR_VIBE_OPTIONS,
                selection_mode="multi",
                format_func=lambda t: TAG_DISPLAY_LABELS.get(t, t),
                key="flt_vibe_tags",
            )
            if (
                int(st.session_state.get("flt_meal_cap", sb_meal_cap)) < sb_meal_cap
                or float(st.session_state.get("flt_min_rating", 0.0)) > 0.0
                or bool(st.session_state.get("flt_only_100_safe", False))
                or bool(st.session_state.get("flt_vibe_tags", []))
            ):
                st.button(
                    "Đặt lại bộ lọc nhanh",
                    key="sb_reset_filters_btn",
                    width="stretch",
                    on_click=reset_live_filters,
                    args=(sb_meal_cap,),
                )

    # Khoi 3: Du toan ngan sach & Gio hanh trinh mini
    sel_places_sb = list(st.session_state.selected_places.values())
    sel_rests_sb = list(st.session_state.selected_restaurants.values())
    with st.container(border=True):
        st.markdown("**Ngân sách & Giỏ hành trình**")
        st.caption(f"Đã chọn: {len(sel_places_sb)} điểm đến · {len(sel_rests_sb)} quán ăn")
        if sel_rests_sb:
            avg_cost_sb = sum(int(r.get("avg_cost_per_person", 0) or 0) for r in sel_rests_sb) / len(sel_rests_sb)
            est_food_sb = int(avg_cost_sb * max(1, sb_group) * max(1, sb_days) * 2)
            ratio_sb = min(1.0, est_food_sb / max(1, sb_budget))
            st.progress(
                ratio_sb,
                text=f"Dự toán ăn uống: {est_food_sb:,}đ / {sb_budget:,}đ ({ratio_sb * 100:.0f}%)",
            )
            if est_food_sb > sb_budget:
                st.warning("Dự toán chi phí ăn uống đang vượt tổng ngân sách.")

        for p_item in sel_places_sb[:2]:
            st.caption(f"• Tham quan: {p_item.get('name')}")
        for r_item in sel_rests_sb[:2]:
            st.caption(f"• Ẩm thực: {r_item.get('name')}")

        st.button(
            "Xem Lịch trình chi tiết",
            key="sb_open_schedule_btn",
            type="primary",
            width="stretch",
            on_click=switch_tab_callback,
            args=("Lịch trình chi tiết",),
        )

    # Khoi 4: Kho du lieu toan bo 315 diem den (Thong tin & Noi dung chi tiet)
    all_catalog_places = load_all_places()
    catalog_total = len(all_catalog_places)
    with st.container(border=True):
        st.markdown(f"**Kho {catalog_total} Điểm đến Việt Nam**")
        st.caption(
            f"Tra cứu danh mục toàn bộ {catalog_total} địa danh trên 64 tỉnh thành kèm ảnh, mô tả và bối cảnh."
        )
        st.button(
            f"Xem toàn bộ {catalog_total} điểm đến",
            key="sb_open_catalog_btn",
            type="secondary",
            width="stretch",
            on_click=switch_tab_callback,
            args=(TAB_CATALOG,),
        )

    # Khoi 5: Tien ich chan Sidebar
    st.divider()
    st.toggle(
        "Chế độ Kỹ thuật / Demo Đồ án",
        key="sb_tech_mode",
        help="Bật để xem nhãn Module 1/2/3/4, Cosine Similarity, API endpoints và JSON bàn giao.",
    )
    st.button(
        "Tạo chuyến đi mới (Làm mới)",
        key="sb_reset_trip_btn",
        width="stretch",
        on_click=reset_trip_callback,
        args=(destinations_list,),
    )


# ==============================================================================
# KHUNG 4 TAB CHINH (STREAMLIT 1.66 STATEFUL TABS)
# ==============================================================================
tab_home, tab_catalog, tab_schedule, tab_history = st.tabs(
    TAB_LABELS,
    key="main_tab",
    on_change="rerun",
)
tech_mode = bool(st.session_state.get("sb_tech_mode", False))
_pending_detail_place = st.session_state.pop("_pending_detail_place", None)
if _pending_detail_place is not None:
    show_place_detail_dialog(_pending_detail_place, tech_mode=tech_mode)


# ------------------------------------------------------------------------------
# TAB 1: TRANG CHU (TONG HOP DIEM DEN & QUAN AN AN TOAN)
# ------------------------------------------------------------------------------
if tab_home.open is not False:
    with tab_home:
        active_params = st.session_state.last_params or _build_active_params_from_cfg()
        active_dest = active_params["destination"]
        is_random_mode_result = bool(st.session_state.is_submitted and st.session_state.get("is_random_challenge"))

        render_hero_banner(
            dest=active_dest,
            tech_mode=tech_mode,
            rec_places=st.session_state.rec_places if st.session_state.is_submitted else [],
            is_random_challenge=is_random_mode_result,
        )

        # Bang chon 4 che do du lich (Solo / Couple / Family / Random) mo hop thoai cau hoi
        # Hien thi "Dang chon" theo trip_cfg de khi bam Solo/Couple/Family/Random the doi trang thai tuc thi
        selected_cfg_mode_key = MODE_OPTIONS.get(
            st.session_state["trip_cfg"].get("mode_label", ""),
            active_params["mode"],
        )
        render_mode_selector_grid(current_mode_key=selected_cfg_mode_key, available_dests=destinations_list)

        if not st.session_state.is_submitted:
            st.markdown("#### Trải nghiệm nhanh trong 1 lần bấm")
            preset_cols = st.columns(3, gap="medium")
            for p_col, preset in zip(preset_cols, QUICK_PRESETS):
                with p_col:
                    with st.container(border=True):
                        st.markdown(f"**{preset['title']}**")
                        st.caption(preset["desc"])
                        st.button(
                            "Khám phá ngay",
                            key=f"preset_btn_{preset['id']}",
                            type="primary",
                            width="stretch",
                            on_click=apply_preset_callback,
                            args=(preset, destinations_list),
                        )

            sh_c1, sh_c2 = st.columns([7, 3], vertical_alignment="bottom")
            with sh_c1:
                st.markdown("#### Một số điểm đến nổi bật tại Việt Nam")
            with sh_c2:
                st.button(
                    f"Xem tất cả {catalog_total} điểm đến",
                    key="welcome_open_catalog_btn",
                    type="secondary",
                    width="stretch",
                    on_click=switch_tab_callback,
                    args=(TAB_CATALOG,),
                )
            landmarks = get_showcase_landmarks()
            if landmarks:
                lm_cols = st.columns(len(landmarks), gap="medium")
                for col, lm in zip(lm_cols, landmarks):
                    with col:
                        with st.container(border=True):
                            if lm["image_src"]:
                                safe_lm_name = html.escape(lm["name"])
                                st.markdown(
                                    f"<div class='place-photo-box' style='height:145px;'>"
                                    f"<div class='place-photo-fallback'>{safe_lm_name}</div>"
                                    f"<img src='{html.escape(lm['image_src'])}' onerror=\"this.style.display='none';\" alt='{safe_lm_name}' />"
                                    f"</div>",
                                    unsafe_allow_html=True,
                                )
                            st.markdown(f"**{lm['name']}**")
                            st.markdown(
                                f"<div class='tm-mode-desc'>{html.escape(lm['destination'])} — {html.escape(lm['subtitle'])}</div>",
                                unsafe_allow_html=True,
                            )
                            st.button(
                                "Lập lịch trình tới đây",
                                key=f"showcase_plan_btn_{lm['poi_id']}",
                                type="primary",
                                width="stretch",
                                on_click=launch_landmark_schedule_callback,
                                args=(lm, destinations_list),
                            )
                            if st.button(
                                "Xem thông tin & nội dung",
                                key=f"showcase_detail_btn_{lm['poi_id']}",
                                type="secondary",
                                width="stretch",
                            ):
                                show_place_detail_dialog(lm, tech_mode=tech_mode)

            with st.container(border=True):
                st.markdown("**Cách hệ thống chuẩn bị chuyến đi cho bạn**")
                c_b1, c_b2, c_b3 = st.columns(3)
                with c_b1:
                    st.markdown(
                        "**1. Hiểu đúng nhu cầu**\n\n"
                        "Chọn nhóm đi cùng gia đình, người yêu hoặc một mình kết hợp mô tả mong muốn tự nhiên."
                    )
                with c_b2:
                    st.markdown(
                        "**2. Gợi ý điểm đến hợp gu**\n\n"
                        "Chấm điểm mức độ phù hợp từ 21 đặc trưng du lịch để lọc ra những nơi đáng đi nhất."
                    )
                with c_b3:
                    st.markdown(
                        "**3. An toàn dị ứng & ngân sách**\n\n"
                        "Rà soát từng món trong thực đơn để loại trừ thành phần dị ứng và giữ chi phí hợp lý."
                    )

        else:
            api_errors = st.session_state.api_errors
            allergens_list = active_params.get("allergens", [])
            allergens_display = ", ".join(allergens_list) if allergens_list else "Không có"
            active_mode = active_params["mode"]

            if api_errors.get("input"):
                st.error(f"Lỗi kiểm định thông tin đầu vào: {api_errors['input']}")

            render_destination_preview_strip(active_dest=active_dest, tech_mode=tech_mode)

            # Thanh tom tat ngu canh bang widget 1.66.1 thuan (khac phuc triet de P0-01)
            with st.container(border=True, key="context_summary_card"):
                if is_random_mode_result:
                    rc_meta = st.session_state.get("random_challenge_meta") or {}
                    rc_fitness = float(rc_meta.get("fitness", 0.0) or 0.0)
                    k1, k2, k3, k4 = st.columns(4)
                    with k1:
                        st.metric("Tỉnh quay trúng (Toàn quốc)", active_dest)
                    with k2:
                        st.metric("Độ đa dạng (Fitness)", f"{rc_fitness:.2f}")
                    with k3:
                        st.metric("Thời gian & Đoàn", f"{active_params['duration_days']} ngày · {active_params['group_size']} khách")
                    with k4:
                        st.metric("Trần bữa ăn & Dị ứng", f"{active_params['max_budget_per_meal']:,}đ | {allergens_display}")

                    with st.container(horizontal=True, wrap=True):
                        st.badge("Chế độ: Thử thách ngẫu nhiên toàn quốc", color="primary")
                        for t in st.session_state.parsed_tags:
                            st.badge(f"Trải nghiệm: {TAG_DISPLAY_LABELS.get(t, t)}", color="blue")

                    if tech_mode:
                        st.caption(
                            "Trạng thái Module 4: Bốc thăm ngẫu nhiên tỉnh toàn quốc, tối ưu tổ hợp trải nghiệm bằng "
                            "Simulated Annealing (POST /api/random-challenge/) và lọc an toàn ẩm thực (Module 2)."
                        )

                    rc_act1, rc_act2, rc_act3 = st.columns([4, 3, 3], vertical_alignment="center")
                    with rc_act1:
                        st.button(
                            "Quay thử thách khác (Đổi tỉnh ngẫu nhiên)",
                            key="home_respin_random_btn",
                            type="primary",
                            width="stretch",
                            on_click=_trigger_respin_random_callback,
                            args=(active_dest,),
                        )
                    with rc_act2:
                        st.button(
                            "Chỉnh dị ứng & ngân sách",
                            key="home_random_edit_btn",
                            type="secondary",
                            width="stretch",
                            on_click=reopen_dialog_callback,
                            args=(destinations_list,),
                        )
                    with rc_act3:
                        if st.button(
                            "Lưu sở thích vào MongoDB",
                            key="home_save_preferences_btn",
                            type="secondary",
                            width="stretch",
                        ):
                            save_pref_res = save_user_preferences(
                                destination=active_dest,
                                mode="random",
                                interests=[t for t in st.session_state.parsed_tags if t in SUPPORTED_TAGS],
                                budget=int(active_params.get("total_budget", 0) or 0),
                                duration=max(1, min(30, int(active_params.get("duration_days", 1) or 1))),
                                allergies=list(allergens_list),
                                user_text="",
                            )
                            if save_pref_res["success"]:
                                pref_id = (save_pref_res.get("data") or {}).get("preference_id")
                                st.session_state["last_saved_preference_id"] = pref_id
                                st.toast(f"Đã lưu sở thích lên MongoDB (ID: {pref_id})")
                            else:
                                st.error(save_pref_res["error"] or "Không thể lưu sở thích.")
                    if st.session_state.get("last_saved_preference_id"):
                        st.success(
                            f"Đã lưu sở thích vào MongoDB · Mã: `{st.session_state['last_saved_preference_id']}`"
                        )
                else:
                    k1, k2, k3, k4 = st.columns(4)
                    with k1:
                        st.metric("Điểm đến", active_dest)
                    with k2:
                        st.metric("Thời gian & Đoàn", f"{active_params['duration_days']} ngày · {active_params['group_size']} khách")
                    with k3:
                        st.metric("Trần chi phí bữa ăn", f"{active_params['max_budget_per_meal']:,}đ")
                    with k4:
                        st.metric("Dị ứng phòng ngừa", allergens_display)

                    with st.container(horizontal=True, wrap=True):
                        st.badge(f"Chế độ: {MODE_LABELS_BY_KEY.get(active_mode, active_mode)}", color="blue")
                        for t, w in st.session_state.tag_weights.items():
                            label = TAG_DISPLAY_LABELS.get(t, t)
                            badge_text = f"{label} (x{w:.1f})" if tech_mode else label
                            st.badge(badge_text, color="primary" if w > 1.0 else "gray")
                        for t in st.session_state.parsed_from_text:
                            st.badge(f"Từ mô tả: {TAG_DISPLAY_LABELS.get(t, t)}", color="green")
                        for t in st.session_state.excluded_from_text:
                            st.badge(f"Đã loại trừ: {TAG_DISPLAY_LABELS.get(t, t)}", color="red")

                    if st.session_state.used_random_fallback:
                        st.caption("Đang áp dụng bộ sở thích khám phá cân bằng cho chế độ tự do.")

                    if tech_mode:
                        val_state = (
                            "Hợp lệ qua POST /api/input/validate"
                            if st.session_state.validated_context
                            else "Chưa kiểm định qua Backend API"
                        )
                        st.caption(f"Trạng thái Module 1: {val_state}")

                    pref_c1, pref_c2 = st.columns([4, 6], vertical_alignment="center")
                    with pref_c1:
                        if st.button(
                            "Lưu sở thích vào MongoDB",
                            key="home_save_preferences_btn",
                            type="secondary",
                            width="stretch",
                        ):
                            raw_interests = (
                                list(st.session_state.parsed_tags)
                                if st.session_state.used_random_fallback
                                else list(active_params.get("selected_tags") or st.session_state.parsed_tags)
                            )
                            save_pref_res = save_user_preferences(
                                destination=active_dest,
                                mode=active_mode,
                                interests=[t for t in raw_interests if t in SUPPORTED_TAGS],
                                budget=int(active_params.get("total_budget", 0) or 0),
                                duration=max(1, min(30, int(active_params.get("duration_days", 1) or 1))),
                                allergies=list(allergens_list),
                                user_text=str(active_params.get("user_text") or ""),
                            )
                            if save_pref_res["success"]:
                                pref_id = (save_pref_res.get("data") or {}).get("preference_id")
                                st.session_state["last_saved_preference_id"] = pref_id
                                st.toast(f"Đã lưu sở thích lên MongoDB (ID: {pref_id})")
                            else:
                                st.error(save_pref_res["error"] or "Không thể lưu sở thích.")
                    with pref_c2:
                        if st.session_state.get("last_saved_preference_id"):
                            st.success(
                                f"Đã lưu sở thích vào MongoDB · Mã: `{st.session_state['last_saved_preference_id']}`"
                            )

            render_selection_dock()

            home_sel_places = list(st.session_state.selected_places.values())
            home_sel_restaurants = list(st.session_state.selected_restaurants.values())
            with st.container(border=True, key="home_official_schedule_box"):
                render_official_schedule_section(
                    p_info=active_params,
                    sel_places=home_sel_places,
                    sel_restaurants=home_sel_restaurants,
                    tech_mode=tech_mode,
                    key_prefix="home_sched",
                    show_open_schedule_tab_btn=True,
                )

            # ------------------------------------------------------------------
            # PHAN 1: DIA DIEM THAM QUAN (MODULE 3 HOAC MODULE 4 RANDOM)
            # ------------------------------------------------------------------
            if is_random_mode_result:
                st.markdown(
                    f"### Địa điểm thử thách ngẫu nhiên tại {active_dest} (Module 4)"
                    if tech_mode
                    else f"### Địa điểm thử thách ngẫu nhiên tại {active_dest}"
                )
                st.caption("Hệ thống tự bốc thăm ngẫu nhiên tổ hợp trải nghiệm đa dạng trên toàn quốc — bấm 'Xem chi tiết' hoặc chọn vào lịch trình.")
            else:
                st.markdown(
                    "### Địa điểm tham quan phù hợp (Module 3 AI)"
                    if tech_mode
                    else "### Địa điểm tham quan dành cho bạn"
                )
                if tech_mode:
                    st.caption("Xếp hạng bằng Weighted Cosine Similarity dựa trên sở thích và trọng số chế độ từ Module 1.")
                else:
                    st.caption("Sắp xếp theo mức độ phù hợp với sở thích và nhóm đồng hành của bạn.")

            if api_errors.get("places"):
                st.error(
                    f"Không thể tải danh sách điểm tham quan từ Backend: {api_errors['places']}. "
                    "Vui lòng chạy lệnh: backend\\.venv\\Scripts\\uvicorn backend.main:app --port 8000 --reload"
                )
            else:
                rec_places = list(st.session_state.rec_places)
                if not rec_places:
                    st.warning(
                        f"Không tìm thấy địa điểm tại {active_dest} trùng khớp trực tiếp với các sở thích đã chọn. "
                        "Bạn có thể tham khảo toàn bộ địa điểm hiện có bên dưới hoặc chọn thêm sở thích ở thanh bên."
                    )
                    fallback_places = st.session_state.all_dest_places[:6]
                    for row_start in range(0, len(fallback_places), 3):
                        cols_fb = st.columns(3, gap="medium")
                        for col_idx, p in enumerate(fallback_places[row_start : row_start + 3]):
                            with cols_fb[col_idx]:
                                render_place_card(
                                    place=p,
                                    idx=row_start + col_idx,
                                    active_dest=active_dest,
                                    active_mode=active_mode,
                                    tech_mode=tech_mode,
                                    is_fallback=True,
                                )
                else:
                    ctrl_l, ctrl_r = st.columns([6, 4], vertical_alignment="center")
                    with ctrl_l:
                        sort_choice = st.segmented_control(
                            "Sắp xếp địa điểm",
                            options=["Độ phù hợp AI", "Đánh giá cao nhất"],
                            default="Độ phù hợp AI",
                            key="place_sort_mode",
                            label_visibility="collapsed",
                        )
                    with ctrl_r:
                        only_sel = st.toggle("Chỉ xem điểm đã chọn", key="place_only_selected")

                    display_places = list(rec_places)
                    min_r_flt = float(st.session_state.get("flt_min_rating", 0.0) or 0.0)
                    vibe_flt = set(st.session_state.get("flt_vibe_tags", []) or [])
                    if min_r_flt > 0.0:
                        display_places = [p for p in display_places if float(p.get("rating", 0) or 0) >= min_r_flt]
                    if vibe_flt:
                        display_places = [
                            p for p in display_places if vibe_flt.intersection(set(p.get("tags", []) or []))
                        ]
                    if sort_choice == "Đánh giá cao nhất":
                        display_places.sort(key=lambda x: float(x.get("rating", 0) or 0), reverse=True)
                    if only_sel:
                        display_places = [
                            p
                            for p in display_places
                            if str(p.get("id") or p.get("name", "")) in st.session_state.selected_places
                        ]

                    if not display_places:
                        st.info("Không có địa điểm nào khớp với bộ lọc nhanh ở thanh bên trái hoặc mục đã chọn.")
                    else:
                        for row_start in range(0, len(display_places), 3):
                            cols_p = st.columns(3, gap="medium")
                            for col_idx, p in enumerate(display_places[row_start : row_start + 3]):
                                with cols_p[col_idx]:
                                    render_place_card(
                                        place=p,
                                        idx=row_start + col_idx,
                                        active_dest=active_dest,
                                        active_mode=active_mode,
                                        tech_mode=tech_mode,
                                        is_fallback=False,
                                    )

                    other_dest_places = [
                        ap
                        for ap in st.session_state.all_dest_places
                        if ap.get("id") not in {rp.get("id") for rp in rec_places}
                    ]
                    if other_dest_places:
                        exp_title = (
                            f"Xem thêm {len(other_dest_places)} địa điểm khác tại {active_dest} (GET /api/places/)"
                            if tech_mode
                            else f"Khám phá thêm {len(other_dest_places)} địa điểm khác tại {active_dest}"
                        )
                        with st.expander(exp_title):
                            for row_start in range(0, len(other_dest_places), 3):
                                cols_o = st.columns(3, gap="medium")
                                for col_idx, op in enumerate(other_dest_places[row_start : row_start + 3]):
                                    with cols_o[col_idx]:
                                        render_place_card(
                                            place=op,
                                            idx=row_start + col_idx,
                                            active_dest=active_dest,
                                            active_mode=active_mode,
                                            tech_mode=tech_mode,
                                            is_fallback=True,
                                        )

            st.divider()

            # ------------------------------------------------------------------
            # PHAN 2: QUAN AN AN TOAN Y TE & NGAN SACH (MODULE 2)
            # ------------------------------------------------------------------
            st.markdown(
                "### Quán ăn an toàn y tế & ngân sách (Module 2)"
                if tech_mode
                else "### Quán ăn an toàn cho đoàn"
            )
            if tech_mode:
                st.caption("Cắt tỉa cứng theo phép giao tập hợp chống dị ứng và trần ngân sách đầu người (POST /api/restaurants/prune-safe).")
            else:
                st.caption("Chỉ hiển thị những quán có thực đơn an toàn với dị ứng đã khai báo và không vượt trần mỗi bữa.")

            if api_errors.get("restaurants"):
                st.error(
                    f"Không thể lọc nhà hàng an toàn từ Backend: {api_errors['restaurants']}. "
                    "Vui lòng chạy lệnh: backend\\.venv\\Scripts\\uvicorn backend.main:app --port 8000 --reload"
                )
            else:
                stats = st.session_state.restaurant_stats
                if stats:
                    total_cand = max(1, int(stats.get("total_candidates", 0) or 0))
                    passed_cnt = int(stats.get("passed_count", 0) or 0)
                    unsafe_cnt = int(stats.get("pruned_unsafe_count", 0) or 0)
                    overbudget_cnt = int(stats.get("pruned_overbudget_count", 0) or 0)

                    m1, m2, m3, m4 = st.columns(4)
                    with m1:
                        st.metric("Tổng quán khảo sát", f"{stats.get('total_candidates', 0)} quán", border=True)
                    with m2:
                        pass_rate = round((passed_cnt / total_cand) * 100) if stats.get("total_candidates") else 0
                        st.metric("Quán đạt chuẩn", f"{passed_cnt} quán", delta=f"{pass_rate}% đạt", border=True)
                    with m3:
                        st.metric("Loại do dị ứng", f"{unsafe_cnt} quán", delta=f"-{unsafe_cnt}" if unsafe_cnt else "0", delta_color="inverse", border=True)
                    with m4:
                        st.metric("Loại vượt ngân sách", f"{overbudget_cnt} quán", delta=f"-{overbudget_cnt}" if overbudget_cnt else "0", delta_color="off", border=True)

                    if stats.get("total_candidates", 0) > 0:
                        st.progress(
                            min(max(passed_cnt / total_cand, 0.0), 1.0),
                            text=f"Tỷ lệ quán vượt qua kiểm định an toàn & ngân sách: {passed_cnt}/{stats['total_candidates']} quán ({pass_rate}%)",
                        )

                safe_restaurants = st.session_state.safe_restaurants
                if not safe_restaurants:
                    safe_dest_err = html.escape(str(active_dest))
                    safe_alg_err = html.escape(allergens_display)
                    st.markdown(
                        f"<div class='tm-empty-box'>"
                        f"<strong>Không tìm thấy quán ăn phù hợp đồng thời cả hai điều kiện tại {safe_dest_err}</strong><br/>"
                        f"Mức trần <strong>{active_params['max_budget_per_meal']:,} VNĐ/bữa</strong> hoặc danh mục dị ứng "
                        f"<strong>{safe_alg_err}</strong> đang loại bỏ toàn bộ ứng viên trong khu vực.<br/>"
                        f"<strong>Gợi ý:</strong> Hãy bấm 'Chỉnh sửa thiết lập chuyến đi' ở thanh bên trái để tăng trần chi phí bữa ăn hoặc rà soát lại danh sách dị ứng."
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    col_filter, col_cnt = st.columns([7, 3], vertical_alignment="center")
                    with col_filter:
                        tier_filter = st.pills(
                            "Phân loại mức độ an toàn",
                            options=[
                                "Tất cả quán đạt chuẩn",
                                "100% An toàn tuyệt đối",
                                "An toàn có điều kiện",
                            ],
                            default="Tất cả quán đạt chuẩn",
                            label_visibility="collapsed",
                        )

                    if tier_filter == "100% An toàn tuyệt đối" or bool(st.session_state.get("flt_only_100_safe", False)):
                        filtered_restaurants = [r for r in safe_restaurants if r.get("is_100_percent_safe")]
                    elif tier_filter == "An toàn có điều kiện":
                        filtered_restaurants = [r for r in safe_restaurants if not r.get("is_100_percent_safe")]
                    else:
                        filtered_restaurants = list(safe_restaurants)

                    live_cap = int(st.session_state.get("flt_meal_cap", active_params.get("max_budget_per_meal", 150000)))
                    live_min_r = float(st.session_state.get("flt_min_rating", 0.0) or 0.0)
                    filtered_restaurants = [
                        r
                        for r in filtered_restaurants
                        if int(r.get("avg_cost_per_person", 0) or 0) <= live_cap
                        and float(r.get("rating", 0) or 0) >= live_min_r
                    ]

                    with col_cnt:
                        st.caption(f"Đang hiển thị: {len(filtered_restaurants)} / {len(safe_restaurants)} quán")

                    if not filtered_restaurants:
                        st.info(
                            f"Không có quán ăn nào khớp bộ lọc hiện tại tại {active_dest} "
                            f"(trần lọc {live_cap:,}đ, đánh giá >= {live_min_r:.1f})."
                        )
                    else:
                        for row_start in range(0, len(filtered_restaurants), 2):
                            cols_r = st.columns(2, gap="medium")
                            for col_idx, r in enumerate(filtered_restaurants[row_start : row_start + 2]):
                                with cols_r[col_idx]:
                                    render_restaurant_card(
                                        restaurant=r,
                                        idx=row_start + col_idx,
                                        max_budget_per_meal=int(active_params.get("max_budget_per_meal", 0) or 0),
                                        tech_mode=tech_mode,
                                    )

                local_foods = st.session_state.local_foods
                if local_foods:
                    food_title = (
                        f"Đặc sản địa phương tại {active_dest} ({len(local_foods)} món — GET /api/foods/by-destination)"
                        if tech_mode
                        else f"Đặc sản địa phương nên biết tại {active_dest} ({len(local_foods)} món)"
                    )
                    with st.expander(food_title):
                        if allergens_list:
                            st.info(
                                f"Lưu ý an toàn: Đây là danh sách đặc sản vùng miền để tham khảo. "
                                f"Do đoàn có khai báo dị ứng ({allergens_display}), hãy ưu tiên chọn món từ các quán đã kiểm định ở trên."
                            )
                        shown_foods = local_foods[:6]
                        for row_start in range(0, len(shown_foods), 3):
                            cols_f = st.columns(3, gap="medium")
                            for col_idx, food in enumerate(shown_foods[row_start : row_start + 3]):
                                with cols_f[col_idx]:
                                    with st.container(border=True):
                                        st.markdown(f"**{food.get('name')}**")
                                        st.badge(f"Đánh giá {food.get('rating', 0)}/5.0", color="orange")
                                        desc_txt = str(food.get("description") or "")
                                        st.caption(f"{desc_txt[:105]}..." if len(desc_txt) > 105 else desc_txt)


# ------------------------------------------------------------------------------
# TAB 2: KHO TOAN BO 315 DIEM DEN (THONG TIN & NOI DUNG CHI TIET)
# ------------------------------------------------------------------------------
if tab_catalog.open is not False:
    with tab_catalog:
        catalog_mode_key = MODE_OPTIONS.get(
            st.session_state["trip_cfg"].get("mode_label", ""),
            "family",
        )
        render_all_places_catalog_tab(
            all_places=all_catalog_places,
            active_mode=catalog_mode_key,
            tech_mode=tech_mode,
        )


# ------------------------------------------------------------------------------
# TAB 3: LICH TRINH CHI TIET & BAN GIAO MODULE 4
# ------------------------------------------------------------------------------
if tab_schedule.open is not False:
    with tab_schedule:
        st.markdown(
            "### Quản lý lịch trình & Bàn giao tối ưu (Module 4)"
            if tech_mode
            else "### Lịch trình chuyến đi dự kiến"
        )
        if tech_mode:
            st.caption("Tổng hợp địa điểm Module 3 và quán ăn an toàn Module 2 sẵn sàng bàn giao cho Simulated Annealing (Module 4).")
        else:
            st.caption("Xem lại các điểm đến và quán ăn an toàn đã chọn để sắp xếp khung giờ cho từng ngày.")

        if not st.session_state.is_submitted and not st.session_state.selected_places and not st.session_state.selected_restaurants:
            st.info(
                "Hãy chọn một chế độ chuyến đi hoặc mở 'Chỉnh sửa thiết lập chuyến đi' ở thanh bên trái, "
                "hoặc chọn điểm tham quan từ Kho 315 điểm đến để bắt đầu."
            )
            st.button("Quay về Trang chủ", type="primary", on_click=switch_tab_callback, args=("Trang chủ",))
        else:
            p_info = st.session_state.last_params or _build_active_params_from_cfg()
            sel_places = list(st.session_state.selected_places.values())
            sel_restaurants = list(st.session_state.selected_restaurants.values())
            days_count = max(1, int(p_info.get("duration_days", 1)))
            group_cnt = max(1, int(p_info.get("group_size", 1)))
            budget_total = max(1, int(p_info.get("total_budget", 1)))

            s1, s2, s3, s4 = st.columns(4)
            with s1:
                st.metric("Điểm đến", p_info.get("destination", ""), border=True)
            with s2:
                st.metric("Thời gian & Đoàn", f"{days_count}N · {group_cnt} người", border=True)
            with s3:
                st.metric("Điểm tham quan", f"{len(sel_places)} điểm", border=True)
            with s4:
                st.metric("Quán ăn an toàn", f"{len(sel_restaurants)} quán", border=True)

            # Uoc tinh ngan sach an uong dua tren cac quan da chon
            if sel_restaurants:
                avg_meal_selected = sum(int(r.get("avg_cost_per_person", 0) or 0) for r in sel_restaurants) / len(sel_restaurants)
                est_food_total = int(avg_meal_selected * group_cnt * days_count * 2)
                ratio = min(1.0, est_food_total / budget_total)
                st.progress(
                    ratio,
                    text=f"Dự toán chi phí ăn uống cả đoàn (~2 bữa/ngày): {est_food_total:,} VNĐ / {budget_total:,} VNĐ tổng ngân sách ({ratio * 100:.0f}%)",
                )

            act_c1, act_c2, act_c3, act_c4 = st.columns([3, 3, 2, 2])
            with act_c1:
                st.button(
                    "Tự động chọn Top 3 địa điểm & Top 2 quán ăn",
                    key="sched_autopick",
                    type="secondary",
                    width="stretch",
                    on_click=select_top_recommendations_callback,
                )
            with act_c2:
                if st.button(
                    "Cập nhật lịch trình theo ngày (Module 4)"
                    if tech_mode
                    else "Tạo / Cập nhật lịch trình theo ngày",
                    key="sched_generate_btn",
                    type="primary",
                    width="stretch",
                    disabled=not (sel_places or sel_restaurants),
                ):
                    with st.spinner("Đang phân bổ lịch trình theo ngày..."):
                        sched_data = _generate_official_schedule_for_current_selection(
                            save_history=True,
                            show_toast=False,
                        )
                    if sched_data:
                        st.toast("Đã cập nhật lịch trình chi tiết theo ngày!")
                    else:
                        err_msg = (st.session_state.get("api_errors") or {}).get("scheduler")
                        st.error(err_msg or "Không thể tạo lịch trình từ Backend.")
            with act_c3:
                summary_txt = build_itinerary_text_summary(p_info, sel_places, sel_restaurants)
                st.download_button(
                    "Tải tóm tắt (.txt)",
                    data=summary_txt.encode("utf-8"),
                    file_name=f"lich_trinh_{p_info.get('destination', 'travelmate').lower().replace(' ', '_')}.txt",
                    mime="text/plain",
                    width="stretch",
                )
            with act_c4:
                st.button(
                    "Xóa toàn bộ",
                    key="sched_clear_all",
                    width="stretch",
                    on_click=clear_selections_callback,
                    disabled=not (sel_places or sel_restaurants),
                )

            col_sp, col_sr = st.columns(2, gap="large")
            with col_sp:
                st.markdown("#### Điểm tham quan đã chọn")
                if not sel_places:
                    st.caption("Chưa có điểm tham quan nào. Hãy chọn tại Trang chủ hoặc bấm tự động chọn ở trên.")
                else:
                    for p in sel_places:
                        p_key = str(p.get("id") or p.get("name", ""))
                        with st.container(border=True):
                            c_t, c_b = st.columns([8, 2], vertical_alignment="center")
                            with c_t:
                                score_txt = f" | Phù hợp: {p['score'] * 100:.0f}%" if p.get("score") is not None else ""
                                st.markdown(f"**{p.get('name')}**")
                                st.caption(f"{p.get('destination')} | Đánh giá: {p.get('rating', 0)}/5.0{score_txt}")
                            with c_b:
                                if st.button("Bỏ", key=f"sched_rm_p_{p_key}", width="stretch"):
                                    del st.session_state.selected_places[p_key]
                                    st.rerun()

            with col_sr:
                st.markdown("#### Quán ăn an toàn đã chọn")
                if not sel_restaurants:
                    st.caption("Chưa có quán ăn an toàn nào. Hãy chọn tại Trang chủ hoặc bấm tự động chọn ở trên.")
                else:
                    for r in sel_restaurants:
                        r_key = str(r.get("id") or r.get("name", ""))
                        with st.container(border=True):
                            c_t, c_b = st.columns([8, 2], vertical_alignment="center")
                            with c_t:
                                badge_lbl = "100% An toàn" if r.get("is_100_percent_safe") else "An toàn có điều kiện"
                                st.markdown(f"**{r.get('name')}**")
                                st.caption(
                                    f"{r.get('address')} | {r.get('avg_cost_per_person', 0):,} VNĐ/người | "
                                    f"{badge_lbl} ({len(r.get('safe_dishes', []))} món an toàn)"
                                )
                            with c_b:
                                if st.button("Bỏ", key=f"sched_rm_r_{r_key}", width="stretch"):
                                    del st.session_state.selected_restaurants[r_key]
                                    st.rerun()

            st.divider()
            render_official_schedule_section(
                p_info=p_info,
                sel_places=sel_places,
                sel_restaurants=sel_restaurants,
                tech_mode=tech_mode,
                key_prefix="tab_sched",
                show_open_schedule_tab_btn=False,
            )

            if tech_mode:
                st.divider()
                st.markdown("#### Khu vực Bản đồ & Dữ liệu bàn giao Module 4 (Simulated Annealing)")
                handoff_payload = {
                    "context": {
                        "destination": p_info.get("destination"),
                        "mode": p_info.get("mode"),
                        "duration_days": p_info.get("duration_days"),
                        "group_size": p_info.get("group_size"),
                        "total_budget": p_info.get("total_budget"),
                        "max_budget_per_meal": p_info.get("max_budget_per_meal"),
                        "group_allergens": p_info.get("allergens", []),
                        "tag_weights": st.session_state.tag_weights,
                    },
                    "selected_places": [
                        {
                            "id": p.get("id"),
                            "name": p.get("name"),
                            "score": p.get("score"),
                            "tags": p.get("tags", []),
                        }
                        for p in sel_places
                    ],
                    "selected_safe_restaurants": [
                        {
                            "id": r.get("id"),
                            "name": r.get("name"),
                            "avg_cost_per_person": r.get("avg_cost_per_person"),
                            "is_100_percent_safe": r.get("is_100_percent_safe"),
                            "safe_dishes": [d.get("dish_name") for d in r.get("safe_dishes", [])],
                        }
                        for r in sel_restaurants
                    ],
                }
                c_dl, _ = st.columns([3, 7])
                with c_dl:
                    st.download_button(
                        "Tải JSON bàn giao Module 4",
                        data=json.dumps(handoff_payload, ensure_ascii=False, indent=2).encode("utf-8"),
                        file_name="travelmate_module4_handoff.json",
                        mime="application/json",
                        width="stretch",
                    )
                with st.expander("Xem cấu trúc dữ liệu JSON bàn giao Module 4"):
                    st.json(handoff_payload)


# ------------------------------------------------------------------------------
# TAB 5: LICH SU CHUYEN DI (PHIEN LAM VIEC + MONGODB CLOUD SEARCH HISTORY)
# ------------------------------------------------------------------------------
if tab_history.open is not False:
    with tab_history:
        st.markdown("### Lịch sử các chuyến đi & tìm kiếm")
        st.caption("Bao gồm lịch sử tức thì trong phiên làm việc và lịch sử lưu trữ trên MongoDB (Module 4).")

        hist_sub_session, hist_sub_cloud = st.tabs([
            "Lịch sử phiên làm việc",
            "Lịch sử MongoDB (Module 4)",
        ])

        with hist_sub_session:
            history_list = st.session_state.trip_history
            if not history_list:
                st.info("Chưa có lịch sử chuyến đi nào được ghi nhận trong phiên hiện tại.")
            else:
                for h_idx, item in enumerate(history_list):
                    hp = item["params"]
                    allergens_txt = ", ".join(hp.get("allergens", [])) or "Không có"
                    with st.container(border=True):
                        c_info, c_act = st.columns([8, 2], vertical_alignment="center")
                        with c_info:
                            multi_keys = list(item.get("multi_dest_results", {}).keys())
                            dest_summary = " · ".join(multi_keys) if len(multi_keys) > 1 else hp.get("destination")
                            st.markdown(
                                f"**#{h_idx + 1} — {dest_summary} ({hp.get('duration_days')} ngày)** "
                                f"• *Lúc {item.get('timestamp')}*"
                            )
                            st.caption(
                                f"Chế độ: {hp.get('mode_label')} | Quy mô: {hp.get('group_size')} người | "
                                f"Ngân sách: {hp.get('total_budget', 0):,} VNĐ (Trần/bữa: {hp.get('max_budget_per_meal', 0):,} VNĐ)"
                            )
                            with st.container(horizontal=True, wrap=True):
                                if len(multi_keys) > 1:
                                    st.badge(f"So sánh Top {len(multi_keys)} tỉnh", color="blue")
                                st.badge(f"{len(item.get('rec_places', []))} điểm tham quan", color="primary")
                                st.badge(f"{len(item.get('safe_restaurants', []))} quán an toàn", color="green")
                                if allergens_txt != "Không có":
                                    st.badge(f"Tránh: {allergens_txt}", color="red")
                                for t in item.get("parsed_tags", [])[:4]:
                                    st.badge(TAG_DISPLAY_LABELS.get(t, t), color="gray")
                        with c_act:
                            st.button(
                                "Mở lại kết quả",
                                key=f"restore_hist_{h_idx}",
                                type="primary",
                                width="stretch",
                                on_click=restore_history_callback,
                                args=(item, destinations_list),
                            )

        with hist_sub_cloud:
            hc1, hc2 = st.columns([6, 4], vertical_alignment="bottom")
            with hc1:
                cloud_type_filter = st.selectbox(
                    "Lọc theo loại hoạt động",
                    options=[
                        "Tất cả",
                        "place_recommendation",
                        "scheduler",
                        "random_challenge",
                        "restaurant",
                        "food",
                    ],
                    key="cloud_hist_type_filter",
                )
            with hc2:
                if st.button(
                    "Tải lịch sử từ MongoDB",
                    key="cloud_hist_refresh_btn",
                    type="primary",
                    width="stretch",
                ):
                    q_type = None if cloud_type_filter == "Tất cả" else cloud_type_filter
                    ch_res = fetch_search_history(limit=30, search_type=q_type)
                    if ch_res["success"]:
                        st.session_state["cloud_history_items"] = ch_res["data"]
                        st.session_state["cloud_history_loaded"] = True
                        st.session_state["cloud_history_detail"] = None
                    else:
                        st.error(ch_res["error"] or "Không thể tải lịch sử từ MongoDB.")

            cloud_items = st.session_state.get("cloud_history_items", [])
            if not st.session_state.get("cloud_history_loaded"):
                st.info("Nhấn 'Tải lịch sử từ MongoDB' để đồng bộ dữ liệu lịch sử lưu trữ trên Backend.")
            elif not cloud_items:
                st.info("Chưa có bản ghi lịch sử nào phù hợp trên MongoDB.")
            else:
                for ch_idx, ch_item in enumerate(cloud_items):
                    ch_id = str(ch_item.get("id", ch_idx))
                    with st.container(border=True):
                        ci1, ci2 = st.columns([8, 2], vertical_alignment="center")
                        with ci1:
                            st.markdown(
                                f"**{ch_item.get('keyword', 'Tìm kiếm')}** "
                                f"— *{ch_item.get('destination') or 'Không rõ điểm đến'}*"
                            )
                            st.caption(
                                f"Loại: {ch_item.get('search_type') or 'N/A'} | Thời gian: {ch_item.get('created_at', '')}"
                            )
                        with ci2:
                            if st.button("Xem chi tiết", key=f"cloud_hist_detail_{ch_id}", width="stretch"):
                                det_res = fetch_search_history_detail(ch_id)
                                if det_res["success"]:
                                    st.session_state["cloud_history_detail"] = det_res["data"]
                                else:
                                    st.error(det_res["error"] or "Không tải được chi tiết lịch sử.")

                cloud_detail = st.session_state.get("cloud_history_detail")
                if cloud_detail:
                    with st.expander(
                        f"Chi tiết bản ghi: {cloud_detail.get('keyword', '')}",
                        expanded=True,
                    ):
                        st.json(cloud_detail)


# ==============================================================================
# HOP THOAI CAU HOI HANH TRINH & AN TOAN AM THUC (MO DUOC TU MOI TAB / SIDEBAR)
# ==============================================================================
if st.session_state.get("active_dialog_open", False):
    show_preferences_dialog(destinations_list)
