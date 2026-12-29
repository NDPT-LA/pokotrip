"""Personalized menu combo generator & practical stay/rental/budget guide builder."""

from __future__ import annotations

import math
from urllib.parse import urlencode

from pokotrip.models import (
    CostBreakdown,
    DayPlan,
    GeoCenter,
    MenuComboSuggestion,
    PlaceCandidate,
    RentalGuide,
    SlotCategory,
    StayOption,
    StayStyle,
    TripPracticalGuide,
    TripRequest,
)


def _fmt_k(vnd_k: int) -> str:
    if vnd_k >= 1000:
        tr = vnd_k / 1000.0
        if abs(tr - round(tr)) < 0.05:
            return f"{int(round(tr))}tr"
        return f"{tr:.1f}tr"
    return f"{vnd_k}k"


def _fmt_range(low_k: int, high_k: int) -> str:
    return f"{_fmt_k(low_k)} – {_fmt_k(high_k)}"


def _maps_search_url(query: str) -> str:
    return f"https://www.google.com/maps/search/?{urlencode({'api': '1', 'query': query})}"


def build_menu_combo(
    place: PlaceCandidate,
    group_size: int,
    category: SlotCategory,
    budget: str = "moderate",
) -> MenuComboSuggestion | None:
    """Create a practical order/combo recommendation tailored to group size and venue type."""
    if category in {"cloud_hunting", "activity", "sunset"}:
        return None

    sigs = place.signature_items or []
    name_low = f"{place.name} {' '.join(sigs)} {' '.join(place.vibe_tags)}".lower()
    is_jp = any(k in name_low for k in ("ramen", "sushi", "gyukatsu", "omakase", "tokyo", "matcha", "izakaya", "nhật", "yuzu"))
    is_western = any(k in name_low for k in ("steak", "pasta", "pizza", "bistro", "brunch", "pancake", "hotcake", "burger", "sourdough", "croissant"))
    is_hotpot_bbq = any(k in name_low for k in ("lẩu", "nướng", "bbq", "hotpot", "grill", "hải sản", "ốc"))
    is_noodle = any(k in name_low for k in ("phở", "bún", "mì", "hủ tiếu", "bánh canh", "ramen", "udon"))

    scale_mult = 0.85 if budget == "budget" else 1.25 if budget == "treat" else 1.0
    g = max(1, group_size)

    if category in {"coffee", "afternoon_cafe"}:
        drink1 = sigs[0] if sigs else "Cà phê signature / Cold Brew"
        drink2 = sigs[1] if len(sigs) > 1 else "Trà trái cây / Matcha Latte"
        pastry_count = max(1, math.ceil(g / 2))
        per_p = int(round(75 * scale_mult))
        total_low = int(round(per_p * g * 0.88))
        total_high = int(round(per_p * g * 1.2))
        items = [
            f"{math.ceil(g / 2)} ly {drink1}",
            f"{g // 2} ly {drink2}" if g >= 2 else "1 bánh ngọt ăn kèm (croissant/tiramisu)",
        ]
        if g >= 2:
            items.append(f"{pastry_count} phần bánh ngọt chia nhau chụp hình & nhâm nhi")
        return MenuComboSuggestion(
            title=f"Combo chill quán cho {g} người",
            items=items,
            estimated_total_vnd=_fmt_range(total_low, total_high),
            per_person_vnd=f"~{_fmt_k(per_p)}/người",
            note="Gọi khác vị để đổi ly chụp ảnh đẹp và thử được nhiều món signature nhất." if g >= 2 else "Ngồi góc cửa sổ/quầy bar vừa chill vừa chụp hình cực xinh.",
        )

    if category == "breakfast":
        main = sigs[0] if sigs else "Món ăn sáng signature của quán"
        side = sigs[1] if len(sigs) > 1 else "Trà nóng / Sữa đậu nành"
        per_p = int(round((110 if is_western else 60) * scale_mult))
        return MenuComboSuggestion(
            title=f"Gợi ý gọi bữa sáng ({g} người)",
            items=[
                f"{g} phần {main}",
                f"{g} ly {side}",
                "1 phần quẩy / topping gọi thêm chia chung" if g >= 2 else "Thêm trứng lòng đào / topping tuỳ thích",
            ],
            estimated_total_vnd=_fmt_range(int(per_p * g * 0.85), int(per_p * g * 1.15)),
            per_person_vnd=f"~{_fmt_k(per_p)}/người",
            note="Bữa sáng gọn ấm bụng, vừa đủ sức đi cafe và tham quan buổi sáng.",
        )

    if category == "nightlife":
        is_bar = any(k in name_low for k in ("bar", "cocktail", "roastery", "izakaya", "lounge", "pub", "highball"))
        per_p = int(round((170 if is_bar else 75) * scale_mult))
        main = sigs[0] if sigs else ("Signature Cocktail / Mocktail" if is_bar else "Món ăn vặt chợ đêm")
        side = sigs[1] if len(sigs) > 1 else ("Đồ nhắm nhẹ / Snack chia chung" if is_bar else "Sữa đậu nành nóng / Kem / Trà")
        return MenuComboSuggestion(
            title=f"Combo chill tối cho {g} người",
            items=[
                f"{g} phần {main}",
                f"{max(1, math.ceil(g / 2))} phần {side}",
            ],
            estimated_total_vnd=_fmt_range(int(per_p * g * 0.85), int(per_p * g * 1.2)),
            per_person_vnd=f"~{_fmt_k(per_p)}/người",
            note="Nhẹ nhàng nhâm nhi khép lại ngày dài, vừa vui vừa không bị quá no trước khi về nghỉ.",
        )

    if is_hotpot_bbq:
        pots = max(1, math.ceil(g / 3))
        per_p = int(round(195 * scale_mult))
        main = sigs[0] if sigs else "Nồi lẩu / Set nướng đặc biệt"
        side = sigs[1] if len(sigs) > 1 else "Thịt/hải sản nướng thêm & rau nấm"
        return MenuComboSuggestion(
            title=f"Combo lẩu/nướng chuẩn cho {g} người",
            items=[
                f"{pots} {main} ({'size vừa' if g <= 2 else 'size lớn'})",
                f"{max(1, g // 2)} phần {side}",
                f"Rau/măng/bún thêm + {g} đồ uống giải ngấy",
            ],
            estimated_total_vnd=_fmt_range(int(per_p * g * 0.88), int(per_p * g * 1.22)),
            per_person_vnd=f"~{_fmt_k(per_p)}/người",
            note="Đi nhóm từ 2–4 người gọi 1 nồi chính + 1 món nướng/gỏi ăn kèm là cân đối nhất, không bị ngán.",
        )

    if is_jp:
        per_p = int(round(240 * scale_mult))
        main = sigs[0] if sigs else "Ramen / Set cơm Nhật signature"
        side = sigs[1] if len(sigs) > 1 else "Gyoza / Salad rong biển"
        return MenuComboSuggestion(
            title=f"Gợi ý gọi món Nhật ({g} người)",
            items=[
                f"{g} phần chính ({main})",
                f"{max(1, math.ceil(g / 2))} đĩa {side} ăn chung",
                f"{g} trà xanh lạnh hoặc Highball",
            ],
            estimated_total_vnd=_fmt_range(int(per_p * g * 0.85), int(per_p * g * 1.2)),
            per_person_vnd=f"~{_fmt_k(per_p)}/người",
            note="Chọn mỗi người 1 vị nước dùng/sốt khác nhau để thử chéo cho đã.",
        )

    if is_western:
        per_p = int(round(260 * scale_mult))
        main = sigs[0] if sigs else "Pasta / Steak / Brunch signature"
        side = sigs[1] if len(sigs) > 1 else "Salad / Khoai tây nghiền bơ tỏi"
        return MenuComboSuggestion(
            title=f"Set món Âu chuẩn gu ({g} người)",
            items=[
                f"{max(1, math.ceil(g / 2))} món khai vị chia chung ({side})",
                f"{g} món chính ({main})",
                f"{g} đồ uống / mocktail",
            ],
            estimated_total_vnd=_fmt_range(int(per_p * g * 0.88), int(per_p * g * 1.25)),
            per_person_vnd=f"~{_fmt_k(per_p)}/người",
            note="Gọi 1 pasta + 1 steak/brunch rồi share giữa bàn sẽ thử được nhiều vị mà rất vừa bụng." if g >= 2 else "Gọi 1 món chính + 1 ly đồ uống là vừa đẹp.",
        )

    if is_noodle:
        per_p = int(round(75 * scale_mult))
        main = sigs[0] if sigs else "Tô đặc biệt đầy đủ"
        return MenuComboSuggestion(
            title=f"Gợi ý gọi món nước ({g} người)",
            items=[
                f"{g} tô {main}",
                f"{max(1, g // 2)} đĩa nem/chả giò hoặc quẩy ăn kèm",
                f"{g} trà đá / trà tắc",
            ],
            estimated_total_vnd=_fmt_range(int(per_p * g * 0.85), int(per_p * g * 1.15)),
            per_person_vnd=f"~{_fmt_k(per_p)}/người",
            note="Ăn nóng tại chỗ nước dùng đậm đà nhất, gọi thêm ít rau trụng/ớt chưng rất cuốn.",
        )

    # Local Vietnamese lunch/dinner default
    per_p = int(round((145 if category == "dinner" else 110 if category == "lunch" else 90) * scale_mult))
    main = sigs[0] if sigs else "Món đặc sản best-seller của quán"
    side = sigs[1] if len(sigs) > 1 else "Món gỏi/rau xào ăn kèm"
    items = (
        [
            f"{max(1, math.ceil(g / 2))} phần {main}",
            f"{max(1, g // 2)} phần {side}",
            f"Cơm/bánh tráng cuốn + {g} nước mát địa phương",
        ]
        if g >= 2
        else [f"1 phần {main}", f"1 phần nhỏ {side} hoặc nước mát"]
    )
    return MenuComboSuggestion(
        title=f"Combo ăn ngon cho {g} người",
        items=items,
        estimated_total_vnd=_fmt_range(int(per_p * g * 0.85), int(per_p * g * 1.2)),
        per_person_vnd=f"~{_fmt_k(per_p)}/người",
        note=f"Khẩu phần vừa vặn cho nhóm {g} người, đảm bảo no ngon mà vẫn còn bụng đi chặng tiếp theo.",
    )


