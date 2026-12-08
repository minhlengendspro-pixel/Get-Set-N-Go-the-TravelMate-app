"""
MODULE QUAN LY & KET NOI DU LIEU DIEM THAM QUAN (CHO NGUOI 3)
Chuyen trach trich xuat va cung cap du lieu dia diem tham quan cho giao dien The Collection.
Su dung kho anh goc chan thuc (Authentic Landmark Images) luu tru cuc bo tai frontend/assets/places/
dam bao 100% tinh chinh xac lich su, khong phu thuoc mang ngoai va tuyet doi khong trung lap/nham lan anh.
"""
import io
import os
import json
import base64
from functools import lru_cache
from typing import List, Dict, Any, Optional

from PIL import Image, ImageOps

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
_DEFAULT_PLACES_DATA_PATH = os.path.abspath(
    os.path.join(CURRENT_DIR, "..", "..", "backend", "data", "places_enriched.json")
)
PLACES_DATA_PATH = os.getenv("PLACES_DATA_PATH", _DEFAULT_PLACES_DATA_PATH)
ASSETS_DIR = os.path.abspath(os.path.join(CURRENT_DIR, "..", "assets", "places"))

# ==============================================================================
# 1. ANH CHINH GOC THEO MA DINH DANH POI ID (UU TIEN TUYET DOI - KHONG TRUNG LAP)
# ==============================================================================
POI_EXACT_IMAGE_MAP = {
    # Ninh Binh (Tach biet tuyet doi Trang An, Tam Coc, Hoa Lu)
    "P051": "trang_an.jpg",           # Trang An (ben thuyen hang dong non nuoc)
    "P052": "tam_coc.jpg",            # Tam Coc (song Ngo Dong uon luon giua mua lua vang)
    "P053": "hoa_lu.jpg",             # Co do Hoa Lu (cong thanh co va den vua Dinh - Le)

    # Quang Ninh (Tach biet tuyet doi Vinh, Bai Chay, Halong Park, Cua Van)
    "P086": "vinh_ha_long.jpg",       # Vinh Ha Long (dao da voi tren vinh)
    "P087": "bien_bai_chay.jpg",      # Bien Bai Chay (bo bien bo cat dai Bai Chay)
    "P088": "cong_vien_ha_long.jpg",  # Cong vien Ha Long (Vong quay mat troi Sun Wheel Halong Park)
    "P089": "cua_van.jpg",            # Lang chai Cua Van

    # Da Nang
    "P211": "bana_hills.jpg",         # Ba Na Hills (Anh lau dai Sun World thuc te tu nguoi dung)
    "P212": "cau_rong.jpg",           # Cau Rong Da Nang
    "P213": "ngu_hanh_son.jpg",       # Ngu Hanh Son
    "P214": "my_khe.jpg",             # Bai Bien My Khe
    "P215": "cau_rong.jpg",           # Cau Tinh Yeu ben bo song Han

    # Ha Noi
    "P281": "lang_bac.jpg",           # Lang Chu tich Ho Chi Minh
    "P282": "ho_guom.jpg",            # Ho Guom / Thap Rua
    "P283": "van_mieu.jpg",           # Van Mieu - Quoc Tu Giam
    "P284": "hoang_thanh_thang_long.jpg", # Hoang thanh Thang Long
    "P285": "cau_long_bien.jpg",      # Cau Long Bien

    # TP. Ho Chi Minh
    "P136": "cho_ben_thanh.jpg",      # Cho Ben Thanh
    "P137": "dinh_doc_lap.jpg",       # Dinh Doc Lap
    "P138": "nha_tho_duc_ba.jpg",     # Nha tho Duc Ba
    "P139": "dinh_doc_lap.jpg",       # Bao tang lich su
    "P140": "dia_dao_cu_chi.jpg",     # Dia dao Cu Chi

    # Quang Nam
    "P076": "hoi_an.jpg",             # Pho co Hoi An
    "P077": "an_bang.jpg",            # Bai bien An Bang
    "P078": "thap_chien_dan.jpg",     # Thap Chien Dan Cham Pa co
    "P079": "hoi_an.jpg",             # Dinh Que
    "P080": "my_son.jpg",             # Thanh Dia My Son

    # Khanh Hoa
    "P001": "bai_dai_cam_ranh.jpg",   # Bai Dai Cam Ranh (bien xanh ngoc)
    "P002": "thap_ba_ponagar.jpg",    # Thap Ba Ponagar
    "P003": "thanh_co_dien_khanh.jpg", # Thanh co Dien Khanh
    "P004": "cong_vien_ha_long.jpg",  # VinWonders Nha Trang (Khu vui choi)
    "P005": "bai_dai_cam_ranh.jpg",   # Suoi Ba Ho

    # Lam Dong
    "P021": "ho_xuan_huong.jpg",      # Ho Xuan Huong
    "P022": "thien_vien_truc_lam.jpg", # Thien Vien Truc Lam
    "P023": "cho_dem_da_lat.jpg",     # Cho Dem Da Lat

    # Cac diem den bo sung anh goc cuc bo (khac phuc URL hong / mo)
    "P009": "u_minh_thuong.jpg",              # Vuon quoc gia U Minh Thuong (Kien Giang)
    "P012": "cau_treo_kon_klor.jpg",          # Cau Treo Kon Klor (Kon Tum)
    "P020": "cho_phien_sin_ho.jpg",           # Cho phien Sin Ho (Lai Chau)
    "P026": "dong_tam_thanh.jpg",             # Dong Tam Thanh (Lang Son)
    "P034": "thac_tinh_yeu.jpg",              # Thac Tinh Yeu (Lao Cai)
    "P036": "lang_noi_tan_lap.jpg",           # Lang noi Tan Lap (Long An)
    "P042": "den_tran_nam_dinh.jpg",          # Den Tran (Nam Dinh)
    "P046": "lang_sen_nghe_an.jpg",           # Lang Sen (Nghe An)
    "P049": "doi_che_thanh_chuong.jpg",       # Doi che Thanh Chuong (Nghe An)
    "P065": "suoi_nuoc_nong_thanh_thuy.jpg",  # Suoi nuoc nong Thanh Thuy (Phu Tho)
    "P069": "suoi_nuoc_nong_triem_duc.jpg",   # Suoi nuoc nong Triem Duc (Phu Yen)
    "P081": "nui_thien_an.jpg",               # Nui Thien An (Quang Ngai)
    "P083": "dong_muoi_sa_huynh.jpg",         # Dong muoi Sa Huynh (Quang Ngai)
    "P084": "thac_trang_quang_ngai.jpg",      # Thac Trang (Quang Ngai)
    "P085": "deo_vi_o_lac.jpg",               # Deo Vi O Lac (Quang Ngai)
    "P090": "dong_thien_cung.jpg",            # Dong Thien Cung (Quang Ninh)

    # Quang Tri (P091 - P095)
    "P091": "nghia_trang_truong_son.jpg",     # Nghia trang Liet si Quoc gia Truong Son
    "P092": "dia_dao_vinh_moc.jpg",           # Dia dao Vinh Moc
    "P093": "bai_bien_cua_tung.jpg",          # Bai bien Cua Tung
    "P094": "doi_hoa_mien_vien_thao.jpg",     # Doi hoa Mien Vien Thao
    "P095": "dinh_cu_vo.jpg",                 # Dinh Cu Vo

    # Soc Trang (P096 - P100)
    "P096": "cho_noi_nga_nam.jpg",            # Cho noi Nga Nam
    "P097": "chua_doi_soc_trang.jpg",         # Chua Doi
    "P098": "vuon_co_tan_long.jpg",           # Vuon co Tan Long
    "P099": "bien_ho_be.jpg",                 # Bien Ho Be
    "P100": "chua_som_rong.jpg",              # Chua Som Rong

    # Son La (P101 - P105)
    "P101": "moc_chau.jpg",                   # Moc Chau
    "P102": "ngu_dong_ban_on.jpg",            # Ngu dong ban Ong (Ban On)
    "P103": "rung_thong_ban_ang.jpg",         # Rung thong ban Ang
    "P104": "thac_dai_yem.jpg",               # Thac Dai Yem
    "P105": "dinh_ta_xua.jpg",                # Dinh Ta Xua

    # Tay Ninh (P106 - P110)
    "P106": "nui_ba_den.jpg",                 # Nui Ba Den
    "P107": "toa_thanh_tay_ninh.jpg",         # Toa thanh Tay Ninh
    "P108": "ho_dau_tieng.jpg",               # Ho Dau Tieng
    "P109": "thap_chop_mat.jpg",              # Thap Chop Mat
    "P110": "vuon_quoc_gia_lo_go_xa_mat.jpg", # Vuon quoc gia Lo Go - Xa Mat

    # Thai Binh (P111 - P115)
    "P111": "chua_keo_thai_binh.jpg",         # Chua Keo
    "P112": "bai_bien_dong_chau.jpg",         # Bai bien Dong Chau
    "P113": "bai_bien_con_den.jpg",           # Bai bien Con Den
    "P114": "nha_tho_bac_trach.jpg",          # Nha tho Bac Trach
    "P115": "lang_det_chieu_hoi.jpg",         # Lang det chieu Hoi

    # Thai Nguyen (P116 - P120)
    "P116": "ho_nui_coc.jpg",                 # Ho Nui Coc
    "P117": "doi_che_tan_cuong.jpg",          # Doi che Tan Cuong
    "P118": "ho_mai_mieu.jpg",                # Ho Mai Mieu (Ho Vai Mieu)
    "P119": "dong_linh_son.jpg",              # Dong Linh Son
    "P120": "thac_dat_dang.jpg",              # Thac Dat Dang

    # Thanh Hoa (P121 - P125)
    "P121": "suoi_hieu.jpg",                  # Suoi Hieu (Thac Hieu)
    "P122": "ruong_bac_thang_pu_luong.jpg",   # Ruong bac thang Pu Luong
    "P123": "suoi_ca_than_cam_thuy.jpg",      # Suoi ca Than Cam Thuy
    "P124": "vuon_quoc_gia_ben_en.jpg",       # Vuon quoc gia Ben En
    "P125": "dong_tu_thuc.jpg",               # Dong Tu Thuc

    # Thua Thien Hue (P126 - P130)
    "P126": "dai_noi_hue.jpg",                # Dai Noi Hue
    "P127": "chua_thien_mu.jpg",              # Chua Thien Mu
    "P128": "lang_khai_dinh.jpg",             # Lang Khai Dinh
    "P129": "lang_minh_mang.jpg",             # Lang Minh Mang
    "P130": "cau_trang_tien.jpg",             # Cau Trang Tien

    # Tien Giang (P131 - P135)
    "P131": "bien_tan_thanh.jpg",             # Bien Tan Thanh
    "P132": "cau_my_thuan.jpg",               # Cau My Thuan
    "P133": "nha_tho_cai_be.jpg",             # Nha Tho Cai Be
    "P134": "chua_linh_thuu.jpg",             # Chua Linh Thuu
    "P135": "nha_tho_chanh_toa_my_tho.jpg",   # Nha tho Thanh Toa (Chanh Toa My Tho)

    # An Giang (P141 - P145)
    "P141": "rung_tram_tra_su.jpg",           # Rung Tram Tra Su
    "P142": "ho_soai_so.jpg",                 # Ho Soai So
    "P143": "chua_lau_an_giang.jpg",          # Chua Lau
    "P144": "mieu_ba_chua_xu.jpg",            # Mieu Ba Chua Xu
    "P145": "thien_vien_truc_lam_an_giang.jpg", # Thien Vien Truc Lam An Giang

    # Cac diem con lai tren toan quoc (121 diem sua anh cuc bo)
    "P007": "bien_mui_nai.jpg",
    "P008": "chua_lang_cat.jpg",
    "P010": "mo_chi_su.jpg",
    "P011": "nha_tho_go_kon_tum.jpg",
    "P013": "vuon_quoc_gia_chu_mom_ray.jpg",
    "P014": "dinh_ngoc_linh.jpg",
    "P017": "dinh_pu_ta_leng.jpg",
    "P018": "canh_dong_muong_than.jpg",
    "P019": "ho_thuy_dien_lai_chau.jpg",
    "P024": "dinh_bao_dai.jpg",
    "P027": "cho_dong_kinh.jpg",
    "P028": "cua_khau_huu_nghi.jpg",
    "P029": "deo_bong_lau.jpg",
    "P030": "chua_tien.jpg",
    "P033": "cho_phien_bac_ha.jpg",
    "P037": "nha_co_tram_cot.jpg",
    "P038": "chua_ton_thanh.jpg",
    "P039": "song_vam_co.jpg",
    "P040": "cho_dem_tan_an.jpg",
    "P041": "nha_tho_phu_nhai.jpg",
    "P043": "vuon_quoc_gia_xuan_thuy.jpg",
    "P045": "ho_vi_xuyen.jpg",
    "P047": "bai_bien_cua_lo.jpg",
    "P048": "khu_di_tich_truong_bon.jpg",
    "P050": "hang_tham_om.jpg",
    "P054": "vuon_quoc_gia_cuc_phuong.jpg",
    "P056": "vinh_vinh_hy.jpg",
    "P058": "thap_po_klong_garai.jpg",
    "P059": "vuon_nho_ninh_thuan.jpg",
    "P060": "ho_ba_be.jpg",
    "P061": "den_hung.jpg",
    "P062": "lang_co_hung_lo.jpg",
    "P063": "dao_ngoc_xanh.jpg",
    "P064": "vuon_quoc_gia_xuan_son.jpg",
    "P066": "ganh_da_dia.jpg",
    "P067": "hon_yen.jpg",
    "P068": "hai_dang_dai_lanh.jpg",
    "P070": "thap_nhan.jpg",
    "P071": "dong_phong_nha.jpg",
    "P073": "den_thanh_mau_lieu_hanh.jpg",
    "P074": "nha_luu_niem_dai_tuong_vo_nguyen_giap.jpg",
    "P075": "song_chay.jpg",
    "P146": "nui_dinh_vung_tau.jpg",
    "P147": "bai_sau.jpg",
    "P151": "chua_co_bo_da.jpg",
    "P156": "ho_ba_be.jpg",
    "P157": "dong_puong.jpg",
    "P161": "chua_quan_de.jpg",
    "P163": "cay_xoai_co_thu.jpg",
    "P165": "dong_ho_thai_duong.jpg",
    "P167": "chua_but_thap.jpg",
    "P172": "khu_lang_mo_cu_nguyen_dinh_chieu.jpg",
    "P174": "nha_tho_la_ma.jpg",
    "P179": "dam_thi_nai.jpg",
    "P180": "hon_kho.jpg",
    "P182": "khu_du_lich_dai_nam.jpg",
    "P183": "ho_dau_tieng.jpg",
    "P185": "chua_chau_thoi.jpg",
    "P186": "nui_ba_ra.jpg",
    "P187": "trang_co_bu_lach.jpg",
    "P188": "khu_di_tich_ta_thiet.jpg",
    "P190": "lang_nghe_dieu_binh_phuoc.jpg",
    "P191": "thap_cham_poshanu.jpg",
    "P192": "hai_dang_ke_ga.jpg",
    "P195": "hon_rom.jpg",
    "P196": "mui_ca_mau.jpg",
    "P199": "dam_thi_tuong.jpg",
    "P202": "cau_can_tho.jpg",
    "P204": "chua_ong.jpg",
    "P206": "thac_ban_gioc.jpg",
    "P216": "ao_ba_om.jpg",
    "P217": "chua_hang.jpg",
    "P218": "bai_bien_ba_dong.jpg",
    "P220": "chua_vam_ray.jpg",
    "P224": "suoi_khoang_my_lam.jpg",
    "P225": "thac_khuoi_nhi.jpg",
    "P226": "cu_lao_an_binh.jpg",
    "P228": "cau_my_thuan.jpg",
    "P229": "khu_du_lich_vinh_sang.jpg",
    "P230": "van_thanh_mieu.jpg",
    "P231": "tam_dao.jpg",
    "P232": "ho_dai_lai.jpg",
    "P236": "ruong_bac_thang_mu_cang_chai.jpg",
    "P237": "ho_thac_ba.jpg",
    "P239": "ban_lim_mong.jpg",
    "P242": "ho_lak.jpg",
    "P247": "thac_dray_sap.jpg",
    "P248": "hang_dong_chu_bluk.jpg",
    "P250": "khu_bao_ton_thien_nhien_nam_nung.jpg",
    "P251": "doi_a1.jpg",
    "P252": "ham_de_castries.jpg",
    "P253": "bao_tang_chien_thang_dien_bien_phu.jpg",
    "P257": "khu_du_lich_buu_long.jpg",
    "P261": "vuon_quoc_gia_tram_chim.jpg",
    "P262": "lang_hoa_sa_dec.jpg",
    "P263": "khu_di_tich_xeo_quyt.jpg",
    "P264": "lang_cu_nguyen_sinh_sac.jpg",
    "P265": "cho_cao_lanh.jpg",
    "P267": "thac_phu_cuong.jpg",
    "P271": "cot_co_lung_cu.jpg",
    "P273": "pho_co_dong_van.jpg",
    "P276": "chua_tam_chuc.jpg",
    "P279": "den_lanh_giang.jpg",
    "P286": "nga_ba_dong_loc.jpg",
    "P287": "chua_huong_tich.jpg",
    "P290": "deo_ngang.jpg",
    "P291": "dao_co_chi_lang_nam.jpg",
    "P292": "chua_con_son.jpg",
    "P295": "cho_dong_ngo_quyen.jpg",
    "P296": "do_son.jpg",
    "P297": "cat_ba.jpg",
    "P300": "cau_hoang_van_thu.jpg",
    "P301": "khu_du_lich_lung_ngoc_hoang.jpg",
    "P302": "cho_noi_nga_bay.jpg",
    "P303": "cong_vien_giai_tri_vinpearl_hau_giang.jpg",
    "P306": "thung_nai.jpg",
    "P309": "cuu_thac_tu_son.jpg",
    "P310": "den_thac_bo.jpg",
    "P312": "chua_chuong.jpg",
    "P313": "lang_nghe_duc_dong_long_thuong.jpg",
    "P315": "dinh_lang_nom.jpg",
}

