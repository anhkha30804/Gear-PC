package com.ecm.catalog.messaging.kafka;

public final class KafkaTopics {

    public static final String STOCK_COMMANDS = "stock.commands";
    public static final String STOCK_COMMANDS_DLT = STOCK_COMMANDS + ".DLT";
    public static final String STOCK_RESERVED = "stock.reserved";
    public static final String STOCK_RESERVE_FAILED = "stock.reserve-failed";
    public static final String STOCK_RELEASED = "stock.released";

    /** Header naming the type of a message, for topics that carry more than one. */
    public static final String MESSAGE_TYPE_HEADER = "messageType";

    private KafkaTopics() {
    }
}
