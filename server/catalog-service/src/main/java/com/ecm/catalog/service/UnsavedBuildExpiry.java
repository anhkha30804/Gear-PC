package com.ecm.catalog.service;

import com.ecm.catalog.repository.PcBuildRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.time.Instant;

/** Deletes the builds nobody kept, so looking around does not fill the database for ever. */
@Component
@RequiredArgsConstructor
@Slf4j
public class UnsavedBuildExpiry {

    private static final long CHECK_INTERVAL_MS = 3_600_000;
    /** Counted from the last version added. */
    private static final Duration KEPT_FOR = Duration.ofDays(30);

    private final PcBuildRepository buildRepository;

    @Scheduled(fixedDelay = CHECK_INTERVAL_MS)
    @Transactional
    public void deleteExpired() {
        int deleted = buildRepository.deleteUnsavedUpdatedBefore(Instant.now().minus(KEPT_FOR));
        if (deleted > 0) {
            log.info("Deleted {} PC builds that were never saved", deleted);
        }
    }
}
