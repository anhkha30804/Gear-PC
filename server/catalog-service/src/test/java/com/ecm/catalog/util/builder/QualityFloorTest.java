package com.ecm.catalog.util.builder;

import com.ecm.catalog.util.compatibility.BuildPart;
import com.ecm.catalog.util.compatibility.PartSlot;
import com.ecm.catalog.util.compatibility.PcBuild;
import com.ecm.catalog.util.compatibility.PowerBudget;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class QualityFloorTest {

    @ParameterizedTest
    @ValueSource(strings = {
            "CPU INTEL CORE I9-14900KF - Tray (UP TO 5.8GHZ)", "CPU Intel Core I7 14700KF (20 Nhân 28 Luồng)",
            "CPU Intel Core i7-13700K (Up To 5.40GHz)",
            "CPU Intel Core i9-13900KS (up to 6Ghz)", "CPU Intel Core i9-12900K (3.9GHz)", "CPU Intel Core Ultra 7 265KF (Up to 5.5GHz)",
            "CPU Intel Core Ultra 7 270K Plus (24 Nhân)", "CPU Intel Core Ultra 9 285K (Up to 5.7GHz)"
    })
    void theHottestIntelChipsNeedALargeRadiatorAndAStrongSupply(String name) {
        BuildPart cpu = cpu(name);

        assertFalse(QualityFloor.cooler(cooler(Map.of("cooler_height_mm", 165)), QualityFloor.Heat.of(cpu)));
        assertFalse(QualityFloor.cooler(cooler(Map.of("radiator_mm", 240)), QualityFloor.Heat.of(cpu)));
        assertTrue(QualityFloor.cooler(cooler(Map.of("radiator_mm", 360)), QualityFloor.Heat.of(cpu)));
        assertFalse(supply(650, cpu));
        assertTrue(supply(750, cpu));
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "CPU INTEL CORE I7-14700F - TRAY (65W)", "CPU Intel Core i7-13700 (Up To 5.00GHz)", "CPU INTEL CORE I9-14900 (UP TO 5.8GHZ)",
            "CPU Intel Core i9-13900F (up to 5.6Ghz, 65W)"
    })
    void theirLockedVersionsNeedATowerCoolerAndADecentSupplyDespiteTheir65Watts(String name) {
        BuildPart cpu = new BuildPart(PartSlot.CPU, name, Map.of("tdp_watts", 65, "cores", 20), 1);

        assertFalse(QualityFloor.cooler(cooler(Map.of("cooler_height_mm", 120)), QualityFloor.Heat.of(cpu)));
        assertTrue(QualityFloor.cooler(cooler(Map.of("cooler_height_mm", 155)), QualityFloor.Heat.of(cpu)));
        assertFalse(QualityFloor.cooler(cooler(Map.of("radiator_mm", 120)), QualityFloor.Heat.of(cpu)));
        assertTrue(QualityFloor.cooler(cooler(Map.of("radiator_mm", 240)), QualityFloor.Heat.of(cpu)));
        assertFalse(supply(550, cpu));
        assertTrue(supply(650, cpu));
    }

    @Test
    void aCoolChipTakesAnyCooler() {
        BuildPart cpu = new BuildPart(PartSlot.CPU, "CPU Intel Core i7-12700F", Map.of("tdp_watts", 65, "cores", 12), 1);

        assertTrue(QualityFloor.cooler(cooler(Map.of("cooler_height_mm", 60)), QualityFloor.Heat.of(cpu)));
        assertTrue(supply(450, cpu));
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "CPU Intel Core i7-12700KF (3.8GHz)", "CPU Intel Core i5-14600K ( Up to 5.3GHz)", "CPU Intel Core Ultra 5 245K  (Up to 5.2GHz)",
            "CPU AMD Ryzen 9 9950X3D (16 nhân 32 luồng)"
    })
    void otherStrongChipsKeepTheUsualFloor(String name) {
        BuildPart cpu = cpu(name);

        assertTrue(QualityFloor.cooler(cooler(Map.of("cooler_height_mm", 155)), QualityFloor.Heat.of(cpu)));
        assertFalse(QualityFloor.cooler(cooler(Map.of("cooler_height_mm", 120)), QualityFloor.Heat.of(cpu)));
        assertTrue(supply(650, cpu));
    }

    private static boolean supply(int watts, BuildPart cpu) {
        BuildPart psu = new BuildPart(PartSlot.PSU, "PSU", Map.of("wattage", watts, "efficiency_rating", "bronze"), 1);
        return QualityFloor.supply(psu, PowerBudget.of(new PcBuild(List.of(cpu))), QualityFloor.hungry(cpu),
                QualityFloor.Heat.of(cpu), null);
    }

    private static BuildPart cpu(String name) {
        return new BuildPart(PartSlot.CPU, name, Map.of("tdp_watts", 125, "cores", 14), 1);
    }

    private static BuildPart cooler(Map<String, Object> specifications) {
        return new BuildPart(PartSlot.COOLER, "Cooler", specifications, 1);
    }
}
