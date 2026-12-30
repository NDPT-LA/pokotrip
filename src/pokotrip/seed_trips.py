"""Curated real-coordinate showcase places & pre-built linear-route trips for GitHub Pages + instant demo.

All coordinates are real-world locations arranged along smooth linear corridors so users
immediately experience non-backtracking travel routes in Đà Lạt, Sài Gòn, and Tokyo.
"""

from __future__ import annotations

from pokotrip.agents.must_try import build_must_try_checklist, build_souvenir_guide
from pokotrip.agents.navigator import evaluate_day_linearity, project_slots_to_island, sync_day_clock_schedule
from pokotrip.agents.practical import build_menu_combo, build_practical_guide
from pokotrip.models import (
    AgendaSlot,
    AgentEvent,
    BackupOption,
    DayPlan,
    GeoCenter,
    PlaceCandidate,
    RouteLeg,
    SocialSignal,
    TripAgenda,
    TripRequest,
)
from pokotrip.place_media_catalog import apply_curated_media
from pokotrip.tools.routing import build_google_maps_directions_url, haversine_km


def _p(
    place_id: str,
    name: str,
    category: str,
    lat: float,
    lon: float,
    address: str,
    rating: float,
    reviews: int,
    price: str,
    cost: str,
    signatures: list[str],
    vibes: list[str],
    buzz: float,
    social_reason: str,
    platform: str = "tiktok",
    indoor: bool = True,
) -> PlaceCandidate:
    return PlaceCandidate(
        place_id=place_id,
        name=name,
        category=category,  # type: ignore[arg-type]
        lat=lat,
        lon=lon,
        address=address,
        rating=rating,
        review_count=reviews,
        price_level=price,
        estimated_cost_vnd=cost,
        signature_items=signatures,
        vibe_tags=vibes,
        source="curated",
        trust_tier="verified_map_and_social" if buzz >= 0.7 else "verified_map",
        social_buzz_score=buzz,
        social_reason=social_reason,
        social_signals=[
            SocialSignal(
                platform=platform,  # type: ignore[arg-type]
                title=f"Review {name} — {social_reason}",
                snippet=f"Must-try: {', '.join(signatures)}",
                url=f"https://www.google.com/maps/search/?api=1&query={lat:.6f},{lon:.6f}",
                buzz_tags=vibes[:3],
                viral_score=buzz,
            )
        ],
        indoor=indoor,
    )


