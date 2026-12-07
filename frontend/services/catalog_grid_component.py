"""
THÀNH PHẦN HIỂN THỊ LƯỚI THẺ KHO 315 ĐIỂM ĐẾN (STREAMLIT COMPONENTS V2)
Gộp toàn bộ lưới thẻ vào một BidiComponent duy nhất để tránh tràn hàng đợi WebSocket
khi hiển thị 60 thẻ hoặc toàn bộ 315 thẻ, đồng thời giữ hai nút hành động ngang hàng 50/50.
"""
import streamlit as st

_CATALOG_GRID_CSS = """
.tm-cg-wrap {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
    width: 100%;
    box-sizing: border-box;
    padding: 4px 0 8px 0;
}
@media (max-width: 1100px) {
    .tm-cg-wrap {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}
@media (max-width: 720px) {
    .tm-cg-wrap {
        grid-template-columns: 1fr;
    }
}
.tm-cg-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 14px;
    display: flex;
    flex-direction: column;
    box-sizing: border-box;
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}
.tm-cg-card:hover {
    border-color: #94A3B8;
    box-shadow: 0 8px 20px -6px rgba(15, 43, 72, 0.08);
}
.tm-cg-card.is-selected {
    background-color: #F0FDFA;
    border: 2px solid #0F766E;
    padding: 13px;
}
.tm-cg-photo {
    position: relative;
    height: 176px;
    border-radius: 8px;
    overflow: hidden;
    margin-bottom: 10px;
    background: linear-gradient(135deg, #0F2B48 0%, #0F766E 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    text-align: center;
}
.tm-cg-fallback {
    padding: 12px;
    color: #F8FAFC;
    font-weight: 700;
    font-size: 0.96rem;
    line-height: 1.35;
}
.tm-cg-fallback-sub {
    display: block;
    font-weight: 500;
    font-size: 0.8rem;
    opacity: 0.88;
    margin-top: 2px;
}
.tm-cg-photo img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    transition: transform 0.35s ease;
}
.tm-cg-photo:hover img {
    transform: scale(1.04);
}
.tm-cg-badges {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin: 4px 0 8px 0;
}
.tm-cg-pill {
    display: inline-flex;
    align-items: center;
    padding: 2px 8px;
    border-radius: 6px;
    font-size: 0.78rem;
    font-weight: 600;
    line-height: 1.4;
}
.tm-cg-pill.blue { background: #E0F2FE; color: #0369A1; }
.tm-cg-pill.orange { background: #FFEDD5; color: #C2410C; }
.tm-cg-pill.green { background: #DCFCE7; color: #15803D; }
.tm-cg-pill.gray { background: #F1F5F9; color: #475569; }
.tm-cg-title {
    font-size: 1.02rem;
    font-weight: 700;
    color: #0F172A;
    line-height: 1.38;
    min-height: 2.76em;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    margin-bottom: 4px;
}
.tm-cg-desc {
    font-size: 0.87rem;
    color: #475569;
    line-height: 1.48;
    min-height: 4.44em;
    display: -webkit-box;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
    margin-bottom: 8px;
}
.tm-cg-ctx {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 8px 10px;
    font-size: 0.8rem;
    color: #475569;
    line-height: 1.48;
    margin: 6px 0 10px 0;
}
.tm-cg-actions {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    margin-top: auto;
    padding-top: 8px;
}
.tm-cg-btn {
    height: 38px;
    border-radius: 8px;
    font-family: inherit;
    font-size: 0.84rem;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    padding: 0 8px;
    transition: background-color 0.15s ease, border-color 0.15s ease;
}
.tm-cg-btn-det {
    background: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
}
.tm-cg-btn-det:hover {
    background: #F8FAFC;
    border-color: #94A3B8;
}
.tm-cg-btn-sel {
    background: #0F766E;
    color: #FFFFFF;
    border: 1px solid #0F766E;
}
.tm-cg-btn-sel:hover {
    background: #0D645D;
    border-color: #0D645D;
}
.tm-cg-btn-rem {
    background: #FFFFFF;
    color: #0F766E;
    border: 1px solid #0F766E;
}
.tm-cg-btn-rem:hover {
    background: #F0FDFA;
}
"""

