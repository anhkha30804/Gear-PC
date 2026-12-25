package com.ecm.order.messaging;

import com.ecm.order.entity.OutboxChannel;
import com.ecm.order.entity.OutboxEvent;
import com.ecm.order.entity.OutboxStatus;
import com.ecm.order.messaging.kafka.KafkaTopics;
import com.ecm.order.repository.OutboxEventRepository;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.kafka.core.KafkaTemplate;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@SuppressWarnings("unchecked")
class OutboxRelayTest {

    private static final UUID ORDER_A = UUID.randomUUID();
    private static final UUID ORDER_B = UUID.randomUUID();

    private OutboxEventRepository repository;
    private KafkaTemplate<String, String> kafka;
    private OutboxRelay relay;

    @BeforeEach
    void setUp() {
        repository = mock(OutboxEventRepository.class);
        kafka = mock(KafkaTemplate.class);
        relay = new OutboxRelay(repository, kafka);
    }

    private static OutboxEvent command(UUID orderId, String type) {
        return OutboxEvent.builder().id(UUID.randomUUID()).aggregateId(orderId).eventType(type).channel(OutboxChannel.KAFKA)
                .destination(KafkaTopics.STOCK_COMMANDS).payload("{}").status(OutboxStatus.PENDING).build();
    }

    @Test
    void sendsACommandKeyedByItsOrderWithItsType() {
        OutboxEvent reserve = command(ORDER_A, "ReserveStockCommand");
        when(repository.findTop100ByStatusOrderByCreatedAtAsc(OutboxStatus.PENDING)).thenReturn(List.of(reserve));
        when(kafka.send(any(ProducerRecord.class))).thenReturn(CompletableFuture.completedFuture(null));

        relay.publishPending();

        ArgumentCaptor<ProducerRecord<String, String>> sent = ArgumentCaptor.forClass(ProducerRecord.class);
        verify(kafka).send(sent.capture());
        assertEquals(KafkaTopics.STOCK_COMMANDS, sent.getValue().topic());
        assertEquals(ORDER_A.toString(), sent.getValue().key());
        assertEquals("ReserveStockCommand",
                new String(sent.getValue().headers().lastHeader(KafkaTopics.MESSAGE_TYPE_HEADER).value(), StandardCharsets.UTF_8));
        assertEquals(OutboxStatus.PUBLISHED, reserve.getStatus());
    }

    @Test
    void aMessageKafkaDidNotAcceptStaysPendingAndHoldsBackTheLaterOnesOfItsOrder() {
        OutboxEvent reserveA = command(ORDER_A, "ReserveStockCommand");
        OutboxEvent releaseA = command(ORDER_A, "ReleaseStockCommand");
        OutboxEvent reserveB = command(ORDER_B, "ReserveStockCommand");
        when(repository.findTop100ByStatusOrderByCreatedAtAsc(OutboxStatus.PENDING)).thenReturn(List.of(reserveA, releaseA, reserveB));
        when(kafka.send(any(ProducerRecord.class)))
                .thenReturn(CompletableFuture.failedFuture(new IllegalStateException("broker down")))
                .thenReturn(CompletableFuture.completedFuture(null));

        relay.publishPending();

        verify(kafka, times(2)).send(any(ProducerRecord.class));
        assertEquals(OutboxStatus.PENDING, reserveA.getStatus());
        assertEquals(OutboxStatus.PENDING, releaseA.getStatus());
        assertEquals(OutboxStatus.PUBLISHED, reserveB.getStatus());
    }
}