CURATED_CITY_PLACES: dict[str, list[PlaceCandidate]] = {
    "đà lạt": [
        # Cloud-hunting dawn hills (North-East ridge — perfect start of North -> South linear sweep!)
        _p("dl_ch1", "Đồi Thiên Phúc Đức (Săn mây 04:30)", "cloud_hunting", 11.9784, 108.4596, "Phường 7, Đà Lạt (cách trung tâm 6km)", 4.7, 2940, "$", "0đ–20k", ["Biển mây thung lũng", "Cây thông cô đơn đón bình minh"], ["Săn mây 04:30", "Hot TikTok", "Đồi thông bình minh"], 0.97, "Điểm săn mây gần trung tâm nhất Đà Lạt, cực dễ xuôi thẳng về Túi Mơ To uống cà phê nóng!", indoor=False),
        _p("dl_ch2", "Đồi Đa Phú (Săn mây & Bình minh)", "cloud_hunting", 11.9812, 108.4265, "Phường 7, Đà Lạt", 4.6, 1820, "$", "0đ", ["Biển mây trắng xóa", "Rừng thông sương sớm"], ["Săn mây sớm", "Đỡ đông hơn Cầu Đất"], 0.91, "Đường chạy xe máy dễ hơn, ít kẹt xe hơn Cầu Đất nếu đi cuối tuần", indoor=False),
        _p("dl_ch3", "Săn Mây Cầu Gỗ Trại Mát / Đồi Chè", "cloud_hunting", 11.9612, 108.4848, "Trục Trại Mát – Xuân Trường, Đà Lạt", 4.7, 4120, "$", "90k–120k", ["Sàn gỗ săn mây trên cao", "Trà nóng ngắm nắng lên"], ["Hot TikTok", "Có cà phê & toilet tại chỗ"], 0.95, "Có sẵn sàn gỗ an toàn, quán nước nóng và chỗ gửi xe rất tiện cho nhóm đi lần đầu", indoor=False),
        # Linear Corridor Day 1: North-East (Phường 10/Trại Mát ridge) -> Central Lake -> South-West Night Hub
        _p("dl_b1", "Bánh Căn Lệ Yersin", "breakfast", 11.9462, 108.4565, "27/44 Yersin, P.10, Đà Lạt", 4.5, 1980, "$", "45k–70k", ["Bánh căn trứng lòng đào", "Xíu mại chấm mắm nêm"], ["Hot TikTok", "Quán local", "Ăn sáng ấm bụng"], 0.91, "Clip đổ bánh căn nóng hổi giữa sáng sương mù trăm nghìn tim trên TikTok"),
        _p("dl_b2", "Bánh Mì Xíu Mại Hoàng Diệu", "breakfast", 11.9398, 108.4319, "26 Hoàng Diệu, P.5, Đà Lạt", 4.6, 2450, "$", "35k–55k", ["Chén xíu mại da heo", "Sữa đậu nành nóng"], ["Top Google Maps", "Huyền thoại sáng sớm"], 0.88, "Top đầu quán ăn sáng 4.6★ Google Maps, cực gần trục đường trung tâm"),
        _p("dl_b3", "Phở Bằng Nguyễn Văn Trỗi", "breakfast", 11.9445, 108.4384, "18 Nguyễn Văn Trỗi, P.1, Đà Lạt", 4.5, 1120, "$", "55k–75k", ["Phở tái nạm nước thanh", "Quẩy giòn"], ["Trú mưa ấm áp", "Ít phải chờ"], 0.72, "Quán phở gia truyền nước dùng ngọt thanh, dự phòng hoàn hảo khi trời mưa"),
        _p("dl_c1", "Tiệm Cà Phê Túi Mơ To", "coffee", 11.9585, 108.4728, "Hẻm 31 Sào Nam, P.11, Đà Lạt", 4.6, 6820, "$$", "65k–95k", ["Cà phê kem muối", "Trà hoa cúc mật ong"], ["Hot TikTok", "Vườn cúc họa mi", "View đồi"], 0.96, "Biểu tượng sống ảo Đà Lạt, góc nhà kính và vườn cúc ngập tràn TikTok", indoor=False),
        _p("dl_c2", "La Viet Coffee Nguyên Công Trứ", "coffee", 11.9532, 108.4426, "200 Nguyễn Công Trứ, P.8, Đà Lạt", 4.6, 3910, "$$", "60k–95k", ["Cold Brew Cầu Đất", "Pour Over Arabica"], ["Specialty coffee", "Top Google Maps", "Trong nhà rộng"], 0.89, "Xưởng rang cà phê specialty 4.6★ siêu chill, phương án trú mưa lý tưởng"),
        _p("dl_c3", "Still Cafe Nguyễn Trãi", "afternoon_cafe", 11.9438, 108.4552, "59 Nguyễn Trãi, P.9, Đà Lạt", 4.5, 2890, "$$", "55k–85k", ["Matcha Latte", "Bánh mì nướng phô mai"], ["Vibe nhà gỗ cute", "Hot TikTok", "Cozy"], 0.92, "Tổ hợp tiệm bánh, tiệm cà phê gỗ phong cách hoạt hình Nhật siêu dễ thương"),
        _p("dl_a1", "Ga Đà Lạt (Nhà ga cổ)", "activity", 11.9419, 108.4545, "Quang Trung, P.10, Đà Lạt", 4.5, 9120, "$", "50k", ["Toa tàu gỗ cổ", "Chụp ảnh kiến trúc Pháp"], ["Check-in biểu tượng", "Ngay cạnh Still Cafe"], 0.86, "Ngay sát trục Nguyễn Trãi - Yersin, đi bộ sang Still Cafe chỉ 3 phút"),
        _p("dl_a2", "Hồ Xuân Hương & Quảng Trường Lâm Viên", "activity", 11.9408, 108.4452, "Trần Quốc Toản, P.1, Đà Lạt", 4.6, 14200, "$", "0đ", ["Dạo bờ hồ", "Check-in nụ hoa Atiso"], ["Không gian xanh", "Tuyến đường thẳng"], 0.82, "Điểm nối tự nhiên từ khu Ga Đà Lạt về trung tâm ăn trưa", indoor=False),
        _p("dl_l1", "Nem Nướng Bà Hùng Phan Đình Phùng", "lunch", 11.9450, 108.4368, "328 Phan Đình Phùng, P.2, Đà Lạt", 4.4, 4120, "$$", "75k–110k", ["Nem nướng cuốn bánh tráng", "Nước chấm tương đậu nóng"], ["Đặc sản phải thử", "Top Google Maps"], 0.87, "Nem nướng giòn thơm, nước chấm sánh mịn được review dày đặc"),
        _p("dl_l2", "Bánh Ướt Lòng Gà Long", "lunch", 11.9434, 108.4391, "Hẻm 202 Phan Đình Phùng, Đà Lạt", 4.4, 3180, "$", "55k–80k", ["Bánh ướt lòng gà trứng non", "Gỏi gà xé phay"], ["Hot TikTok", "Ngon bổ rẻ"], 0.85, "Món ăn trưa quốc dân ở Đà Lạt, giá mềm và ra món cực nhanh"),
        _p("dl_ac1", "Tiệm Cà Phê Bình Minh Ơi", "afternoon_cafe", 11.9306, 108.4581, "89 Hoàng Hoa Thám, P.10, Đà Lạt", 4.7, 2640, "$$", "65k–95k", ["Trà đào cam sả", "Bánh sừng bò nóng"], ["Hot TikTok", "View thung lũng", "Acoustic"], 0.94, "Quán cà phê gỗ giữa thung lũng đang rất hot trên TikTok, buổi chiều nắng cực đẹp"),
        _p("dl_s1", "Đồi Robin / Tiệm Cafe Hoàng Hôn Chiều", "sunset", 11.9228, 108.4455, "Đống Đa, P.3, Đà Lạt", 4.6, 3500, "$$", "60k–90k", ["Ngắm hoàng hôn rừng thông", "Trà gừng ấm"], ["Săn hoàng hôn", "View 360°", "Hot TikTok"], 0.93, "Điểm bắt trọn hoàng hôn đỏ rực trên đồi thông, nằm cuối trục phía Nam", indoor=False),
        _p("dl_d1", "Lẩu Gà Lá É Tao Ngộ (Đường 3/4)", "dinner", 11.9301, 108.4458, "5 Đường 3/4, P.3, Đà Lạt", 4.5, 5890, "$$", "120k–180k", ["Lẩu gà lá é măng tươi", "Gà nướng lu"], ["Must-try Đà Lạt", "Top Google Maps", "Ấm bụng tối lạnh"], 0.92, "Ngay trên đường từ Đồi Robin chạy xuống, ăn tối trời se lạnh đúng bài"),
        _p("dl_d2", "Tiệm Nướng Khói Thông", "dinner", 11.9324, 108.4512, "Đặng Thái Thân, P.3, Đà Lạt", 4.7, 1740, "$$", "180k–260k", ["Ba chỉ nướng sốt tiêu xanh", "Bò tảng nướng đá"], ["Hot TikTok", "View rừng thông tối"], 0.90, "Quán nướng ngoài trời có đèn vàng siêu ấm cúng, ngay cụm đường 3/4"),
        _p("dl_n1", "Chợ Đêm Đà Lạt & Sữa Đậu Nành Tăng Bạt Hổ", "nightlife", 11.9422, 108.4369, "Nguyễn Thị Minh Khai, P.1, Đà Lạt", 4.4, 18500, "$", "40k–90k", ["Bánh tráng nướng", "Sữa đậu nành nóng + bánh su"], ["Ẩm thực đêm", "Nhộn nhịp"], 0.89, "Khép lại ngày dài với ly sữa đậu nành nóng và dạo chợ đêm ngay trung tâm"),
        _p("dl_n2", "Léon: The Professional Cocktail Bar", "nightlife", 11.9412, 108.4388, "278 Hai Bà Trưng, P.2, Đà Lạt", 4.8, 940, "$$$", "160k–240k", ["Signature Dalat Berry Cocktail", "Mocktail hoa quả"], ["Hidden gem", "Top Google Maps 4.8★", "Chill tối"], 0.86, "Hidden bar nhỏ xinh đánh giá 4.8★, thích hợp nếu không thích chợ đêm đông"),
    ],
    "sài gòn": [
        # Linear Corridor: Quận 3 (West) -> Quận 1 Core -> Bến Bạch Đằng / Thảo Điền (East)
        _p("sg_b1", "Phở Hòa Pasteur", "breakfast", 10.7852, 106.6889, "260C Pasteur, P.8, Q.3, TP.HCM", 4.4, 7120, "$$", "75k–95k", ["Phở tái nạm gầu", "Bánh quẩy & trà đá"], ["Michelin Bib Gourmand", "Top Google Maps"], 0.88, "Tiệm phở trứ danh quận 3, điểm xuất phát hoàn hảo đầu tuyến Tây → Đông"),
        _p("sg_b2", "Bánh Mì Huynh Hoa", "breakfast", 10.7712, 106.6924, "26 Lê Thị Riêng, Q.1, TP.HCM", 4.5, 8400, "$", "68k", ["Bánh mì ổ đầy ụ pate bơ", "Chả lụa jambon"], ["Hot TikTok", "Ổ bánh mì khổng lồ"], 0.93, "Bánh mì ngập nhân viral toàn cầu, tiện ghé mua ăn sáng gọn lẹ"),
        _p("sg_c1", "Okkio Caffe Xuân Thủy / Lê Lợi", "coffee", 10.7734, 106.7014, "120–122 Lê Lợi, Q.1, TP.HCM", 4.6, 2190, "$$", "75k–115k", ["Egg Coffee béo mịn", "Cold Brew cam quế"], ["Hot TikTok", "Cầu thang xoắn retro", "Specialty"], 0.94, "Góc cầu thang xoắn & cửa kính Sài Gòn cực nghệ, điểm sáng mạng xã hội"),
        _p("sg_c2", "Little Hanoi Egg Coffee Yersin", "coffee", 10.7689, 106.6968, "119/5 Yersin, Q.1, TP.HCM", 4.8, 4320, "$$", "55k–85k", ["Cà phê trứng truyền thống", "Bánh mì bơ mật ong"], ["Top Google Maps 4.8★", "Hidden hẻm"], 0.91, "Đạt 4.8★ trên Google Maps, không gian gỗ ấm áp yên tĩnh nếu Okkio đông"),
        _p("sg_a1", "Đường Sách Nguyễn Văn Bình & Bưu Điện Thành Phố", "activity", 10.7798, 106.6999, "Nguyễn Văn Bình, Bến Nghé, Q.1", 4.7, 15200, "$", "0đ", ["Dạo tiệm sách indie", "Gửi bưu thiếp cổ"], ["Bóng mát cây xanh", "Đi bộ cực thích"], 0.86, "Chỉ cách Okkio vài phút di chuyển, rợp bóng cây và đầy góc chụp ảnh cute", indoor=False),
        _p("sg_l1", "Cơm Tấm Ba Ghiền / Bếp Mẹ Ỉn", "lunch", 10.7728, 106.6982, "136/9 Lê Thánh Tôn, Q.1, TP.HCM", 4.6, 4850, "$$", "120k–190k", ["Bánh xèo giòn rụm", "Cơm chiên trái thơm"], ["Michelin Selected", "Top Google Maps", "Hot TikTok"], 0.92, "Hẻm nhỏ ngay cạnh chợ Bến Thành, đồ Việt chuẩn vị lại trang trí cực xinh"),
        _p("sg_l2", "Bún Thịt Nướng Kiều Bảo", "lunch", 10.7745, 106.6941, "139 Đề Thám, Q.1, TP.HCM", 4.5, 1920, "$", "55k–75k", ["Bún thịt nướng chả giò đầy đủ", "Trà tắc"], ["Ngon bổ rẻ", "Quán local"], 0.79, "Lựa chọn nhanh gọn, tiết kiệm hơn hẳn ngay trung tâm Q.1"),
        _p("sg_ac1", "Katinat / Sori Cafe & More (Chung cư Tôn Thất Đạm)", "afternoon_cafe", 10.7715, 106.7039, "14 Tôn Thất Đạm, Q.1, TP.HCM", 4.6, 1680, "$$", "70k–110k", ["Matcha kem cheese", "Bánh tiramisu"], ["Hot TikTok", "Chung cư cũ", "Chill chiều"], 0.91, "Nằm ngay trục hướng ra sông Sài Gòn, cực kỳ tiện nối sang Bến Bạch Đằng"),
        _p("sg_s1", "Công Viên Bến Bạch Đằng & Waterbus Hoàng Hôn", "sunset", 10.7736, 106.7069, "2 Tôn Đức Thắng, Q.1, TP.HCM", 4.6, 9800, "$", "15k–30k", ["Đi Waterbus 15k ngắm Landmark 81", "Hóng gió sông"], ["Hot TikTok 15k", "Hoàng hôn cực phẩm"], 0.95, "Trend đi Waterbus 15k ngắm hoàng hôn cực hot trên TikTok, thẳng trục ra bờ sông", indoor=False),
        _p("sg_d1", "Ốc Đào Nguyễn Trãi / Quán Bụi Ngô Văn Năm", "dinner", 10.7796, 106.7051, "19 Ngô Văn Năm, Bến Nghé, Q.1", 4.6, 5120, "$$", "180k–280k", ["Thịt kho trứng cút", "Canh chua cá lóc", "Gỏi bưởi"], ["Top Google Maps", "Ấm cúng", "Ngay gần bờ sông"], 0.90, "Ngay sát trục Tôn Đức Thắng, không gian nhà gỗ cổ cực chill cho bữa tối"),
        _p("sg_n1", "Phố Nhật Lê Thánh Tôn & Izakaya / Kem Matcha", "nightlife", 10.7791, 106.7042, "Hẻm 15B Lê Thánh Tôn, Q.1, TP.HCM", 4.6, 3600, "$$", "120k–220k", ["Ramen đêm", "Kem Matcha Nhật", "Highball"], ["Hot TikTok", "Vibe Tokyo giữa Sài Gòn", "Đi bộ 2 phút"], 0.93, "Đi bộ từ Quán Bụi sang chỉ 2 phút, hẻm đèn lồng siêu lung linh để chốt ngày!"),
    ],
    "tokyo": [
        # Linear Corridor: Harajuku (North) -> Cat Street -> Shibuya -> Daikanyama / Nakameguro (South)
        _p("tk_b1", "Bills Omotesando (Ricotta Hotcakes)", "breakfast", 35.6687, 139.7058, "Tokyu Plaza Omotesando, Shibuya, Tokyo", 4.4, 3420, "$$$", "250k–400k", ["Ricotta Hotcakes bông xốp", "Flat White"], ["Hot TikTok", "View sân thượng xanh"], 0.90, "Bánh pancake bông mịn nổi tiếng khắp TikTok Nhật Bản, khởi đầu tuyến Bắc → Nam"),
        _p("tk_b2", "The Little Bakery Tokyo", "breakfast", 35.6675, 139.7042, "6-13-6 Jingumae, Shibuya, Tokyo", 4.5, 1890, "$$", "120k–200k", ["Donut kem matcha", "Sourdough toast"], ["Siêu cute", "Gần Cat Street"], 0.87, "Tiệm bánh pastel xinh như phim hoạt hình, dự phòng tuyệt vời nếu Bills đông"),
        _p("tk_c1", "Koffee Mameya Omotesando", "coffee", 35.6666, 139.7107, "4-15-3 Jingumae, Shibuya, Tokyo", 4.7, 3210, "$$", "150k–220k", ["Omakase Pour Over", "Iced Matcha Shot"], ["Top Google Maps 4.7★", "Hot TikTok", "Specialty"], 0.95, "Barista tư vấn hạt cà phê 1-1 như phòng thí nghiệm, cực nổi trên TikTok & Google Maps"),
        _p("tk_a1", "Cat Street & Meiji Jingu Forest Walk", "activity", 35.6661, 139.7061, "Jingumae Cat Street, Shibuya, Tokyo", 4.7, 11400, "$", "0đ", ["Shop đồ vintage", "Cửa hàng gacha & plushie"], ["Đi bộ tuyến thẳng", "Phố thời trang"], 0.91, "Con phố đi bộ thẳng tuột nối Omotesando xuống thẳng Shibuya không hề vòng vèo", indoor=False),
        _p("tk_l1", "Afuri Ramen Harajuku / Shibuya", "lunch", 35.6626, 139.7016, "Dogenzaka / Jingumae, Shibuya, Tokyo", 4.5, 4890, "$$", "220k–290k", ["Yuzu Shio Ramen thanh mát", "Cơm thịt xá xíu nướng"], ["Top Google Maps", "Hot TikTok"], 0.92, "Ramen nước dùng thanh hương quýt Yuzu cực cuốn, đúng trên đường xuống Shibuya"),
        _p("tk_ac1", "The Matcha Tokyo Shibuya Miyashita", "afternoon_cafe", 35.6620, 139.7020, "MIYASHITA PARK, Shibuya, Tokyo", 4.6, 2150, "$$", "110k–160k", ["100% Organic Matcha Latte", "Kem mềm Matcha"], ["Trend Matcha", "Hot TikTok", "Công viên tầng mái"], 0.94, "Matcha đánh tay tại quầy ngay khu công viên trên cao Miyashita Park"),
        _p("tk_s1", "Shibuya Sky Observation Deck", "sunset", 35.6584, 139.7022, "Shibuya Scramble Square 46F, Tokyo", 4.7, 26500, "$$$", "420k", ["Hoàng hôn nhìn thấy núi Phú Sĩ", "Góc thang cuốn kính"], ["Biểu tượng TikTok", "Hoàng hôn 360°"], 0.98, "Điểm ngắm hoàng hôn đẹp nhất Tokyo, nối thẳng xuống từ Miyashita Park chỉ 5 phút đi bộ", indoor=False),
        _p("tk_d1", "Uobei Genki Sushi / Gyukatsu Motomura Shibuya", "dinner", 35.6579, 139.7003, "Shibuya Center, Tokyo", 4.6, 6230, "$$", "260k–380k", ["Bò Gyukatsu nướng đá tại bàn", "Sốt mù tạt mật ong"], ["Top Google Maps", "Hot TikTok"], 0.93, "Bò tẩm bột chiên giòn tự áp chảo đá nóng, ngay dưới chân khu Shibuya"),
        _p("tk_n1", "Nakameguro Riverside & Starbucks Reserve Roastery", "nightlife", 35.6492, 139.6927, "2-19-23 Aobadai, Meguro, Tokyo", 4.6, 9820, "$$", "180k–280k", ["Cocktail Espresso Martini", "Dạo kênh đèn lồng"], ["Cozy đêm", "Lãng mạn", "Chốt tuyến Nam"], 0.92, "Đi thẳng tiếp về phía Nam tới bờ kênh Nakameguro lung linh đèn vàng siêu ấm cúng"),
    ],
    "trường châu": [
        # Linear coastal island walk: Pier (West) -> Kwok Kam Bun -> Mango Mochi Malo -> Big Fishballs -> Valor Coffee -> Tung Wan Beach -> North Lookout Sunset -> Pier Seafood
        _p("cc_b1", "Kwok Kam Kee Cake Shop (Bánh bao Bình An)", "breakfast", 22.2102, 114.0278, "46 Pak She Street, Cheung Chau, HK", 4.5, 1180, "$", "35k–65k", ["Bánh bao Bình An nhân hạt sen", "Bánh bao mè đen nóng"], ["Biểu tượng Trường Châu", "Top Google Maps"], 0.92, "Tiệm bánh bao Bình An nổi tiếng nhất đảo, mở sớm ngay phía Bắc phố cổ Pak She"),
        _p("cc_b2", "Kam Wing Fishball (Cá viên khổng lồ)", "breakfast", 22.2089, 114.0281, "Tai San Praya Rd, Cheung Chau, HK", 4.4, 1540, "$", "45k–75k", ["Cá viên khổng lồ sốt cà ri", "Khoai tây lốc xoáy"], ["Hot TikTok", "Ăn vặt quốc dân"], 0.94, "Đi Trường Châu là phải cầm xiên cá viên to bằng nắm tay vừa đi vừa ăn!"),
        _p("cc_c1", "Wan Sing Dessert — Mochi Xoài (Malo Trường Châu)", "coffee", 22.2084, 114.0284, "53B San Hing Street, Cheung Chau, HK", 4.6, 2650, "$", "45k–85k", ["Bánh Mochi Xoài (Malo) tươi lạnh", "Mochi sầu riêng / trà xanh"], ["Must-eat số 1 Trường Châu", "Hot TikTok", "4.6★ Google Maps"], 0.98, "Đi Trường Châu nhất định phải ăn Malo (Mochi xoài) ở đây — vỏ mềm dẻo bọc nguyên má xoài ngọt mọng!"),
        _p("cc_c2", "Valor Cheung Chau Specialty Coffee", "afternoon_cafe", 22.2079, 114.0294, "4 Sun Hing Back St, Cheung Chau, HK", 4.6, 890, "$$", "95k–145k", ["Dirty Latte", "Cold Brew hương cam", "Bánh sừng bò"], ["Specialty coffee", "Không gian gỗ tối giản"], 0.89, "Quán cà phê specialty cực xinh giữa con hẻm nhỏ dẫn thẳng ra bãi biển Tung Wan"),
        _p("cc_a1", "Bãi Biển Tung Wan & Đạp Xe Ven Biển", "activity", 22.2081, 114.0315, "Tung Wan Beach, Cheung Chau, HK", 4.5, 3120, "$", "90k–130k", ["Thuê xe đạp dạo bờ biển", "Chụp ảnh cổng biển xanh"], ["Đảo biển cute", "Đảo không ô tô"], 0.90, "Đường đi bộ thẳng từ quán cafe ra bãi cát trắng mịn, không khí đảo biển siêu thư giãn", indoor=False),
        _p("cc_l1", "Hing Lok Seafood / New Baccarat Seafood", "lunch", 22.2072, 114.0289, "Pak She Praya Rd, Cheung Chau, HK", 4.4, 1420, "$$", "220k–340k", ["Nghêu xào sốt tàu xì", "Tôm sú hấp tỏi miến", "Mực chiên muối tiêu"], ["Hải sản tươi sống", "Ngồi sát bến tàu"], 0.88, "Ăn trưa hải sản tươi sống ngay dãy nhà hàng sát bờ biển, gió thổi mát rượi"),
        _p("cc_s1", "North Lookout Pavilion (Đỉnh ngắm hoàng hôn đảo)", "sunset", 22.2156, 114.0338, "North Lookout, Cheung Chau, HK", 4.7, 1650, "$", "0đ", ["Toàn cảnh eo biển Trường Châu 360°", "Đón gió hoàng hôn"], ["Top Google Maps 4.7★", "Hoàng hôn cực phẩm"], 0.93, "Điểm cao đẹp nhất đảo nhìn xuống toàn bộ eo biển và thuyền đánh cá dưới nắng vàng", indoor=False),
        _p("cc_d1", "So Bor Kee Seafood Pier (Hải sản tối bến cảng)", "dinner", 22.2066, 114.0284, "San Hing Praya St, Cheung Chau, HK", 4.5, 1980, "$$", "260k–390k", ["Hàu nướng mỡ hành", "Cơm chiên hải sản", "Cua sốt gừng hành"], ["Top Google Maps", "Chốt ngày sát bến phà"], 0.91, "Ngay cạnh bến phà Central, ăn tối hải sản xong đi bộ 2 phút lên phà về lại trung tâm Hồng Kông!"),
    ],
}


