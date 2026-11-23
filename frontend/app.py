"""
TRAVELMATE AI - UNIFIED FRONTEND APPLICATION
He thong Lap ke hoach Du lich & Bao ve Y te
Tich hop toan dien 4 Module thanh vien:
- Module 1 (Thanh vien 1): Nhan dien che do du lich (Mode) va Phan tich so thich
- Module 2 (Thanh vien 2): Cat tia an toan y te (Hard Pruning di ung) va Tran ngan sach
- Module 3 (Thanh vien 3): Goi y dia diem tham quan Cosine & Jaccard AI Engine
- Module 4 (Thanh vien 4): Khung quan ly lich trinh chi tiet va Ban do
"""

import streamlit as st
import requests
from typing import Dict, Any, List, Optional
import os
import sys
from pathlib import Path

# Thiet lap cau hinh trang Streamlit
st.set_page_config(
    page_title="TravelMate AI - He thong Lap ke hoach Du lich & Y te",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Them duong dan goc vao sys.path de import cac services noi bo
CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from services.api_client import (
    fetch_safe_restaurants,
    fetch_recommended_places,
    check_backend_connection,
    BACKEND_BASE_URL
)
import importlib
try:
    import services.places_service
    importlib.reload(services.places_service)
    from services.places_service import get_place_image
except Exception:
    def get_place_image(name: str = "", destination: str = "", poi_id: str = "") -> tuple:
        return "", ""

API_URL = BACKEND_BASE_URL


# ==============================================================================
# CSS SCOPED CUSTOM STYLING (ATLAS EDITORIAL & WCAG COMPLIANT - ZERO EMOJIS)
# ==============================================================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,500;0,700;1,400&family=Plus+Jakarta+Sans:wght@300;400;500;600;700&family=Space+Mono:wght@400;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Style cho Tab tong the */
    .stTabs [data-baseweb="tab-list"] {
        gap: 16px;
        border-bottom: 2px solid #e2e8f0;
        margin-bottom: 20px;
    }
    .stTabs [data-baseweb="tab"] {
        font-family: 'Space Mono', monospace;
        font-size: 0.95rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1px;
        padding: 12px 20px;
        color: #64748b;
    }
    .stTabs [aria-selected="true"] {
        color: #0f2b48 !important;
        border-bottom-color: #0f2b48 !important;
    }

    /* Hero Banner */
    .hero-banner {
        background: linear-gradient(135deg, #f0f7ff 0%, #e0effe 100%);
        border: 1px solid #bfdbfe;
        border-radius: 16px;
        padding: 24px 30px;
        margin-bottom: 24px;
    }
    .hero-tag {
        font-family: 'Space Mono', monospace;
        font-size: 0.72rem;
        letter-spacing: 1.5px;
        color: #1e40af;
        text-transform: uppercase;
        font-weight: 700;
        margin-bottom: 6px;
    }
    .hero-title {
        font-family: 'Playfair Display', Georgia, serif;
        font-size: 2.1rem;
        font-weight: 700;
        color: #0f2b48;
        margin: 0 0 8px 0;
        line-height: 1.25;
    }
    .hero-subtitle {
        font-size: 0.96rem;
        color: #334155;
        line-height: 1.6;
        margin: 0;
    }

    /* Sub-section Title */
    .section-title {
        font-family: 'Playfair Display', Georgia, serif;
        font-size: 1.45rem;
        color: #0f2b48;
        font-weight: 700;
        margin-top: 20px;
        margin-bottom: 12px;
        border-left: 4px solid #0f2b48;
        padding-left: 12px;
    }
    .section-caption {
        font-family: 'Space Mono', monospace;
        font-size: 0.72rem;
        color: #64748b;
        letter-spacing: 1.2px;
        text-transform: uppercase;
        margin-bottom: 4px;
    }

    /* Badges an toan y te */
    .badge-safe {
        display: inline-block;
        padding: 4px 10px;
        background-color: #ecfdf5;
        color: #065f46;
        border: 1px solid #a7f3d0;
        border-radius: 6px;
        font-family: 'Space Mono', monospace;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.8px;
    }
    .badge-conditional {
        display: inline-block;
        padding: 4px 10px;
        background-color: #fffbeb;
        color: #92400e;
        border: 1px solid #fde68a;
        border-radius: 6px;
        font-family: 'Space Mono', monospace;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.8px;
    }
    .badge-ai-score {
        display: inline-block;
        padding: 4px 10px;
        background-color: #eff6ff;
        color: #1d4ed8;
        border: 1px solid #bfdbfe;
        border-radius: 6px;
        font-family: 'Space Mono', monospace;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.8px;
    }

    /* Thong bao an toan y te */
    .warning-box {
        background-color: #fff7ed;
        border-left: 4px solid #f97316;
        padding: 10px 14px;
        border-radius: 6px;
        font-size: 0.86rem;
        color: #9a3412;
        margin-bottom: 12px;
        line-height: 1.5;
    }

    /* Tag pill */
    .pill-tag {
        display: inline-block;
        padding: 3px 8px;
        background-color: #f1f5f9;
        color: #334155;
        border-radius: 4px;
        font-size: 0.75rem;
        margin-right: 6px;
        margin-bottom: 6px;
    }
</style>
""", unsafe_allow_html=True)


# ==============================================================================
# CAU HINH DANH MUC & CHUAN HOA DU LIEU
# ==============================================================================

# 1. Danh sach tinh thanh mac dinh va goi tu Backend
@st.cache_data(ttl=300)
def load_destinations():
    try:
        response = requests.get(f"{API_URL}/api/places/destinations", timeout=5)
        if response.status_code == 200:
            data = response.json().get("data", [])
            if data:
                return data
    except Exception:
        pass
    return [
        "Đà Nẵng", "Hà Nội", "Thành phố Hồ Chí Minh", "Khánh Hòa", 
        "Quảng Nam", "Lâm Đồng", "Thừa Thiên Huế", "Kiên Giang", "Ninh Bình"
    ]

# 2. Anh xa so thich giao dien sang tag chuan cua Module 1 & 3
HOBBY_TAGS = {
    "Đi biển": "biển đảo",
    "Leo núi & Trekking": "leo núi & trekking",
    "Tham quan di tích lịch sử": "kiến trúc & di tích cổ",
    "Ngắm cảnh thiên nhiên": "thiên nhiên",
    "Hải sản tươi sống": "hải sản tươi sống",
    "Ẩm thực đường phố": "ẩm thực đường phố",
    "Nghỉ dưỡng & Thư giãn": "nghỉ dưỡng",
    "Vui chơi giải trí": "vui chơi giải trí",
    "Khám phá văn hóa bản địa": "văn hóa - lịch sử"
}

# 3. Chế độ du lịch (Module 1)
MODE_OPTIONS = {
    "Đi du lịch cùng gia đình": "family",
    "Đi du lịch cùng người yêu": "couple",
    "Đi du lịch một mình": "solo",
    "Để AI tự do lựa chọn": "random"
}

# 4. Danh mục chất gây dị ứng phổ biến (Module 2)
COMMON_ALLERGENS = [
    "tôm", "cua", "hải sản", "đậu phộng", "trứng", "sữa", "cá", "gluten", "đậu nành", "mè (vừng)"
]


# ==============================================================================
# KHOI TAO STATE PHIEN LAM VIEC
# ==============================================================================
if "is_submitted" not in st.session_state:
    st.session_state.is_submitted = False
if "rec_places" not in st.session_state:
    st.session_state.rec_places = []
if "safe_restaurants" not in st.session_state:
    st.session_state.safe_restaurants = []
if "restaurant_stats" not in st.session_state:
    st.session_state.restaurant_stats = {}
if "selected_restaurants" not in st.session_state:
    st.session_state.selected_restaurants = set()


# ==============================================================================
# MODAL DIALOG: HO SO Y TE CHI TIET NHA HANG (MODULE 2)
# ==============================================================================
@st.dialog("Ho so an toan y te & Kiem soat di ung chi tiet", width="large")
def show_medical_dossier_dialog(restaurant: Dict[str, Any]):
    name = restaurant.get("name", "Nha hang")
    address = restaurant.get("address", "")
    rating = restaurant.get("rating", 4.5)
    cost = restaurant.get("avg_cost_per_person", 0)
    risk = restaurant.get("cross_contamination_risk", "medium").upper()
    warning = restaurant.get("warning_note", "")
    source = restaurant.get("source", "Cong TT Du lich & Am thuc")
    safe_dishes = restaurant.get("safe_dishes", [])
    unsafe_dishes = restaurant.get("unsafe_dishes", [])

    st.markdown(f"### {name}")
    st.markdown(f"**Dia chi:** {address} | **Danh gia:** ★ {rating}/5.0 | **Chi phi uoc tinh:** {cost:,} VND / nguoi")
    st.markdown(f"**Nguon kiem chung thuc te:** {source}")
    st.markdown("---")

    c_risk, c_safe, c_unsafe = st.columns(3)
    with c_risk:
        st.metric("Nguy co nhiem cheo", risk)
    with c_safe:
        st.metric("Mon an toan de xuat", f"{len(safe_dishes)} mon")
    with c_unsafe:
        st.metric("Mon can kieng cu", f"{len(unsafe_dishes)} mon")

    if warning:
        st.markdown(f'<div class="warning-box"><strong>Luu y y te:</strong> {warning}</div>', unsafe_allow_html=True)

    col_l, col_r = st.columns(2)
    with col_l:
        st.markdown("#### Danh sach mon an toan de xuat")
        for d in safe_dishes:
            st.markdown(f"• **{d.get('dish_name')}** — `{d.get('price', 0):,} VND`")
    with col_r:
        st.markdown("#### Mon can kieng cu (Co chua di ung)")
        if unsafe_dishes:
            for d in unsafe_dishes:
                raw_matched = d.get("matched_allergens", [])
                matched_str = f"chua: {', '.join(raw_matched)}" if raw_matched else "chua thanh phan di ung cua doan"
                st.markdown(f"• <span style='color: #b91c1c; font-weight: 600;'>{d.get('dish_name')}</span> — `{d.get('price', 0):,} VND`<br/><span style='font-size: 0.8rem; color: #dc2626; margin-left: 12px;'>-> {matched_str}</span>", unsafe_allow_html=True)
        else:
            st.info("Thuc don khong co mon nao xung dot voi di ung cua doan.")


# ==============================================================================
# SIDEBAR: THU THAP THONG TIN TONG HOP (MODULE 1 & MODULE 2)
# ==============================================================================
with st.sidebar:
    st.markdown("## THONG TIN CHUYEN DI")
    st.caption("He thong tich hop da che do & bao ve y te")

    # 1. Che do du lich (Module 1)
    selected_mode_label = st.selectbox(
        "Ban di du lich voi ai?",
        options=list(MODE_OPTIONS.keys()),
        index=0
    )
    mode = MODE_OPTIONS[selected_mode_label]

    # 2. So thich chuyen di (Module 1 & 3)
    hobby_selected = st.multiselect(
        "So thich & Phong cach chuyen di",
        options=list(HOBBY_TAGS.keys()),
        default=["Ngắm cảnh thiên nhiên", "Hải sản tươi sống"]
    )

    # 3. Diem den khao sat
    destinations_list = load_destinations()
    default_dest_idx = destinations_list.index("Đà Nẵng") if "Đà Nẵng" in destinations_list else 0
    destination = st.selectbox(
        "Thanh pho / Tinh thanh muon den",
        options=destinations_list,
        index=default_dest_idx
    )

    # 4. Thoi gian va Tong ngan sach
    col_day, col_bud = st.columns(2)
    with col_day:
        duration_days = st.number_input("Thoi gian (Ngay)", min_value=1, max_value=14, value=3, step=1)
    with col_bud:
        total_budget = st.number_input("Tong ngan sach (VND)", min_value=500000, max_value=100000000, value=6000000, step=500000)

    st.markdown("---")

    # 5. Khai bao an toan y te & Di ung thuc pham (Module 2)
    st.markdown("## AN TOAN Y TE & AM THUC")
    st.caption("Module 2: Hard Pruning loai bo mon nguy hiem")

    group_size = st.number_input("Quy mo doan (So nguoi)", min_value=1, max_value=30, value=4, step=1)

    group_allergens = st.multiselect(
        "Khai bao di ung thuc pham cua doan",
        options=COMMON_ALLERGENS,
        default=["tôm"]
    )

    # Tinh toan tran ngan sach cho 1 bua an / nguoi
    auto_max_budget = int(total_budget / (group_size * duration_days * 2.5))
    max_budget_per_meal = st.number_input(
        "Tran ngan sach / nguoi / bua (VND)",
        min_value=30000,
        max_value=2000000,
        value=max(auto_max_budget, 100000),
        step=10000
    )

    st.markdown("<br/>", unsafe_allow_html=True)

    # Nút submit chính thức của nhóm
    submit_button = st.button("TAO LICH TRINH & GOI Y AN TOAN", type="primary", use_container_width=True)


# ==============================================================================
# XU LY LOGIC KHI NGUOI DUNG BAM NUT XAC NHAN
# ==============================================================================
if submit_button:
    st.session_state.is_submitted = True
    st.session_state.destination = destination
    st.session_state.mode = mode
    st.session_state.duration_days = duration_days
    st.session_state.total_budget = total_budget
    st.session_state.group_size = group_size
    st.session_state.group_allergens = group_allergens
    st.session_state.max_budget_per_meal = max_budget_per_meal

    mapped_interests = [HOBBY_TAGS[h] for h in hobby_selected if h in HOBBY_TAGS]
    if not mapped_interests:
        mapped_interests = ["thiên nhiên"]

    with st.spinner("TravelMate AI dang phan tich du lieu & cat tia an toan y te..."):
        # 1. Goi Module 3: Recommendation Engine cho dia diem tham quan
        rec_res = fetch_recommended_places(
            destination=destination,
            interests=mapped_interests,
            mode=mode,
            top_k=6
        )
        if rec_res.get("success"):
            st.session_state.rec_places = rec_res.get("data", [])
        else:
            st.session_state.rec_places = []

        # 2. Goi Module 2: Hard Pruning Engine cho quan an an toan
        safe_res = fetch_safe_restaurants(
            destination=destination,
            group_allergens=group_allergens,
            max_budget_per_person=max_budget_per_meal,
            group_size=group_size
        )
        if safe_res.get("success"):
            data = safe_res.get("data", {})
            st.session_state.safe_restaurants = data.get("safe_restaurants", [])
            st.session_state.restaurant_stats = {
                "total_candidates": data.get("total_candidates", 0),
                "passed_count": data.get("passed_count", 0),
                "pruned_unsafe_count": data.get("pruned_unsafe_count", 0),
                "pruned_overbudget_count": data.get("pruned_overbudget_count", 0),
            }
        else:
            st.session_state.safe_restaurants = []
            st.session_state.restaurant_stats = {}


# ==============================================================================
# KHUNG GIAO DIEN CHINH CUA NHOM (3 TABS CHUAN)
# ==============================================================================
tab_home, tab_schedule, tab_history = st.tabs(["TRANG CHU", "LICH TRINH CHI TIET", "LICH SU CHUYEN DI"])


# ------------------------------------------------------------------------------
# TAB 1: TRANG CHU (TICH HOP DIA DIEM & QUAN AN AN TOAN)
# ------------------------------------------------------------------------------
with tab_home:
    # Hero Banner chung của ứng dụng
    st.markdown(f"""
    <div class="hero-banner">
        <div class="hero-tag">HE THONG DU LICH THONG MINH & Y TE - TRAVELMATE AI</div>
        <div class="hero-title">Ke Hoach Du Lich Toan Dien: {destination.upper()}</div>
        <div class="hero-subtitle">
            Ket hop thong minh giua thuat toan goi y dia diem ca nhan hoa (Module 3) va co che loc an toan y te phong ngua di ung thuc pham tuyet doi (Module 2).
        </div>
    </div>
    """, unsafe_allow_html=True)

    if not st.session_state.is_submitted:
        st.info(
            "Chao mung ban den voi TravelMate AI! Vui long thiet lap thong tin chuyen di, "
            "so thich va danh muc di ung o thanh ben trai, sau do bam 'TAO LICH TRINH & GOI Y AN TOAN' de nhan ket qua."
        )
    else:
        # Thanh tóm tắt thông số chuyến đi
        allergens_display = ", ".join(group_allergens) if group_allergens else "Khong co di ung"
        st.markdown(f"""
        <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 14px 18px; margin-bottom: 20px;">
            <span style="font-family: 'Space Mono', monospace; font-size: 0.75rem; color: #64748b; text-transform: uppercase;">
                THONG SO THUC THI:
            </span>
            <span style="font-size: 0.9rem; color: #1e293b; margin-left: 8px;">
                Diem den: <strong>{destination}</strong> | Che do: <strong>{mode.upper()}</strong> | Doan: <strong>{group_size} nguoi</strong> | Tran bua an: <strong>{max_budget_per_meal:,} VND</strong> | Phong ngua di ung: <strong style="color: #b91c1c;">{allergens_display}</strong>
            </span>
        </div>
        """, unsafe_allow_html=True)

        # PHAN 1: DIA DIEM THAM QUAN DO AI GOI Y (MODULE 3)
        st.markdown('<div class="section-caption">MODULE 3 - AI RECOMMENDATION ENGINE</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title">Dia Diem Tham Quan Phu Hop Voi Ban</div>', unsafe_allow_html=True)

        rec_places = st.session_state.rec_places
        if not rec_places:
            st.warning("Khong tim thay dia diem phu hop voi so thich nay. Ban hay thu chon them so thich khac nhe!")
        else:
            cols_p = st.columns(3)
            for idx, p in enumerate(rec_places[:6]):
                col_target = cols_p[idx % 3]
                with col_target:
                    with st.container(border=True):
                        p_name = p.get("name", "Dia diem tham quan")
                        p_dest = p.get("destination", destination)
                        p_rating = p.get("rating", 4.5)
                        p_desc = p.get("description", "Chua co mo ta.")
                        p_score = p.get("score")
                        p_tags = p.get("tags") or p.get("matched_tags", [])
                        img_src, data_uri = get_place_image(p_name, p_dest)
                        active_img = data_uri or p.get("image_url") or img_src

                        if active_img:
                            st.markdown(f'<div style="height: 160px; overflow: hidden; border-radius: 8px; margin-bottom: 10px;"><img src="{active_img}" style="width: 100%; height: 100%; object-fit: cover;" /></div>', unsafe_allow_html=True)

                        st.markdown(f"**{p_name}**")
                        st.caption(f"{p_dest.upper()} — Danh gia: ★ {p_rating}/5.0")
                        st.write(f"{p_desc[:95]}..." if len(p_desc) > 95 else p_desc)

                        # Tag & Score
                        score_html = f'<span class="badge-ai-score">DIEM AI: {p_score*100:.1f}%</span>' if p_score is not None else ''
                        tags_html = "".join([f'<span class="pill-tag">{t}</span>' for t in p_tags[:2]])
                        st.markdown(f'<div style="margin-top: 8px; margin-bottom: 6px;">{tags_html} {score_html}</div>', unsafe_allow_html=True)

        st.markdown("---")

        # PHAN 2: QUAN AN AN TOAN Y TE & AM THUC DOAN (MODULE 2)
        st.markdown('<div class="section-caption">MODULE 2 - SMART HARD PRUNING & ALLERGEN SAFETY</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title">Quan An An Toan Y Te & Am Thuc Doan</div>', unsafe_allow_html=True)

        stats = st.session_state.restaurant_stats
        if stats:
            m1, m2, m3, m4 = st.columns(4)
            with m1:
                st.metric("Tong quan khao sat", f"{stats.get('total_candidates', 0)} quan")
            with m2:
                st.metric("Vuot qua an toan", f"{stats.get('passed_count', 0)} quan")
            with m3:
                st.metric("Loai bo do di ung", f"{stats.get('pruned_unsafe_count', 0)} quan")
            with m4:
                st.metric("Loai bo do vuot ngan sach", f"{stats.get('pruned_overbudget_count', 0)} quan")

        safe_restaurants = st.session_state.safe_restaurants
        if not safe_restaurants:
            st.error(
                f"Khong tim thay nha hang nao thoa man dong thoi: Tran ngan sach {max_budget_per_meal:,} VND "
                f"va phong ngua di ung {allergens_display}. Ban hay tang tran ngan sach hoac kiem tra lai danh muc di ung!"
            )
        else:
            for idx, r in enumerate(safe_restaurants):
                r_name = r.get("name", "Nha hang")
                r_addr = r.get("address", "")
                r_rating = r.get("rating", 4.5)
                r_cost = r.get("avg_cost_per_person", 0)
                is_100 = r.get("is_100_percent_safe", False)
                safe_dishes = r.get("safe_dishes", [])
                unsafe_dishes = r.get("unsafe_dishes", [])
                warning = r.get("warning_note", "")
                source = r.get("source", "Nguon kiem chung thuc te")
                r_id = r.get("id", f"R_{idx}")

                badge_html = '<span class="badge-safe">[100% AN TOAN Y TE]</span>' if is_100 else '<span class="badge-conditional">[AN TOAN CO DIEU KIEN]</span>'

                with st.container(border=True):
                    head_col1, head_col2 = st.columns([7, 3])
                    with head_col1:
                        st.markdown(f"### {r_name}")
                        st.caption(f"{r_addr} | Chi phi uoc tinh: {r_cost:,} VND / nguoi | Danh gia: ★ {r_rating}/5.0")
                        st.markdown(f"• **Nguon kiem chung thuc te:** *{source}*")
                    with head_col2:
                        st.markdown(f"<div style='text-align: right; padding-top: 8px;'>{badge_html}</div>", unsafe_allow_html=True)

                    if warning:
                        st.markdown(f'<div class="warning-box">{warning}</div>', unsafe_allow_html=True)

                    # Thuc don chi tiet
                    with st.expander(f"Xem thuc don chi tiet cua {r_name} ({len(safe_dishes)} mon an toan de xuat)"):
                        col_s, col_u = st.columns(2)
                        with col_s:
                            st.markdown("**Mon an toan cho nguoi di ung:**")
                            for d in safe_dishes:
                                st.write(f"• **{d.get('dish_name')}** — {d.get('price', 0):,} VND")
                        with col_u:
                            if unsafe_dishes:
                                st.markdown("**Mon can kieng (Chua chat di ung cua doan):**")
                                for d in unsafe_dishes:
                                    raw_matched = d.get("matched_allergens", [])
                                    matched_text = f"chua: {', '.join(raw_matched)}" if raw_matched else "chua thanh phan di ung cua doan"
                                    st.write(f"• <span style='color: #b91c1c; font-weight: 500;'>{d.get('dish_name')}</span> *({matched_text})*", unsafe_allow_html=True)
                            else:
                                st.write("• Thuc don khong co mon nao xung dot voi di ung cua doan.")

                    # Nut bam ho so y te & lua chon quan
                    btn_col1, btn_col2 = st.columns([3, 7])
                    with btn_col1:
                        if st.button("Ho so y te chi tiet ->", key=f"dossier_{r_id}"):
                            show_medical_dossier_dialog(r)
                    with btn_col2:
                        is_selected = r_id in st.session_state.selected_restaurants
                        select_label = f"Da chon {r_name} [Bo chon]" if is_selected else f"Chon {r_name} cho lich trinh"
                        if st.button(select_label, key=f"sel_{r_id}"):
                            if is_selected:
                                st.session_state.selected_restaurants.remove(r_id)
                            else:
                                st.session_state.selected_restaurants.add(r_id)
                            st.rerun()


# ------------------------------------------------------------------------------
# TAB 2: LICH TRINH CHI TIET (MODULE 4)
# ------------------------------------------------------------------------------
with tab_schedule:
    st.markdown('<div class="section-title">Quan Ly Lich Trinh Chuyen Di Chi Tiet</div>', unsafe_allow_html=True)
    st.caption("Khung dieu phoi thuat toan Simulated Annealing sap xep buoi Sang / Chieu / Toi (Thanh vien 4)")

    if not st.session_state.is_submitted:
        st.info("Vui long thiet lap thong tin va bam 'TAO LICH TRINH & GOI Y AN TOAN' tai Tab Trang chu de xem lich trinh.")
    else:
        st.markdown(f"""
        <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px; margin-bottom: 20px;">
            <div style="font-size: 1.1rem; font-weight: 700; color: #0f2b48; margin-bottom: 8px;">
                Tong quan hanh trinh: {destination} ({duration_days} ngay)
            </div>
            <div>• <strong>Che do:</strong> {mode.upper()}</div>
            <div>• <strong>Tong ngan sach khao sat:</strong> {total_budget:,} VND</div>
            <div>• <strong>So quan an toan da chon cho lich trinh:</strong> {len(st.session_state.selected_restaurants)} quan</div>
        </div>
        """, unsafe_allow_html=True)

        if st.session_state.selected_restaurants:
            st.markdown("#### Danh sach quan an an toan duoc chon ban giao cho Module 4:")
            for r in st.session_state.safe_restaurants:
                if r.get("id") in st.session_state.selected_restaurants:
                    st.write(f"• **{r.get('name')}** — {r.get('address')} ({r.get('avg_cost_per_person', 0):,} VND / nguoi)")
        else:
            st.caption("Chua co quan an nao duoc chon tu Tab Trang chu.")

        st.info("Thuat toan toi uu hoa lich trinh (Simulated Annealing) cua Thanh vien 4 se tu dong ghep cac dia diem tham quan va nha hang an toan vao tung khung gio hop ly nhat.")


# ------------------------------------------------------------------------------
# TAB 3: LICH SU CHUYEN DI
# ------------------------------------------------------------------------------
with tab_history:
    st.markdown('<div class="section-title">Lich Su Cac Chuyen Di Da Tao</div>', unsafe_allow_html=True)
    st.caption("Luu tru cac phien lap ke hoach gan day cua ban")

    if st.session_state.is_submitted:
        with st.container(border=True):
            st.markdown(f"**Chuyen di {destination} ({duration_days} ngay)**")
            st.caption(f"Che do: {mode.upper()} | Ngan sach: {total_budget:,} VND | Quy mo: {group_size} nguoi")
            st.write(f"Di ung phong ngua: {', '.join(group_allergens) if group_allergens else 'Khong co'}")
    else:
        st.write("Chua co lich su chuyen di nao duoc ghi nhan trong phien hien tai.")