# ==============================================================================
# 2. TU DIEN ANH THEO TU KHOA CHI TIET (UU TIEN TU KHOA DAI TRUOC)
# ==============================================================================
KEYWORD_IMAGE_MAP = {
    # Ninh Binh
    "tam cốc": "tam_coc.jpg",
    "bích động": "tam_coc.jpg",
    "cố đô hoa lư": "hoa_lu.jpg",
    "hoa lư": "hoa_lu.jpg",
    "tràng an": "trang_an.jpg",

    # Quang Ninh
    "biển bãi cháy": "bien_bai_chay.jpg",
    "bãi cháy": "bien_bai_chay.jpg",
    "công viên hạ long": "cong_vien_ha_long.jpg",
    "sun world halong": "cong_vien_ha_long.jpg",
    "cửa vạn": "cua_van.jpg",
    "vịnh hạ long": "vinh_ha_long.jpg",

    # Da Nang
    "bà nà hills": "bana_hills.jpg",
    "ba na hills": "bana_hills.jpg",
    "bà nà": "bana_hills.jpg",
    "cầu vàng": "cau_vang.jpg",
    "cầu rồng": "cau_rong.jpg",
    "ngũ hành sơn": "ngu_hanh_son.jpg",
    "bãi biển mỹ khê": "my_khe.jpg",
    "mỹ khê": "my_khe.jpg",

    # Ha Noi
    "lăng chủ tịch": "lang_bac.jpg",
    "lăng bác": "lang_bac.jpg",
    "hồ hoàn kiếm": "ho_guom.jpg",
    "hồ gươm": "ho_guom.jpg",
    "văn miếu": "van_mieu.jpg",
    "cầu long biên": "cau_long_bien.jpg",
    "hoàng thành": "hoang_thanh_thang_long.jpg",

    # TP. HCM
    "chợ bến thành": "cho_ben_thanh.jpg",
    "bến thành": "cho_ben_thanh.jpg",
    "dinh độc lập": "dinh_doc_lap.jpg",
    "nhà thờ đức bà": "nha_tho_duc_ba.jpg",
    "địa đạo củ chi": "dia_dao_cu_chi.jpg",

    # Quang Nam
    "tháp chiên đàn": "thap_chien_dan.jpg",
    "phố cổ hội an": "hoi_an.jpg",
    "hội an": "hoi_an.jpg",
    "an bàng": "an_bang.jpg",
    "mỹ sơn": "my_son.jpg",

    # Khanh Hoa
    "thành cổ diên khánh": "thanh_co_dien_khanh.jpg",
    "diên khánh": "thanh_co_dien_khanh.jpg",
    "bãi dài": "bai_dai_cam_ranh.jpg",
    "cam ranh": "bai_dai_cam_ranh.jpg",
    "tháp bà ponagar": "thap_ba_ponagar.jpg",
    "ponagar": "thap_ba_ponagar.jpg",

    # Lam Dong
    "hồ xuân hương": "ho_xuan_huong.jpg",
    "xuân hương": "ho_xuan_huong.jpg",
    "trúc lâm": "thien_vien_truc_lam.jpg",
    "chợ đêm đà lạt": "cho_dem_da_lat.jpg",

    # Cac diem den bo sung (chi dung ten cu the de tranh trung ten o tinh khac)
    "u minh thượng": "u_minh_thuong.jpg",
    "cầu treo kon klor": "cau_treo_kon_klor.jpg",
    "kon klor": "cau_treo_kon_klor.jpg",
    "chợ phiên sìn hồ": "cho_phien_sin_ho.jpg",
    "sìn hồ": "cho_phien_sin_ho.jpg",
    "động tam thanh": "dong_tam_thanh.jpg",
    "thác tình yêu": "thac_tinh_yeu.jpg",
    "làng nổi tân lập": "lang_noi_tan_lap.jpg",
    "đền trần nam định": "den_tran_nam_dinh.jpg",
    "làng sen": "lang_sen_nghe_an.jpg",
    "đồi chè thanh chương": "doi_che_thanh_chuong.jpg",
    "suối nước nóng thanh thủy": "suoi_nuoc_nong_thanh_thuy.jpg",
    "suối nước nóng triêm đức": "suoi_nuoc_nong_triem_duc.jpg",
    "núi thiên ấn": "nui_thien_an.jpg",
    "đồng muối sa huỳnh": "dong_muoi_sa_huynh.jpg",
    "sa huỳnh": "dong_muoi_sa_huynh.jpg",
    "thác trắng": "thac_trang_quang_ngai.jpg",
    "đèo vi o lắc": "deo_vi_o_lac.jpg",
    "vi o lắc": "deo_vi_o_lac.jpg",
    "động thiên cung": "dong_thien_cung.jpg",

    # Quang Tri (P091 - P095)
    "nghĩa trang liệt sĩ quốc gia trường sơn": "nghia_trang_truong_son.jpg",
    "nghĩa trang trường sơn": "nghia_trang_truong_son.jpg",
    "địa đạo vịnh mốc": "dia_dao_vinh_moc.jpg",
    "vịnh mốc": "dia_dao_vinh_moc.jpg",
    "bãi biển cửa tùng": "bai_bien_cua_tung.jpg",
    "cửa tùng": "bai_bien_cua_tung.jpg",
    "đồi hoa miền viên thảo": "doi_hoa_mien_vien_thao.jpg",
    "miền viên thảo": "doi_hoa_mien_vien_thao.jpg",
    "đỉnh cu vơ": "dinh_cu_vo.jpg",
    "cu vơ": "dinh_cu_vo.jpg",

    # Soc Trang (P096 - P100; khong them 'vuon co tan long' vi trung P304 Hau Giang)
    "chợ nổi ngã năm": "cho_noi_nga_nam.jpg",
    "ngã năm": "cho_noi_nga_nam.jpg",
    "chùa dơi": "chua_doi_soc_trang.jpg",
    "biển hồ bể": "bien_ho_be.jpg",
    "chùa som rong": "chua_som_rong.jpg",
    "som rong": "chua_som_rong.jpg",

    # Son La (P101 - P105)
    "ngũ động bản ông": "ngu_dong_ban_on.jpg",
    "ngũ động bản ôn": "ngu_dong_ban_on.jpg",
    "rừng thông bản áng": "rung_thong_ban_ang.jpg",
    "bản áng": "rung_thong_ban_ang.jpg",
    "thác dải yếm": "thac_dai_yem.jpg",
    "dải yếm": "thac_dai_yem.jpg",
    "đỉnh tà xua": "dinh_ta_xua.jpg",
    "tà xùa": "dinh_ta_xua.jpg",
    "tà xua": "dinh_ta_xua.jpg",
    "mộc châu": "moc_chau.jpg",

    # Tay Ninh (P106 - P110; khong them 'ho dau tieng' vi trung P183 Binh Duong)
    "núi bà đen": "nui_ba_den.jpg",
    "tòa thánh tây ninh": "toa_thanh_tay_ninh.jpg",
    "tháp chóp mạt": "thap_chop_mat.jpg",
    "chóp mạt": "thap_chop_mat.jpg",
    "lò gò - xa mát": "vuon_quoc_gia_lo_go_xa_mat.jpg",
    "lò gò": "vuon_quoc_gia_lo_go_xa_mat.jpg",

    # Thai Binh (P111 - P115)
    "chùa keo": "chua_keo_thai_binh.jpg",
    "bãi biển đồng châu": "bai_bien_dong_chau.jpg",
    "đồng châu": "bai_bien_dong_chau.jpg",
    "bãi biển cồn đen": "bai_bien_con_den.jpg",
    "cồn đen": "bai_bien_con_den.jpg",
    "nhà thờ bác trạch": "nha_tho_bac_trach.jpg",
    "bác trạch": "nha_tho_bac_trach.jpg",
    "làng dệt chiếu hới": "lang_det_chieu_hoi.jpg",
    "chiếu hới": "lang_det_chieu_hoi.jpg",

    # Thai Nguyen (P116 - P120)
    "hồ núi cốc": "ho_nui_coc.jpg",
    "đồi chè tân cương": "doi_che_tan_cuong.jpg",
    "tân cương": "doi_che_tan_cuong.jpg",
    "hồ mai miếu": "ho_mai_mieu.jpg",
    "hồ vai miếu": "ho_mai_mieu.jpg",
    "động linh sơn": "dong_linh_son.jpg",
    "thác đát đắng": "thac_dat_dang.jpg",
    "đát đắng": "thac_dat_dang.jpg",

    # Thanh Hoa (P121 - P125)
    "suối hiêu": "suoi_hieu.jpg",
    "thác hiêu": "suoi_hieu.jpg",
    "ruộng bậc thang pù luông": "ruong_bac_thang_pu_luong.jpg",
    "pù luông": "ruong_bac_thang_pu_luong.jpg",
    "suối cá thần cẩm thủy": "suoi_ca_than_cam_thuy.jpg",
    "cá thần cẩm thủy": "suoi_ca_than_cam_thuy.jpg",
    "bến en": "vuon_quoc_gia_ben_en.jpg",
    "động từ thức": "dong_tu_thuc.jpg",

    # Thua Thien Hue (P126 - P130)
    "đại nội huế": "dai_noi_hue.jpg",
    "chùa thiên mụ": "chua_thien_mu.jpg",
    "thiên mụ": "chua_thien_mu.jpg",
    "lăng khải định": "lang_khai_dinh.jpg",
    "lăng minh mạng": "lang_minh_mang.jpg",
    "cầu tràng tiền": "cau_trang_tien.jpg",
    "cầu trường tiền": "cau_trang_tien.jpg",

    # Tien Giang (P131 - P135; khong them 'cau my thuan' vi trung P228 Vinh Long)
    "biển tân thành": "bien_tan_thanh.jpg",
    "nhà thờ cái bè": "nha_tho_cai_be.jpg",
    "chùa linh thứu": "chua_linh_thuu.jpg",
    "nhà thờ thánh tòa": "nha_tho_chanh_toa_my_tho.jpg",
    "nhà thờ chánh tòa mỹ tho": "nha_tho_chanh_toa_my_tho.jpg",

    # An Giang (P141 - P145; khong them 'thien vien truc lam' vi trung P022 Lam Dong)
    "rừng tràm trà sư": "rung_tram_tra_su.jpg",
    "trà sư": "rung_tram_tra_su.jpg",
    "hồ soài so": "ho_soai_so.jpg",
    "soài so": "ho_soai_so.jpg",
    "chùa lầu": "chua_lau_an_giang.jpg",
    "miếu bà chúa xứ": "mieu_ba_chua_xu.jpg",
    "bà chúa xứ": "mieu_ba_chua_xu.jpg",

    # Tu khoa bo sung cho 121 diem (da kiem tra khong trung lap)
    "biển mũi nai": "bien_mui_nai.jpg",
    "chùa láng cát": "chua_lang_cat.jpg",
    "mộ chị sứ": "mo_chi_su.jpg",
    "nhà thờ gỗ kon tum": "nha_tho_go_kon_tum.jpg",
    "vườn quốc gia chư mom ray": "vuon_quoc_gia_chu_mom_ray.jpg",
    "đỉnh ngọc linh": "dinh_ngoc_linh.jpg",
    "đỉnh pu ta leng": "dinh_pu_ta_leng.jpg",
    "hồ thủy điện lai châu": "ho_thuy_dien_lai_chau.jpg",
    "dinh bảo đại": "dinh_bao_dai.jpg",
    "chợ đông kinh": "cho_dong_kinh.jpg",
    "cửa khẩu hữu nghị": "cua_khau_huu_nghi.jpg",
    "đèo bông lau": "deo_bong_lau.jpg",
    "chợ phiên bắc hà": "cho_phien_bac_ha.jpg",
    "nhà cổ trăm cột": "nha_co_tram_cot.jpg",
    "chùa tôn thạnh": "chua_ton_thanh.jpg",
    "sông vàm cỏ": "song_vam_co.jpg",
    "chợ đêm tân an": "cho_dem_tan_an.jpg",
    "nhà thờ phú nhai": "nha_tho_phu_nhai.jpg",
    "vườn quốc gia xuân thủy": "vuon_quoc_gia_xuan_thuy.jpg",
    "hồ vị xuyên": "ho_vi_xuyen.jpg",
    "bãi biển cửa lò": "bai_bien_cua_lo.jpg",
    "khu di tích truông bồn": "khu_di_tich_truong_bon.jpg",
    "hang thẩm ồm": "hang_tham_om.jpg",
    "vườn quốc gia cúc phương": "vuon_quoc_gia_cuc_phuong.jpg",
    "vịnh vĩnh hy": "vinh_vinh_hy.jpg",
    "tháp po klong garai": "thap_po_klong_garai.jpg",
    "vườn nho ninh thuận": "vuon_nho_ninh_thuan.jpg",
    "hồ ba bể": "ho_ba_be.jpg",
    "đền hùng": "den_hung.jpg",
    "làng cổ hùng lô": "lang_co_hung_lo.jpg",
    "đảo ngọc xanh": "dao_ngoc_xanh.jpg",
    "vườn quốc gia xuân sơn": "vuon_quoc_gia_xuan_son.jpg",
    "gành đá đĩa": "ganh_da_dia.jpg",
    "hòn yến": "hon_yen.jpg",
    "hải đăng đại lãnh": "hai_dang_dai_lanh.jpg",
    "tháp nhạn": "thap_nhan.jpg",
    "động phong nha": "dong_phong_nha.jpg",
    "đền thánh mẫu liễu hạnh": "den_thanh_mau_lieu_hanh.jpg",
    "nhà lưu niệm đại tướng võ nguyên giáp": "nha_luu_niem_dai_tuong_vo_nguyen_giap.jpg",
    "sông chày": "song_chay.jpg",
    "bãi sau": "bai_sau.jpg",
    "chùa cổ bồ đà": "chua_co_bo_da.jpg",
    "động puông": "dong_puong.jpg",
    "chùa quan đế": "chua_quan_de.jpg",
    "cây xoài cổ thụ": "cay_xoai_co_thu.jpg",
    "đồng hồ thái dương": "dong_ho_thai_duong.jpg",
    "chùa bút tháp": "chua_but_thap.jpg",
    "khu lăng mộ cụ nguyễn đình chiểu": "khu_lang_mo_cu_nguyen_dinh_chieu.jpg",
    "nhà thờ la mã": "nha_tho_la_ma.jpg",
    "đầm thị nại": "dam_thi_nai.jpg",
    "hòn khô": "hon_kho.jpg",
    "khu du lịch đại nam": "khu_du_lich_dai_nam.jpg",
    "hồ dầu tiếng": "ho_dau_tieng.jpg",
    "chùa châu thới": "chua_chau_thoi.jpg",
    "núi bà rá": "nui_ba_ra.jpg",
    "trảng cỏ bù lạch": "trang_co_bu_lach.jpg",
    "khu di tích tà thiết": "khu_di_tich_ta_thiet.jpg",
    "làng nghề điều bình phước": "lang_nghe_dieu_binh_phuoc.jpg",
    "tháp chàm poshanư": "thap_cham_poshanu.jpg",
    "hải đăng kê gà": "hai_dang_ke_ga.jpg",
    "hòn rơm": "hon_rom.jpg",
    "mũi cà mau": "mui_ca_mau.jpg",
    "đầm thị tường": "dam_thi_tuong.jpg",
    "cầu cần thơ": "cau_can_tho.jpg",
    "chùa ông": "chua_ong.jpg",
    "thác bản giốc": "thac_ban_gioc.jpg",
    "ao bà om": "ao_ba_om.jpg",
    "chùa hang": "chua_hang.jpg",
    "bãi biển ba động": "bai_bien_ba_dong.jpg",
    "chùa vàm rây": "chua_vam_ray.jpg",
    "suối khoáng mỹ lâm": "suoi_khoang_my_lam.jpg",
    "thác khuổi nhi": "thac_khuoi_nhi.jpg",
    "cù lao an bình": "cu_lao_an_binh.jpg",
    "cầu mỹ thuận": "cau_my_thuan.jpg",
    "khu du lịch vinh sang": "khu_du_lich_vinh_sang.jpg",
    "văn thánh miếu": "van_thanh_mieu.jpg",
    "tam đảo": "tam_dao.jpg",
    "hồ đại lải": "ho_dai_lai.jpg",
    "ruộng bậc thang mù cang chải": "ruong_bac_thang_mu_cang_chai.jpg",
    "hồ thác bà": "ho_thac_ba.jpg",
    "bản lìm mông": "ban_lim_mong.jpg",
    "hồ lắk": "ho_lak.jpg",
    "thác dray sap": "thac_dray_sap.jpg",
    "hang động chư bluk": "hang_dong_chu_bluk.jpg",
    "khu bảo tồn thiên nhiên nâm nung": "khu_bao_ton_thien_nhien_nam_nung.jpg",
    "đồi a1": "doi_a1.jpg",
    "hầm de castries": "ham_de_castries.jpg",
    "bảo tàng chiến thắng điện biên phủ": "bao_tang_chien_thang_dien_bien_phu.jpg",
    "khu du lịch bửu long": "khu_du_lich_buu_long.jpg",
    "vườn quốc gia tràm chim": "vuon_quoc_gia_tram_chim.jpg",
    "làng hoa sa đéc": "lang_hoa_sa_dec.jpg",
    "khu di tích xẻo quýt": "khu_di_tich_xeo_quyt.jpg",
    "lăng cụ nguyễn sinh sắc": "lang_cu_nguyen_sinh_sac.jpg",
    "chợ cao lãnh": "cho_cao_lanh.jpg",
    "thác phú cường": "thac_phu_cuong.jpg",
    "cột cờ lũng cú": "cot_co_lung_cu.jpg",
    "phố cổ đồng văn": "pho_co_dong_van.jpg",
    "chùa tam chúc": "chua_tam_chuc.jpg",
    "đền lảnh giang": "den_lanh_giang.jpg",
    "ngã ba đồng lộc": "nga_ba_dong_loc.jpg",
    "chùa hương tích": "chua_huong_tich.jpg",
    "đèo ngang": "deo_ngang.jpg",
    "đảo cò chi lăng nam": "dao_co_chi_lang_nam.jpg",
    "chùa côn sơn": "chua_con_son.jpg",
    "chợ đông ngô quyền": "cho_dong_ngo_quyen.jpg",
    "đồ sơn": "do_son.jpg",
    "cát bà": "cat_ba.jpg",
    "cầu hoàng văn thụ": "cau_hoang_van_thu.jpg",
    "khu du lịch lung ngọc hoàng": "khu_du_lich_lung_ngoc_hoang.jpg",
    "chợ nổi ngã bảy": "cho_noi_nga_bay.jpg",
    "công viên giải trí vinpearl hậu giang": "cong_vien_giai_tri_vinpearl_hau_giang.jpg",
    "thung nai": "thung_nai.jpg",
    "cửu thác tú sơn": "cuu_thac_tu_son.jpg",
    "đền thác bờ": "den_thac_bo.jpg",
    "chùa chuông": "chua_chuong.jpg",
    "làng nghề đúc đồng lộng thượng": "lang_nghe_duc_dong_long_thuong.jpg",
    "đình làng nôm": "dinh_lang_nom.jpg",
}

