"""
MODULE XU LY NGU CANH & SO THICH NGUOI DUNG (HO TRO THANH VIEN 1)
Dong bo hoa 21 nhan chuan (SUPPORTED_TAGS), 4 che do du lich (MODE_DETAILS),
tu dien dong nghia (SYNONYM_TO_TAG) va bo loc cum phu dinh tu backend Module 1.
"""
import unicodedata
from typing import Dict, List, Tuple, Any

# 4 Che do du lich tu backend/config/mode_config.py
MODE_OPTIONS: Dict[str, str] = {
    "Đi du lịch cùng gia đình": "family",
    "Đi du lịch cùng người yêu": "couple",
    "Đi du lịch một mình": "solo",
    "Để AI tự do lựa chọn": "random",
}

MODE_LABELS_BY_KEY: Dict[str, str] = {v: k for k, v in MODE_OPTIONS.items()}

MODE_TAG_WEIGHT: Dict[str, Dict[str, float]] = {
    "solo": {
        "leo núi & trekking": 2.0,
        "thiên nhiên": 1.5,
        "núi rừng": 1.5,
    },
    "couple": {
        "ngắm hoàng hôn & bình minh": 2.0,
        "nghỉ dưỡng": 1.5,
        "cà phê & trà": 1.5,
    },
    "family": {
        "vui chơi giải trí": 2.0,
        "nghỉ dưỡng": 1.5,
        "văn hóa - lịch sử": 1.5,
    },
    "random": {},
}

MODE_DESCRIPTIONS: Dict[str, str] = {
    "family": "Ưu tiên điểm đến giải trí, nghỉ dưỡng và văn hóa - lịch sử phù hợp nhiều thế hệ.",
    "couple": "Ưu tiên không gian ngắm hoàng hôn & bình minh, nghỉ dưỡng và cà phê & trà.",
    "solo": "Ưu tiên leo núi & trekking, thiên nhiên và khám phá núi rừng tự do.",
    "random": "Trọng số cân bằng cho mọi nhóm sở thích để AI tự do khám phá.",
}

# Danh muc 21 tag chuan tu backend/config/tag_config.py
SUPPORTED_TAGS_GROUPED: Dict[str, List[str]] = {
    "Địa hình": [
        "biển đảo",
        "núi rừng",
        "sông nước",
        "làng quê & đồng bằng",
        "đô thị",
    ],
    "Thể loại": [
        "thiên nhiên",
        "văn hóa - lịch sử",
        "nghỉ dưỡng",
        "ẩm thực",
        "vui chơi giải trí",
    ],
    "Trải nghiệm & Đặc trưng": [
        "hải sản tươi sống",
        "ẩm thực đường phố",
        "cà phê & trà",
        "đặc sản địa phương",
        "kiến trúc & di tích cổ",
        "du lịch tâm linh",
        "check-in sống ảo",
        "tắm biển & lặn ngắm san hô",
        "leo núi & trekking",
        "ngắm hoàng hôn & bình minh",
        "lễ hội dân gian",
    ],
}

SUPPORTED_TAGS: List[str] = [
    tag for group_tags in SUPPORTED_TAGS_GROUPED.values() for tag in group_tags
]

# Nhan hien thi than thien cho 21 tag (giu nguyen gia tri chuan o key)
TAG_DISPLAY_LABELS: Dict[str, str] = {
    "biển đảo": "Biển đảo",
    "núi rừng": "Núi rừng",
    "sông nước": "Sông nước",
    "làng quê & đồng bằng": "Làng quê & Đồng bằng",
    "đô thị": "Đô thị",
    "thiên nhiên": "Thiên nhiên",
    "văn hóa - lịch sử": "Văn hóa - Lịch sử",
    "nghỉ dưỡng": "Nghỉ dưỡng",
    "ẩm thực": "Ẩm thực",
    "vui chơi giải trí": "Vui chơi giải trí",
    "hải sản tươi sống": "Hải sản tươi sống",
    "ẩm thực đường phố": "Ẩm thực đường phố",
    "cà phê & trà": "Cà phê & Trà",
    "đặc sản địa phương": "Đặc sản địa phương",
    "kiến trúc & di tích cổ": "Kiến trúc & Di tích cổ",
    "du lịch tâm linh": "Du lịch tâm linh",
    "check-in sống ảo": "Check-in sống ảo",
    "tắm biển & lặn ngắm san hô": "Tắm biển & Lặn ngắm san hô",
    "leo núi & trekking": "Leo núi & Trekking",
    "ngắm hoàng hôn & bình minh": "Ngắm hoàng hôn & Bình minh",
    "lễ hội dân gian": "Lễ hội dân gian",
}

