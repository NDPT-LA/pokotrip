import type { StartScheduleMode, TravelMode } from "./types";

export interface CityTimeOption {
  mode: StartScheduleMode;
  time: string;
  label: string;
}

export interface CityMustTryChip {
  emoji: string;
  label: string;
  keyword: string;
}

export interface CityPlannerPreset {
  displayName: string;
  defaultTransport: TravelMode;
  transportHint: string;
  timeOptions: CityTimeOption[];
  mustTryChips: CityMustTryChip[];
  notesPlaceholder: string;
}

const DEFAULT_PRESET: CityPlannerPreset = {
  displayName: "điểm đến này",
  defaultTransport: "scooter",
  transportHint: "Tự động tra cứu quán hot bằng DuckDuckGo + OpenStreetMap",
  timeOptions: [
    { mode: "sunrise", time: "05:30", label: "🌅 Sáng sớm (05:30)" },
    { mode: "standard", time: "07:30", label: "☀️ Chuẩn (07:30)" },
    { mode: "late_chill", time: "09:30", label: "😴 Dậy trễ (09:30)" },
    { mode: "evening_tour", time: "17:00", label: "🌙 Chơi tối (17:00)" },
  ],
  mustTryChips: [],
  notesPlaceholder: "VD: không ăn cay, thích quán ngồi mát, ưu tiên đặc sản địa phương...",
};

