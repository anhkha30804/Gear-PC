package com.ecm.catalog.util.compatibility;

import java.math.BigDecimal;
import java.util.List;
import java.util.Locale;

/** Rules on what fits inside the case, and on the cooler. A rule returns null when its parts are not chosen yet. */
final class FitRules {

    private static final List<String> BOARD_SIZES = List.of("ITX", "mATX", "ATX", "E-ATX");
    private static final int LARGE_FAN_MM = 140;
    // A radiator (about 27 mm) with its fans (25 mm) behind the front panel takes this from the length left for the card
    private static final int FRONT_RADIATOR_MM = 55;

    private FitRules() {
    }

    static Finding boardSize(PcBuild build) {
        BuildPart board = build.one(PartSlot.MAINBOARD);
        BuildPart pcCase = build.one(PartSlot.CASE);
        if (board == null || pcCase == null) {
            return null;
        }
        String size = board.text(SpecKeys.FORM_FACTOR);
        List<String> supported = pcCase.list(SpecKeys.SUPPORTED_BOARDS);
        if (size == null || supported == null) {
            return Finding.unknown("Chưa rõ cỡ mainboard hoặc cỡ case nhận.",
                    size == null ? board.specName(SpecKeys.FORM_FACTOR) : pcCase.specName(SpecKeys.SUPPORTED_BOARDS));
        }
        if (supported.contains(size)) {
            return Finding.ok("Case nhận mainboard cỡ %s.".formatted(size));
        }
        // A case that takes a larger board nearly always takes a smaller one, so its list is likely incomplete
        boolean takesLarger = supported.stream().anyMatch(other -> BOARD_SIZES.indexOf(other) > BOARD_SIZES.indexOf(size));
        if (takesLarger) {
            return Finding.unknown("Case ghi nhận %s, chưa ghi rõ có nhận %s không.".formatted(String.join(", ", supported), size),
                    pcCase.specName(SpecKeys.SUPPORTED_BOARDS));
        }
        return Finding.incompatible("Mainboard cỡ %s, case chỉ nhận %s.".formatted(size, String.join(", ", supported)),
                "Chọn case nhận mainboard %s.".formatted(size));
    }

    static Finding gpuLength(PcBuild build) {
        BuildPart gpu = build.one(PartSlot.GPU);
        BuildPart pcCase = build.one(PartSlot.CASE);
        if (gpu == null || pcCase == null) {
            return null;
        }
        return withinLimit("Card", "dài", gpu, SpecKeys.GPU_LENGTH, pcCase, SpecKeys.MAX_GPU_LENGTH);
    }

    static Finding radiatorSpace(PcBuild build) {
        BuildPart gpu = build.one(PartSlot.GPU);
        BuildPart pcCase = build.one(PartSlot.CASE);
        BuildPart cooler = build.one(PartSlot.COOLER);
        if (gpu == null || pcCase == null || cooler == null || cooler.number(SpecKeys.RADIATOR) == null) {
            return null;
        }
        Double length = gpu.number(SpecKeys.GPU_LENGTH);
        Double limit = pcCase.number(SpecKeys.MAX_GPU_LENGTH);
        if (length == null || limit == null || length > limit) {
            return null; // gpuLength already reports it
        }
        double spare = limit - length;
        if (spare < FRONT_RADIATOR_MM) {
            return Finding.warning("Card chỉ còn dư %smm chiều dài, két nước gắn mặt trước có thể cấn card.".formatted(plain(spare)),
                    "Gắn két nước lên nóc case, hoặc chọn case dài hơn.");
        }
        return Finding.ok("Còn dư %smm giữa card và mặt trước case cho két nước.".formatted(plain(spare)));
    }

    static Finding coolerSocket(PcBuild build) {
        BuildPart cpu = build.one(PartSlot.CPU);
        BuildPart cooler = build.one(PartSlot.COOLER);
        if (cpu == null || cooler == null) {
            return null;
        }
        String socket = cpu.text(SpecKeys.SOCKET);
        List<String> supported = cooler.list(SpecKeys.SUPPORTED_SOCKETS);
        if (socket == null || supported == null) {
            return Finding.unknown("Chưa rõ tản nhiệt gắn được socket nào.",
                    socket == null ? cpu.specName(SpecKeys.SOCKET) : cooler.specName(SpecKeys.SUPPORTED_SOCKETS));
        }
        if (!supported.contains(socket)) {
            return Finding.incompatible("Tản nhiệt không có ngàm cho socket %s.".formatted(socket),
                    "Chọn tản nhiệt hỗ trợ socket %s.".formatted(socket));
        }
        return Finding.ok("Tản nhiệt gắn được socket %s.".formatted(socket));
    }

