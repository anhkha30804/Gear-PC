package com.ecm.order.messaging.kafka;

public final class KafkaTopics {

    public static final String STOCK_COMMANDS = "stock.commands";
    public static final String STOCK_RESERVED = "stock.reserved";
    public static final String STOCK_RESERVE_FAILED = "stock.reserve-failed";
    public static final String PAYMENT_COMPLETED = "payment.completed";
    public static final String PAYMENT_FAILED = "payment.failed";
    public static final String ORDER_CANCELLED = "order.cancelled";

    /** Header naming the type of a message, for topics that carry more than one. */
    public static final String MESSAGE_TYPE_HEADER = "messageType";

    private KafkaTopics() {
    }
}
