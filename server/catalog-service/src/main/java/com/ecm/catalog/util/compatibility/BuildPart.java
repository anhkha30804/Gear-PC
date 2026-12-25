package com.ecm.catalog.util.compatibility;

import java.util.Collection;
import java.util.List;
import java.util.Map;

/** One product of a build. The getters return null when the shop does not know a spec, never a default. */
public record BuildPart(PartSlot slot, String name, Map<String, Object> specifications, int quantity) {

    public BuildPart {
        specifications = specifications == null ? Map.of() : specifications;
    }

    public Double number(String key) {
        return specifications.get(key) instanceof Number number ? number.doubleValue() : null;
    }

    public String text(String key) {
        return specifications.get(key) instanceof String text && !text.isBlank() ? text.trim() : null;
    }

    public Boolean flag(String key) {
        return specifications.get(key) instanceof Boolean flag ? flag : null;
    }

    public List<String> list(String key) {
        return specifications.get(key) instanceof Collection<?> items && !items.isEmpty()
                ? items.stream().map(String::valueOf).toList() : null;
    }

    /** How a missing spec of this part is named in a result, for example {@code MAINBOARD.m2_slots}. */
    public String specName(String key) {
        return slot + "." + key;
    }
}