_CATALOG_GRID_JS = """
export default function(component) {
    const { data, setTriggerValue, parentElement } = component;
    const root = parentElement.querySelector('.tm-cg-wrap');
    if (!root) return;

    const cards = (data && Array.isArray(data.cards)) ? data.cards : [];
    const showInline = !!(data && data.show_inline);
    const mode = (data && data.mode) ? String(data.mode) : '';

    const esc = (val) => String(val == null ? '' : val)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');

    const sig = cards.map((c) => c.id).join(',') + '|' + (showInline ? '1' : '0') + '|' + mode;

    if (root.dataset.sig === sig && root.children.length === cards.length) {
        const cardEls = root.children;
        for (let i = 0; i < cards.length; i++) {
            const c = cards[i];
            const el = cardEls[i];
            const isSel = !!c.is_selected;
            el.classList.toggle('is-selected', isSel);

            const topBadges = el.querySelector('.tm-cg-top-badges');
            if (topBadges) {
                let selPill = topBadges.querySelector('.tm-cg-sel-pill');
                if (isSel && !selPill) {
                    selPill = document.createElement('span');
                    selPill.className = 'tm-cg-pill green tm-cg-sel-pill';
                    selPill.textContent = 'Đã chọn';
                    topBadges.appendChild(selPill);
                } else if (!isSel && selPill) {
                    selPill.remove();
                }
            }

            const togBtn = el.querySelector('button[data-action="toggle"]');
            if (togBtn) {
                togBtn.className = isSel ? 'tm-cg-btn tm-cg-btn-rem' : 'tm-cg-btn tm-cg-btn-sel';
                togBtn.textContent = isSel ? 'Bỏ khỏi lịch trình' : 'Chọn điểm này';
            }
        }
    } else {
        const renderCard = (c) => {
            const idEsc = esc(c.id);
            const nameEsc = esc(c.name);
            const destEsc = esc(c.dest);
            const ratingEsc = esc(c.rating_pill);
            const descEsc = esc(c.desc);
            const isSel = !!c.is_selected;
            const imgTag = c.img_src
                ? `<img src="${esc(c.img_src)}" alt="${nameEsc}" loading="lazy" decoding="async" onerror="this.style.display='none';" />`
                : '';
            const selPill = isSel ? '<span class="tm-cg-pill green tm-cg-sel-pill">Đã chọn</span>' : '';
            const tagsHtml = Array.isArray(c.tags) && c.tags.length
                ? `<div class="tm-cg-badges">${c.tags.map((t) => `<span class="tm-cg-pill ${t.tone === 'blue' ? 'blue' : 'gray'}">${esc(t.label)}</span>`).join('')}</div>`
                : '';
            const ctxHtml = (showInline && c.ref)
                ? `<div class="tm-cg-ctx"><strong>Bối cảnh văn hóa &amp; lịch sử:</strong> ${esc(c.ref)}</div>`
                : '';
            const toggleClass = isSel ? 'tm-cg-btn tm-cg-btn-rem' : 'tm-cg-btn tm-cg-btn-sel';
            const toggleLabel = isSel ? 'Bỏ khỏi lịch trình' : 'Chọn điểm này';

            return (
                `<article class="tm-cg-card${isSel ? ' is-selected' : ''}" data-card-id="${idEsc}">`
                + `<div class="tm-cg-photo">`
                + `<div class="tm-cg-fallback">${nameEsc}<span class="tm-cg-fallback-sub">${destEsc}</span></div>`
                + imgTag
                + `</div>`
                + `<div class="tm-cg-badges tm-cg-top-badges">`
                + `<span class="tm-cg-pill blue">${destEsc}</span>`
                + `<span class="tm-cg-pill orange">${ratingEsc}</span>`
                + selPill
                + `</div>`
                + `<div class="tm-cg-title">${nameEsc}</div>`
                + `<div class="tm-cg-desc">${descEsc}</div>`
                + tagsHtml
                + ctxHtml
                + `<div class="tm-cg-actions">`
                + `<button type="button" class="tm-cg-btn tm-cg-btn-det" data-action="detail" data-id="${idEsc}">Xem chi tiết</button>`
                + `<button type="button" class="${toggleClass}" data-action="toggle" data-id="${idEsc}">${toggleLabel}</button>`
                + `</div>`
                + `</article>`
            );
        };

        root.dataset.sig = sig;
        root.innerHTML = cards.map(renderCard).join('');
    }

    root.onclick = (e) => {
        const btn = e.target.closest('button[data-action][data-id]');
        if (!btn) return;
        e.preventDefault();
        e.stopPropagation();
        setTriggerValue('action', {
            type: btn.getAttribute('data-action'),
            id: btn.getAttribute('data-id'),
            ts: Date.now(),
        });
    };
}
"""


@st.cache_resource
def get_catalog_grid_component():
    """Dang ky thanh phan luoi the catalog mot lan duy nhat trong vong doi ung dung."""
    return st.components.v2.component(
        "tm_catalog_cards_grid",
        html="<div class='tm-cg-wrap'></div>",
        css=_CATALOG_GRID_CSS,
        js=_CATALOG_GRID_JS,
        isolate_styles=False,
    )