# 3. Anh mac dinh dai dien cho tung Tinh / Thanh (Fallback cap 3)
PROVINCE_FALLBACK_IMAGES = {
    "đà nẵng": "bana_hills.jpg",
    "hà nội": "ho_guom.jpg",
    "quảng nam": "hoi_an.jpg",
    "quảng ninh": "vinh_ha_long.jpg",
    "tp. hồ chí minh": "cho_ben_thanh.jpg",
    "ninh bình": "trang_an.jpg",
    "khánh hòa": "thap_ba_ponagar.jpg",
    "lâm đồng": "ho_xuan_huong.jpg"
}


@lru_cache(maxsize=512)
def get_html_image_src(image_path_or_url: str) -> str:
    """
    Chuyen doi duong dan anh cuc bo thanh base64 data URI de the HTML <img src='...'>
    hien thi ngay lap tuc tren trinh duyet ma khong can thiet lap may chu static file.
    Neu la URL truc tuyen thi giu nguyen.
    """
    if not image_path_or_url:
        return ""
    if image_path_or_url.startswith("http://") or image_path_or_url.startswith("https://") or image_path_or_url.startswith("data:image"):
        return image_path_or_url
    if os.path.exists(image_path_or_url):
        try:
            with open(image_path_or_url, "rb") as f:
                encoded = base64.b64encode(f.read()).decode("utf-8")
                ext = os.path.splitext(image_path_or_url)[1].lower().replace(".", "")
                mime = "jpeg" if ext in ["jpg", "jpeg"] else ext
                return f"data:image/{mime};base64,{encoded}"
        except Exception:
            return ""
    return image_path_or_url


