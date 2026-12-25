package com.ecm.catalog.util.compatibility;

import com.ecm.catalog.util.compatibility.ChipsetSupport.Level;
import com.ecm.catalog.util.compatibility.ChipsetSupport.Support;

import java.util.List;
import java.util.Optional;

/** Rules between the CPU, the mainboard, the memory and the drives. A rule returns null when its parts are not chosen yet. */
final class PlatformRules {

    private static final String DESKTOP = "desktop";
    private static final String M2 = "M.2";

    private PlatformRules() {
    }

    static Finding socket(PcBuild build) {
        BuildPart cpu = build.one(PartSlot.CPU);
        BuildPart board = build.one(PartSlot.MAINBOARD);
        if (cpu == null || board == null) {
            return null;
        }
        String cpuSocket = cpu.text(SpecKeys.SOCKET);
        String boardSocket = board.text(SpecKeys.SOCKET);
        if (cpuSocket == null || boardSocket == null) {
            return Finding.unknown("Chưa rõ socket của CPU hoặc mainboard.", (cpuSocket == null ? cpu : board).specName(SpecKeys.SOCKET));
        }
        if (!cpuSocket.equals(boardSocket)) {
            return Finding.incompatible("CPU dùng socket %s, mainboard dùng socket %s.".formatted(cpuSocket, boardSocket),
                    "Chọn mainboard socket %s.".formatted(cpuSocket));
        }
        return Finding.ok("CPU và mainboard cùng socket %s.".formatted(cpuSocket));
    }

    static Finding chipset(PcBuild build) {
        if (!sameSocket(build)) {
            return null;
        }
        BuildPart cpu = build.one(PartSlot.CPU);
        BuildPart board = build.one(PartSlot.MAINBOARD);
        Optional<CpuGeneration> generation = CpuGeneration.ofName(cpu.name());
        String chipset = board.text(SpecKeys.CHIPSET);
        Optional<Support> support = support(cpu, board);
        if (support.isEmpty()) {
            return Finding.unknown("Chưa có dữ liệu chipset %s có chạy CPU này không.".formatted(chipset == null ? "của mainboard" : chipset),
                    chipset == null ? board.specName(SpecKeys.CHIPSET) : cpu.specName("generation"));
        }
        String cpuLabel = generation.orElseThrow().label();
        Finding finding = switch (support.get().level()) {
            case READY, BIOS_UPDATE -> Finding.ok("Chipset %s hỗ trợ %s.".formatted(chipset, cpuLabel));
            case UNSUPPORTED -> Finding.incompatible("Cùng socket nhưng chipset %s không hỗ trợ %s.".formatted(chipset, cpuLabel),
                    "Chọn mainboard chipset mới hơn hoặc CPU đời khác.");
            case UNCLEAR -> Finding.unknown("Không phải mainboard %s nào cũng chạy %s, cần xem danh sách CPU của đúng mẫu này."
                    .formatted(chipset, cpuLabel), board.specName("cpu_support_list"));
        };
        return finding.from(support.get().source());
    }

    static Finding bios(PcBuild build) {
        if (!sameSocket(build)) {
            return null;
        }
        BuildPart board = build.one(PartSlot.MAINBOARD);
        Optional<Support> support = support(build.one(PartSlot.CPU), board);
        if (support.isEmpty() || (support.get().level() != Level.READY && support.get().level() != Level.BIOS_UPDATE)) {
            return null;
        }
        if (support.get().level() == Level.BIOS_UPDATE) {
            return Finding.warning("Mainboard %s có thể phải cập nhật BIOS mới nhận CPU này.".formatted(board.text(SpecKeys.CHIPSET)),
                    "Nhờ shop kiểm tra và cập nhật BIOS trước khi giao.").from(support.get().source());
        }
        return Finding.ok("Không cần cập nhật BIOS để nhận CPU.").from(support.get().source());
    }

    static Finding cpuMemory(PcBuild build) {
        BuildPart cpu = build.one(PartSlot.CPU);
        BuildPart board = build.one(PartSlot.MAINBOARD);
        List<BuildPart> kits = build.all(PartSlot.RAM);
        if (cpu == null || (kits.isEmpty() && board == null)) {
            return null;
        }
        List<String> supported = cpu.list(SpecKeys.MEMORY_TYPES);
        if (supported == null) {
            return Finding.unknown("Chưa rõ CPU hỗ trợ loại RAM nào.", cpu.specName(SpecKeys.MEMORY_TYPES));
        }
        // Without memory chosen yet, the type of the mainboard decides which memory it will be
        for (BuildPart part : kits.isEmpty() ? List.of(board) : kits) {
            String type = part.text(SpecKeys.RAM_TYPE);
            if (type == null) {
                return Finding.unknown("Chưa rõ loại RAM.", part.specName(SpecKeys.RAM_TYPE));
            }
            if (!supported.contains(type)) {
                return Finding.incompatible("CPU chỉ hỗ trợ %s, không hỗ trợ %s.".formatted(String.join(", ", supported), type),
                        "Chọn RAM và mainboard %s.".formatted(String.join(" hoặc ", supported)));
            }
        }
        return Finding.ok("CPU hỗ trợ loại RAM đã chọn.");
    }