# Tu dien dong nghia tu backend/services/tag_parser.py
SYNONYM_TO_TAG: Dict[str, str] = {
    "đi biển": "biển đảo",
    "du lịch biển": "biển đảo",
    "khám phá rừng núi": "núi rừng",
    "ngắm cảnh thiên nhiên": "thiên nhiên",
    "đi chợ nổi": "sông nước",
    "du ngoạn sông": "sông nước",
    "khám phá làng quê": "làng quê & đồng bằng",
    "khám phá thành phố": "đô thị",
    "nghỉ ngơi": "nghỉ dưỡng",
    "thư giãn": "nghỉ dưỡng",
    "khám phá văn hóa": "văn hóa - lịch sử",
    "tìm hiểu lịch sử": "văn hóa - lịch sử",
    "tham quan di tích": "kiến trúc & di tích cổ",
    "khám phá kiến trúc cổ": "kiến trúc & di tích cổ",
    "khám phá ẩm thực": "ẩm thực",
    "ăn hải sản": "hải sản tươi sống",
    "ăn đặc sản": "đặc sản địa phương",
    "ăn vặt đường phố": "ẩm thực đường phố",
    "uống cà phê": "cà phê & trà",
    "uống trà": "cà phê & trà",
    "trò chơi giải trí": "vui chơi giải trí",
    "đi công viên giải trí": "vui chơi giải trí",
    "chụp ảnh check-in": "check-in sống ảo",
    "sống ảo": "check-in sống ảo",
    "lặn ngắm san hô": "tắm biển & lặn ngắm san hô",
    "tắm biển": "tắm biển & lặn ngắm san hô",
    "tham gia lễ hội": "lễ hội dân gian",
    "leo núi": "leo núi & trekking",
    "trekking": "leo núi & trekking",
    "ngắm hoàng hôn": "ngắm hoàng hôn & bình minh",
    "ngắm bình minh": "ngắm hoàng hôn & bình minh",
    "hành hương": "du lịch tâm linh",
    "đi chùa": "du lịch tâm linh",
    "viếng đền": "du lịch tâm linh",
}

# Tag goi y mo rong khi nguoi dung chon che do 'random' ma khong chon tag cu the
RANDOM_DISCOVERY_TAGS: List[str] = [
    "thiên nhiên",
    "văn hóa - lịch sử",
    "ẩm thực",
    "nghỉ dưỡng",
    "biển đảo",
    "núi rừng",
]


def normalize_text(text: str) -> str:
    """Chuan hoa chuoi tieng Viet theo Unicode NFC va khoang trang don."""
    if not text:
        return ""
    clean = unicodedata.normalize("NFC", text.strip().lower())
    return " ".join(clean.split())


def is_negative(text: str, keyword: str) -> bool:
    """Kiem tra cum tu phu dinh (khong thich, khong muon, ghet) giong backend tag_parser.py."""
    negative_phrases = [
        f"không thích {keyword}",
        f"không muốn {keyword}",
        f"ghét {keyword}",
    ]
    return any(phrase in text for phrase in negative_phrases)


def parse_user_preferences(
    selected_tags: List[str],
    user_text: str = ""
) -> Tuple[List[str], List[str], List[str]]:
    """
    Ket hop tag duoc chon thu cong va trich xuat tag tu doan van ban user_text.
    Tra ve tuple:
    - final_tags: danh sach tag cuoi cung da khu trung va loai bo tag bi phu dinh
    - parsed_from_text: danh sach tag moi duoc trich xuat tu user_text
    - excluded_from_text: danh sach tag bi loai do cum phu dinh trong user_text
    """
    normalized_user_text = normalize_text(user_text)
    excluded_tags: List[str] = []
    parsed_tags: List[str] = []

    # 1. Kiem tra cac cum tu dong nghia & phu dinh trong user_text
    if normalized_user_text:
        for keyword, tag in SYNONYM_TO_TAG.items():
            if keyword in normalized_user_text:
                if is_negative(normalized_user_text, keyword):
                    if tag not in excluded_tags:
                        excluded_tags.append(tag)
                else:
                    if tag not in parsed_tags:
                        parsed_tags.append(tag)

        # Ho tro nguoi dung go truc tiep ten tag chuan trong SUPPORTED_TAGS
        for tag in SUPPORTED_TAGS:
            if tag in normalized_user_text:
                if is_negative(normalized_user_text, tag):
                    if tag not in excluded_tags:
                        excluded_tags.append(tag)
                elif tag not in parsed_tags:
                    parsed_tags.append(tag)

    # 2. Hop nhat voi selected_tags va loai bo cac tag bi phu dinh ro rang
    final_tags: List[str] = []
    for tag in list(selected_tags) + parsed_tags:
        if tag in SUPPORTED_TAGS and tag not in excluded_tags and tag not in final_tags:
            final_tags.append(tag)

    new_from_text = [t for t in parsed_tags if t not in selected_tags and t not in excluded_tags]
    return final_tags, new_from_text, excluded_tags


def calculate_tag_weights(mode: str, tags: List[str]) -> Dict[str, float]:
    """Tinh bang trong so tung tag theo che do du lich (tuong thich input_score.py)."""
    mode_weights = MODE_TAG_WEIGHT.get(mode, {})
    return {tag: mode_weights.get(tag, 1.0) for tag in tags if tag in SUPPORTED_TAGS}


def count_words(text: str) -> int:
    """Dem so tu trong chuoi user_text (gioi han 30 tu cua InputContextRequest)."""
    return len(text.split()) if text and text.strip() else 0


def format_mode_weights_summary(mode: str) -> str:
    """Tao chuoi tom tat cac tag duoc tang trong so theo che do."""
    weights = MODE_TAG_WEIGHT.get(mode, {})
    if not weights:
        return "Tất cả nhãn giữ trọng số cân bằng (x1.0)."
    parts = [f"{TAG_DISPLAY_LABELS.get(k, k)} (x{v:.1f})" for k, v in weights.items()]
    return "Nhãn được tăng trọng số: " + ", ".join(parts)