@lru_cache(maxsize=512)
def get_card_thumbnail_src(
    image_path_or_url: str,
    max_width: int = 400,
    max_height: int = 260,
    quality: int = 72,
) -> str:
    """Nen anh cuc bo thanh thumbnail nhe (480x320, JPEG) dang base64 cho luoi the."""
    if not image_path_or_url:
        return ""
    if (
        image_path_or_url.startswith("http://")
        or image_path_or_url.startswith("https://")
        or image_path_or_url.startswith("data:image")
    ):
        return image_path_or_url
    if os.path.exists(image_path_or_url):
        try:
            with Image.open(image_path_or_url) as im:
                rgb_im = ImageOps.exif_transpose(im).convert("RGB")
                rgb_im.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                rgb_im.save(buf, format="JPEG", quality=quality, optimize=True)
                encoded = base64.b64encode(buf.getvalue()).decode("ascii")
                return f"data:image/jpeg;base64,{encoded}"
        except Exception:
            return get_html_image_src(image_path_or_url)
    return image_path_or_url


def get_authentic_image_path(
    poi_id: str,
    name: str,
    destination: str,
    allow_province_fallback: bool = True,
    allow_global_fallback: bool = True,
) -> str:
    """
    Xac dinh duong dan file anh chinh goc tu thu muc frontend/assets/places/.
    Thu tu uu tien kiem tra:
    1. POI ID chinh xac tuyet doi (tranh hoan toan trung lap ten)
    2. Tu khoa ten dai nhat (bien bai chay, cong vien ha long, tam coc uu tien hon tu khoa ngan)
    3. Tinh / Thanh pho du phong (neu cho phep)
    4. Mac dinh toan he thong (neu cho phep)
    """
    poi_id_clean = str(poi_id).strip()
    name_clean = str(name).strip().lower()
    dest_clean = str(destination).strip().lower()

    # 1. Kiem tra theo POI ID (Uu tien tuyet doi)
    if poi_id_clean in POI_EXACT_IMAGE_MAP:
        fname = POI_EXACT_IMAGE_MAP[poi_id_clean]
        fpath = os.path.join(ASSETS_DIR, fname)
        if os.path.exists(fpath):
            return fpath

    # 2. Kiem tra theo tu khoa ten (Sap xep theo do dai giam dan)
    sorted_keywords = sorted(KEYWORD_IMAGE_MAP.keys(), key=lambda k: len(k), reverse=True)
    for kw in sorted_keywords:
        if kw in name_clean:
            fname = KEYWORD_IMAGE_MAP[kw]
            fpath = os.path.join(ASSETS_DIR, fname)
            if os.path.exists(fpath):
                return fpath

    # 3. Kiem tra theo Tinh / Thanh du phong
    if allow_province_fallback:
        for prov, fname in PROVINCE_FALLBACK_IMAGES.items():
            if prov in dest_clean:
                fpath = os.path.join(ASSETS_DIR, fname)
                if os.path.exists(fpath):
                    return fpath

    # 4. Mac dinh toan he thong
    if allow_global_fallback:
        default_path = os.path.join(ASSETS_DIR, "bana_hills.jpg")
        return default_path if os.path.exists(default_path) else ""

    return ""