    static Finding boardMemory(PcBuild build) {
        BuildPart board = build.one(PartSlot.MAINBOARD);
        List<BuildPart> kits = build.all(PartSlot.RAM);
        if (board == null || kits.isEmpty()) {
            return null;
        }
        String boardType = board.text(SpecKeys.RAM_TYPE);
        if (boardType == null) {
            return Finding.unknown("Chưa rõ mainboard dùng loại RAM nào.", board.specName(SpecKeys.RAM_TYPE));
        }
        for (BuildPart kit : kits) {
            String type = kit.text(SpecKeys.RAM_TYPE);
            String form = kit.text(SpecKeys.RAM_FORM);
            if (type != null && !type.equals(boardType)) {
                return Finding.incompatible("RAM là %s, mainboard chỉ nhận %s.".formatted(type, boardType), "Chọn RAM %s.".formatted(boardType));
            }
            if (form != null && !DESKTOP.equals(form)) {
                return Finding.incompatible("RAM này dành cho laptop hoặc máy chủ, mainboard máy bàn không dùng được.", "Chọn RAM máy bàn.");
            }
            if (type == null || form == null) {
                return Finding.unknown("Chưa rõ loại RAM.", kit.specName(type == null ? SpecKeys.RAM_TYPE : SpecKeys.RAM_FORM));
            }
        }
        return Finding.ok("RAM và mainboard cùng loại %s.".formatted(boardType));
    }

    static Finding memorySlots(PcBuild build) {
        BuildPart board = build.one(PartSlot.MAINBOARD);
        List<BuildPart> kits = build.all(PartSlot.RAM);
        if (board == null || kits.isEmpty()) {
            return null;
        }
        Double slots = board.number(SpecKeys.RAM_SLOTS);
        int modules = 0;
        for (BuildPart kit : kits) {
            Double perKit = kit.number(SpecKeys.KIT_MODULES);
            if (perKit == null) {
                return Finding.unknown("Chưa rõ bộ RAM có mấy thanh.", kit.specName(SpecKeys.KIT_MODULES));
            }
            modules += perKit.intValue() * kit.quantity();
        }
        if (slots == null) {
            return Finding.unknown("Chưa rõ mainboard có mấy khe RAM.", board.specName(SpecKeys.RAM_SLOTS));
        }
        if (modules > slots) {
            return Finding.incompatible("Chọn %d thanh RAM, mainboard chỉ có %d khe.".formatted(modules, slots.intValue()),
                    "Chọn bộ RAM ít thanh hơn hoặc mainboard nhiều khe hơn.");
        }
        return Finding.ok("%d thanh RAM vừa %d khe của mainboard.".formatted(modules, slots.intValue()));
    }

    static Finding m2Slots(PcBuild build) {
        BuildPart board = build.one(PartSlot.MAINBOARD);
        List<BuildPart> drives = build.all(PartSlot.SSD);
        if (board == null || drives.isEmpty()) {
            return null;
        }
        int needed = 0;
        for (BuildPart drive : drives) {
            String form = drive.text(SpecKeys.FORM_FACTOR);
            if (form == null) {
                return Finding.unknown("Chưa rõ SSD thuộc loại nào.", drive.specName(SpecKeys.FORM_FACTOR));
            }
            needed += M2.equals(form) ? drive.quantity() : 0;
        }
        if (needed == 0) {
            return null;
        }
        Double slots = board.number(SpecKeys.M2_SLOTS);
        if (slots == null) {
            return Finding.unknown("Chưa rõ mainboard có mấy khe M.2.", board.specName(SpecKeys.M2_SLOTS));
        }
        if (needed > slots) {
            return Finding.incompatible("Chọn %d SSD M.2, mainboard chỉ có %d khe.".formatted(needed, slots.intValue()),
                    "Bớt SSD M.2 hoặc chọn mainboard nhiều khe hơn.");
        }
        return Finding.ok("%d SSD M.2 vừa %d khe của mainboard.".formatted(needed, slots.intValue()));
    }

    static Finding displayOutput(PcBuild build) {
        BuildPart cpu = build.one(PartSlot.CPU);
        if (cpu == null) {
            return null;
        }
        if (build.has(PartSlot.GPU)) {
            return Finding.ok("Có card đồ họa để xuất hình.");
        }
        Boolean integrated = cpu.flag(SpecKeys.INTEGRATED_GRAPHICS);
        if (integrated == null) {
            return Finding.unknown("Chưa rõ CPU có đồ họa tích hợp không.", cpu.specName(SpecKeys.INTEGRATED_GRAPHICS));
        }
        if (integrated) {
            return Finding.ok("CPU có đồ họa tích hợp để xuất hình.");
        }
        String message = "CPU này không có đồ họa tích hợp, máy sẽ không lên hình nếu thiếu card.";
        String suggestion = "Chọn thêm card đồ họa, hoặc CPU có đồ họa tích hợp.";
        // While other parts are still to be chosen the card may simply come later, so it is only an error at the end
        return build.missingParts().equals(List.of(PartSlot.GPU))
                ? Finding.incompatible(message, suggestion) : Finding.warning(message, suggestion);
    }

    private static boolean sameSocket(PcBuild build) {
        Finding socket = socket(build);
        return socket != null && socket.status() == CheckStatus.OK;
    }

    private static Optional<Support> support(BuildPart cpu, BuildPart board) {
        return CpuGeneration.ofName(cpu.name())
                .flatMap(generation -> ChipsetSupport.of(board.text(SpecKeys.CHIPSET), board.name(), generation));
    }
}