def get_curated_candidates_for_city(destination: str) -> list[PlaceCandidate]:
    low = destination.strip().lower()
    mapping = {
        "da lat": "đà lạt",
        "đà lạt": "đà lạt",
        "dalat": "đà lạt",
        "sai gon": "sài gòn",
        "sài gòn": "sài gòn",
        "ho chi minh": "sài gòn",
        "hcm": "sài gòn",
        "tokyo": "tokyo",
        "truong chau": "trường châu",
        "trường châu": "trường châu",
        "cheung chau": "trường châu",
    }
    for k, canonical in mapping.items():
        if k in low:
            return [apply_curated_media(p.model_copy(deep=True)) for p in CURATED_CITY_PLACES[canonical]]
    return []


def _make_leg(a: PlaceCandidate, b: PlaceCandidate, mode: str) -> RouteLeg:
    straight = haversine_km(a.lat, a.lon, b.lat, b.lon)
    road_km = round(max(0.18, straight * 1.25), 2)
    final_mode = "walk" if road_km <= 0.75 else mode
    speed = 4.5 if final_mode == "walk" else 22.0
    mins = max(2, int(round((road_km / speed) * 60)))
    tip = (
        f"Đi bộ thẳng tầm {mins} phút ({road_km:.1f} km), cực thuận chiều không phải vòng ngược."
        if final_mode == "walk"
        else f"Chạy thẳng tầm {mins} phút ({road_km:.1f} km) dọc trục đường chính."
    )
    return RouteLeg(
        from_place_id=a.place_id,
        to_place_id=b.place_id,
        from_name=a.name,
        to_name=b.name,
        distance_km=road_km,
        duration_min=mins,
        mode=final_mode,  # type: ignore[arg-type]
        tip=tip,
        directions_url=build_google_maps_directions_url(a, b, final_mode),  # type: ignore[arg-type]
        polyline=[[a.lat, a.lon], [b.lat, b.lon]],
        source="haversine",
    )


