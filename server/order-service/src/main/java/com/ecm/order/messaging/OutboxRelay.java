package com.ecm.order.messaging;

import com.ecm.order.entity.OutboxEvent;
import com.ecm.order.entity.OutboxStatus;
import com.ecm.order.messaging.kafka.KafkaTopics;
import com.ecm.order.repository.OutboxEventRepository;
import com.ecm.common.tracing.TraceSupport;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.HashSet;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.TimeUnit;

/**
 * Polls {@code outbox_events} and publishes each PENDING row to Kafka, decoupled
 * from the transaction that created the row (see docs/02-architecture/service-communication.md
 * "Outbox pattern"). A polling job here stands in for a Debezium CDC relay.
 */
@Component
@RequiredArgsConstructor
@Slf4j
public class OutboxRelay {

    private static final long POLL_INTERVAL_MS = 2000;
    private static final long SEND_TIMEOUT_SECONDS = 10;

    private final OutboxEventRepository outboxEventRepository;
    private final KafkaTemplate<String, String> kafkaTemplate;

    @Scheduled(fixedDelay = POLL_INTERVAL_MS)
    public void publishPending() {
        var pending = outboxEventRepository.findTop100ByStatusOrderByCreatedAtAsc(OutboxStatus.PENDING);
        Set<UUID> heldBack = new HashSet<>();
        for (OutboxEvent event : pending) {
            // 1. Messages of one order go out in order: a release must not overtake its reservation
            if (heldBack.contains(event.getAggregateId())) {
                continue;
            }
            try {
                try (TraceSupport.TraceScope ignored = TraceSupport.restore(event.getTraceContext())) {
                    dispatch(event);
                }
                event.setStatus(OutboxStatus.PUBLISHED);
                event.setPublishedAt(Instant.now());
                outboxEventRepository.save(event);
            } catch (Exception ex) {
                // 2. Leave the row PENDING so the next poll retries — a broker outage is transient.
                heldBack.add(event.getAggregateId());
                log.error("Failed to publish outbox event {} ({}), will retry", event.getId(), event.getEventType(), ex);
            }
        }
    }

    /** Waits for Kafka to accept the message: a row marked PUBLISHED is never sent again. */
    private void dispatch(OutboxEvent event) throws Exception {
        var message = new ProducerRecord<>(event.getDestination(), event.getAggregateId().toString(), event.getPayload());
        message.headers().add(KafkaTopics.MESSAGE_TYPE_HEADER, event.getEventType().getBytes(StandardCharsets.UTF_8));
        kafkaTemplate.send(message).get(SEND_TIMEOUT_SECONDS, TimeUnit.SECONDS);
    }
}
