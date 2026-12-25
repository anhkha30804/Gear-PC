package com.ecm.catalog.util.compatibility;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

class CpuGenerationTest {

    // Product names as they are written in the shop
    @ParameterizedTest
    @CsvSource(delimiter = ';', value = {
            "CPU Intel Core i3-10105F (3.7GHz turbo up to 4.4Ghz, 4 nhân 8 luồng);INTEL_10",
            "CPU Intel Pentium Gold G6405 (4.1GHz, 2 nhân 4 luồng, 4MB Cache, 58W);INTEL_10",
            "CPU Intel Core i5-11400F - Tray (2.6GHz turbo up to 4.4Ghz);INTEL_11",
            "CPU INTEL CORE I5-12400F  -TRAY NEW (UPTO 4.4GHZ);INTEL_12",
            "CPU Intel Core I5 13400F (10 Cores 16 Threads 20MB Up to 4.6GHz);INTEL_13",
            "CPU Intel Core i9-14900KS ( up to 6.2GHz );INTEL_14",
            "CPU Intel Core Ultra 5 245KF (Up to 5.2GHz , 14 nhân - 14 luồng);CORE_ULTRA_200",
            "CPU Intel Core Ultra 7 270K Plus (24 Nhân 24 Luồng , Up 5.5GHz) -TRAY;CORE_ULTRA_200_PLUS",
            "CPU AMD Ryzen 3 3200G - TRAY (3.6 GHz Upto 4.0 GHz);RYZEN_3000_G",
            "CPU AMD Ryzen 5 4600G (3.7 GHz turbo upto 4.2GHz);RYZEN_4000",
            "CPU AMD RYZEN 5 5600X3D - TRAY (6 CORES | 12 THREADS);RYZEN_5000",
            "CPU AMD Ryzen 5 5500GT (4.4 GHz);RYZEN_5000",
            "CPU AMD Ryzen Ryzen 5 7500F (3.7 GHz Upto 5.0GHz);RYZEN_7000",
            "CPU AMD Ryzen 5 8400F Tray New;RYZEN_8000",
            "CPU AMD Ryzen 9 9950X3D2 Dual Edition;RYZEN_9000"
    })
    void readsTheGenerationFromTheName(String name, CpuGeneration expected) {
        assertEquals(expected, CpuGeneration.ofName(name).orElseThrow());
    }

    @Test
    void aNameWithoutAModelHasNoGeneration() {
        assertTrue(CpuGeneration.ofName("Test test").isEmpty());
        assertEquals(CpuGeneration.INTEL_12, CpuGeneration.ofName("Core i5-12400").orElseThrow());
    }
}