    static Finding coolerHeight(PcBuild build) {
        BuildPart cooler = build.one(PartSlot.COOLER);
        BuildPart pcCase = build.one(PartSlot.CASE);
        if (cooler == null || pcCase == null || cooler.number(SpecKeys.RADIATOR) != null) {
            return null;
        }
        return withinLimit("Tản nhiệt", "cao", cooler, SpecKeys.COOLER_HEIGHT, pcCase, SpecKeys.MAX_COOLER_HEIGHT);
    }

    static Finding radiatorSize(PcBuild build) {
        BuildPart cooler = build.one(PartSlot.COOLER);
        BuildPart pcCase = build.one(PartSlot.CASE);
        Double radiator = cooler == null ? null : cooler.number(SpecKeys.RADIATOR);
        if (radiator == null || pcCase == null) {
            return null;
        }
        Double limit = pcCase.number(SpecKeys.MAX_RADIATOR);
        if (limit == null) {
            return Finding.unknown("Chưa rõ case gắn được két nước cỡ nào.", pcCase.specName(SpecKeys.MAX_RADIATOR));
        }
        if (limit == 0) {
            return Finding.incompatible("Case không gắn được két nước.", "Chọn tản nhiệt khí hoặc case khác.");
        }
        if (radiator > limit) {
            return Finding.incompatible("Két nước %smm, case chỉ nhận tới %smm.".formatted(plain(radiator), plain(limit)),
                    "Chọn két nước tối đa %smm hoặc case lớn hơn.".formatted(plain(limit)));
        }
        // 280 and 360 are built from fans of different widths, so a larger maximum does not prove a smaller size fits
        if (largeFans(radiator) != largeFans(limit)) {
            return Finding.unknown("Case ghi nhận két nước tới %smm, chưa rõ có vừa cỡ %smm không.".formatted(plain(limit), plain(radiator)),
                    pcCase.specName("supported_radiators"));
        }
        return Finding.ok("Két nước %smm vừa case (tối đa %smm).".formatted(plain(radiator), plain(limit)));
    }

    static Finding coolerPower(PcBuild build) {
        BuildPart cpu = build.one(PartSlot.CPU);
        BuildPart cooler = build.one(PartSlot.COOLER);
        if (cpu == null || cooler == null) {
            return null;
        }
        Double heat = cpu.number(SpecKeys.TDP);
        Double capacity = cooler.number(SpecKeys.TDP);
        if (heat == null || capacity == null) {
            return Finding.unknown("Hãng hoặc shop chưa ghi tản nhiệt chịu được bao nhiêu watt.",
                    (heat == null ? cpu : cooler).specName(SpecKeys.TDP)).asMinor();
        }
        if (heat > capacity) {
            return Finding.warning("CPU tỏa nhiệt %sW, tản nhiệt chịu được %sW.".formatted(plain(heat), plain(capacity)),
                    "Chọn tản nhiệt mạnh hơn.");
        }
        return Finding.ok("Tản nhiệt %sW đủ cho CPU %sW.".formatted(plain(capacity), plain(heat)));
    }

    static Finding coolerChosen(PcBuild build) {
        BuildPart cpu = build.one(PartSlot.CPU);
        if (cpu == null) {
            return null;
        }
        if (build.has(PartSlot.COOLER)) {
            return Finding.ok("Đã chọn tản nhiệt.");
        }
        boolean tray = cpu.name().toUpperCase(Locale.ROOT).contains("TRAY");
        return Finding.warning(tray ? "CPU hàng TRAY không kèm tản nhiệt." : "Chưa chọn tản nhiệt; không phải CPU nào cũng kèm sẵn.",
                "Chọn thêm tản nhiệt.");
    }

    /** Compares a size of a part with the most a case takes. */
    static Finding withinLimit(String part, String dimension, BuildPart item, String key, BuildPart pcCase, String limitKey) {
        Double size = item.number(key);
        Double limit = pcCase.number(limitKey);
        if (size == null || limit == null) {
            return Finding.unknown("Chưa rõ kích thước để biết %s có vừa case không.".formatted(part.toLowerCase(Locale.ROOT)),
                    size == null ? item.specName(key) : pcCase.specName(limitKey));
        }
        if (size > limit) {
            return Finding.incompatible("%s %s %smm, case chỉ nhận tới %smm.".formatted(part, dimension, plain(size), plain(limit)),
                    "Chọn case nhận từ %smm trở lên, hoặc món ngắn hơn %smm.".formatted(plain(size), plain(limit)));
        }
        return Finding.ok("%s %s %smm vừa case (tối đa %smm).".formatted(part, dimension, plain(size), plain(limit)));
    }

    static String plain(double value) {
        return BigDecimal.valueOf(value).stripTrailingZeros().toPlainString();
    }

    private static boolean largeFans(double radiatorMm) {
        return radiatorMm % LARGE_FAN_MM == 0;
    }
}
