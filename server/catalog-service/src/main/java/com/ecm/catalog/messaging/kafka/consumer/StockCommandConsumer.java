package com.ecm.catalog.messaging.kafka.consumer;

import com.ecm.catalog.messaging.InboxGuard;
import com.ecm.catalog.messaging.command.ReleaseStockCommand;
import com.ecm.catalog.messaging.command.ReserveStockCommand;
import com.ecm.catalog.messaging.event.StockReleasedEvent;
import com.ecm.catalog.messaging.event.StockReserveFailedEvent;
import com.ecm.catalog.messaging.event.StockReservedEvent;
import com.ecm.catalog.messaging.kafka.KafkaTopics;
import com.ecm.catalog.messaging.kafka.producer.StockEventProducer;
import com.ecm.catalog.service.StockReservationService;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.SneakyThrows;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.kafka.common.header.Header;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.nio.charset.StandardCharsets;
import java.util.Optional;
import java.util.UUID;

/**
 * The single consumer of stock commands issued by order-service's saga orchestrator. Both command types share one topic
 * keyed by order, so the release of an order is always handled after its reservation; a header tells them apart.
 */
@Component
@RequiredArgsConstructor
public class StockCommandConsumer {

    private static final String CONSUMER_NAME = "catalog-service.stock-command-consumer";

    private final InboxGuard inboxGuard;
    private final StockReservationService stockReservationService;
    private final StockEventProducer stockEventProducer;
    private final ObjectMapper objectMapper;

    @KafkaListener(topics = KafkaTopics.STOCK_COMMANDS)
    @Transactional
    @SneakyThrows
    public void onStockCommand(ConsumerRecord<String, String> message) {
        Header header = message.headers().lastHeader(KafkaTopics.MESSAGE_TYPE_HEADER);
        String type = header == null ? "" : new String(header.value(), StandardCharsets.UTF_8);
        switch (type) {
            case "ReserveStockCommand" -> reserve(objectMapper.readValue(message.value(), ReserveStockCommand.class));
            case "ReleaseStockCommand" -> release(objectMapper.readValue(message.value(), ReleaseStockCommand.class));
            default -> throw new IllegalArgumentException("Unknown stock command type '" + type + "'");
        }
    }

    private void reserve(ReserveStockCommand command) {
        if (inboxGuard.alreadyProcessed(command.commandId(), CONSUMER_NAME)) {
            return;
        }
        Optional<String> failure = stockReservationService.reserve(command);
        if (failure.isPresent()) {
            stockEventProducer.publishStockReserveFailed(new StockReserveFailedEvent(UUID.randomUUID(), command.orderId(), failure.get()));
            return;
        }
        stockEventProducer.publishStockReserved(new StockReservedEvent(UUID.randomUUID(), command.orderId()));
    }

    private void release(ReleaseStockCommand command) {
        if (inboxGuard.alreadyProcessed(command.commandId(), CONSUMER_NAME)) {
            return;
        }
        if (stockReservationService.release(command)) {
            stockEventProducer.publishStockReleased(new StockReleasedEvent(UUID.randomUUID(), command.orderId()));
        }
    }
}