const CITY_PRESETS: Record<string, CityPlannerPreset> = {
  "đà lạt": {
    displayName: "Đà Lạt",
    defaultTransport: "scooter",
    transportHint: "Đà Lạt nhiều dốc: nên chọn xe tay ga 125cc hoặc xe số",
    timeOptions: [
      { mode: "cloud_hunting", time: "04:30", label: "☁️ Săn mây (04:30)" },
      { mode: "standard", time: "07:30", label: "☀️ Cà phê sáng sớm (07:30)" },
      { mode: "late_chill", time: "09:30", label: "😴 Dậy trễ chill (09:30)" },
    ],
    mustTryChips: [
      { emoji: "☁️", label: "Săn mây sáng", keyword: "săn mây" },
      { emoji: "🍳", label: "Bánh căn trứng", keyword: "bánh căn" },
      { emoji: "🍲", label: "Lẩu gà lá é", keyword: "lẩu gà lá é" },
      { emoji: "🍗", label: "Bánh ướt lòng gà", keyword: "bánh ướt" },
      { emoji: "🥛", label: "Sữa đậu nành nóng", keyword: "sữa đậu nành" },
      { emoji: "🥑", label: "Kem bơ", keyword: "kem bơ" },
    ],
    notesPlaceholder: "VD: muốn săn mây xong về phòng nghỉ 1 tiếng, thích quán có bếp lửa...",
  },
  "trường châu": {
    displayName: "Trường Châu",
    defaultTransport: "walk",
    transportHint: "Đảo Trường Châu không có ô tô/xe máy — đi bộ & thuê xe đạp cực vui!",
    timeOptions: [
      { mode: "standard", time: "08:30", label: "⛴️ Lên phà sáng (08:30)" },
      { mode: "late_chill", time: "10:00", label: "☀️ Qua đảo trưa (10:00)" },
      { mode: "evening_tour", time: "15:00", label: "🌅 Chiều ngắm hoàng hôn (15:00)" },
    ],
    mustTryChips: [
      { emoji: "🥭", label: "Malo (Mochi Xoài)", keyword: "mochi xoài malo" },
      { emoji: "🍢", label: "Cá viên khổng lồ", keyword: "cá viên" },
      { emoji: "🥟", label: "Bánh bao Bình An", keyword: "bánh bao bình an" },
      { emoji: "🚲", label: "Đạp xe bãi Tung Wan", keyword: "đạp xe tung wan" },
      { emoji: "🦞", label: "Hải sản bến cảng", keyword: "hải sản" },
    ],
    notesPlaceholder: "VD: muốn ăn Malo ngay khi xuống phà, kịp bắt phà 20h30 về Central...",
  },
  "đà nẵng": {
    displayName: "Đà Nẵng",
    defaultTransport: "scooter",
    transportHint: "Đà Nẵng đường rộng cực dễ chạy xe máy (~130k/ngày)",
    timeOptions: [
      { mode: "sunrise", time: "05:00", label: "🌅 Bình minh Mỹ Khê (05:00)" },
      { mode: "standard", time: "07:30", label: "☀️ Khởi hành chuẩn (07:30)" },
      { mode: "late_chill", time: "09:30", label: "😴 Dậy trễ chill (09:30)" },
      { mode: "evening_tour", time: "17:00", label: "🐉 Chơi tối & Cầu Rồng (17:00)" },
    ],
    mustTryChips: [
      { emoji: "🍜", label: "Mì Quảng", keyword: "mì quảng" },
      { emoji: "🐟", label: "Bún chả cá", keyword: "bún chả cá" },
      { emoji: "🥬", label: "Bánh tráng thịt heo", keyword: "bánh tráng" },
      { emoji: "🦐", label: "Hải sản Mỹ Khê", keyword: "hải sản" },
      { emoji: "🐉", label: "Cầu Rồng tối", keyword: "cầu rồng" },
    ],
    notesPlaceholder: "VD: muốn đi biển sáng, trưa ăn đặc sản mát mẻ, tối ăn hải sản ven biển...",
  },
  "hội an": {
    displayName: "Hội An",
    defaultTransport: "walk",
    transportHint: "Phố cổ đi bộ & đạp xe cực đẹp, nhất là chiều tối lên đèn lồng",
    timeOptions: [
      { mode: "standard", time: "07:30", label: "☀️ Sáng phố cổ vắng (07:30)" },
      { mode: "late_chill", time: "09:30", label: "😴 Thong thả trưa (09:30)" },
      { mode: "evening_tour", time: "15:30", label: "🏮 Chiều tối đèn lồng (15:30)" },
    ],
    mustTryChips: [
      { emoji: "🍜", label: "Cao Lầu", keyword: "cao lầu" },
      { emoji: "🥖", label: "Bánh mì Phượng", keyword: "bánh mì" },
      { emoji: "🌿", label: "Nước Mót thảo mộc", keyword: "nước mót" },
      { emoji: "🏮", label: "Thả hoa đăng sông Hoài", keyword: "sông hoài" },
    ],
    notesPlaceholder: "VD: muốn chụp ảnh phố cổ vắng buổi sáng, tối đi thuyền hoa đăng...",
  },
  "sài gòn": {
    displayName: "Sài Gòn",
    defaultTransport: "walk",
    transportHint: "Cụm Q.1–Q.3 đi bộ kết hợp Grab/xe máy rất gọn",
    timeOptions: [
      { mode: "standard", time: "07:00", label: "☕ Sáng tránh kẹt xe (07:00)" },
      { mode: "late_chill", time: "09:30", label: "😴 Brunch cuối tuần (09:30)" },
      { mode: "evening_tour", time: "16:30", label: "🌙 Hoàng hôn & Food tour tối (16:30)" },
    ],
    mustTryChips: [
      { emoji: "🍜", label: "Phở / Cơm tấm", keyword: "phở cơm tấm" },
      { emoji: "🥖", label: "Bánh mì ngập nhân", keyword: "bánh mì" },
      { emoji: "☕", label: "Cafe chung cư cũ", keyword: "chung cư okkio" },
      { emoji: "⛴️", label: "Waterbus 15k hoàng hôn", keyword: "waterbus" },
      { emoji: "🏮", label: "Phố Nhật đêm", keyword: "phố nhật" },
    ],
    notesPlaceholder: "VD: tránh nắng trưa ngồi cafe máy lạnh, tối đi ăn ốc hoặc Phố Nhật...",
  },
  "hà nội": {
    displayName: "Hà Nội",
    defaultTransport: "walk",
    transportHint: "Phố cổ đi bộ + XanhSM/Grab tiện hơn do nhiều đường 1 chiều",
    timeOptions: [
      { mode: "standard", time: "07:00", label: "🍜 Phở sáng sớm (07:00)" },
      { mode: "late_chill", time: "09:30", label: "😴 Sáng muộn Phố Cổ (09:30)" },
      { mode: "evening_tour", time: "16:30", label: "🌅 Hoàng hôn Hồ Tây & Đêm (16:30)" },
    ],
    mustTryChips: [
      { emoji: "🍜", label: "Phở bò sáng", keyword: "phở" },
      { emoji: "🥢", label: "Bún chả nướng", keyword: "bún chả" },
      { emoji: "☕", label: "Cà phê trứng", keyword: "cà phê trứng" },
      { emoji: "🌅", label: "Hoàng hôn Hồ Tây", keyword: "hồ tây" },
    ],
    notesPlaceholder: "VD: thích ngồi cafe ban công nhìn phố cổ, không thích chỗ quá ồn...",
  },
  tokyo: {
    displayName: "Tokyo",
    defaultTransport: "walk",
    transportHint: "Đi tàu điện (Suica) + đi bộ tuyến thẳng cực nhanh và tiện",
    timeOptions: [
      { mode: "standard", time: "08:00", label: "⛩️ Sáng sớm tránh đông (08:00)" },
      { mode: "late_chill", time: "10:00", label: "🥞 Brunch muộn (10:00)" },
      { mode: "evening_tour", time: "16:00", label: "🌆 Shibuya Sky & Izakaya tối (16:00)" },
    ],
    mustTryChips: [
      { emoji: "🍵", label: "Matcha đánh tay", keyword: "matcha" },
      { emoji: "🍜", label: "Yuzu Ramen", keyword: "ramen" },
      { emoji: "🥩", label: "Bò Gyukatsu đá nóng", keyword: "gyukatsu" },
      { emoji: "☕", label: "Koffee Mameya", keyword: "mameya" },
      { emoji: "🌆", label: "Hoàng hôn Shibuya Sky", keyword: "shibuya sky" },
    ],
    notesPlaceholder: "VD: thích tiệm gacha & stationery dọc Cat Street, tối chill ở Nakameguro...",
  },
  bangkok: {
    displayName: "Bangkok",
    defaultTransport: "taxi",
    transportHint: "Kết hợp tàu BTS/MRT + Grab để tránh kẹt xe giờ cao điểm",
    timeOptions: [
      { mode: "standard", time: "08:30", label: "☀️ Sáng sớm mát mẻ (08:30)" },
      { mode: "late_chill", time: "10:30", label: "😴 Cafe trưa tránh nắng (10:30)" },
      { mode: "evening_tour", time: "17:00", label: "🏮 Chợ đêm Jodd Fairs (17:00)" },
    ],
    mustTryChips: [
      { emoji: "🥭", label: "Xôi xoài", keyword: "xôi xoài mango" },
      { emoji: "🍜", label: "Pad Thai / Tom Yum", keyword: "pad thai tom yum" },
      { emoji: "🧋", label: "Trà sữa Thái", keyword: "trà sữa thái" },
      { emoji: "🏮", label: "Chợ đêm", keyword: "chợ đêm" },
    ],
    notesPlaceholder: "VD: ưu tiên trung tâm thương mại/cafe máy lạnh buổi trưa, tối đi chợ đêm...",
  },
};

const ALIASES: Record<string, string> = {
  "da lat": "đà lạt",
  dalat: "đà lạt",
  "đà lạt": "đà lạt",
  "truong chau": "trường châu",
  "trường châu": "trường châu",
  "cheung chau": "trường châu",
  "da nang": "đà nẵng",
  "đà nẵng": "đà nẵng",
  "hoi an": "hội an",
  "hội an": "hội an",
  "sai gon": "sài gòn",
  "sài gòn": "sài gòn",
  "ho chi minh": "sài gòn",
  "ha noi": "hà nội",
  "hà nội": "hà nội",
  hanoi: "hà nội",
  tokyo: "tokyo",
  kyoto: "tokyo",
  bangkok: "bangkok",
};

export function getCityPlannerPreset(destination: string): CityPlannerPreset {
  const low = destination.trim().toLowerCase();
  for (const [alias, key] of Object.entries(ALIASES)) {
    if (low && (low.includes(alias) || alias.includes(low))) {
      return CITY_PRESETS[key];
    }
  }
  return {
    ...DEFAULT_PRESET,
    displayName: destination.trim() || "điểm đến này",
  };
}