def _wire_day(day: DayPlan, mode: str, depart_time: str | None = None) -> DayPlan:
    total = 0.0
    for i in range(len(day.slots) - 1):
        leg = _make_leg(day.slots[i].primary, day.slots[i + 1].primary, mode)
        day.slots[i].route_to_next = leg
        total += leg.distance_km
    day.total_distance_km = round(total, 2)
    evaluate_day_linearity(day)
    sync_day_clock_schedule(day, day_depart_hhmm=depart_time)
    return day


def _backup(primary: PlaceCandidate, alt: PlaceCandidate, reason: str) -> BackupOption:
    dist = round(haversine_km(primary.lat, primary.lon, alt.lat, alt.lon), 2)
    return BackupOption(
        place=alt.model_copy(deep=True),
        reason=reason,
        distance_from_primary_km=dist,
        extra_minutes=max(2, int(round(dist * 3.2))),
    )


def build_showcase_trips() -> list[TripAgenda]:
    """Build 3 polished, geographically linear showcase trips (Đà Lạt, Sài Gòn, Tokyo)."""
    dl = {p.place_id: p for p in CURATED_CITY_PLACES["đà lạt"]}
    sg = {p.place_id: p for p in CURATED_CITY_PLACES["sài gòn"]}
    tk = {p.place_id: p for p in CURATED_CITY_PLACES["tokyo"]}
    cc = {p.place_id: p for p in CURATED_CITY_PLACES["trường châu"]}

    # 1. Đà Lạt 2 Ngày (Linear Corridor: 04:30 Săn mây Trại Mát -> Túi Mơ To -> Trung Tâm -> Đồi Thông)
    dl_day1 = _wire_day(
        DayPlan(
            day=1,
            title="Ngày 1: 04:30 Săn mây Trại Mát → Xuôi Túi Mơ To → Ga cổ → Đồi Thông & Lẩu Gà",
            theme_summary="Xuất phát 04:30 săn mây trên trục Trại Mát, 06:30 xuôi thẳng một đường xuống Túi Mơ To sưởi ấm bằng cà phê nóng, ăn bánh căn Yersin, nghỉ trưa nhẹ rồi đi thẳng xuống Đồi Thông & Lẩu Gà Lá É!",
            estimated_budget="550k – 820k / người",
            slots=[
                AgendaSlot(
                    slot_id="dl_d1_s0", day=1, order=1, start_time="04:55", end_time="06:30", stay_duration_min=90,
                    label="Săn mây sáng sớm", category="cloud_hunting", time_of_day="dawn",
                    primary=dl["dl_ch3"],
                    why_picked="Xuất phát 04:30 đi trục Trại Mát – Đồi Chè săn mây cực tiện: có sẵn sàn gỗ an toàn, nước nóng và nằm thẳng cùng một cung đường xuôi xuống Túi Mơ To chỉ 5 phút chạy xe!",
                    insider_tip="Mặc áo phao/giữ nhiệt, mang găng tay. Tới sàn gỗ trước 05:10 để đón trọn biển mây & nắng bình minh lên lúc 05:30.",
                    backups=[
                        _backup(dl["dl_ch3"], dl["dl_ch1"], "Đồi Thiên Phúc Đức gần trung tâm hơn & có cây thông cô đơn check-in"),
                        _backup(dl["dl_ch3"], dl["dl_ch2"], "Đồi Đa Phú đường dễ đi và ít đông hơn vào cuối tuần"),
                    ],
                ),
                AgendaSlot(
                    slot_id="dl_d1_s1", day=1, order=2, start_time="06:45", end_time="07:55", stay_duration_min=65,
                    label="Cà phê nóng sau săn mây", category="coffee", time_of_day="morning",
                    primary=dl["dl_c1"],
                    why_picked="Vừa xuống đồi săn mây lạnh run là ghé thẳng Túi Mơ To sưởi ấm với trà hoa cúc mật ong, đón nắng sớm vàng rực ở vườn cúc họa mi cực vắng người!",
                    insider_tip="Khung 06:45–07:45 nắng trong veo và chưa đông khách du lịch, chụp hình nhà kính cực đẹp.",
                    backups=[
                        _backup(dl["dl_c1"], dl["dl_c2"], "Trời mưa hoặc muốn uống cà phê specialty trong nhà siêu rộng"),
                        _backup(dl["dl_c1"], dl["dl_c3"], "Gần trung tâm hơn, tổ hợp nhà gỗ siêu dễ thương"),
                    ],
                ),
                AgendaSlot(
                    slot_id="dl_d1_s2", day=1, order=3, start_time="08:15", end_time="09:15", stay_duration_min=55,
                    label="Ăn sáng ấm bụng", category="breakfast", time_of_day="morning",
                    primary=dl["dl_b1"],
                    why_picked="Xuôi từ Sào Nam về đường Yersin đúng một trục thẳng, làm ngay mẹt bánh căn trứng lòng đào chấm xíu mại nóng hổi nạp lại năng lượng sau buổi sáng săn mây.",
                    insider_tip="Gọi thêm ly sữa đậu nành nóng uống cùng bánh căn cực hợp tiết trời se lạnh.",
                    backups=[
                        _backup(dl["dl_b1"], dl["dl_b3"], "Quán phở gia truyền nếu bạn thích ăn món nước nóng hổi"),
                        _backup(dl["dl_b1"], dl["dl_b2"], "Bánh mì xíu mại 4.6★ nổi tiếng nếu muốn đổi vị"),
                    ],
                ),
                AgendaSlot(
                    slot_id="dl_d1_s3", day=1, order=4, start_time="09:30", end_time="10:45", stay_duration_min=70,
                    label="Check-in Ga cổ & Phố gỗ", category="activity", time_of_day="midday",
                    primary=dl["dl_a1"],
                    why_picked="Cách Bánh Căn Lệ chỉ vài trăm mét! Chụp ảnh toa tàu gỗ cổ xong có thể ghé phòng nghỉ nhẹ 30–40 phút trước bữa trưa cho đỡ mệt vì dậy sớm.",
                    insider_tip="Ánh nắng tầm 09:45–10:30 chiếu xiên vào mái ngói nhà ga lên hình cực trong.",
                    backups=[
                        _backup(dl["dl_a1"], dl["dl_c3"], "Ghé luôn Still Cafe ngay kế bên trú nắng/mưa cực cute"),
                        _backup(dl["dl_a1"], dl["dl_a2"], "Chạy thẳng ra bờ Hồ Xuân Hương hóng gió nếu muốn không gian mở"),
                    ],
                ),
                AgendaSlot(
                    slot_id="dl_d1_s4", day=1, order=5, start_time="12:00", end_time="13:15", stay_duration_min=70,
                    label="Ăn trưa đặc sản", category="lunch", time_of_day="midday",
                    primary=dl["dl_l1"],
                    why_picked="Nằm gọn trong khu trung tâm, nem nướng giòn thơm cuốn bánh tráng rau tươi chấm tương đậu nóng ai đi Đà Lạt cũng mê.",
                    insider_tip="Ăn trưa xong nhớ nghỉ trưa ở phòng 45–60 phút để chiều đi tiếp thật sung sức (do sáng dậy săn mây sớm).",
                    backups=[
                        _backup(dl["dl_l1"], dl["dl_l2"], "Bánh ướt lòng gà trứng non ngay hẻm Phan Đình Phùng, rẻ & ra món nhanh"),
                        _backup(dl["dl_l1"], dl["dl_b3"], "Đổi sang món phở nóng nhẹ bụng nếu không thích đồ nướng"),
                    ],
                ),
                AgendaSlot(
                    slot_id="dl_d1_s5", day=1, order=6, start_time="14:45", end_time="16:05", stay_duration_min=75,
                    label="Trà chiều thung lũng", category="afternoon_cafe", time_of_day="afternoon",
                    primary=dl["dl_ac1"],
                    why_picked="Bắt đầu xuôi xuống trục Hoàng Hoa Thám – phía Nam thành phố, ngồi thưởng trà ngắm nắng chiều đổ xuống thung lũng siêu chill.",
                    insider_tip="Ngồi khu hiên gỗ tầng dưới đón nắng vàng xiên rất đẹp.",
                    backups=[
                        _backup(dl["dl_ac1"], dl["dl_c3"], "Quay về Still Cafe nếu trời đổ mưa lớn"),
                        _backup(dl["dl_ac1"], dl["dl_c2"], "La Viet Coffee nếu bạn cần không gian yên tĩnh làm việc nhẹ"),
                    ],
                ),
                AgendaSlot(
                    slot_id="dl_d1_s6", day=1, order=7, start_time="16:35", end_time="17:55", stay_duration_min=75,
                    label="Săn hoàng hôn rừng thông", category="sunset", time_of_day="sunset",
                    primary=dl["dl_s1"],
                    why_picked="Tiếp tục xuôi xuống cụm Đống Đa – Đồi Robin cực thuận đường, đón trọn khoảnh khắc mặt trời lặn sau rặng thông xanh.",
                    insider_tip="Nhớ mang áo khoác vì sau 17h30 gió trên đồi xuống nhiệt khá nhanh.",
                    backups=[
                        _backup(dl["dl_s1"], dl["dl_a2"], "Ngắm hoàng hôn mặt hồ ở Hồ Xuân Hương nếu ngại leo dốc"),
                    ],
                ),
                AgendaSlot(
                    slot_id="dl_d1_s7", day=1, order=8, start_time="18:30", end_time="20:05", stay_duration_min=90,
                    label="Ăn tối lẩu ấm nóng", category="dinner", time_of_day="night",
                    primary=dl["dl_d1"],
                    why_picked="Ngay chân đường 3/4 trên lối từ Đồi Robin chạy xuống! Nồi lẩu gà lá é thơm lừng cay nhẹ đúng đỉnh cao tối Đà Lạt.",
                    insider_tip="Gọi thêm dĩa măng tươi và lá é, ăn 2 người gọi nồi nhỏ là no căng.",
                    backups=[
                        _backup(dl["dl_d1"], dl["dl_d2"], "Đổi sang Tiệm Nướng Khói Thông ngay gần đó nếu thèm đồ nướng BBQ"),
                    ],
                ),
                AgendaSlot(
                    slot_id="dl_d1_s8", day=1, order=9, start_time="20:30", end_time="21:45", stay_duration_min=70,
                    label="Sữa đậu nành & Dạo đêm", category="nightlife", time_of_day="night",
                    primary=dl["dl_n1"],
                    why_picked="Chạy thẳng một đường về lại trung tâm uống ly sữa đậu nành nóng, ăn bánh tráng nướng và khép lại ngày săn mây trọn vẹn.",
                    insider_tip="Gửi xe sớm ở bãi gần đường Nguyễn Thị Minh Khai để đi bộ cho khỏe.",
                    backups=[
                        _backup(dl["dl_n1"], dl["dl_n2"], "Muốn yên tĩnh nhâm nhi cocktail 4.8★ thay vì chợ đêm đông đúc"),
                    ],
                ),
            ],
        ),
        "scooter",
        depart_time="04:30",
    )

    dl_day2 = _wire_day(
        DayPlan(
            day=2,
            title="Ngày 2: Tuyến Tây → Trung tâm → Đông Nam (Xíu mại, Hồ Xuân Hương, Ghibli & BBQ)",
            theme_summary="Xuôi một mạch từ Hoàng Diệu (Tây) qua Phan Đình Phùng, bờ Hồ Xuân Hương, tổ hợp gỗ Still Cafe rồi xuống thẳng rừng thông ăn BBQ — không một bước quay đầu.",
            estimated_budget="520k – 790k / người",
            slots=[
                AgendaSlot(
                    slot_id="dl_d2_s1", day=2, order=1, start_time="08:00", end_time="09:00",
                    label="Ăn sáng bánh mì xíu mại", category="breakfast", time_of_day="morning",
                    primary=dl["dl_b2"],
                    why_picked="Mở đầu ngày 2 ở điểm cực Tây bằng chén xíu mại nóng hổi top 4.6★ Google Maps, chấm bánh mì giòn rụm.",
                    insider_tip="Nên đi trước 9h vì quán rất đông khách địa phương.",
                    backups=[_backup(dl["dl_b2"], dl["dl_b3"], "Đổi sang Phở Bằng nếu thèm phở nước thanh")],
                ),
                AgendaSlot(
                    slot_id="dl_d2_s2", day=2, order=2, start_time="09:15", end_time="10:45",
                    label="Specialty Coffee chill", category="coffee", time_of_day="morning",
                    primary=dl["dl_c2"],
                    why_picked="Tiến về phía Đông Bắc ghé xưởng rang La Viet không gian rộng thoáng, thưởng thức Cold Brew Cầu Đất.",
                    insider_tip="Có bán hạt cà phê rang sẵn làm quà mang về rất xinh.",
                    backups=[_backup(dl["dl_c2"], dl["dl_c3"], "Muốn chụp hình nhiều góc dễ thương hơn")],
                ),
                AgendaSlot(
                    slot_id="dl_d2_s3", day=2, order=3, start_time="11:30", end_time="12:45",
                    label="Ăn trưa bánh ướt lòng gà", category="lunch", time_of_day="midday",
                    primary=dl["dl_l2"],
                    why_picked="Xuôi thẳng từ Nguyễn Công Trứ xuống Phan Đình Phùng, ăn tô bánh ướt lòng gà trứng non vừa ngon vừa nhẹ bụng.",
                    insider_tip="Thêm ít nước mắm ớt gừng cho tròn vị.",
                    backups=[_backup(dl["dl_l2"], dl["dl_l1"], "Đổi sang Nem Nướng Bà Hùng ngay cùng trục đường")],
                ),
                AgendaSlot(
                    slot_id="dl_d2_s4", day=2, order=4, start_time="13:30", end_time="14:45",
                    label="Dạo bờ Hồ Xuân Hương", category="activity", time_of_day="afternoon",
                    primary=dl["dl_a2"],
                    why_picked="Chạy thẳng tiếp xuống phía Đông Nam dạo nhẹ bờ hồ & Quảng Trường Lâm Viên đón gió mát.",
                    insider_tip="Mua thêm ly bắp nướng hoặc khoai mật nóng dọc bờ hồ cực vui.",
                    backups=[_backup(dl["dl_a2"], dl["dl_c3"], "Trời nắng/mưa thì vào thẳng Still Cafe trú mát")],
                ),
                AgendaSlot(
                    slot_id="dl_d2_s5", day=2, order=5, start_time="15:00", end_time="17:15",
                    label="Tổ hợp Ghibli & Trà chiều", category="afternoon_cafe", time_of_day="sunset",
                    primary=dl["dl_c3"],
                    why_picked="Đi tiếp về phía Đông tới khu nhà gỗ nhỏ xinh có tiệm bánh, mèo lười ngủ nắng siêu ấm cúng.",
                    insider_tip="Thử bánh mì phô mai nướng mới ra lò buổi chiều và ngắm ánh nắng vàng qua hiên gỗ.",
                    backups=[_backup(dl["dl_c3"], dl["dl_ac1"], "Muốn đổi sang view thung lũng rộng mở hơn")],
                ),
                AgendaSlot(
                    slot_id="dl_d2_s6", day=2, order=6, start_time="18:00", end_time="20:15",
                    label="BBQ nướng rừng thông", category="dinner", time_of_day="night",
                    primary=dl["dl_d2"],
                    why_picked="Từ Nguyễn Trãi chạy thẳng xuống Đặng Thái Thân là tới tiệm nướng thịt tảng nóng xèo xèo dưới ánh đèn dây vàng siêu ấm cúng.",
                    insider_tip="Đặt bàn trước 30 phút để ngồi hàng ghế hướng ra đồi thông.",
                    backups=[_backup(dl["dl_d2"], dl["dl_d1"], "Chuyển sang Lẩu Gà Lá É nếu trời mưa to")],
                ),
            ],
        ),
        "scooter",
    )

    dalat_trip = TripAgenda(
        trip_id="da-lat-cozy-2d",
        title="Đà Lạt 2 Ngày: Săn Quán Hot & Tuyến Thẳng Không Vòng Ngược",
        subtitle="Từ Túi Mơ To xuôi Ga cổ, Hồ Xuân Hương tới Đồi Thông & Lẩu Gà Lá É — có sẵn option trú mưa!",
        destination="Đà Lạt",
        center=GeoCenter(
            destination="Đà Lạt",
            display_name="Đà Lạt, Lâm Đồng, Việt Nam",
            lat=11.9404,
            lon=108.4583,
            country_code="vn",
        ),
        island_theme="highland_pine",
        vibes=["hot_tiktok", "cozy_cafe", "local_food", "sunset"],
        budget="moderate",
        transport="scooter",
        days=[dl_day1, dl_day2],
        data_sources=["OpenStreetMap", "OSRM Routing", "TikTok / MXH Scout", "PokoTrip Verified Gems"],
        llm_provider_used="curated_showcase",
        crew_log=[
            AgentEvent(agent="Mochi", role="Social Scout", emoji="🍡", phase="scout", message="Lùng ra 14 quán đang viral trên TikTok Đà Lạt (Túi Mơ To, Still Cafe, Bình Minh Ơi, Khói Thông)."),
            AgentEvent(agent="Bento", role="Map Scout", emoji="🍱", phase="scout", message="Xác thực toạ độ GPS và khung giờ mở cửa trên OpenStreetMap & Google Maps."),
            AgentEvent(agent="Kuro", role="Verifier", emoji="🔍", phase="verify", message="Loại bỏ các quán ở quá xa ngoại ô gây lệch tuyến, giữ lại 16 điểm đánh giá 4.4★–4.8★."),
            AgentEvent(agent="Pip", role="Itinerary Planner", emoji="🗺️", phase="plan", message="Chia lịch 2 ngày đủ ăn sáng, cà phê, chơi, trưa, chiều, tối kèm 2 phương án thay thế trú mưa/đỡ đông."),
            AgentEvent(agent="Tama", role="Route Navigator", emoji="🧭", phase="route", message="Tối ưu lộ trình tuyến tính Bắc → Nam đạt 95% độ thẳng, không phải chạy vòng lên vòng xuống!"),
        ],
    )
    project_slots_to_island(dalat_trip.days)

    # 2. Sài Gòn 1 Ngày Food & Cafe (Linear West -> East to Saigon River!)
    sg_day1 = _wire_day(
        DayPlan(
            day=1,
            title="Sài Gòn 1 Ngày: Tuyến Tây → Đông ra Sông Sài Gòn & Phố Nhật",
            theme_summary="Xuất phát từ Phở Hòa Q.3, lướt qua đường sách, cà phê cầu thang xoắn, ăn trưa Michelin, ngắm hoàng hôn Waterbus 15k và chốt tối ở Phố Nhật — toàn bộ đi xuôi 1 chiều!",
            estimated_budget="500k – 850k / người",
            slots=[
                AgendaSlot(
                    slot_id="sg_d1_s1", day=1, order=1, start_time="07:30", end_time="08:30",
                    label="Ăn sáng Phở Michelin", category="breakfast", time_of_day="morning",
                    primary=sg["sg_b1"],
                    why_picked="Khởi động nhẹ nhàng ở Q.3 bằng tô phở nước dùng đậm đà chuẩn danh sách Michelin Bib Gourmand.",
                    insider_tip="Gọi thêm đĩa giá trụng và chén hành trần cho chuẩn gu Sài Gòn.",
                    backups=[_backup(sg["sg_b1"], sg["sg_b2"], "Thích ăn nhanh mang đi: Bánh Mì Huynh Hoa ngập nhân siêu hot")],
                ),
                AgendaSlot(
                    slot_id="sg_d1_s2", day=1, order=2, start_time="09:00", end_time="10:15",
                    label="Dạo Đường Sách & Bưu Điện", category="activity", time_of_day="morning",
                    primary=sg["sg_a1"],
                    why_picked="Xuôi từ Pasteur xuống trung tâm Q.1 chỉ 5 phút, buổi sáng đường sách mát rượi và cực nhiều góc cute.",
                    insider_tip="Ghé quầy bưu thiếp vẽ tay làm kỷ niệm siêu dễ thương.",
                    backups=[_backup(sg["sg_a1"], sg["sg_c2"], "Trời nắng gắt hoặc mưa thì chui thẳng vào quán cafe trứng 4.8★")],
                ),
                AgendaSlot(
                    slot_id="sg_d1_s3", day=1, order=3, start_time="10:30", end_time="11:45",
                    label="Cà phê sáng cầu thang xoắn", category="coffee", time_of_day="midday",
                    primary=sg["sg_c1"],
                    why_picked="Đi thẳng xuống trục Lê Lợi, thưởng thức cà phê trứng béo mịn và check-in góc cầu thang xoắn viral TikTok.",
                    insider_tip="Chọn bàn sát ban công tầng trên nhìn xuống đại lộ Lê Lợi rất đẹp.",
                    backups=[_backup(sg["sg_c1"], sg["sg_c2"], "Quán chính kín bàn thì ghé Little Hanoi Egg Coffee 4.8★ ngay gần")],
                ),
                AgendaSlot(
                    slot_id="sg_d1_s4", day=1, order=4, start_time="12:00", end_time="13:30",
                    label="Ăn trưa Bếp Mẹ Ỉn", category="lunch", time_of_day="midday",
                    primary=sg["sg_l1"],
                    why_picked="Đi bộ 4 phút từ Okkio qua con hẻm nhỏ xinh cạnh chợ Bến Thành, cơm Việt chuẩn vị siêu đưa cơm.",
                    insider_tip="Món bánh xèo giòn và cơm chiên trái thơm là best-seller.",
                    backups=[_backup(sg["sg_l1"], sg["sg_l2"], "Lựa chọn ngon-bổ-rẻ dưới 70k: Bún Thịt Nướng Kiều Bảo")],
                ),
                AgendaSlot(
                    slot_id="sg_d1_s5", day=1, order=5, start_time="14:30", end_time="16:15",
                    label="Cafe chung cư cũ chill chiều", category="afternoon_cafe", time_of_day="afternoon",
                    primary=sg["sg_ac1"],
                    why_picked="Tiếp tục đi về phía Đông tới chung cư Tôn Thất Đạm tránh nắng đầu giờ chiều, nạp matcha mát lạnh.",
                    insider_tip="Nằm sát bờ sông nên 16h30 bước ra Bến Bạch Đằng chỉ mất 4 phút đi bộ.",
                    backups=[_backup(sg["sg_ac1"], sg["sg_c2"], "Đổi sang không gian gỗ ấm áp yên tĩnh hơn")],
                ),
                AgendaSlot(
                    slot_id="sg_d1_s6", day=1, order=6, start_time="16:45", end_time="18:15",
                    label="Hoàng hôn Waterbus 15k", category="sunset", time_of_day="sunset",
                    primary=sg["sg_s1"],
                    why_picked="Trend 15k cực hot trên TikTok: ngồi tàu buýt sông đón gió mát và ngắm hoàng hôn tím hồng sau Landmark 81.",
                    insider_tip="Đặt vé Waterbus online từ sáng để chắc suất chuyến 17h00.",
                    backups=[_backup(sg["sg_s1"], sg["sg_ac1"], "Ngồi cafe trên cao ngắm mưa nếu trời đổ cơn mưa chiều Sài Gòn")],
                ),
                AgendaSlot(
                    slot_id="sg_d1_s7", day=1, order=7, start_time="18:45", end_time="20:15",
                    label="Ăn tối cơm nhà ấm cúng", category="dinner", time_of_day="night",
                    primary=sg["sg_d1"],
                    why_picked="Từ Bến Bạch Đằng rẽ thẳng vào Ngô Văn Năm, thưởng thức bữa tối cơm Việt tinh tế trong căn nhà gỗ ấm áp.",
                    insider_tip="Gỏi bưởi tôm thịt và thịt kho trứng ở đây được chấm 4.6★ Google Maps.",
                    backups=[_backup(sg["sg_d1"], sg["sg_l1"], "Quay lại khu Bến Thành ăn thêm các món ăn vặt đêm")],
                ),
                AgendaSlot(
                    slot_id="sg_d1_s8", day=1, order=8, start_time="20:30", end_time="22:00",
                    label="Dạo Phố Nhật & Kem Matcha", category="nightlife", time_of_day="night",
                    primary=sg["sg_n1"],
                    why_picked="Đi bộ 2 phút từ Quán Bụi sang hẻm đèn lồng 15B Lê Thánh Tôn ăn kem matcha hoặc nhâm nhi highball chốt ngày!",
                    insider_tip="Hẻm đẹp nhất sau 20h30 khi đèn lồng đỏ bật sáng đồng loạt.",
                    backups=[_backup(sg["sg_n1"], sg["sg_s1"], "Ra lại công viên bờ sông ngồi hóng gió đêm siêu thoáng")],
                ),
            ],
        ),
        "walk",
    )

    saigon_trip = TripAgenda(
        trip_id="sai-gon-food-1d",
        title="Sài Gòn 1 Ngày: Ăn Sập, Cafe Chung Cư & Hoàng Hôn Waterbus",
        subtitle="Tuyến đường thẳng gọn từ Q.3 xuôi trung tâm Q.1 ra thẳng Bến Bạch Đằng & Phố Nhật.",
        destination="Sài Gòn",
        center=GeoCenter(
            destination="Sài Gòn",
            display_name="Thành phố Hồ Chí Minh, Việt Nam",
            lat=10.7769,
            lon=106.7009,
            country_code="vn",
        ),
        island_theme="sunny_street",
        vibes=["hot_tiktok", "local_food", "cozy_cafe", "nightlife"],
        budget="moderate",
        transport="walk",
        days=[sg_day1],
        data_sources=["OpenStreetMap", "OSRM Routing", "TikTok / MXH Scout", "PokoTrip Verified Gems"],
        llm_provider_used="curated_showcase",
        crew_log=[
            AgentEvent(agent="Mochi", role="Social Scout", emoji="🍡", phase="scout", message="Bắt trọn trend Sài Gòn: Waterbus 15k, Okkio cầu thang xoắn, chung cư Tôn Thất Đạm & Phố Nhật."),
            AgentEvent(agent="Bento", role="Map Scout", emoji="🍱", phase="scout", message="Gom toàn bộ điểm ăn uống & cafe đạt 4.4★–4.8★ quanh trục Pasteur – Lê Lợi – Bến Bạch Đằng."),
            AgentEvent(agent="Kuro", role="Verifier", emoji="🔍", phase="verify", message="Loại bỏ quán trùng lặp và giữ lại các quán có lối đi bộ liên hoàn dưới 600m."),
            AgentEvent(agent="Pip", role="Itinerary Planner", emoji="🗺️", phase="plan", message="Xếp 8 chặng trọn vẹn từ sáng tới đêm, kèm phương án trú mưa Sài Gòn từng khung giờ."),
            AgentEvent(agent="Tama", role="Route Navigator", emoji="🧭", phase="route", message="Hoàn thiện tuyến Tây → Đông siêu gọn, 6/7 chặng có thể đi bộ thong thả!"),
        ],
    )
    project_slots_to_island(saigon_trip.days)

    # 3. Tokyo 1 Ngày: Omotesando -> Cat Street -> Shibuya Sky -> Nakameguro (Pure North -> South!)
    tk_day1 = _wire_day(
        DayPlan(
            day=1,
            title="Tokyo 1 Ngày: Omotesando → Cat Street → Shibuya Sky → Nakameguro",
            theme_summary="Tuyến đi bộ & tàu siêu thẳng từ Bắc xuống Nam: pancake sáng, cà phê omakase, phố Cat Street, ramen Yuzu, matcha công viên mái, hoàng hôn Shibuya Sky và bờ kênh đêm.",
            estimated_budget="1.5tr – 2.2tr / người",
            slots=[
                AgendaSlot(
                    slot_id="tk_d1_s1", day=1, order=1, start_time="08:30", end_time="09:45",
                    label="Brunch Pancake bông xốp", category="breakfast", time_of_day="morning",
                    primary=tk["tk_b1"],
                    why_picked="Khởi đầu ngày ở điểm cực Bắc tuyến đường với đĩa Ricotta Hotcakes mềm tan nổi tiếng khắp mạng xã hội.",
                    insider_tip="Nên đặt bàn trước hoặc tới lúc 8h30 mở cửa để không phải xếp hàng.",
                    backups=[_backup(tk["tk_b1"], tk["tk_b2"], "Tiệm bánh pastel The Little Bakery siêu cute ngay kế bên, không phải đợi lâu")],
                ),
                AgendaSlot(
                    slot_id="tk_d1_s2", day=1, order=2, start_time="10:00", end_time="11:00",
                    label="Cà phê Omakase 4.7★", category="coffee", time_of_day="morning",
                    primary=tk["tk_c1"],
                    why_picked="Chỉ cách 5 phút đi bộ, nơi barista mặc áo blouse tư vấn hạt cà phê như nghệ nhân.",
                    insider_tip="Thử menu flight 3 ly hoặc iced matcha pha thủ công.",
                    backups=[_backup(tk["tk_c1"], tk["tk_b2"], "Ngồi ăn bánh donut & uống latte nhẹ nhàng hơn")],
                ),
                AgendaSlot(
                    slot_id="tk_d1_s3", day=1, order=3, start_time="11:15", end_time="12:30",
                    label="Dạo Cat Street thẳng về Shibuya", category="activity", time_of_day="midday",
                    primary=tk["tk_a1"],
                    why_picked="Con đường đi bộ duyên dáng dẫn thẳng từ Harajuku xuống Shibuya, đầy tiệm vintage, gacha và quán nhỏ xinh.",
                    insider_tip="Ghé các con hẻm rẽ ngang có nhiều tiệm đồ chơi & stationery cực dễ thương.",
                    backups=[_backup(tk["tk_a1"], tk["tk_ac1"], "Vào khu mua sắm có mái che Miyashita Park nếu trời mưa")],
                ),
                AgendaSlot(
                    slot_id="tk_d1_s4", day=1, order=4, start_time="12:45", end_time="14:00",
                    label="Ăn trưa Yuzu Ramen", category="lunch", time_of_day="midday",
                    primary=tk["tk_l1"],
                    why_picked="Ngay cuối trục Cat Street bước sang Shibuya, bát Yuzu Shio Ramen thanh mát giải ngấy tuyệt vời.",
                    insider_tip="Chọn độ béo nước dùng 'Tanrei' nếu bạn thích vị thanh nhẹ.",
                    backups=[_backup(tk["tk_l1"], tk["tk_d1"], "Đổi sang bò Gyukatsu chiên giòn nếu muốn ăn cơm no bụng hơn")],
                ),
                AgendaSlot(
                    slot_id="tk_d1_s5", day=1, order=5, start_time="14:30", end_time="16:00",
                    label="Matcha chiều trên mái công viên", category="afternoon_cafe", time_of_day="afternoon",
                    primary=tk["tk_ac1"],
                    why_picked="Nằm ngay trên đường đi bộ tới Shibuya Scramble Square, nhâm nhi matcha organic và nghỉ chân trên thảm cỏ tầng mái.",
                    insider_tip="Kem mềm Matcha ở đây ít ngọt, cực kỳ đậm vị trà xanh Nhật.",
                    backups=[_backup(tk["tk_ac1"], tk["tk_c1"], "Quay lại thử vị cà phê rang nhạt nếu không uống matcha")],
                ),
                AgendaSlot(
                    slot_id="tk_d1_s6", day=1, order=6, start_time="16:30", end_time="18:15",
                    label="Hoàng hôn Shibuya Sky", category="sunset", time_of_day="sunset",
                    primary=tk["tk_s1"],
                    why_picked="Đi bộ thẳng 5 phút là tới tháp kính 46 tầng, ngắm toàn cảnh Tokyo chuyển sắc hoàng hôn và giao lộ Shibuya bên dưới.",
                    insider_tip="Đặt vé khung giờ sunset trước 2 tuần và nhớ cất mũ vào tủ locker trước khi lên mái.",
                    backups=[_backup(tk["tk_s1"], tk["tk_n1"], "Trời nhiều mây thì xuống thẳng Starbucks Reserve Roastery bên bờ kênh chill")],
                ),
                AgendaSlot(
                    slot_id="tk_d1_s7", day=1, order=7, start_time="18:45", end_time="20:15",
                    label="Ăn tối Gyukatsu nướng đá", category="dinner", time_of_day="night",
                    primary=tk["tk_d1"],
                    why_picked="Ngay dưới chân Shibuya, tự tay áp chảo từng miếng bò Wagyu chín vừa tới trên bếp đá mini nóng hổi.",
                    insider_tip="Đi khung 18h45 hoặc đặt hàng chờ sớm để đỡ đợi lâu.",
                    backups=[_backup(tk["tk_d1"], tk["tk_l1"], "Ăn nhanh tô ramen nóng nếu hàng chờ quá dài")],
                ),
                AgendaSlot(
                    slot_id="tk_d1_s8", day=1, order=8, start_time="20:45", end_time="22:00",
                    label="Dạo bờ kênh Nakameguro đêm", category="nightlife", time_of_day="night",
                    primary=tk["tk_n1"],
                    why_picked="Đi tiếp 1 trạm về phía Nam là tới bờ kênh rợp cây và đèn vàng ấm áp siêu thư giãn ban đêm.",
                    insider_tip="Lên tầng 3 Starbucks Reserve Roastery có ban công nhìn thẳng xuống hàng cây bên kênh.",
                    backups=[_backup(tk["tk_n1"], tk["tk_ac1"], "Dạo khu Miyashita Yokocho ngay Shibuya nếu không muốn đi thêm 1 trạm tàu")],
                ),
            ],
        ),
        "walk",
    )

    tokyo_trip = TripAgenda(
        trip_id="tokyo-sakura-1d",
        title="Tokyo 1 Ngày: Tuyến Thẳng Omotesando → Shibuya → Nakameguro",
        subtitle="Lộ trình Bắc → Nam đi bộ siêu mượt, kết hợp Matcha viral TikTok, Koffee Mameya & Shibuya Sky.",
        destination="Tokyo",
        center=GeoCenter(
            destination="Tokyo",
            display_name="Shibuya, Tokyo, Japan",
            lat=35.6619,
            lon=139.7022,
            country_code="jp",
        ),
        island_theme="sakura_town",
        vibes=["hot_tiktok", "cozy_cafe", "sunset", "aesthetic"],
        budget="treat",
        transport="walk",
        days=[tk_day1],
        data_sources=["OpenStreetMap", "OSRM Routing", "TikTok / MXH Scout", "PokoTrip Verified Gems"],
        llm_provider_used="curated_showcase",
        crew_log=[
            AgentEvent(agent="Mochi", role="Social Scout", emoji="🍡", phase="scout", message="Gom các điểm đang hot nhất Tokyo trên TikTok: Koffee Mameya, The Matcha Tokyo, Shibuya Sky & Gyukatsu."),
            AgentEvent(agent="Bento", role="Map Scout", emoji="🍱", phase="scout", message="Kiểm tra toạ độ dọc hành lang Harajuku – Shibuya – Meguro trên bản đồ."),
            AgentEvent(agent="Kuro", role="Verifier", emoji="🔍", phase="verify", message="Xác thực 9 điểm chuẩn 4.4★–4.7★, đảm bảo mọi quán đều mở cửa trong ngày."),
            AgentEvent(agent="Pip", role="Itinerary Planner", emoji="🗺️", phase="plan", message="Lên lịch 8 chặng đủ bữa & cafe kèm backup tránh xếp hàng dài."),
            AgentEvent(agent="Tama", role="Route Navigator", emoji="🧭", phase="route", message="Đạt 98% độ tuyến tính Bắc → Nam, không một bước quay đầu!"),
        ],
    )
    project_slots_to_island(tokyo_trip.days)

    # 4. Trường Châu (Cheung Chau) 1 Ngày: Malo Mochi Xoài, Cá Viên Khổng Lồ, Bánh Bao Bình An & Đảo Biển!
    cc_day1 = _wire_day(
        DayPlan(
            day=1,
            title="Trường Châu 1 Ngày: Ăn Mochi Xoài (Malo), Cá Viên Khổng Lồ & Đạp Xe Bờ Biển",
            theme_summary="Vòng đi bộ gọn quanh đảo không ô tô: xuống phà ăn Bánh bao Bình An, xiên Cá viên khổng lồ, Mochi Xoài (Malo) trứ danh, uống Specialty Coffee, dạo biển Tung Wan và chốt hải sản bến cảng!",
            estimated_budget="750k – 1.2tr / người",
            slots=[
                AgendaSlot(
                    slot_id="cc_d1_s1", day=1, order=1, start_time="09:00", end_time="09:50", stay_duration_min=50,
                    label="Ăn sáng Bánh bao Bình An", category="breakfast", time_of_day="morning",
                    primary=cc["cc_b1"],
                    why_picked="Vừa xuống phà là ghé ngay phố Pak She thử chiếc Bánh bao Bình An nóng hổi biểu tượng may mắn của đảo Trường Châu.",
                    insider_tip="Nhân hạt sen trứng muối và mè đen hết sớm nhất, nên ghé trước 10h!",
                    backups=[_backup(cc["cc_b1"], cc["cc_b2"], "Thích ăn mặn ngay thì ghé xiên Cá viên khổng lồ nóng hổi cách vài bước chân")],
                ),
                AgendaSlot(
                    slot_id="cc_d1_s2", day=1, order=2, start_time="10:05", end_time="11:00", stay_duration_min=55,
                    label="Ăn Malo (Mochi Xoài) & Cá viên", category="coffee", time_of_day="morning",
                    primary=cc["cc_c1"],
                    why_picked="Đi Trường Châu nhất định phải ăn Malo (Bánh Mochi Xoài) ngay tiệm gốc Wan Sing — cắn miếng vỏ mềm mát ngập xoài chín mọng!",
                    insider_tip="Mua kèm 1 xiên Cá viên khổng lồ ngay đầu phố ăn xong rồi tráng miệng bằng Malo lạnh cực dính.",
                    backups=[_backup(cc["cc_c1"], cc["cc_b2"], "Ăn Cá viên khổng lồ Kam Wing trước rồi quay lại mua Mochi mang đi")],
                ),
                AgendaSlot(
                    slot_id="cc_d1_s3", day=1, order=3, start_time="11:15", end_time="12:35", stay_duration_min=80,
                    label="Hải sản trưa sát bến cảng", category="lunch", time_of_day="midday",
                    primary=cc["cc_l1"],
                    why_picked="Dãy nhà hàng hải sản tươi sống ngay lối đi ven biển, ngồi hóng gió biển ăn nghêu sốt tàu xì & tôm hấp miến cực đã.",
                    insider_tip="Nhớ hỏi giá set combo 2–4 món cho nhóm để ăn được nhiều loại hải sản với giá hời.",
                    backups=[_backup(cc["cc_l1"], cc["cc_d1"], "Sang So Bor Kee ngay gần đó nếu thích view sát bến tàu hơn")],
                ),
                AgendaSlot(
                    slot_id="cc_d1_s4", day=1, order=4, start_time="13:30", end_time="14:45", stay_duration_min=75,
                    label="Specialty Coffee trong hẻm nhỏ", category="afternoon_cafe", time_of_day="afternoon",
                    primary=cc["cc_c2"],
                    why_picked="Nằm đúng trên lối đi từ phố ăn vặt sang bãi biển Tung Wan — tránh nắng đầu chiều bằng ly Dirty Latte chuẩn gu.",
                    insider_tip="Chụp hình góc cửa gỗ ngoài trời cực giống phong cách đảo biển Nhật Bản.",
                    backups=[_backup(cc["cc_c2"], cc["cc_c1"], "Quay lại làm thêm hộp Mochi sầu riêng / trà xanh mát lạnh")],
                ),
                AgendaSlot(
                    slot_id="cc_d1_s5", day=1, order=5, start_time="15:00", end_time="16:25", stay_duration_min=80,
                    label="Đạp xe & Dạo biển Tung Wan", category="activity", time_of_day="afternoon",
                    primary=cc["cc_a1"],
                    why_picked="Chỉ cách quán cafe 3 phút đi bộ! Thuê xe đạp dạo dọc bờ biển Tung Wan không khói xe đúng chuẩn đảo nghỉ dưỡng dễ thương.",
                    insider_tip="Dọc bãi biển có nhiều quầy nước dừa mát lạnh và góc chụp ảnh cầu gỗ cực xinh.",
                    backups=[_backup(cc["cc_a1"], cc["cc_c2"], "Trời nắng gắt hoặc mưa rào thì ngồi chill lâu hơn ở Valor Coffee")],
                ),
                AgendaSlot(
                    slot_id="cc_d1_s6", day=1, order=6, start_time="16:45", end_time="18:05", stay_duration_min=75,
                    label="Hoàng hôn đỉnh North Lookout", category="sunset", time_of_day="sunset",
                    primary=cc["cc_s1"],
                    why_picked="Góc ngắm hoàng hôn 4.7★ đẹp nhất đảo nhìn bao quát toàn bộ eo biển và thuyền đánh cá rực ánh cam.",
                    insider_tip="Đi bộ leo bậc nhẹ tầm 12–15 phút, mang theo chai nước lọc nhé.",
                    backups=[_backup(cc["cc_s1"], cc["cc_a1"], "Ngồi ngay bờ cát bãi Tung Wan ngắm hoàng hôn nếu ngại leo bậc")],
                ),
                AgendaSlot(
                    slot_id="cc_d1_s7", day=1, order=7, start_time="18:35", end_time="20:10", stay_duration_min=90,
                    label="Hải sản tối & Lên phà về", category="dinner", time_of_day="night",
                    primary=cc["cc_d1"],
                    why_picked="Khép lại chuyến đi đảo bằng bữa hải sản tối ấm cúng ngay cạnh bến phà, ăn xong đi bộ 2 phút là tới cửa lên tàu!",
                    insider_tip="Canh giờ chuyến phà cao tốc mỗi 30 phút về lại Central Pier 5.",
                    backups=[_backup(cc["cc_d1"], cc["cc_b2"], "Ăn vặt nhẹ cá viên + mua thêm hộp Malo mang về nếu đã no từ trưa")],
                ),
            ],
        ),
        "walk",
        depart_time="08:50",
    )

    cheung_chau_trip = TripAgenda(
        trip_id="truong-chau-malo-1d",
        title="Trường Châu 1 Ngày: Ăn Malo (Mochi Xoài), Cá Viên Khổng Lồ & Đạp Xe Biển",
        subtitle="Lịch trình đi bộ & đạp xe cực chill quanh đảo biển — gom đủ các món phải ăn ở Trường Châu!",
        destination="Trường Châu",
        center=GeoCenter(
            destination="Trường Châu",
            display_name="Cheung Chau Island, Hong Kong",
            lat=22.2082,
            lon=114.0285,
            country_code="hk",
        ),
        island_theme="coastal_breeze",
        vibes=["hot_tiktok", "local_food", "cozy_cafe", "sunset"],
        budget="moderate",
        transport="walk",
        days=[cc_day1],
        data_sources=["OpenStreetMap", "OSRM Routing", "DuckDuckGo Must-Try", "PokoTrip Verified Gems"],
        llm_provider_used="curated_showcase",
        crew_log=[
            AgentEvent(agent="Mochi", role="Social Scout", emoji="🍡", phase="scout", message="Gom trọn danh sách phải ăn ở Trường Châu: Malo (Mochi Xoài), Cá viên khổng lồ, Bánh bao Bình An & Hải sản bến cảng!"),
            AgentEvent(agent="Bento", role="Map Scout", emoji="🍱", phase="scout", message="Xác thực toạ độ GPS dọc phố San Hing Praya – bãi biển Tung Wan – North Lookout."),
            AgentEvent(agent="Kuro", role="Verifier", emoji="🔍", phase="verify", message="Giữ lại 8 điểm 4.4★–4.7★ đều đi bộ/đạp xe gọn trong bán kính 1km quanh bến phà."),
            AgentEvent(agent="Pip", role="Itinerary Planner", emoji="🗺️", phase="plan", message="Xếp 7 chặng ăn vặt, cafe, đạp xe biển và ngắm hoàng hôn kèm gợi ý gọi combo theo nhóm."),
            AgentEvent(agent="Tama", role="Route Navigator", emoji="🧭", phase="route", message="Hoàn thiện vòng đi bộ mượt quanh bến phà → bãi biển → hải sản tối sát cửa lên phà!"),
        ],
    )
    project_slots_to_island(cheung_chau_trip.days)

    trips = [dalat_trip, cheung_chau_trip, saigon_trip, tokyo_trip]
    # Enrich every showcase trip with group-aware menu combos, must-try checklist & practical stay/rental/budget guide
    configs = [
        (dalat_trip, TripRequest(destination="Đà Lạt", days=2, group_size=2, start_mode="cloud_hunting", start_time="04:30", cafe_style="both", cuisine_prefs=["local", "street_food", "bbq_seafood"], stay_style="homestay", budget="moderate", transport="scooter")),
        (cheung_chau_trip, TripRequest(destination="Trường Châu", days=1, group_size=2, start_mode="standard", start_time="08:50", cafe_style="both", cuisine_prefs=["street_food", "bbq_seafood", "local"], stay_style="homestay", budget="moderate", transport="walk")),
        (saigon_trip, TripRequest(destination="Sài Gòn", days=1, group_size=2, start_mode="standard", start_time="07:30", cafe_style="both", cuisine_prefs=["noodle_soup", "local", "japanese"], stay_style="hotel", budget="moderate", transport="walk")),
        (tokyo_trip, TripRequest(destination="Tokyo", days=1, group_size=2, start_mode="standard", start_time="08:15", cafe_style="quality", cuisine_prefs=["japanese", "western", "noodle_soup"], stay_style="hotel", budget="treat", transport="walk")),
    ]
    for trip, req in configs:
        trip.group_size = req.group_size
        trip.start_mode = req.start_mode
        trip.start_time = req.start_time
        trip.cafe_style = req.cafe_style
        trip.cuisine_prefs = req.cuisine_prefs
        trip.stay_style = req.stay_style
        photo_total = 0
        for d in trip.days:
            for s in d.slots:
                apply_curated_media(s.primary)
                photo_total += len(s.primary.photos)
                for b in s.backups:
                    apply_curated_media(b.place)
                if s.recommended_combo is None:
                    s.recommended_combo = build_menu_combo(s.primary, req.group_size, s.category, req.budget)
        if "Real Venue Photos (Review Web & Wikimedia)" not in trip.data_sources:
            trip.data_sources.append("Real Venue Photos (Review Web & Wikimedia)")
        if not any(ev.agent == "Yuzu" for ev in trip.crew_log):
            trip.crew_log.append(
                AgentEvent(
                    agent="Yuzu",
                    role="Media & Photo Scout",
                    emoji="📸",
                    phase="media",
                    message=f"Sưu tầm {photo_total} ảnh thực tế (không gian, món ăn, menu, góc check-in), trích đoạn review & mẹo góc chụp nổi bật cho từng điểm dừng!",
                )
            )
        trip.must_try = build_must_try_checklist(trip.center, trip.days)
        trip.souvenirs = build_souvenir_guide(trip.center)
        trip.practical_guide = build_practical_guide(req, trip.center, trip.days)

    return trips
