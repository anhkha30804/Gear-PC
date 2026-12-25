package com.ecm.catalog.util.performance;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

class CpuModelTest {

    // Product names as they are written in the shop
    @ParameterizedTest
    @CsvSource(delimiter = ';', value = {
            "CPU AMD Ryzen 9 9950X3D2 Dual Edition (Up to 5.6GHz);Ryzen 9 9950X3D2",
            "CPU AMD RYZEN 5 5600X3D - TRAY (6 CORES);Ryzen 5 5600X3D",
            "CPU AMD Ryzen Ryzen 5 7500F (3.7 GHz Upto 5.0GHz);Ryzen 5 7500F",
            "CPU AMD Ryzen 3 3200G, with Wraith Stealth cooler;Ryzen 3 3200G",
            "CPU INTEL CORE I5-12400F  -TRAY NEW (UPTO 4.4GHZ);i5-12400F",
            "CPU Intel Core I7 14700KF (20 Nhân 28 Luồng);i7-14700KF",
            "CPU Intel Core i5-12600KF- TRAY NEW (3.7GHz);i5-12600KF",
            "CPU Intel Core Ultra 7 270K Plus (24 Nhân 24 Luồng) -TRAY;Ultra 7 270K Plus",
            "CPU Intel Core Ultra 5 245KF (Up to 5.2GHz);Ultra 5 245KF",
            "CPU Intel Pentium Gold G6405 (4.1GHz);Pentium G6405"
    })
    void readsTheModelFromTheName(String name, String expected) {
        assertEquals(expected, CpuModel.ofName(name).orElseThrow());
    }

    @Test
    void aNameWithoutAModelHasNone() {
        assertTrue(CpuModel.ofName("Test test").isEmpty());
    }
}
