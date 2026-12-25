package com.ecm.catalog.messaging;

import com.ecm.catalog.messaging.command.ReleaseStockCommand;
import com.ecm.catalog.messaging.command.ReserveStockCommand;
import com.ecm.catalog.messaging.command.StockItem;
import com.ecm.catalog.messaging.kafka.KafkaTopics;
import com.ecm.catalog.messaging.kafka.consumer.StockCommandConsumer;
import com.ecm.catalog.messaging.kafka.producer.StockEventProducer;
import com.ecm.catalog.service.StockReservationService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.argThat;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

class StockCommandConsumerTest {

    private static final UUID COMMAND_ID = UUID.fromString("00000000-0000-4000-8000-000000000001");
    private static final UUID ORDER_ID = UUID.fromString("00000000-0000-4000-8000-0000000000a1");
    private static final UUID VARIANT = UUID.fromString("00000000-0000-4000-8000-0000000000b1");
    private static final List<StockItem> ITEMS = List.of(new StockItem(VARIANT, 1));

    private InboxGuard inbox;
    private StockReservationService stock;
    private StockEventProducer events;
    private StockCommandConsumer consumer;

    @BeforeEach
    void setUp() {
        inbox = mock(InboxGuard.class);
        stock = mock(StockReservationService.class);
        events = mock(StockEventProducer.class);
        consumer = new StockCommandConsumer(inbox, stock, events, new ObjectMapper());
    }

    private static ConsumerRecord<String, String> message(String type, String extraFields) {
        String body = """
                {"commandId": "%s", "orderId": "%s", "items": [{"productVariantId": "%s", "quantity": 1}]%s}
                """.formatted(COMMAND_ID, ORDER_ID, VARIANT, extraFields);
        var message = new ConsumerRecord<>(KafkaTopics.STOCK_COMMANDS, 0, 0L, ORDER_ID.toString(), body);
        if (type != null) {
            message.headers().add(KafkaTopics.MESSAGE_TYPE_HEADER, type.getBytes(StandardCharsets.UTF_8));
        }
        return message;
    }

    @Test
    void reservesTheStockAndReportsIt() {
        when(stock.reserve(any())).thenReturn(Optional.empty());

        consumer.onStockCommand(message("ReserveStockCommand", ""));

        verify(stock).reserve(new ReserveStockCommand(COMMAND_ID, ORDER_ID, ITEMS));
        verify(events).publishStockReserved(argThat(event -> event.orderId().equals(ORDER_ID)));
    }

    @Test
    void reportsWhyTheStockCouldNotBeReserved() {
        when(stock.reserve(any())).thenReturn(Optional.of("no stock"));

        consumer.onStockCommand(message("ReserveStockCommand", ""));

        verify(events).publishStockReserveFailed(argThat(event -> event.orderId().equals(ORDER_ID)));
    }

    @Test
    void readsAReleaseWithOrderReceiptMetadata() {
        when(stock.release(any())).thenReturn(true);

        consumer.onStockCommand(message("ReleaseStockCommand",
                ", \"shipmentReceipt\": {\"employeeId\": \"00000000-0000-4000-8000-000000000002\", \"items\": []}"));

        verify(stock).release(new ReleaseStockCommand(COMMAND_ID, ORDER_ID, ITEMS));
        verify(events).publishStockReleased(argThat(event -> event.orderId().equals(ORDER_ID)));
    }

    @Test
    void ignoresACommandDeliveredTwice() {
        when(inbox.alreadyProcessed(eq(COMMAND_ID), anyString())).thenReturn(true);

        consumer.onStockCommand(message("ReserveStockCommand", ""));
        consumer.onStockCommand(message("ReleaseStockCommand", ""));

        verifyNoInteractions(stock, events);
    }

    @Test
    void refusesACommandOfAnUnknownTypeSoItReachesTheDeadLetterTopic() {
        assertThrows(IllegalArgumentException.class, () -> consumer.onStockCommand(message("Other", "")));
        assertThrows(IllegalArgumentException.class, () -> consumer.onStockCommand(message(null, "")));
        verifyNoInteractions(inbox, stock, events);
    }
}