CITY_STAY_PRESETS: dict[str, dict[str, object]] = {
    "đà lạt": {
        "best_area": "Ưu tiên ở **Phường 1, Phường 2 hoặc đầu Phường 10 (quanh Hồ Xuân Hương / Yersin)** — nằm đúng trục giữa tuyến Bắc → Nam nên sáng đi Túi Mơ To, chiều xuống Đồi Thông đều cực gần, không phải chạy ngược dốc.",
        "stays": [
            ("LengKeng / Cú Trên Cây Homestay", "Phường 3 – view đồi thông chill", "homestay", "550k – 850k/đêm", 4.7, "Nhà gỗ ấm áp chuẩn vibe Pokopia, săn mây sáng ngay ban công."),
            ("Ana Mandara / Dalat Wonder Resort", "Khu biệt thự cổ / Hồ Tuyền Lâm", "resort", "1.8tr – 2.9tr/đêm", 4.7, "Yên tĩnh giữa rừng thông, rất hợp cặp đôi hoặc nhóm muốn nghỉ dưỡng xịn."),
            ("Colline / MerPerle Dalat Hotel", "Phường 1 – sát Chợ Đêm & Hồ", "hotel", "1.1tr – 1.7tr/đêm", 4.6, "Ngay trung tâm đi bộ ra chợ đêm, có bãi đậu xe rộng và ăn sáng buffet."),
            ("The Circle / Sleep Box Dalat", "Phường 2 – trung tâm gọn nhẹ", "budget", "280k – 450k/đêm", 4.5, "Sạch đẹp, dễ thương, tối ưu chi phí cho nhóm trẻ đi chơi cả ngày."),
        ],
        "scooter_day": (130, 160),
        "car_day": (750, 950),
        "rental_tips": [
            "Đà Lạt nhiều dốc cao: chọn xe tay ga 125cc (AirBlade/NVX) hoặc xe số khoẻ nếu đi 2 người.",
            "Nhận xe ngay tại homestay hoặc bến xe (thường miễn phí giao nhận trong P.1–P.3).",
            "Mang theo áo khoác gió + áo mưa bộ mỏng vì chiều Đà Lạt hay có mưa bất chợt.",
        ],
    },
    "sài gòn": {
        "best_area": "Nên chọn **Quận 1 (phường Bến Nghé / Đa Kao) hoặc Quận 3 (gần Pasteur – Võ Văn Tần)** — đi bộ tới hầu hết các quán cafe chung cư, Bến Bạch Đằng và Phố Nhật chỉ 5–10 phút.",
        "stays": [
            ("The Myst Đồng Khởi / Silverland Ben Thanh", "Bến Nghé, Quận 1", "hotel", "1.4tr – 2.4tr/đêm", 4.6, "Vị trí kim cương ngay trục đi bộ, có hồ bơi tầng thượng cực chill."),
            ("Cozy Studio / Maison de Camille Boutique", "Quận 1 / Bình Thạnh sát cầu", "homestay", "650k – 1.0tr/đêm", 4.6, "Phòng thiết kế gỗ pastel xinh xắn, gần các quán cafe hot."),
            ("Park Hyatt / Mia Saigon Luxury", "Quận 1 / Thảo Điền ven sông", "resort", "3.2tr – 5.5tr/đêm", 4.8, "Không gian xanh tách biệt giữa lòng thành phố, có tàu riêng ra Bến Bạch Đằng."),
            ("CityHouse / M Village Living", "Quận 3 – hẻm cây xanh yên tĩnh", "budget", "550k – 800k/đêm", 4.6, "Sạch sẽ, tối giản, xung quanh ngập tràn quán ăn sáng và cafe specialty."),
        ],
        "scooter_day": (130, 170),
        "car_day": (800, 1100),
        "rental_tips": [
            "Đi cụm Quận 1–Quận 3 nên kết hợp đi bộ + GrabBike/GrabCar để đỡ tốn công tìm bãi gửi xe.",
            "Nếu thuê xe máy tự chạy, nhớ hỏi trước phí gửi xe ở chung cư cafe cũ (thường 5k–10k/lượt).",
            "Tránh khung giờ cao điểm 17h30–18h45 ở các nút giao trung tâm bằng cách ngồi cafe ngắm hoàng hôn.",
        ],
    },
    "đà nẵng": {
        "best_area": "Ở khu **Mỹ Khê / An Thượng (Sơn Trà – Ngũ Hành Sơn)** nếu thích biển & cafe chill, hoặc **gần Cầu Rồng / Hải Châu** nếu muốn ăn sập đặc sản địa phương và chạy tuyến thẳng ra bán đảo Sơn Trà.",
        "stays": [
            ("Fivitel / Sala Danang Beach Hotel", "Bãi biển Mỹ Khê", "hotel", "900k – 1.5tr/đêm", 4.7, "Cách biển vài bước chân, bể bơi vô cực nhìn thẳng ra bán đảo Sơn Trà."),
            ("An Thượng Cozy Boutique / Minh House", "Khu phố Tây An Thượng", "homestay", "550k – 850k/đêm", 4.7, "Gần loạt quán brunch, cafe sống ảo và hải sản tươi ngon."),
            ("Fusion Suites / Furama Resort", "Đường Võ Nguyên Giáp ven biển", "resort", "2.4tr – 4.2tr/đêm", 4.7, "Nghỉ dưỡng ven biển cực êm, phù hợp cặp đôi & gia đình."),
            ("Rom Casa / Memory Hostel", "Hải Châu – ven sông Hàn", "budget", "300k – 500k/đêm", 4.6, "Thiết kế cá tính, ngắm Cầu Rồng cực gần mà giá cực mềm."),
        ],
        "scooter_day": (120, 150),
        "car_day": (700, 950),
        "rental_tips": [
            "Đà Nẵng đường rộng cực dễ chạy xe máy (~120k–150k/ngày, giao tận sân bay/khách sạn).",
            "Lưu ý lên bán đảo Sơn Trà: nên đi xe số hoặc thuê xe điện/taxi vì nhiều đoạn cấm xe tay ga.",
            "Nếu đi nhóm 4+ người kết hợp Hội An, thuê xe 4–7 chỗ có tài xế (~600k/chiều khứ hồi) cực khỏe.",
        ],
    },
    "hà nội": {
        "best_area": "Ưu tiên **Phố Cổ (Hoàn Kiếm) hoặc ven Hồ Tây (Quảng An – Trúc Bạch)** — dễ ghép tuyến ăn sáng phở/bún chả, cà phê phố cổ rồi xuôi ra ngắm hoàng hôn Hồ Tây.",
        "stays": [
            ("La Siesta Classic / Acoustic Hotel", "Phố Cổ, Hoàn Kiếm", "hotel", "1.1tr – 1.8tr/đêm", 4.8, "Đánh giá top Google Maps, bước ra cửa là phố ẩm thực & cafe trứng."),
            ("Veque Villa / Nhà Của Nắng Homestay", "Hồ Tây / Ba Đình", "homestay", "600k – 950k/đêm", 4.6, "Ban công nhiều cây xanh, yên tĩnh và gần loạt tiệm cafe view hồ."),
            ("InterContinental Hanoi Westlake", "Hồ Tây", "resort", "2.9tr – 4.5tr/đêm", 4.7, "Phòng nổi trên mặt nước Hồ Tây ngắm hoàng hôn cực phẩm."),
            ("Little Charm / Old Quarter View", "Hoàn Kiếm", "budget", "320k – 550k/đêm", 4.6, "Gọn sạch, đi bộ quanh bờ Hồ Hoàn Kiếm chỉ 5 phút."),
        ],
        "scooter_day": (130, 160),
        "car_day": (800, 1050),
        "rental_tips": [
            "Khu Phố Cổ nhiều đường một chiều & phố đi bộ cuối tuần: đi bộ + XanhSM/Grab cực tiện.",
            "Nếu chạy ra Hồ Tây ngắm hoàng hôn, thuê xe máy tầm 130k–150k/ngày rất chủ động.",
        ],
    },
    "trường châu": {
        "best_area": "Ở ngay khu **Bến phà Trường Châu (San Hing Praya) hoặc ven bãi biển Tung Wan** — đảo không có ô tô nên ở gần bến phà đi bộ 3–5 phút tới toàn bộ phố ăn vặt Malo, cá viên khổng lồ và bãi biển cực tiện!",
        "stays": [
            ("Warwick Hotel Cheung Chau", "Bãi biển Tung Wan – sát biển", "hotel", "2.1tr – 3.4tr/đêm", 4.3, "Khách sạn duy nhất có hồ bơi hướng thẳng ra biển Tung Wan, ngắm bình minh cực đẹp."),
            ("B&B Cheung Chau / Lychee Sunset Hotel", "Gần bến phà San Hing Praya", "homestay", "1.4tr – 2.2tr/đêm", 4.5, "Phòng gỗ sáng xinh phong cách đảo biển, bước ra cửa là hàng Mochi xoài Malo."),
            ("Saiyuen Camping & Adventure Park", "Đồi phía Nam đảo Trường Châu", "resort", "2.6tr – 4.0tr/đêm", 4.6, "Glamping lều tròn cực chill kiểu Animal Crossing, thích hợp nhóm bạn."),
            ("Holiday Flat ven bãi Tung Wan", "Khu bãi biển Đông", "budget", "950k – 1.4tr/đêm", 4.4, "Căn hộ nghỉ dưỡng địa phương cho thuê ngay bến phà, giá mềm."),
        ],
        "scooter_day": (90, 140),
        "car_day": (150, 220),
        "rental_tips": [
            "Đảo Trường Châu hoàn toàn KHÔNG có ô tô & xe máy: đi bộ + thuê xe đạp (~90k–130k/buổi) là trải nghiệm đúng chất nhất!",
            "Bắt phà cao tốc từ Central Pier 5 (Hồng Kông) mất khoảng 35 phút (~95k/lượt), quẹt thẻ Octopus cực nhanh.",
            "Chuẩn bị một ít tiền mặt HKD lẻ vì các tiệm Mochi xoài Malo, cá viên khổng lồ & bánh bao Bình An thường ưu tiên tiền mặt/Octopus.",
        ],
    },
    "tokyo": {
        "best_area": "Ở quanh **Shibuya, Shinjuku hoặc Ebisu/Meguro** gần tuyến tàu Yamanote — nối thẳng Omotesando → Shibuya → Nakameguro chỉ trong 1–2 trạm tàu.",
        "stays": [
            ("Sequence Miyashita Park / Shibuya Stream", "Ngay trung tâm Shibuya", "hotel", "3.2tr – 4.8tr/đêm", 4.6, "Ngay cạnh Miyashita Park và ga Shibuya, đi bộ thẳng ra hầu hết các điểm trong lịch."),
            ("Mustard Hotel Shimokitazawa", "Shimokitazawa – khu indie cute", "homestay", "2.1tr – 3.2tr/đêm", 4.6, "Khu phố vintage siêu dễ thương, chỉ cách Shibuya 7 phút tàu."),
            ("Trunk Hotel Yoyogi Park", "Tomigaya – sát công viên Yoyogi", "resort", "5.5tr – 8.0tr/đêm", 4.7, "Boutique resort siêu thẩm mỹ chuẩn gu Nhật hiện đại."),
            ("The Millennials Shibuya", "Shibuya trung tâm", "budget", "1.2tr – 1.8tr/đêm", 4.6, "Smart pod cao cấp, sạch tinh tươm và vị trí cực đỉnh."),
        ],
        "scooter_day": (180, 260),
        "car_day": (1400, 2000),
        "rental_tips": [
            "Ở Tokyo đi tàu điện (thẻ Suica / Pasmo trên Apple Wallet) + đi bộ là nhanh và rẻ nhất (~150k–220k/người/ngày).",
            "Mua Tokyo Subway 24h/48h Ticket (~140k–210k) nếu di chuyển hơn 4 chặng tàu/ngày.",
            "Mang giày thể thao thật êm vì trung bình sẽ đi bộ 10.000–14.000 bước/ngày!",
        ],
    },
}