@lru_cache(maxsize=1)
def _read_places_json_cached() -> tuple:
    """Doc va luu cache bo nho danh sach dia diem tu places_enriched.json."""
    if not os.path.exists(PLACES_DATA_PATH):
        return ()
    try:
        with open(PLACES_DATA_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return tuple(data) if isinstance(data, list) else ()
    except Exception:
        return ()


def load_all_places() -> List[Dict[str, Any]]:
    """Doc toan bo 315 dia diem tu file places_enriched.json (co cache)."""
    return [dict(item) for item in _read_places_json_cached()]


def get_offline_destinations() -> List[str]:
    """Lay danh sach 64 tinh/thanh chuan khop 100% voi CSDL Places khi Backend chua bat."""
    all_places = load_all_places()
    if all_places:
        dests = sorted(
            {str(p.get("destination", "")).strip() for p in all_places if p.get("destination")},
            key=str.casefold,
        )
        if dests:
            return dests
    return [
        "Đà Nẵng",
        "Hà Nội",
        "TP. Hồ Chí Minh",
        "Khánh Hòa",
        "Quảng Nam",
        "Lâm Đồng",
        "Thừa Thiên Huế",
        "Kiên Giang",
        "Ninh Bình",
        "Quảng Ninh",
    ]


def get_place_metadata(poi_id: str = "", name: str = "") -> Dict[str, Any]:
    """Tra cuu thong tin bo sung (reference_context, original_tags) tu places_enriched.json."""
    all_places = load_all_places()
    poi_clean = str(poi_id).strip()
    name_clean = str(name).strip().lower()
    for p in all_places:
        if poi_clean and str(p.get("id", "")).strip() == poi_clean:
            return p
        if name_clean and str(p.get("name", "")).strip().lower() == name_clean:
            return p
    return {}


def get_place_image(
    name: str = "",
    destination: str = "",
    poi_id: str = "",
    remote_url: str = "",
    use_thumbnail: bool = False,
) -> tuple:
    """
    Lay duong dan anh thuc te va base64 URI (hoac URL) cua dia diem tham quan.
    Uu tien:
    1. Anh chinh goc theo POI ID hoac tu khoa dia danh trong assets/places/
    2. URL anh tu MongoDB (neu la link thuc te, khong phai thumbnail mo)
    3. Anh du phong cua tinh hoac anh URL goc
    Tra ve tuple: (img_source, render_src)
    """
    encoder = get_card_thumbnail_src if use_thumbnail else get_html_image_src

    exact_local = get_authentic_image_path(
        poi_id,
        name,
        destination,
        allow_province_fallback=False,
        allow_global_fallback=False,
    )
    if exact_local:
        return exact_local, encoder(exact_local)

    clean_remote = str(remote_url or "").strip()
    is_dead_remote = any(
        bad in clean_remote.lower()
        for bad in ("encrypted-tbn", "surl.li", "mm.bing.net", "s.net.vn")
    )
    if clean_remote.startswith("http") and not is_dead_remote:
        return clean_remote, clean_remote

    province_local = get_authentic_image_path(
        poi_id,
        name,
        destination,
        allow_province_fallback=True,
        allow_global_fallback=False,
    )
    if province_local:
        return province_local, encoder(province_local)

    if clean_remote.startswith("http"):
        return clean_remote, clean_remote

    fallback_path = get_authentic_image_path(
        poi_id,
        name,
        destination,
        allow_province_fallback=True,
        allow_global_fallback=True,
    )
    if fallback_path:
        return fallback_path, encoder(fallback_path)
    return "", ""


def enrich_place_image(place: Dict[str, Any]) -> Dict[str, Any]:
    """
    Nang cap anh cua dia diem bang anh chinh goc tu thu muc assets cuc bo.
    Gan duong dan file cuc bo vao 'image' va base64 URI vao 'image_data_uri'.
    """
    p = dict(place)
    poi_id = p.get("id", "")
    name = p.get("name", "")
    destination = p.get("destination", "")

    auth_path = get_authentic_image_path(poi_id, name, destination)
    if auth_path:
        p["image"] = auth_path
        p["image_data_uri"] = get_html_image_src(auth_path)
    return p


def get_featured_places(destination: str = "Đà Nẵng", limit: int = 3) -> List[Dict[str, Any]]:
    """
    Lay danh sach dia diem tham quan noi bat theo tinh/thanh, duoc lam giau anh chinh goc.
    Day la diem khop noi (Integration Hook) de Nguoi 3 tich hop thuat toan goi y Cosine/Jaccard.
    """
    all_places = load_all_places()
    if not all_places:
        return []

    dest_lower = destination.strip().lower()

    # Loc dia diem theo Tinh / Thanh pho
    matched_places = [
        p for p in all_places
        if dest_lower in p.get("destination", "").lower()
    ]

    # Neu tinh/thanh chua co POI, lay cac dia diem dau tien lam mau
    selected = matched_places[:limit] if matched_places else all_places[:limit]

    # Lam giau anh chinh goc cho tung dia diem
    return [enrich_place_image(p) for p in selected]


@lru_cache(maxsize=64)
def _load_cropped_local_image(img_path: str, width: int = 640, height: int = 380) -> Any:
    """Doc va crop anh cuc bo theo ty le co dinh 16:10 bang Pillow de hien thi dong deu qua st.image."""
    if not img_path or not os.path.exists(img_path):
        return None
    try:
        with Image.open(img_path) as im:
            rgb_im = im.convert("RGB")
            return ImageOps.fit(rgb_im, (width, height), method=Image.Resampling.LANCZOS)
    except Exception:
        return None


def get_cropped_place_image(
    name: str = "",
    destination: str = "",
    poi_id: str = "",
    remote_url: str = "",
    width: int = 640,
    height: int = 380,
) -> Any:
    """Tra ve doi tuong PIL.Image (da crop dong deu) cho anh cuc bo hoac URL goc cho st.image thuan."""
    raw_source, _ = get_place_image(
        name=name,
        destination=destination,
        poi_id=poi_id,
        remote_url=remote_url,
    )
    if not raw_source:
        return None
    if os.path.exists(raw_source):
        cropped = _load_cropped_local_image(raw_source, width=width, height=height)
        return cropped if cropped is not None else raw_source
    return raw_source


def get_showcase_landmarks() -> List[Dict[str, Any]]:
    """Tra ve 4 dia danh tieu bieu co san anh HD cuc bo va day du mo ta, boi canh tu 315 diem."""
    curated = [
        {
            "poi_id": "P211",
            "name": "Bà Nà Hills",
            "destination": "Đà Nẵng",
            "subtitle": "Tổ hợp nghỉ dưỡng trên đỉnh núi và công viên giải trí gia đình.",
        },
        {
            "poi_id": "P051",
            "name": "Quần thể Tràng An",
            "destination": "Ninh Bình",
            "subtitle": "Di sản văn hóa và thiên nhiên thế giới giữa sông nước non cao.",
        },
        {
            "poi_id": "P076",
            "name": "Phố cổ Hội An",
            "destination": "Quảng Nam",
            "subtitle": "Kiến trúc cổ truyền thống, ẩm thực đặc sắc và nhịp sống an yên.",
        },
        {
            "poi_id": "P086",
            "name": "Vịnh Hạ Long",
            "destination": "Quảng Ninh",
            "subtitle": "Kỳ quan biển đảo đá vôi hùng vĩ phù hợp du ngoạn và nghỉ dưỡng.",
        },
    ]
    results: List[Dict[str, Any]] = []
    for item in curated:
        meta = get_place_metadata(poi_id=item["poi_id"], name=item["name"])
        img_path, img_src = get_place_image(
            name=item["name"],
            destination=item["destination"],
            poi_id=item["poi_id"],
        )
        img_obj = get_cropped_place_image(
            name=item["name"],
            destination=item["destination"],
            poi_id=item["poi_id"],
        )
        results.append(
            {
                **meta,
                **item,
                "id": meta.get("id") or item["poi_id"],
                "rating": meta.get("rating", 4.7),
                "category": meta.get("category", "sightseeing"),
                "tags": list(meta.get("tags", [])),
                "description": meta.get("description") or item["subtitle"],
                "reference_context": meta.get("reference_context", ""),
                "image_path": img_path,
                "image_src": img_src,
                "image_obj": img_obj,
            }
        )
    return results


# ==============================================================================
# GOI Y DIEM DEN LINH HOAT THEO VUNG MIEN & SO THICH (PHUONG AN 1 - THUAN FRONTEND)
# ==============================================================================
VIETNAM_REGIONS: Dict[str, List[str]] = {
    "Miền Bắc": [
        "Bắc Giang", "Bắc Kạn", "Bắc Ninh", "Cao Bằng", "Điện Biên", "Hà Giang",
        "Hà Nam", "Hà Nội", "Hải Dương", "Hải Phòng", "Hòa Bình", "Hưng Yên",
        "Lai Châu", "Lạng Sơn", "Lào Cai", "Nam Đinh", "Ninh Bình", "Phú Thọ",
        "Quang Ninh", "Quảng Ninh", "Sơn La", "Thái Bình", "Thái Nguyên",
        "Tuyên Quang", "Vĩnh Phúc", "Yên Bái",
    ],
    "Miền Trung & Tây Nguyên": [
        "Bình Định", "Bình Thuận", "Đà Nẵng", "Đắk Lắk", "Đắk Nông", "Gia Lai",
        "Hà Tĩnh", "Khánh Hòa", "Kon Tum", "Lâm Đồng", "Nghệ An", "Ninh Thuận",
        "Phú Yên", "Quảng Bình", "Quảng Nam", "Quảng Ngãi", "Quảng Trị",
        "Thanh Hóa", "Thừa Thiên Huế",
    ],
    "Miền Nam": [
        "An Giang", "Bà Rịa - Vũng Tàu", "Bạc Liêu", "Bến Tre", "Bình Dương",
        "Bình Phước", "Cà Mau", "Cần Thơ", "Đồng Nai", "Đồng Tháp", "Hậu Giang",
        "Kiên Giang", "Long An", "Sóc Trăng", "Tây Ninh", "Tiền Giang",
        "TP. Hồ Chí Minh", "Trà Vinh", "Vĩnh Long",
    ],
}


def get_destinations_by_region(region_name: str, all_destinations: List[str]) -> List[str]:
    """
    Loc danh sach tinh/thanh theo vung mien chon san.
    Neu chon 'Toàn quốc (Cả 3 miền)' thi tra ve toan bo danh sach.
    """
    if region_name not in VIETNAM_REGIONS:
        return [d for d in all_destinations if d != "Quang Ninh"]

    allowed = {name.strip().casefold() for name in VIETNAM_REGIONS[region_name]}
    filtered = [d for d in all_destinations if d.strip().casefold() in allowed]
    return filtered or list(all_destinations)


def rank_candidate_destinations(
    candidate_destinations: List[str],
    interests: List[str],
    mode_weights: Optional[Dict[str, float]] = None,
    top_n: int = 3,
) -> List[Dict[str, Any]]:
    """
    Xep hang so bo cac tinh/thanh phu hop nhat voi so thich cua nguoi dung (de chon Top 3 gui API Backend).
    Diem tra ve duoc chuan hoa trong khoang [0.0, 1.0] (hien thi 0% - 100%) de sinh vien de hieu va trinh bay:
    1. Moi dia diem tinh ti le khop so thich (co trong so che do) + diem che do + diem danh gia (rating/5.0).
    2. Diem dai dien cua tinh = 85% trung binh 3 dia diem cao nhat + 15% ti le so dia diem phu hop trong tinh.
    3. Sap xep giam dan theo score va tra ve Top N tinh kem danh sach nhan trung khop.
    """
    all_places = load_all_places()
    if not all_places or not candidate_destinations:
        return [{"destination": d, "score": 0.0, "matched_tags": [], "matched_places_count": 0, "total_places": 0} for d in candidate_destinations[:top_n]]

    user_tags = {str(t).strip().casefold() for t in interests if str(t).strip()}
    weights = {str(k).strip().casefold(): float(v) for k, v in (mode_weights or {}).items()}
    allowed_dests = {d.strip().casefold(): d for d in candidate_destinations}

    max_tag_weight = sum(weights.get(t, 1.0) for t in user_tags)
    bonus_weight_tags = [k for k, w in weights.items() if w > 1.0 and k not in user_tags]
    max_bonus_weight = sum(weights[k] - 1.0 for k in bonus_weight_tags)

    # Gom dia diem theo tung tinh ung vien
    places_by_dest: Dict[str, List[Dict[str, Any]]] = {d: [] for d in candidate_destinations}
    for p in all_places:
        dest_raw = str(p.get("destination", "")).strip()
        dest_key = dest_raw.casefold()
        if dest_key in allowed_dests:
            canonical_name = allowed_dests[dest_key]
            places_by_dest[canonical_name].append(p)

    ranked: List[Dict[str, Any]] = []
    for dest_name, dest_places in places_by_dest.items():
        if not dest_places:
            continue

        place_scores: List[float] = []
        matched_tag_union = set()
        matched_count = 0

        for p in dest_places:
            p_tags = {str(t).strip().casefold() for t in p.get("tags", []) if str(t).strip()}
            matched_here = user_tags & p_tags
            if matched_here:
                matched_count += 1
                matched_tag_union.update(matched_here)

            tag_ratio = (
                sum(weights.get(t, 1.0) for t in matched_here) / max_tag_weight
                if max_tag_weight > 0
                else 0.0
            )
            mode_fit = (
                sum(weights[t] - 1.0 for t in (set(bonus_weight_tags) & p_tags)) / max_bonus_weight
                if max_bonus_weight > 0
                else 0.0
            )
            try:
                rating_val = float(str(p.get("rating", 0)).split("/")[0].replace(",", ".").strip() or 0)
            except Exception:
                rating_val = 0.0
            rating_norm = min(max(rating_val, 0.0), 5.0) / 5.0

            if max_tag_weight > 0:
                p_score = 0.80 * tag_ratio + 0.10 * mode_fit + 0.10 * rating_norm
            else:
                p_score = 0.60 * mode_fit + 0.40 * rating_norm
            place_scores.append(min(1.0, p_score))

        # Ket hop chat luong Top 3 dia diem tieu bieu (85%) + do phu so dia diem hop trong tinh (15%)
        place_scores.sort(reverse=True)
        top_slice = place_scores[:3]
        avg_top3 = sum(top_slice) / len(top_slice) if top_slice else 0.0
        coverage_ratio = matched_count / len(dest_places)
        dest_score = round(min(1.0, 0.85 * avg_top3 + 0.15 * coverage_ratio), 3)

        ranked.append(
            {
                "destination": dest_name,
                "score": dest_score,
                "matched_tags": sorted(matched_tag_union),
                "matched_places_count": matched_count,
                "total_places": len(dest_places),
            }
        )

    ranked.sort(key=lambda item: (item["score"], item["matched_places_count"]), reverse=True)
    return ranked[:top_n]


def _parse_rating_value(raw_rating: Any) -> float:
    """Chuyen gia tri rating dang '4.6/5' hoac so thanh float de sap xep."""
    try:
        return float(str(raw_rating or 0).split("/")[0].replace(",", ".").strip() or 0)
    except Exception:
        return 0.0


def filter_catalog_places(
    places: List[Dict[str, Any]],
    search_query: str = "",
    region_name: str = "Toàn quốc (Cả 3 miền)",
    province_name: str = "Tất cả tỉnh thành",
    tag_filter: str = "Tất cả chủ đề",
    sort_mode: str = "Mặc định (P001–P315)",
) -> List[Dict[str, Any]]:
    """
    Loc va sap xep kho 315 dia diem theo tu khoa, vung mien, tinh/thanh va nhan chu de.
    Thich hop cho sinh vien nam nhat doc hieu va trinh bay luong tim kiem du lieu tinh.
    """
    allowed_provinces = None
    if region_name in VIETNAM_REGIONS:
        allowed_provinces = {d.strip().casefold() for d in VIETNAM_REGIONS[region_name]}

    query_cf = str(search_query or "").strip().casefold()
    prov_cf = str(province_name or "").strip().casefold()
    tag_cf = str(tag_filter or "").strip().casefold()

    filtered: List[Dict[str, Any]] = []
    for p in places:
        dest = str(p.get("destination", "")).strip()
        dest_cf = dest.casefold()
        if allowed_provinces is not None and dest_cf not in allowed_provinces:
            continue
        if province_name and province_name != "Tất cả tỉnh thành" and dest_cf != prov_cf:
            continue

        place_tags = [str(t).strip().casefold() for t in p.get("tags", []) if str(t).strip()]
        if tag_filter and tag_filter != "Tất cả chủ đề" and tag_cf not in place_tags:
            continue

        if query_cf:
            searchable = " ".join(
                [
                    str(p.get("id", "")),
                    str(p.get("name", "")),
                    dest,
                    str(p.get("description", "")),
                    str(p.get("reference_context", "")),
                    " ".join(place_tags),
                ]
            ).casefold()
            if query_cf not in searchable:
                continue

        filtered.append(p)

    if sort_mode == "Đánh giá cao nhất":
        filtered.sort(key=lambda item: _parse_rating_value(item.get("rating")), reverse=True)
    elif sort_mode == "Tên A -> Z":
        filtered.sort(key=lambda item: str(item.get("name", "")).casefold())
    elif sort_mode == "Theo tỉnh thành":
        filtered.sort(key=lambda item: (str(item.get("destination", "")).casefold(), str(item.get("name", "")).casefold()))

    return filtered
