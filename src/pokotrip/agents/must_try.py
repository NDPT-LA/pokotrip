"""Must-Try Local Food & Experience checklist engine (curated + DuckDuckGo fallback, zero LLM required!)."""

from __future__ import annotations

import re
from urllib.parse import urlencode

from pokotrip.models import DayPlan, GeoCenter, MustTryItem, SocialSignal, SouvenirItem


def _maps_url(query: str) -> str:
    return f"https://www.google.com/maps/search/?{urlencode({'api': '1', 'query': query})}"


# Tuple format: (item_id, emoji, name, kind, why_famous, best_time, price_hint, match_keywords)
CITY_MUST_TRY: dict[str, list[tuple[str, str, str, str, str, str, str, tuple[str, ...]]]] = {
    "trường châu": [
        ("cc_malo", "🥭", "Bánh Mochi Xoài (Malo Trường Châu)", "food", "Đặc sản số 1 phải ăn khi đặt chân lên đảo Trường Châu — vỏ mochi dẻo mềm bọc nguyên miếng xoài tươi mọng lạnh!", "Ăn ngay khi xuống phà / Tráng miệng trưa", "~45k – 60k/cái", ("mochi", "malo", "xoài", "mango", "wan sing")),
        ("cc_fishball", "🍢", "Cá viên khổng lồ (Big Fishballs)", "food", "Xiên cá viên to bằng nắm tay dai giòn sần sật, chấm sốt cà ri cay nhẹ cực cuốn dọc phố ven cảng.", "Ăn vặt sáng / chiều", "~40k – 55k/xiên", ("cá viên", "fishball", "kam wing")),
        ("cc_bun", "🥟", "Bánh bao Bình An (Ping On Bun)", "food", "Biểu tượng may mắn của lễ hội Trường Châu, nhân hạt sen/mè đen/đậu đỏ mềm thơm nóng hổi.", "Sáng hoặc mua làm quà", "~35k – 45k/cái", ("bánh bao", "ping on", "kwok kam", "bun")),
        ("cc_potato", "🥔", "Khoai tây lốc xoáy & Kem dưa hấu", "food", "Món ăn vặt quốc dân vừa đi bộ dạo bến phà vừa nhâm nhi rắc phô mai/rong biển.", "Xế chiều", "~55k – 75k", ("khoai tây", "ăn vặt", "snack", "bến phà")),
        ("cc_bike", "🚲", "Đạp xe ven biển & ngắm hoàng hôn Tung Wan", "experience", "Đảo không có ô tô nên thuê xe đạp dạo quanh bãi biển Tung Wan & đỉnh North Lookout cực chill kiểu Animal Crossing!", "Hoàng hôn 16:30 – 18:00", "~90k – 130k/buổi", ("đạp xe", "tung wan", "hoàng hôn", "lookout", "biển")),
        ("cc_seafood", "🦞", "Hải sản tươi ven bến cảng buổi tối", "food", "Ngồi bàn ngoài trời sát biển ăn nghêu xào sốt tàu xì, tôm hấp tỏi và hàu nướng siêu tươi.", "Bữa tối 18:30+", "~280k – 420k/người", ("hải sản", "seafood", "cảng", "bến")),
    ],
    "đà lạt": [
        ("dl_cloud", "☁️", "Săn mây bình minh 04:30", "experience", "Trải nghiệm biểu tượng nhất Đà Lạt — đứng trên đồi thông đón biển mây trắng bồng bềnh trước khi mặt trời lên.", "04:30 – 06:30 sáng", "0đ – 120k", ("săn mây", "trại mát", "thiên phúc đức", "đa phú", "cầu đất")),
        ("dl_banhcan", "🍳", "Bánh căn trứng lòng đào chấm xíu mại", "food", "Đổ khuôn đất nóng hổi giữa sáng se lạnh, chấm chén nước xíu mại mỡ hành béo thơm nức mũi.", "Bữa sáng 07:30 – 09:30", "45k – 70k", ("bánh căn", "yersin", "xíu mại")),
        ("dl_lauge", "🍲", "Lẩu gà lá é măng tươi", "food", "Nồi lẩu sôi sùng sục thơm mùi lá é the cay, ăn tối khi Đà Lạt xuống 16°C là chân ái.", "Bữa tối trời lạnh", "120k – 180k/người", ("lẩu gà", "lá é", "tao ngộ")),
        ("dl_banhuot", "🍗", "Bánh ướt lòng gà trứng non", "food", "Bánh ướt mềm mướt trộn thịt gà ta xé phay, lòng trứng non và nước mắm chua ngọt cực dính.", "Ăn trưa / Xế chiều", "55k – 80k", ("bánh ướt", "lòng gà")),
        ("dl_suadau", "🥛", "Sữa đậu nành nóng & Bánh tráng nướng", "drink", "Combo chốt đêm không thể thiếu ở chợ đêm Đà Lạt — tay cầm ly sữa nóng, tay ăn bánh tráng nướng giòn rụm.", "Tối muộn 20:30+", "30k – 65k", ("sữa đậu nành", "chợ đêm", "bánh tráng")),
        ("dl_kembo", "🥑", "Kem bơ Đà Lạt (Thanh Thảo / Nari)", "food", "Bơ sáp Đà Lạt xay mịn béo ngậy phủ viên kem dừa mát lạnh & dừa sấy giòn.", "Tráng miệng chiều", "30k – 45k", ("kem bơ", "cafe", "trà chiều")),
        ("dl_hong", "🍓", "Dâu tây tươi & Hồng treo gió mang về", "souvenir", "Đặc sản mua làm quà chuẩn gu Đà Lạt — nhớ mua ở vườn/tiệm uy tín để hồng dẻo mật ngọt thanh.", "Trước khi về", "120k – 280k", ("dâu", "hồng", "chợ")),
    ],
    "sài gòn": [
        ("sg_pho", "🍜", "Phở bò / Cơm tấm sáng chuẩn vị", "food", "Bắt đầu ngày mới ở Sài Gòn đúng điệu với tô phở nước dùng đậm đà hoặc đĩa cơm tấm sườn nướng cháy cạnh.", "Bữa sáng 07:00 – 09:00", "55k – 95k", ("phở", "cơm tấm")),
        ("sg_banhmi", "🥖", "Bánh mì Sài Gòn ngập pate bơ", "food", "Ổ bánh mì giòn rụm đầy ắp pate, bơ trứng và thịt nguội nổi tiếng toàn cầu.", "Sáng hoặc ăn xế", "35k – 68k", ("bánh mì", "huynh hoa")),
        ("sg_cftrung", "☕", "Cà phê chung cư cũ / Cà phê trứng", "drink", "Trải nghiệm đặc trưng Sài Gòn: leo cầu thang chung cư cổ uống cà phê trứng hoặc cold brew ngắm phố.", "Sáng / Đầu giờ chiều", "55k – 110k", ("okkio", "cà phê", "egg coffee", "chung cư")),
        ("sg_waterbus", "⛴️", "Đi Waterbus 15k ngắm hoàng hôn sông Sài Gòn", "experience", "Chuyến tàu buýt sông chỉ 15k mà ngắm trọn hoàng hôn đỏ tím sau Landmark 81 cực hot TikTok.", "16:45 – 18:00", "15k – 30k", ("waterbus", "bạch đằng", "hoàng hôn")),
        ("sg_oc", "🐚", "Ốc Sài Gòn / Cơm nhà Việt & Phố Nhật đêm", "food", "Tối Sài Gòn nhất định phải tụ tập ăn cơm Việt hoặc lượn hẻm đèn lồng Lê Thánh Tôn ăn kem matcha/ramen.", "Tối 18:30 – 22:00", "140k – 260k", ("ốc", "quán bụi", "phố nhật", "bếp mẹ ỉn")),
    ],
    "hà nội": [
        ("hn_pho", "🍜", "Phở bò tái chín + Quẩy giòn", "food", "Linh hồn sáng Hà Nội với nước dùng thanh thơm gừng nướng, ăn kèm quẩy nóng.", "Sáng sớm 06:30 – 09:00", "55k – 80k", ("phở",)),
        ("hn_buncha", "🥢", "Bún chả nướng than hoa", "food", "Thịt ba chỉ & chả băm nướng xém cạnh thơm lừng thả bát nước chấm đu đủ ấm.", "Ăn trưa", "60k – 85k", ("bún chả",)),
        ("hn_cftrung", "☕", "Cà phê trứng Phố Cổ (Giảng / Đinh)", "drink", "Lớp kem trứng đánh bông béo mịn phủ lên cà phê phin đậm đặc chuẩn vị Hà Nội.", "Sáng / Chiều", "40k – 65k", ("cà phê trứng", "cafe", "coffee")),
        ("hn_hotay", "🌅", "Ngắm hoàng hôn Hồ Tây & Ăn bánh tôm", "experience", "Hoàng hôn mặt hồ Hồ Tây đẹp bậc nhất miền Bắc, tiện nhâm nhi trà sen hoặc bánh tôm giòn.", "16:45 – 18:15", "50k – 120k", ("hồ tây", "hoàng hôn")),
    ],
    "đà nẵng": [
        ("dn_miquang", "🍜", "Mì Quảng ếch / gà bánh tráng nướng", "food", "Sợi mì dày dẻo, nước nhân đậm đà ăn cùng rau sống Trà Quế và bánh tráng mè giòn tan.", "Ăn sáng / Trưa", "45k – 70k", ("mì quảng", "mỳ quảng")),
        ("dn_banchaca", "🐟", "Bún chả cá Đà Nẵng", "food", "Nước dùng bí đỏ thơm ngọt tự nhiên, chả cá chiên & hấp dai thơm không tanh.", "Ăn sáng", "40k – 60k", ("bún chả cá", "chả cá")),
        ("dn_banhtrang", "🥬", "Bánh tráng cuốn thịt heo 2 đầu da", "food", "Thịt luộc mỏng có 2 đầu da giòn cuốn rau tươi chấm mắm nêm chuẩn vị miền Trung.", "Ăn trưa / Tối", "90k – 140k", ("bánh tráng", "thịt heo")),
        ("dn_haisan", "🦐", "Hải sản tươi ven biển Mỹ Khê", "food", "Chọn hải sản sống tại bể chế biến nóng ngay sát biển gió mát rượi.", "Bữa tối", "220k – 380k", ("hải sản", "mỹ khê", "seafood")),
        ("dn_caurong", "🐉", "Ngắm biển bình minh & Cầu Rồng tối cuối tuần", "experience", "Đón bình minh Mỹ Khê sáng sớm và xem Cầu Rồng phun lửa/nước lúc 21h tối T6–CN.", "Sáng sớm / 21:00 cuối tuần", "0đ", ("cầu rồng", "biển", "mỹ khê", "sơn trà")),
    ],
    "hội an": [
        ("ha_caolau", "🍜", "Cao Lầu Hội An chính gốc", "food", "Sợi mì vàng dai trộn nước tro tràm, thịt xá xíu thơm và tóp mỡ vuông giòn rụm.", "Ăn trưa", "45k – 65k", ("cao lầu",)),
        ("ha_banhmi", "🥖", "Bánh mì Phượng / Madam Khánh", "food", "Bánh mì vỏ giòn xốp kẹp hơn chục loại nhân sốt đặc biệt trứ danh phố cổ.", "Sáng / Xế chiều", "30k – 45k", ("bánh mì",)),
        ("ha_mot", "🌿", "Trà thảo mộc Mót Hội An", "drink", "Ly trà sả chanh hoa sen mát lành gắn cánh sen hồng sống ảo cực xinh giữa phố cổ.", "Trưa / Chiều nắng", "18k – 25k", ("mót", "trà")),
        ("ha_denlong", "🏮", "Dạo phố đèn lồng & thả hoa đăng sông Hoài", "experience", "Khi phố cổ lên đèn vàng rực đẹp y như đảo Animal Crossing phiên bản đời thực!", "18:30 – 21:00", "50k – 150k", ("sông hoài", "đèn lồng", "phố cổ")),
    ],
    "tokyo": [
        ("tk_matcha", "🍵", "Matcha hữu cơ đánh tay & Kem Matcha", "drink", "Trà xanh Uji đậm vị thanh chát nhẹ không bị ngọt gắt, cực kỳ hot trên mạng xã hội.", "Trà chiều", "110k – 160k", ("matcha",)),
        ("tk_ramen", "🍜", "Yuzu Shio Ramen thanh mát", "food", "Ramen nước dùng trong vắt thơm tinh dầu quýt Yuzu Nhật Bản, ăn trưa cực đã không ngán.", "Ăn trưa", "220k – 280k", ("ramen", "afuri")),
        ("tk_gyukatsu", "🥩", "Bò Gyukatsu tự áp chảo đá nóng", "food", "Thịt bò tẩm bột chiên giòn bên ngoài, tái hồng bên trong rồi tự nướng trên bếp đá mini tại bàn.", "Ăn tối", "260k – 380k", ("gyukatsu", "bò")),
        ("tk_omakase_cf", "☕", "Cà phê Omakase (Koffee Mameya)", "drink", "Trải nghiệm barista tư vấn hạt cà phê 1-1 như nghi thức trà đạo hiện đại.", "Sáng 10:00", "150k – 220k", ("mameya", "coffee", "omakase")),
        ("tk_sky", "🌆", "Hoàng hôn tầng 46 Shibuya Sky", "experience", "Góc thang cuốn kính huyền thoại ngắm toàn cảnh Tokyo chuyển sắc hoàng hôn và núi Phú Sĩ.", "16:30 – 18:15", "420k", ("shibuya sky", "hoàng hôn")),
    ],
    "bangkok": [
        ("bkk_mango", "🥭", "Xôi xoài (Mango Sticky Rice)", "food", "Xôi nếp dẻo rưới nước cốt dừa mặn béo ăn cùng xoài chín ngọt lịm.", "Tráng miệng", "60k – 100k", ("xoài", "mango")),
        ("bkk_tomyum", "🍜", "Pad Thai & Tom Yum Goong", "food", "Bộ đôi ẩm thực chua cay mặn ngọt chuẩn vị Thái Lan phải thử ngay ngày đầu.", "Trưa / Tối", "100k – 180k", ("pad thai", "tom yum", "thai")),
        ("bkk_tea", "🧋", "Trà sữa Thái ChaTraMue", "drink", "Trà đỏ/trà xanh Thái thơm nồng béo ngậy giải nhiệt giữa trưa Bangkok.", "Chiều", "40k – 60k", ("trà sữa", "tea", "cafe")),
        ("bkk_night", "🏮", "Ăn vặt chợ đêm Jodd Fairs / Banthat Thong", "experience", "Thiên đường sườn cay khổng lồ, bánh mì nướng bơ sữa và hải sản đêm.", "Tối 19:00+", "150k – 300k", ("chợ đêm", "night")),
    ],
    "seoul": [
        ("kr_bbq", "🍖", "Thịt nướng Samgyeopsal & Gà rán Hongdae", "food", "Thịt ba chỉ nướng xèo xèo cuốn lá vừng kim chi đúng chuẩn phim Hàn.", "Ăn tối", "250k – 400k", ("bbq", "nướng", "gà")),
        ("kr_market", "🍢", "Bánh kếp Bindaetteok & Tteokbokki chợ Gwangjang", "food", "Khu ẩm thực truyền thống cực đông vui được lên Netflix & TikTok dày đặc.", "Trưa / Xế", "100k – 180k", ("chợ", "market", "tteokbokki")),
        ("kr_cafe", "☕", "Cafe thẩm mỹ khu Seongsu / Yeonnam", "drink", "Thủ phủ quán cafe thiết kế siêu đẹp và bánh muối Salt Bread nóng hổi.", "Chiều", "110k – 170k", ("cafe", "coffee", "bakery")),
    ],
}