def build_practical_guide(
    request: TripRequest,
    center: GeoCenter,
    days: list[DayPlan],
    osm_stays: list[StayOption] | None = None,
) -> TripPracticalGuide:
    """Build accommodation picks, vehicle rental pricing, and per-person budget breakdown."""
    g = max(1, request.group_size)
    nights = max(0, request.days - 1) if request.days == 1 else request.days - 1
    # Even for 1-day trips, show 1-night reference for hotel/homestay price clarity,
    # while clearly calculating 0 nights if it's a day trip (or 1 night if stay_style selected for multi-day)
    stay_nights = max(1, request.days - 1)

    low_dest = center.destination.lower()
    preset = None
    for key, val in CITY_STAY_PRESETS.items():
        if key in low_dest or low_dest in key:
            preset = val
            break

    # 1. Stay options
    stay_options: list[StayOption] = []
    if preset:
        best_area = str(preset["best_area"])
        raw_stays = list(preset["stays"])  # type: ignore[arg-type]
        # Prioritize user's preferred stay_style first!
        if request.stay_style not in {"any", "none"}:
            raw_stays.sort(key=lambda x: 0 if x[2] == request.stay_style else 1)
        for name, area, style, price, rating, why in raw_stays[:3]:
            room_fit = (
                f" Phù hợp cho {g} người ({math.ceil(g / 2)} phòng đôi)."
                if g > 2
                else f" Rất vừa vặn cho {g} người."
            )
            stay_options.append(
                StayOption(
                    name=name,
                    area=area,
                    style=style,
                    price_per_night_vnd=price,
                    why_fit=why + room_fit,
                    rating=rating,
                    maps_url=_maps_search_url(f"{name} {center.destination}"),
                )
            )
    else:
        best_area = (
            f"Ưu tiên chọn chỗ ở ngay **khu trung tâm {center.destination}** (gần điểm bắt đầu hoặc giữa tuyến đường Ngày 1) "
            "để sáng xuất phát thuận chiều và tối về nghỉ không tốn thời gian."
        )
        # Use real OSM stays if Bento found any, else clean city-level estimates
        price_by_style: dict[StayStyle, str] = {
            "any": "550k – 1.2tr/đêm",
            "none": "0đ (đã có phòng / về trong ngày)",
            "budget": "320k – 550k/đêm",
            "homestay": "550k – 900k/đêm",
            "hotel": "950k – 1.6tr/đêm",
            "resort": "2.0tr – 3.5tr/đêm",
        }
        if osm_stays:
            for st in osm_stays[:3]:
                st_copy = st.model_copy(deep=True)
                if not st_copy.price_per_night_vnd:
                    st_copy.price_per_night_vnd = price_by_style.get(request.stay_style, "600k – 1.1tr/đêm")
                stay_options.append(st_copy)
        if not stay_options:
            eff_style: StayStyle = "homestay" if request.stay_style in {"any", "none"} else request.stay_style
            stay_options = [
                StayOption(
                    name=f"Homestay / Boutique Trung Tâm {center.destination}",
                    area=f"Trung tâm {center.destination}",
                    style=eff_style,
                    price_per_night_vnd=price_by_style[eff_style],
                    why_fit=f"Gần trục ăn chơi chính, thuận tiện cho nhóm {g} người ({math.ceil(g / 2)} phòng).",
                    maps_url=_maps_search_url(f"{eff_style} tốt nhất {center.destination}"),
                ),
                StayOption(
                    name=f"Khách sạn 3–4★ gần cụm quán ăn {center.destination}",
                    area=f"Khu vực gần tuyến Ngày 1",
                    style="hotel",
                    price_per_night_vnd="950k – 1.5tr/đêm",
                    why_fit="Tiện nghi ổn định, dễ gọi xe và có lễ tân hỗ trợ thuê xe máy.",
                    maps_url=_maps_search_url(f"khách sạn trung tâm {center.destination}"),
                ),
            ]

    # 2. Rental & transport guide scaled to group_size & auto-resolved transport
    is_jp = center.country_code == "jp"
    is_island_walk = any(k in low_dest for k in ("trường châu", "cheung chau", "hội an", "hoi an"))
    eff_transport = request.transport
    if eff_transport == "auto":
        eff_transport = "transit" if is_jp else "walk" if is_island_walk else ("car" if g >= 5 else "scooter")

    scooter_low, scooter_high = preset["scooter_day"] if preset else (120, 155)  # type: ignore[misc]
    car_low, car_high = preset["car_day"] if preset else (750, 950)  # type: ignore[misc]
    tips = list(preset["rental_tips"]) if preset else [  # type: ignore[arg-type]
        "Kiểm tra phanh, đèn, lốp và chụp ảnh xe trước khi nhận xe thuê.",
        "Hỏi lễ tân chỗ ở để thuê xe giao tận cửa, thường không cần cọc tiền mặt lớn.",
    ]

    if eff_transport in {"walk", "transit"} or (is_jp and eff_transport != "car"):
        per_day_low = 140 if is_jp else 75 if eff_transport == "transit" else 50
        per_day_high = 220 if is_jp else 140 if eff_transport == "transit" else 120
        rental = RentalGuide(
            recommended_vehicle="Đi bộ kết hợp Tàu điện / Bus nội đô" if (is_jp or eff_transport == "transit") else f"Đi bộ / Xe đạp kết hợp Grab ngắn ({g} người)",
            price_per_day_vnd=_fmt_range(per_day_low * g, per_day_high * g) + "/ngày (cả nhóm)",
            fuel_or_transit_note="Lộ trình tuyến tính gọn giúp tiết kiệm tối đa tiền tàu/xe." if (is_jp or eff_transport == "transit") else "Các chặng cách nhau ngắn, đi bộ/xe đạp kết hợp bắt xe khi mỏi chân rất hợp lý.",
            per_person_per_day_vnd=_fmt_range(per_day_low, per_day_high) + "/người/ngày",
            tips=tips,
        )
        transport_pp_day_low, transport_pp_day_high = per_day_low, per_day_high
    elif eff_transport == "scooter":
        bikes = max(1, math.ceil(g / 2))
        fuel_k = 45 * bikes
        day_low = bikes * scooter_low + fuel_k
        day_high = bikes * scooter_high + fuel_k + 15 * bikes
        pp_low = int(round(day_low / g))
        pp_high = int(round(day_high / g))
        rental = RentalGuide(
            recommended_vehicle=f"Thuê {bikes} xe máy tay ga ({'1 xe đi 2' if g == 2 else f'cho nhóm {g} người'})",
            price_per_day_vnd=f"{_fmt_range(bikes * scooter_low, bikes * scooter_high)}/ngày ({bikes} xe)",
            fuel_or_transit_note=f"Cộng thêm xăng & gửi xe khoảng ~{_fmt_k(fuel_k)}/ngày → chia ra cực rẻ!",
            per_person_per_day_vnd=f"{_fmt_range(pp_low, pp_high)}/người/ngày",
            tips=tips,
        )
        transport_pp_day_low, transport_pp_day_high = pp_low, pp_high
    else:
        # Taxi / Grab or self-drive car
        seats = 7 if g >= 5 else 4
        cars = max(1, math.ceil(g / seats))
        veh_label = (
            f"Thuê {cars} xe ô tô tự lái ({seats} chỗ) cho nhóm {g} người"
            if eff_transport == "car"
            else (f"Grab 4 chỗ / Thuê {cars} xe cho {g} người" if g <= 4 else f"Thuê {cars} xe 7 chỗ / Grab chia nhóm {g} người")
        )
        mult = 1.25 if seats == 7 else 1.0
        day_low = int(round(car_low * mult * (0.7 if (g <= 2 and eff_transport == "taxi") else 1.0))) * cars
        day_high = int(round(car_high * mult * (0.9 if (g <= 2 and eff_transport == "taxi") else 1.0))) * cars
        pp_low = int(round(day_low / g))
        pp_high = int(round(day_high / g))
        rental = RentalGuide(
            recommended_vehicle=veh_label,
            price_per_day_vnd=f"{_fmt_range(day_low, day_high)}/ngày",
            fuel_or_transit_note="Mát mẻ không ngại nắng mưa, chia đầu người rất êm khi đi nhóm đông.",
            per_person_per_day_vnd=f"{_fmt_range(pp_low, pp_high)}/người/ngày",
            tips=tips,
        )
        transport_pp_day_low, transport_pp_day_high = pp_low, pp_high

    # 3. Cost breakdown per person & whole group
    room_per_night_map: dict[StayStyle, tuple[int, int]] = {
        "any": (650, 1150) if not is_jp else (2200, 3400),
        "none": (0, 0),
        "budget": (350, 550) if not is_jp else (1200, 1700),
        "homestay": (600, 900) if not is_jp else (2000, 3000),
        "hotel": (1100, 1700) if not is_jp else (3000, 4500),
        "resort": (2200, 3400) if not is_jp else (5000, 7200),
    }
    r_low, r_high = room_per_night_map.get(request.stay_style, room_per_night_map["any"])
    rooms_needed = max(1, math.ceil(g / 2))
    effective_nights = request.days - 1
    if request.stay_style == "none":
        stay_pp_low, stay_pp_high = 0, 0
        stay_label = "0đ (đã có phòng / không cần thuê)"
    elif effective_nights == 0:
        stay_pp_low, stay_pp_high = 0, 0
        stay_label = "0đ (đi về trong ngày)"
    else:
        stay_pp_low = int(round((r_low * rooms_needed * effective_nights) / g))
        stay_pp_high = int(round((r_high * rooms_needed * effective_nights) / g))
        stay_label = f"{_fmt_range(stay_pp_low, stay_pp_high)} ({effective_nights} đêm)"

    food_day_map = {
        "budget": (320, 480) if not is_jp else (950, 1300),
        "moderate": (480, 750) if not is_jp else (1300, 1850),
        "flexible": (450, 780) if not is_jp else (1250, 1900),
        "custom": (450, 780) if not is_jp else (1250, 1900),
        "treat": (780, 1200) if not is_jp else (1900, 2800),
    }
    f_low, f_high = food_day_map.get(request.budget, food_day_map["moderate"])
    food_pp_low = f_low * request.days
    food_pp_high = f_high * request.days

    trans_pp_low = transport_pp_day_low * request.days
    trans_pp_high = transport_pp_day_high * request.days

    ticket_pp_low = (120 if is_jp else 60) * request.days
    ticket_pp_high = (350 if is_jp else 160) * request.days

    tot_pp_low = stay_pp_low + trans_pp_low + food_pp_low + ticket_pp_low
    tot_pp_high = stay_pp_high + trans_pp_high + food_pp_high + ticket_pp_high

    total_pp_str = (
        f"{_fmt_range(tot_pp_low, tot_pp_high)} (mục tiêu: {request.custom_budget_vnd})"
        if request.budget == "custom" and request.custom_budget_vnd.strip()
        else _fmt_range(tot_pp_low, tot_pp_high)
    )

    cost = CostBreakdown(
        group_size=g,
        nights=effective_nights,
        stay_per_person_vnd=stay_label,
        transport_per_person_vnd=_fmt_range(trans_pp_low, trans_pp_high),
        food_cafe_per_person_vnd=_fmt_range(food_pp_low, food_pp_high),
        tickets_misc_per_person_vnd=_fmt_range(ticket_pp_low, ticket_pp_high),
        total_per_person_vnd=total_pp_str,
        total_group_vnd=_fmt_range(tot_pp_low * g, tot_pp_high * g),
    )

    return TripPracticalGuide(
        best_area_summary=best_area,
        stay_options=stay_options,
        rental_guide=rental,
        cost_breakdown=cost,
    )
