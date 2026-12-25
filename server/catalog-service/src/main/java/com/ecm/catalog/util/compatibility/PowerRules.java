package com.ecm.catalog.util.compatibility;

import java.util.List;

/** Rules on the power supply. A rule returns null when its parts are not chosen yet. */
final class PowerRules {

    private static final String ATX = "ATX";
    private static final String SFX_FAMILY = "SFX";
    private static final String SIXTEEN_PIN = "16-pin";

    private PowerRules() {
    }

    static Finding minimum(PcBuild build) {
        BuildPart psu = build.one(PartSlot.PSU);
        if (psu == null) {
            return build.caseIncludesPsu() && build.has(PartSlot.CPU)
                    ? Finding.unknown("Case kèm sẵn nguồn, chưa rõ công suất.", build.one(PartSlot.CASE).specName(SpecKeys.WATTAGE)) : null;
        }
        if (!build.has(PartSlot.CPU)) {
            return null;
        }
        PowerBudget budget = PowerBudget.of(build);
        Double wattage = psu.number(SpecKeys.WATTAGE);
        if (budget == null || wattage == null) {
            BuildPart cpu = build.one(PartSlot.CPU);
            return Finding.unknown("Chưa đủ dữ liệu để tính công suất.", wattage == null ? psu.specName(SpecKeys.WATTAGE)
                    : (cpu.number(SpecKeys.TDP) == null ? cpu : build.one(PartSlot.GPU)).specName(SpecKeys.TDP));
        }
        if (wattage < budget.loadWatts()) {
            return Finding.incompatible("Máy cần khoảng %dW, nguồn chỉ có %sW.".formatted(budget.loadWatts(), FitRules.plain(wattage)),
                    "Chọn nguồn từ %dW.".formatted(budget.recommendedWatts()));
        }
        return Finding.ok("Nguồn %sW đủ cho mức tải khoảng %dW.".formatted(FitRules.plain(wattage), budget.loadWatts()));
    }

    static Finding recommended(PcBuild build) {
        Finding minimum = minimum(build);
        if (minimum == null || minimum.status() != CheckStatus.OK) {
            return null;
        }
        PowerBudget budget = PowerBudget.of(build);
        double wattage = build.one(PartSlot.PSU).number(SpecKeys.WATTAGE);
        if (wattage < budget.recommendedWatts()) {
            return Finding.warning("Nên dùng nguồn từ %dW, nguồn đang chọn %sW.".formatted(budget.recommendedWatts(), FitRules.plain(wattage)),
                    "Chọn nguồn từ %dW.".formatted(budget.recommendedWatts()));
        }
        return Finding.ok("Nguồn đạt mức khuyên dùng %dW.".formatted(budget.recommendedWatts()));
    }

    static Finding caseForm(PcBuild build) {
        BuildPart psu = build.one(PartSlot.PSU);
        BuildPart pcCase = build.one(PartSlot.CASE);
        if (psu == null || pcCase == null) {
            return null;
        }
        String form = psu.text(SpecKeys.PSU_FORM_FACTOR);
        List<String> supported = pcCase.list(SpecKeys.SUPPORTED_PSUS);
        if (form == null || supported == null) {
            return Finding.unknown("Chưa rõ cỡ nguồn có vừa case không.",
                    form == null ? psu.specName(SpecKeys.PSU_FORM_FACTOR) : pcCase.specName(SpecKeys.SUPPORTED_PSUS));
        }
        if (supported.contains(form)) {
            return Finding.ok("Case nhận nguồn cỡ %s.".formatted(form));
        }
        if (form.startsWith(SFX_FAMILY) && supported.contains(ATX)) {
            return Finding.warning("Nguồn %s nhỏ hơn khoang nguồn ATX của case.".formatted(form), "Cần giá chuyển %s sang ATX.".formatted(form));
        }
        return Finding.incompatible("Nguồn cỡ %s, case chỉ nhận %s.".formatted(form, String.join(", ", supported)),
                "Chọn nguồn %s.".formatted(String.join(" hoặc ", supported)));
    }

    static Finding caseLength(PcBuild build) {
        BuildPart psu = build.one(PartSlot.PSU);
        BuildPart pcCase = build.one(PartSlot.CASE);
        if (psu == null || pcCase == null) {
            return null;
        }
        Finding finding = FitRules.withinLimit("Nguồn", "dài", psu, SpecKeys.PSU_LENGTH, pcCase, SpecKeys.MAX_PSU_LENGTH);
        return finding.status() == CheckStatus.UNKNOWN ? finding.asMinor() : finding;
    }

    static Finding gpuConnector(PcBuild build) {
        BuildPart psu = build.one(PartSlot.PSU);
        BuildPart gpu = build.one(PartSlot.GPU);
        if (psu == null || gpu == null) {
            return null;
        }
        List<String> connectors = gpu.list(SpecKeys.POWER_CONNECTORS);
        if (connectors == null) {
            return Finding.unknown("Chưa rõ card cần đầu cấp nguồn nào.", gpu.specName(SpecKeys.POWER_CONNECTORS)).asMinor();
        }
        String needed = String.join(", ", connectors);
        boolean needs16Pin = connectors.stream().anyMatch(connector -> connector.endsWith(SIXTEEN_PIN));
        Boolean has16Pin = psu.flag(SpecKeys.HAS_16_PIN);
        if (needs16Pin && Boolean.TRUE.equals(has16Pin)) {
            return Finding.ok("Nguồn có sẵn đầu 16-pin cho card.");
        }
        if (needs16Pin && Boolean.FALSE.equals(has16Pin)) {
            return Finding.warning("Card cần đầu 16-pin, nguồn không có sẵn.", "Chọn nguồn ATX 3.x có đầu 12V-2x6, hoặc dùng đầu chuyển kèm card.");
        }
        return Finding.unknown("Card cần %s, chưa rõ nguồn có đủ đầu này không.".formatted(needed),
                psu.specName(needs16Pin ? SpecKeys.HAS_16_PIN : "pcie_connectors")).asMinor();
    }
}