CITY_ALIASES: dict[str, str] = {
    "cheung chau": "trường châu",
    "trường châu": "trường châu",
    "truong chau": "trường châu",
    "da lat": "đà lạt",
    "đà lạt": "đà lạt",
    "dalat": "đà lạt",
    "sai gon": "sài gòn",
    "sài gòn": "sài gòn",
    "ho chi minh": "sài gòn",
    "ha noi": "hà nội",
    "hà nội": "hà nội",
    "hanoi": "hà nội",
    "da nang": "đà nẵng",
    "đà nẵng": "đà nẵng",
    "hoi an": "hội an",
    "hội an": "hội an",
    "tokyo": "tokyo",
    "bangkok": "bangkok",
    "seoul": "seoul",
}


def resolve_canonical_city(destination: str) -> str | None:
    low = destination.strip().lower()
    for alias, canon in CITY_ALIASES.items():
        if alias in low or low in alias:
            return canon
    return None


def get_city_must_try_preview(destination: str) -> list[dict[str, str]]:
    """Fast lookup used by the planner modal to show instant 'Đi X phải ăn Y' chips."""
    canon = resolve_canonical_city(destination)
    if not canon or canon not in CITY_MUST_TRY:
        return []
    return [
        {
            "item_id": row[0],
            "emoji": row[1],
            "name": row[2],
            "kind": row[3],
            "why_famous": row[4],
            "best_time": row[5],
            "price_hint": row[6],
        }
        for row in CITY_MUST_TRY[canon]
    ]


