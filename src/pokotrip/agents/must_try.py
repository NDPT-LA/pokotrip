"""Must-Try Local Food & Experience checklist engine (curated + DuckDuckGo fallback, zero LLM required!)."""

from __future__ import annotations

import re
from urllib.parse import urlencode

from pokotrip.models import DayPlan, GeoCenter, MustTryItem, SocialSignal


def _maps_url(query: str) -> str:
    return f"https://www.google.com/maps/search/?{urlencode({'api': '1', 'query': query})}"


# Tuple format: (item_id, emoji, name, kind, why_famous, best_time, price_hint, match_keywords)
CITY_MUST_TRY: dict[str, list[tuple[str, str, str, str, str, str, str, tuple[str, ...]]]] = {
    "trường châu": [
        ("cc_malo", "🥭", "Bánh Mochi Xoài (Malo Trường Châu)", "food", "Đặc sản số 1 phải ăn khi đặt chân lên đảo Trường Châu — vỏ mochi dẻo mềm bọc nguyên miếng xoài tươi mọng lạnh!", "Ăn ngay khi xuống phà / Tráng miệng trưa", "~45k – 60k/cái", ("mochi", "malo", "xoài", "mango", "trường châu")),
        ("cc_fishball", "🍢", "Cá viên khổng lồ (Big Fishballs)", "food", "Xiên cá viên to bằng nắm tay dai giòn sần sật, chấm sốt cà ri cay nhẹ cực cuốn dọc phố ven cảng.", "Ăn vặt sáng / chiều", "~40k – 55k/xiên", ("cá viên", "fishball", "kam wing", "hải sản")),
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
