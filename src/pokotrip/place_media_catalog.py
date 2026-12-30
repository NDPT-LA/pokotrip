"""Curated verified real photos, iconic check-in photo spots, and review highlights for showcase cities.

Keeps PokoTrip's 4 pre-built showcase trips (Đà Lạt, Trường Châu, Sài Gòn, Tokyo) rich, fast,
and reliable on static GitHub Pages while live trips dynamically fetch fresh photos & reviews
through Yuzu (`MediaScoutAgent`).
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from pokotrip.models import PhotoSpot, PlaceCandidate, PlacePhoto, ReviewHighlight
from pokotrip.tools.media_scout import build_fallback_photo_spots


def _sp(title: str, angle_tip: str, best_light: str) -> PhotoSpot:
    return PhotoSpot(title=title, angle_tip=angle_tip, best_light=best_light)


CURATED_PHOTO_SPOTS: dict[str, list[PhotoSpot]] = {
    # ==================== ĐÀ LẠT ====================
    "dl_ch3": [
        _sp(
            "Góc cầu gỗ chữ S hướng thẳng biển mây",
            "Đứng giữa sàn gỗ quay nhẹ lưng về phía biển mây, chụp góc rộng 0.5x–1x từ trên dốc nhìn xuống để thấy trọn đường gỗ uốn lượn.",
            "05:15–05:55 bình minh ló dạng",
        ),
        _sp(
            "Góc cối xay gió & đồi chè Cầu Đất phía sau",
            "Chếch máy sang bên cánh quạt gió trắng nổi bật trên nền sương sớm và đồi chè xanh mướt.",
            "05:45–06:25 nắng xiên vàng ấm",
        ),
    ],
    "dl_ch1": [
        _sp(
            "Góc cây thông cô đơn trên đỉnh đồi",
            "Lùi xuống triền cỏ khoảng 5m, lấy trọn dáng cây thông nghiêng cùng biển mây trắng phủ thung lũng phía sau.",
            "05:20–06:10 sáng sớm",
        ),
        _sp(
            "Góc ngược sáng đón tia nắng xuyên rừng thông",
            "Hạ độ sáng (-0.5 EV) chụp bóng dáng đứng trên sống đồi giữa lớp sương mù bảng lảng.",
            "05:50–06:30 sáng",
        ),
    ],
    "dl_ch2": [
        _sp(
            "Góc đỉnh đồi Đa Phú nhìn toàn cảnh thung lũng mây",
            "Chụp ngang góc rộng hướng về phía Đông Bắc khi mây còn dày kín thung lũng.",
            "05:15–06:00 sáng",
        ),
        _sp(
            "Góc lều cắm trại & rừng thông sớm",
            "Chụp candid cầm ly cà phê nóng trước rừng thông sương sớm, tone ấm cực chill.",
            "06:00–06:45 sáng",
        ),
    ],
    "dl_c1": [
        _sp(
            "Góc nhà kính giữa vườn cúc họa mi (iconic)",
            "Đứng ở lối đi gạch giữa vườn cúc, chụp hơi chếch 30° lấy trọn khung nhà kính gỗ và cánh hoa cúc trắng phía trước.",
            "06:45–08:30 sáng (nắng trong & cực vắng)",
        ),
        _sp(
            "Góc ban công gỗ ngắm thung lũng nhà lồng lên đèn",
            "Ngồi tựa lan can gỗ chụp 2x chân dung hướng ra thung lũng Trại Mát, đẹp nhất lúc nắng xiên chiều hoặc khi nhà kính lên đèn.",
            "16:30–17:45 chiều vàng",
        ),
    ],
    "dl_c2": [
        _sp(
            "Góc xưởng rang gỗ & tường kính ánh sáng công nghiệp",
            "Chụp góc 1x từ bàn dài trung tâm lấy chiều sâu khu rang cà phê và khung cửa sáng.",
            "08:30–10:30 sáng",
        ),
        _sp(
            "Flatlay ly Cold Brew Cầu Đất & túi hạt rang",
            "Đặt ly thủy tinh trên mặt bàn gỗ mộc, chụp góc 45° rõ màu hổ phách của cà phê.",
            "Cả ngày (trong nhà rộng rãi)",
        ),
    ],
    "dl_c3": [
        _sp(
            "Góc mặt tiền nhà gỗ & biển hiệu phong cách Ghibli",
            "Đứng phía ngoài sân sỏi chụp vào hiên gỗ ấm cúng với cây xanh và bảng hiệu vải cute.",
            "08:30–10:00 hoặc 15:00–16:30",
        ),
        _sp(
            "Góc hiên cửa sổ gỗ & tiệm bánh mì",
            "Ngồi tựa khung cửa gỗ bên trong nhìn ra sân nắng, chụp chân dung 2x tông màu film Nhật.",
            "15:00–16:45 nắng xiên",
        ),
    ],
    "dl_b1": [
        _sp(
            "Cận cảnh lò đổ bánh căn đất nung bốc khói",
            "Chụp nhanh khoảnh khắc cô chủ mở nắp khuôn đất với bánh căn trứng lòng đào nóng hổi.",
            "07:30–09:00 sáng",
        ),
        _sp(
            "Top-down mẹt bánh căn + chén xíu mại mắm nêm",
            "Đặt đĩa bánh căn bên cạnh chén xíu mại có hành lá và ly sữa đậu nành, chụp 45° zoom 2x.",
            "Ngay khi dọn nóng lên bàn",
        ),
    ],
    "dl_b2": [
        _sp(
            "Góc chén xíu mại da heo nóng hổi chấm bánh mì",
            "Bẻ nửa ổ bánh mì giòn chấm ngập nước xíu mại đỏ cam, chụp cận 2x cực kích thích vị giác.",
            "07:00–08:45 sáng",
        ),
    ],
    "dl_a1": [
        _sp(
            "Góc mặt tiền 3 chóp mái tam giác Ga Đà Lạt",
            "Đứng giữa sân rộng phía trước nhà ga, chụp góc 1x đối xứng lấy trọn 3 đỉnh mái tượng trưng núi Langbiang.",
            "09:15–10:30 sáng nắng trong",
        ),
        _sp(
            "Góc toa tàu gỗ cổ & đường ray",
            "Đứng bên bậc lên xuống toa tàu hoặc nghiêng đầu qua ô cửa gỗ cổ, mặc đồ tone be/nâu/trắng rất ăn ảnh.",
            "09:30–10:45 hoặc 15:30–16:45",
        ),
    ],
    "dl_a2": [
        _sp(
            "Góc nụ hoa Atiso kính xanh Quảng Trường Lâm Viên",
            "Chụp từ góc thấp hơi chéo bên bậc thang hướng lên khối kính nụ hoa và bầu trời xanh.",
            "08:30–10:00 hoặc 16:00–17:30",
        ),
        _sp(
            "Góc bờ Hồ Xuân Hương hàng thông phản chiếu",
            "Chụp dọc lối đi ven hồ lúc mặt nước phẳng lặng có ánh nắng cuối chiều.",
            "16:30–17:45 chiều",
        ),
    ],
    "dl_l1": [
        _sp(
            "Mâm nem nướng cuốn bánh tráng & tương đậu nóng",
            "Sắp đầy đủ đĩa nem nướng vàng ươm, ram giòn, rau sống và chén tương chấm sệt rồi chụp góc 45°.",
            "11:30–13:00 trưa",
        ),
    ],
    "dl_l2": [
        _sp(
            "Cận cảnh tô bánh ướt lòng gà trứng non đầy ắp",
            "Gắp miếng lòng gà & trứng non nổi trên lớp bánh ướt nóng, thêm chén nước mắm ớt kế bên.",
            "11:00–13:00",
        ),
    ],
    "dl_ac1": [
        _sp(
            "Góc hiên gỗ tầng dưới nhìn thẳng thung lũng thông",
            "Ngồi ghế gỗ ngoài hiên hướng mắt ra đồi, chụp từ phía sau chéo 45° lấy cả người và thung lũng nắng vàng.",
            "14:45–16:30 nắng chiều cực mềm",
        ),
        _sp(
            "Góc khung cửa vòm & vườn hoa cúc trước sân",
            "Đứng gần lối bậc thang gỗ chụp lên lấy khung quán gỗ kiểu Đà Lạt cổ điển.",
            "15:00–16:15",
        ),
    ],
    "dl_s1": [
        _sp(
            "Góc ban công đồi thông bắt trọn hoàng hôn đỏ rực",
            "Canh trước lúc mặt trời chạm đỉnh thông 15 phút, hạ sáng nhẹ (-0.3 EV) để giữ rõ tầng mây cam tím.",
            "17:05–17:50 (giờ vàng)",
        ),
        _sp(
            "Góc ngắm cáp treo & toàn cảnh Đà Lạt lên đèn",
            "Chụp thêm 1 tấm lúc 18:00 khi đèn thành phố bắt đầu lấp lánh dưới nền trời xanh tím.",
            "17:50–18:15 (blue hour)",
        ),
    ],
    "dl_d1": [
        _sp(
            "Góc nồi lẩu gà lá é nghi ngút khói giữa trời lạnh",
            "Chụp cận lúc nước lẩu sôi bùng với lá é xanh mướt và măng tươi vàng ươm, bật chế độ chụp đêm nhẹ.",
            "18:30–20:00 tối",
        ),
    ],
    "dl_d2": [
        _sp(
            "Góc bàn nướng ngoài trời dưới dãy đèn dây vàng",
            "Ngồi hàng ghế hướng đồi thông, chụp góc 1x lấy cả vỉ thịt xèo xèo lẫn background đèn vàng lung linh.",
            "18:00–19:30 tối",
        ),
    ],
    "dl_n1": [
        _sp(
            "Góc cầu thang Chợ Đêm Đà Lạt từ trên cao",
            "Đứng ở chiếu nghỉ bậc thang nhìn xuống biển đèn vàng & dòng người nhộn nhịp của chợ đêm.",
            "20:30–21:30 tối",
        ),
        _sp(
            "Góc ly sữa đậu nành nóng + bánh su kem phố Tăng Bạt Hổ",
            "Cầm ly sữa nóng bốc khói với background phố đêm mờ bokeh phía sau.",
            "20:45–22:00 tối",
        ),
    ],
    "dl_n2": [
        _sp(
            "Góc quầy bar vintage ánh đèn hổ phách",
            "Chụp chân dung ly signature cocktail cạnh ánh nến mờ, không dùng flash để giữ chất phim điện ảnh.",
            "20:30–22:30 tối",
        ),
    ],
    # ==================== SÀI GÒN ====================
    "sg_b1": [
        _sp(
            "Cận cảnh tô phở tái nạm gầu & rổ rau đặc trưng Sài Gòn",
            "Chụp góc 45° với tô phở đầy đặn, đĩa giá trụng, quế và chén tương đen ớt đỏ đặc trưng miền Nam.",
            "07:30–09:00 sáng",
        ),
    ],
    "sg_b2": [
        _sp(
            "Góc cầm ổ bánh mì Huynh Hoa cắt đôi lộ tầng nhân dày",
            "Cầm hai nửa bánh mì sát nhau chụp 2x rõ lớp pate, bơ béo và chả lụa ngập tràn.",
            "Sáng hoặc xế chiều",
        ),
    ],
    "sg_a1": [
        _sp(
            "Góc dãy gian hàng sách rợp bóng cây xanh",
            "Đứng giữa lối đi lát gạch, chụp 1x theo trục dẫn sâu giữa hai hàng tiệm sách và vòm cây.",
            "08:30–10:00 sáng nắng lọt tán lá",
        ),
        _sp(
            "Góc mặt tiền vàng cổ điển Bưu Điện Thành Phố",
            "Chụp từ vỉa hè đối diện lấy trọn mái vòm vàng và đồng hồ cổ ngay trung tâm.",
            "09:00–10:30 sáng",
        ),
    ],
    "sg_c1": [
        _sp(
            "Góc cầu thang xoắn ốc tầng 2 (iconic TikTok)",
            "Đứng ở chiếu nghỉ giữa cầu thang chụp từ trên xuống hoặc từ dưới lên theo đường cong xoắn cực nghệ.",
            "09:30–11:30 sáng",
        ),
        _sp(
            "Góc ban công & khung cửa kính retro nhìn ra Lê Lợi",
            "Ngồi bên cửa sổ gỗ với ly cà phê trứng, chụp 2x tận dụng ánh sáng tự nhiên chiếu xiên.",
            "10:00–11:30 sáng",
        ),
    ],
    "sg_c2": [
        _sp(
            "Góc quầy pha cà phê trứng & ban công hẻm gỗ ấm",
            "Chụp cận ly cà phê trứng vẽ hình xinh xắn trên bàn gỗ trầm.",
            "09:00–11:30",
        ),
    ],
    "sg_l1": [
        _sp(
            "Góc mẹt cơm nhà & bánh xèo giòn trong con hẻm nhỏ",
            "Chụp top-down mâm đồ Việt bài trí mộc mạc với bánh xèo vàng giòn và cơm chiên trái thơm.",
            "12:00–13:15 trưa",
        ),
    ],
    "sg_ac1": [
        _sp(
            "Góc hành lang chung cư cũ Tôn Thất Đạm & ban công",
            "Chụp dọc hành lang cổ điển hoặc bên khung cửa sắt nhìn xuống phố Q.1.",
            "14:30–16:00 chiều",
        ),
    ],
    "sg_s1": [
        _sp(
            "Góc boong tàu Waterbus ngắm hoàng hôn & Landmark 81",
            "Ngồi hàng ghế sát mạn tàu phía sau, chụp góc rộng 1x lấy trọn vệt sóng nước và tòa tháp dưới nền trời cam tím.",
            "17:05–17:50 (chuyến tàu 17h00)",
        ),
        _sp(
            "Góc công viên Bến Bạch Đằng ngắm cầu Ba Son lên đèn",
            "Chụp ngược về phía cầu Ba Son khi ánh đèn LED bắt đầu phản chiếu xuống mặt sông Sài Gòn.",
            "17:50–18:25",
        ),
    ],
    "sg_d1": [
        _sp(
            "Góc mâm cơm Việt truyền thống trong nhà gỗ cổ",
            "Chụp góc 45° dưới ánh đèn vàng ấm, nổi bật nồi thịt kho, tô canh chua và đĩa gỏi bưởi.",
            "18:45–20:00 tối",
        ),
    ],
    "sg_n1": [
        _sp(
            "Góc hẻm đèn lồng đỏ 15B Lê Thánh Tôn (Little Tokyo)",
            "Đứng đầu con hẻm nhỏ chụp sâu vào trong với hai hàng đèn lồng đỏ và bảng hiệu tiếng Nhật rực sáng.",
            "20:30–22:00 tối",
        ),
    ],
    # ==================== TOKYO ====================
    "tk_b1": [
        _sp(
            "Góc bàn kính nhìn ra vườn cây tầng mái Tokyu Plaza",
            "Đặt đĩa Ricotta Hotcakes bông xốp cạnh ly Flat White ngay sát cửa sổ kính ngập sáng.",
            "08:30–09:45 sáng",
        ),
    ],
    "tk_c1": [
        _sp(
            "Góc quầy bar tối giản đen-gỗ chuẩn Nhật (1-1 Barista)",
            "Chụp khoảnh khắc barista áo trắng rót Pour Over cực chỉn chu với phông nền tường tối giản.",
            "10:00–11:30 sáng",
        ),
    ],
    "tk_a1": [
        _sp(
            "Góc mặt tiền shop vintage & con phố đi bộ Cat Street",
            "Chụp góc candid bước dọc con phố sạch bong giữa hai hàng boutique tối giản cực chất Tokyo.",
            "10:30–12:00",
        ),
    ],
    "tk_l1": [
        _sp(
            "Cận cảnh tô Yuzu Shio Ramen nước trong ánh vàng",
            "Chụp ngay tại quầy bar chữ L khi miếng thịt nướng than vừa đặt lên mặt tô ramen nóng.",
            "12:00–13:30",
        ),
    ],
    "tk_ac1": [
        _sp(
            "Góc cầm ly Matcha đánh tay trên công viên mái Miyashita Park",
            "Mang ly matcha xanh mướt ra thảm cỏ tầng mái chụp với nền skyline Shibuya phía sau.",
            "14:30–16:00",
        ),
    ],
    "tk_s1": [
        _sp(
            "Góc mũi nhọn kính Sky Edge (iconic Shibuya Sky)",
            "Xếp hàng sớm 15 phút để chụp tại góc kính 45° nhìn thẳng xuống ngã tư Shibuya và hướng núi Phú Sĩ phía xa.",
            "16:30–17:40 (khung hoàng hôn)",
        ),
        _sp(
            "Góc thang cuốn kính ngoài trời lên tầng 46",
            "Quay clip ngắn hoặc chụp từ phía sau khi thang cuốn trượt lên giữa bầu trời thành phố Tokyo.",
            "16:20–17:15",
        ),
    ],
    "tk_d1": [
        _sp(
            "Cận cảnh miếng bò Gyukatsu xèo xèo trên đá nóng",
            "Chụp góc gần lúc đặt lát bò tẩm bột giòn lên bếp đá mini bốc khói tại bàn.",
            "18:30–20:00",
        ),
    ],
    "tk_n1": [
        _sp(
            "Góc tháp đồng rang cà phê 4 tầng Starbucks Reserve Roastery",
            "Đứng từ ban công tầng 2–3 chụp trọn trụ đồng khổng lồ và bờ kênh Nakameguro lung linh đèn đêm.",
            "20:00–21:30 tối",
        ),
    ],
    # ==================== TRƯỜNG CHÂU (CHEUNG CHAU) ====================
    "cc_b1": [
        _sp(
            "Góc cầm chiếc bánh bao Bình An (Ping On Bun) trước tiệm cổ",
            "Giơ chiếc bánh bao đóng dấu đỏ chữ 'Bình An' trước mặt tiền tiệm Kwok Kam Kee hơn 40 năm tuổi.",
            "09:00–10:30 sáng",
        ),
    ],
    "cc_b2": [
        _sp(
            "Góc cầm xiên cá viên khổng lồ dạo phố ven biển",
            "Cầm xiên cá viên to bằng nắm tay chụp cận 2x với nền biển và phố đảo phía sau.",
            "09:30–11:00",
        ),
    ],
    "cc_c1": [
        _sp(
            "Góc bẻ đôi bánh Mochi Xoài (Malo) lộ nguyên má xoài mọng",
            "Cắn hoặc tách đôi chiếc Malo vỏ dẻo trắng lộ phần xoài vàng rực bên trong, chụp 2x trước biển hiệu Wan Sing.",
            "10:30–12:00",
        ),
    ],
    "cc_c2": [
        _sp(
            "Góc quán gỗ tối giản giữa hẻm biển đảo Trường Châu",
            "Chụp ly Dirty Latte bên quầy gỗ sáng hoặc ghế băng nhỏ ngay cửa tiệm.",
            "13:30–15:00",
        ),
    ],
    "cc_a1": [
        _sp(
            "Góc đạp xe ven biển Tung Wan & hàng thuyền đầy màu sắc",
            "Chụp góc 1x dọc đường ven biển với bãi cát trắng mịn và bầu trời trong xanh không bóng ô tô.",
            "14:30–16:15 nắng chiều dịu",
        ),
    ],
    "cc_l1": [
        _sp(
            "Góc bàn hải sản tươi sống ngay sát bến tàu gió lộng",
            "Chụp góc 45° mâm nghêu xào tàu xì, tôm hấp tỏi với nền bến thuyền đánh cá Trường Châu phía sau.",
            "12:00–13:30",
        ),
    ],
    "cc_s1": [
        _sp(
            "Góc đình North Lookout nhìn trọn eo biển hình quả tạ",
            "Chụp toàn cảnh 0.5x–1x từ đỉnh đồi nhìn xuống hai bờ vịnh Trường Châu và ánh nắng hoàng hôn rải vàng mặt biển.",
            "16:50–17:45 (giờ vàng)",
        ),
    ],
    "cc_d1": [
        _sp(
            "Góc phố hải sản lên đèn dọc bến cảng đêm",
            "Chụp dãy bàn ngoài trời lung linh ánh đèn phản chiếu xuống mặt nước bến phà trước khi lên tàu về.",
            "18:45–20:00 tối",
        ),
    ],
}


@lru_cache(maxsize=1)
def _load_curated_media_store() -> dict[str, dict]:
    data_file = Path(__file__).resolve().parent / "data" / "curated_media.json"
    if not data_file.is_file():
        return {}
    try:
        return json.loads(data_file.read_text(encoding="utf-8"))
    except Exception:
        return {}


def apply_curated_media(place: PlaceCandidate) -> PlaceCandidate:
    """Attach verified showcase photos, iconic photo spots, and real review highlights to a curated place."""
    store = _load_curated_media_store()
    entry = store.get(place.place_id) or {}

    if not place.photos and entry.get("photos"):
        place.photos = [PlacePhoto(**item) for item in entry["photos"]]

    if not place.review_highlights and entry.get("reviews"):
        place.review_highlights = [ReviewHighlight(**item) for item in entry["reviews"]]

    if not place.photo_spots:
        curated_spots = CURATED_PHOTO_SPOTS.get(place.place_id)
        if curated_spots:
            place.photo_spots = [sp.model_copy(deep=True) for sp in curated_spots]
        else:
            place.photo_spots = build_fallback_photo_spots(place)

    return place