CITY_SOUVENIRS: dict[str, list[tuple[str, str, str, str, str, str, str]]] = {
    "đà lạt": [
        ("dl_s_hong", "🍊", "Hồng treo gió công nghệ Nhật", "food_gift", "L'angfarm / Vườn hồng Cầu Đất / Tiệm đặc sản uy tín P.1", "160k – 280k / 500g", "Chọn loại hút chân không có hạn rõ ràng, để ngăn mát về làm quà siêu sang."),
        ("dl_s_cafe", "☕", "Cà phê Arabica Cầu Đất & Trà Atiso túi lọc", "food_gift", "La Viet Coffee / L'angfarm Store gần Chợ Đà Lạt", "120k – 260k / hộp", "Nhẹ, gọn, không lo hư hỏng — tặng đồng nghiệp hay gia đình đều mê."),
        ("dl_s_dau", "🍓", "Dâu tây tươi giống Nhật & Mứt dâu tằm", "food_gift", "Mua trực tiếp tại vườn hoặc tiệm uy tín sáng ngày về", "150k – 300k / kg", "Nhờ đóng thùng carton đục lỗ xách tay lên máy bay, mua sát giờ về để dâu tươi nhất."),
        ("dl_s_len", "🧣", "Đồ len móc tay, móc khóa cúc họa mi & postcard gỗ", "craft", "Tổ hợp Still Cafe / Phố Hòa Bình / Chợ đêm Đà Lạt", "45k – 180k", "Nhỏ xinh siêu nhẹ, rất hợp tặng bạn thân giữ kỷ niệm."),
    ],
    "trường châu": [
        ("cc_s_charm", "🥟", "Móc khoá & Gối bông Bánh bao Bình An (Ping On)", "craft", "Cửa hàng lưu niệm phố Pak She & San Hing Street", "60k – 180k", "Biểu tượng may mắn độc quyền của đảo Trường Châu — ai nhìn cũng nhận ra ngay!"),
        ("cc_s_seafood", "🦑", "Khô mực xé tẩm vị & Hải sản khô bến cảng", "food_gift", "Dãy tiệm đặc sản khô ven đường San Hing Praya", "120k – 260k / gói", "Nhờ tiệm bọc túi zip kín mùi trước khi bỏ vào vali ký gửi."),
        ("cc_s_almond", "🍪", "Bánh hạnh nhân & Bánh quy bơ thủ công Hồng Kông", "food_gift", "Kwok Kam Kee / Tiệm bánh truyền thống phố cổ", "95k – 220k / hộp", "Xếp hộp thiếc gọn giữa quần áo mềm để bánh không bị vụn."),
        ("cc_s_post", "💌", "Nam châm tủ lạnh & Bưu thiếp vẽ tay đảo biển", "lifestyle", "Các tiệm indie nhỏ quanh hẻm Valor Coffee & Tung Wan", "40k – 110k", "Mỏng nhẹ cực dễ mang về làm bộ sưu tập du lịch."),
    ],
    "sài gòn": [
        ("sg_s_cf", "☕", "Cà phê rang mộc & Phin pha cà phê khắc tên", "food_gift", "Okkio / Bosgaurus / Đường Sách Nguyễn Văn Bình", "140k – 320k", "Quà đặc trưng Sài Gòn siêu thiết thực, đóng gói hộp giấy sẵn rất lịch sự."),
        ("sg_s_book", "🎨", "Túi tote, sổ tay & postcard minh họa Sài Gòn", "lifestyle", "Đường Sách Nguyễn Văn Bình / The Craft House Q.1", "80k – 250k", "Thiết kế hiện đại cực xinh, gọn nhẹ bỏ ba lô dễ dàng."),
        ("sg_s_snack", "🥜", "Bánh pía Sóc Trăng / Kẹo dừa / Cơm cháy chà bông", "food_gift", "Chợ Bến Thành / Cửa hàng đặc sản Q.1–Q.3", "70k – 180k / hộp", "Hạn dùng lâu, dễ chia làm quà ăn vặt văn phòng."),
    ],
    "hà nội": [
        ("hn_s_com", "🌾", "Bánh cốm Hàng Than & Cốm tươi làng Vòng", "food_gift", "Bánh cốm Nguyên Ninh 11 Hàng Than (lưu ý đúng địa chỉ gốc)", "80k – 150k / hộp", "Bánh cốm tươi hạn ngắn (~3–4 ngày), nên mua vào buổi sáng ngày về."),
        ("hn_s_omai", "🍑", "Ô mai sấu bao tử, mơ gừng mặn ngọt", "food_gift", "Ô mai Hồng Lam / Phố Hàng Đường, Hoàn Kiếm", "90k – 190k / hộp", "Hộp nhựa đậy kín cực gọn, mua nhiều vị để cả nhà ăn thử."),
        ("hn_s_tra", "🪷", "Trà ướp bông sen Tây Hồ & Gốm Bát Tràng mini", "craft", "Phố cổ Hoàn Kiếm / Tiệm trà quanh Hồ Tây", "150k – 350k", "Gói chống sốc kỹ nếu mua tách gốm nhỏ."),
    ],
    "đà nẵng": [
        ("dn_s_muc", "🦑", "Mực rim me & Cá bò khô tẩm gia vị", "food_gift", "Chợ Hàn / Chợ Cồn / Đặc sản Miền Trung uy tín", "95k – 220k / hũ", "Chọn hũ đóng màng seal kỹ để hành lý không ám mùi hải sản."),
        ("dn_s_chabo", "🥩", "Chả bò Đà Nẵng chính gốc", "food_gift", "Chả bò Bà Hường / Cô Lễ (nhờ đóng thùng xốp nhỏ)", "280k – 360k / kg", "Mua sát giờ ra sân bay, nhờ đóng đá gel mang ký gửi giữ tươi ngon."),
        ("dn_s_me", "🍘", "Bánh khô mè Bà Liễu", "food_gift", "Siêu thị đặc sản Đà Nẵng / Chợ Hàn", "45k – 90k / gói", "Nhẹ, giòn thơm ăn cùng trà nóng, cực hợp tặng người lớn tuổi."),
    ],
    "hội an": [
        ("ha_s_lantern", "🏮", "Đèn lồng lụa Hội An gấp gọn", "craft", "Các xưởng làm đèn lồng phố cổ (Nguyễn Thái Học / Trần Phú)", "80k – 220k / chiếc", "Đèn lồng Hội An gập phẳng lại như chiếc ô được nên nhét vali rất dễ!"),
        ("ha_s_cake", "🥮", "Bánh đậu xanh nướng nhân thịt/chay Hội An", "food_gift", "Tiệm bánh Bà Trinh / Chợ Hội An", "50k – 95k / hộp", "Ngon thơm bùi, gọn nhẹ mang lên máy bay thoải mái."),
        ("ha_s_leather", "👜", "Ví da / Móc khóa khắc tên thủ công", "craft", "Các tiệm đồ da thủ công dọc phố cổ Hội An", "120k – 350k", "Có thể đặt khắc tên lấy ngay trong ngày cực ý nghĩa."),
    ],
    "tokyo": [
        ("tk_s_banana", "🍌", "Bánh Tokyo Banana / KitKat Nhật vị độc quyền", "food_gift", "Ga Shibuya / Don Quijote / Sân bay Haneda & Narita", "180k – 320k / hộp", "Mua ở cửa hàng miễn thuế sân bay cho đỡ nặng tay khi đi chơi."),
        ("tk_s_matcha", "🍵", "Bột Matcha Uji hộp thiếc & Bánh quy trà xanh", "food_gift", "The Matcha Tokyo / Itohkyuemon / Tầng hầm Depachika Shibuya", "220k – 450k", "Hộp thiếc nhỏ gọn giữ trọn hương trà xanh Nhật."),
        ("tk_s_gacha", "🧸", "Gacha, Stationery Nhật & Móc khoá Pokémon/Sanrio", "lifestyle", "Pokémon Center Shibuya / Loft / Cat Street", "80k – 350k", "Thiên đường quà cute chuẩn phong cách Pokopia, nhớ mang theo passport để hoàn thuế >5.500¥!"),
        ("tk_s_omamori", "⛩️", "Bùa bình an Omamori & Đũa gỗ sơn mài", "craft", "Đền Meiji Jingu / Khu lưu niệm Asakusa", "120k – 280k", "Nhỏ xinh, tinh tế và giàu ý nghĩa may mắn."),
    ],
    "bangkok": [
        ("bkk_s_inhaler", "🌿", "Ống hít thảo mộc Hong Thai (hũ xanh lá)", "lifestyle", "7-Eleven / Big C / Hiệu thuốc Bangkok", "25k – 40k / hũ", "Món quà quốc dân từ Thái — mua hẳn lốc 6–12 hũ tặng ai cũng thích!"),
        ("bkk_s_mango", "🥭", "Xoài sấy dẻo, Rong biển Tao Kae Noi & Trà sữa gói ChaTraMue", "food_gift", "Siêu thị Big C Ratchadamri / Gourmet Market", "60k – 160k", "Gói nhẹ, giá siêu rẻ, mua 1 lượt tại Big C rất tiết kiệm thời gian."),
        ("bkk_s_bag", "👜", "Túi vải / Đồ thủ công & Xà phòng hình trái cây", "craft", "Chợ cuối tuần Chatuchak / Chợ đêm Jodd Fairs", "70k – 220k", "Gấp phẳng gọn trong vali, nhiều mẫu cực dễ thương."),
    ],
    "seoul": [
        ("kr_s_hbaf", "🥜", "Hạnh nhân HBAF (mật ong bơ, wasabi, tteokbokki)", "food_gift", "HBAF Almond Store Myeongdong / Lotte Mart", "90k – 180k / gói", "Có gói mix mini siêu tiện chia quà cho bạn bè."),
        ("kr_s_beauty", "🧴", "Mặt nạ giấy & Son dưỡng Olive Young", "lifestyle", "Olive Young Myeongdong / Hongdae / Seongsu", "50k – 300k", "Nhớ xuất trình passport để giảm thuế trực tiếp tại quầy (Tax Refund)."),
        ("kr_s_cute", "🎀", "Văn phòng phẩm cute, Sticker & Móc khóa Kakao/Line", "craft", "Object Seongsu / Kakao Friends Hongdae", "80k – 260k", "Đậm chất dễ thương Hàn Quốc, cực hợp tặng bạn thân."),
    ],
}


def build_souvenir_guide(center: GeoCenter) -> list[SouvenirItem]:
    """Build curated authentic souvenirs & packing tips for the destination (pure code, zero LLM!)."""
    canon = resolve_canonical_city(center.destination)
    if canon and canon in CITY_SOUVENIRS:
        return [
            SouvenirItem(
                item_id=row[0],
                emoji=row[1],
                name=row[2],
                category=row[3],  # type: ignore[arg-type]
                where_to_buy=row[4],
                price_range_vnd=row[5],
                packing_tip=row[6],
                maps_url=_maps_url(f"{row[2]} {center.destination}"),
            )
            for row in CITY_SOUVENIRS[canon]
        ]

    # Clean universal fallback for any destination on Earth
    dest = center.destination
    return [
        SouvenirItem(
            item_id="gen_s_food",
            emoji="🍪",
            name=f"Đặc sản khô / Bánh kẹo địa phương {dest}",
            category="food_gift",
            where_to_buy=f"Chợ trung tâm hoặc cửa hàng đặc sản đánh giá cao tại {dest}",
            price_range_vnd="80k – 220k / hộp",
            packing_tip="Ưu tiên đồ đóng gói hút chân không, còn hạn xa để dễ mang về làm quà.",
            maps_url=_maps_url(f"đặc sản làm quà {dest}"),
        ),
        SouvenirItem(
            item_id="gen_s_craft",
            emoji="🧲",
            name=f"Nam châm tủ lạnh, Postcard & Móc khóa {dest}",
            category="craft",
            where_to_buy=f"Các tiệm lưu niệm / phố đi bộ trung tâm {dest}",
            price_range_vnd="35k – 120k",
            packing_tip="Gọn nhẹ, giữ kỷ niệm lâu và dễ tìm ngay cạnh điểm tham quan chính.",
            maps_url=_maps_url(f"souvenir shop {dest}"),
        ),
        SouvenirItem(
            item_id="gen_s_drink",
            emoji="☕",
            name=f"Trà / Cà phê / Gia vị đặc trưng vùng {dest}",
            category="lifestyle",
            where_to_buy=f"Tiệm rang xay / cửa hàng nông sản sạch tại {dest}",
            price_range_vnd="100k – 250k",
            packing_tip="Đóng hộp chắc chắn, dễ tặng cả người thân lẫn đồng nghiệp.",
            maps_url=_maps_url(f"local specialty coffee tea shop {dest}"),
        ),
    ]


def build_must_try_checklist(
    center: GeoCenter,
    days: list[DayPlan],
    social_signals: list[SocialSignal] | None = None,
) -> list[MustTryItem]:
    """Assemble 'Đi X nhất định phải thử Y' list and auto-link items to matching itinerary slots!"""
    all_slots = [s for d in days for s in d.slots]
    canon = resolve_canonical_city(center.destination)
    items: list[MustTryItem] = []

    if canon and canon in CITY_MUST_TRY:
        for item_id, emoji, name, kind, why, best_time, price, keywords in CITY_MUST_TRY[canon]:
            matched_slot_id: str | None = None
            matched_place_name = ""
            for slot in all_slots:
                haystack = f"{slot.primary.name} {' '.join(slot.primary.signature_items)} {' '.join(slot.primary.vibe_tags)} {slot.label}".lower()
                if any(kw in haystack for kw in keywords):
                    matched_slot_id = slot.slot_id
                    matched_place_name = slot.primary.name
                    break
            items.append(
                MustTryItem(
                    item_id=item_id,
                    emoji=emoji,
                    name=name,
                    kind=kind,  # type: ignore[arg-type]
                    why_famous=why,
                    best_time=best_time,
                    price_hint=price,
                    matched_slot_id=matched_slot_id,
                    matched_place_name=matched_place_name,
                    maps_url=_maps_url(f"{name} {center.destination}"),
                    source="curated",
                )
            )
        return items

    # For ANY other city on Earth: extract must-try items cleanly from DuckDuckGo signals + planned slots (no LLM needed!)
    seen_titles: set[str] = set()
    for idx, sig in enumerate((social_signals or [])[:4]):
        clean_title = re.sub(r"\s*[-|–].*$", "", sig.title).strip()
        if not clean_title or clean_title.lower() in seen_titles or len(clean_title) < 6:
            continue
        seen_titles.add(clean_title.lower())
        items.append(
            MustTryItem(
                item_id=f"ddg_mt_{idx}",
                emoji="🔥",
                name=clean_title[:68],
                kind="food",
                why_famous=sig.snippet[:160] if sig.snippet else f"Gợi ý đang được nhắc nhiều khi du lịch {center.destination} (nguồn DuckDuckGo/MXH).",
                best_time="Trong lịch trình",
                price_hint="Tuỳ quán",
                maps_url=sig.url or _maps_url(f"{clean_title} {center.destination}"),
                source="duckduckgo",
            )
        )

    # Supplement from the top verified venues in the planned itinerary
    cat_emoji = {
        "cloud_hunting": "☁️",
        "breakfast": "🥐",
        "coffee": "☕",
        "activity": "📸",
        "lunch": "🍜",
        "afternoon_cafe": "🍵",
        "sunset": "🌅",
        "dinner": "🍲",
        "nightlife": "🏮",
    }
    for slot in all_slots[:6]:
        if len(items) >= 6:
            break
        key = slot.primary.name.lower()
        if key in seen_titles:
            continue
        seen_titles.add(key)
        items.append(
            MustTryItem(
                item_id=f"slot_mt_{slot.slot_id}",
                emoji=cat_emoji.get(slot.category, "✨"),
                name=slot.primary.signature_items[0] if slot.primary.signature_items else slot.primary.name,
                kind="drink" if slot.category in {"coffee", "afternoon_cafe"} else "experience" if slot.category in {"activity", "sunset", "cloud_hunting"} else "food",
                why_famous=f"Điểm nổi bật tại {slot.primary.name} ({slot.label.lower()}).",
                best_time=f"{slot.start_time} – {slot.end_time}",
                price_hint=slot.primary.estimated_cost_vnd,
                matched_slot_id=slot.slot_id,
                matched_place_name=slot.primary.name,
                maps_url=slot.primary.maps_url,
                source="duckduckgo",
            )
        )

    return items
