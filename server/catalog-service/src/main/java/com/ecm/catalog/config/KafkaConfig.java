package com.ecm.catalog.config;

import com.ecm.catalog.messaging.kafka.KafkaTopics;
import org.apache.kafka.clients.admin.AdminClientConfig;
import org.apache.kafka.clients.admin.NewTopic;
import org.apache.kafka.clients.producer.ProducerConfig;
import org.apache.kafka.common.TopicPartition;
import org.apache.kafka.common.config.TopicConfig;
import org.apache.kafka.common.serialization.StringSerializer;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.kafka.config.TopicBuilder;
import org.springframework.kafka.core.DefaultKafkaProducerFactory;
import org.springframework.kafka.core.KafkaAdmin;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.kafka.listener.DeadLetterPublishingRecoverer;
import org.springframework.kafka.listener.DefaultErrorHandler;
import org.springframework.util.backoff.FixedBackOff;

import java.util.Map;

/**
 * Declares the topics catalog-service produces, and the stock commands it consumes. A command that keeps failing is
 * retried 3 times, then parked on {@code stock.commands.DLT} instead of blocking its partition forever.
 */
@Configuration
public class KafkaConfig {

    private static final long RETRY_BACKOFF_MS = 1000L;
    private static final long RETRY_MAX_ATTEMPTS = 3L;
    private static final String KEEP_FOREVER = "-1";

    /**
     * Declared explicitly (not relying on autoconfiguration) so NewTopic beans below are reliably created on startup.
     */
    @Bean
    public KafkaAdmin kafkaAdmin(@Value("${spring.kafka.bootstrap-servers}") String bootstrapServers) {
        return new KafkaAdmin(Map.of(AdminClientConfig.BOOTSTRAP_SERVERS_CONFIG, bootstrapServers));
    }

    /**
     * Spring Boot autoconfigures a {@code KafkaTemplate<Object, Object>} bean, which does not
     * satisfy an injection point declared as {@code KafkaTemplate<String, String>} (Spring
     * matches producer/template beans by exact generic type) — every publisher/consumer here
     * agrees on plain String keys/values, so this declares that exact type explicitly.
     */
    @Bean
    public KafkaTemplate<String, String> kafkaTemplate(@Value("${spring.kafka.bootstrap-servers}") String bootstrapServers) {
        Map<String, Object> props = Map.of(
                ProducerConfig.BOOTSTRAP_SERVERS_CONFIG, bootstrapServers,
                ProducerConfig.KEY_SERIALIZER_CLASS_CONFIG, StringSerializer.class,
                ProducerConfig.VALUE_SERIALIZER_CLASS_CONFIG, StringSerializer.class);
        var template = new KafkaTemplate<String, String>(new DefaultKafkaProducerFactory<>(props));
        // Creates a producer span and injects the traceparent header so consumers continue the trace.
        template.setObservationEnabled(true);
        return template;
    }

    @Bean
    public DefaultErrorHandler kafkaErrorHandler(KafkaTemplate<String, String> kafkaTemplate) {
        // A negative partition lets the producer choose: the dead letter topic has fewer partitions than the commands
        var recoverer = new DeadLetterPublishingRecoverer(kafkaTemplate,
                (message, ex) -> new TopicPartition(message.topic() + ".DLT", -1));
        return new DefaultErrorHandler(recoverer, new FixedBackOff(RETRY_BACKOFF_MS, RETRY_MAX_ATTEMPTS));
    }

    /** order-service, the producer, declares it too, so it exists with these partitions whichever starts first. */
    @Bean
    public NewTopic stockCommandsTopic() {
        return TopicBuilder.name(KafkaTopics.STOCK_COMMANDS).partitions(3).replicas(1).build();
    }

    /** Kept until someone looks at it: each one is stock that was not taken or not given back. */
    @Bean
    public NewTopic stockCommandsDeadLetterTopic() {
        return TopicBuilder.name(KafkaTopics.STOCK_COMMANDS_DLT).partitions(1).replicas(1)
                .config(TopicConfig.RETENTION_MS_CONFIG, KEEP_FOREVER).build();
    }

    @Bean
    public NewTopic stockReservedTopic() {
        return TopicBuilder.name(KafkaTopics.STOCK_RESERVED).partitions(3).replicas(1).build();
    }

    @Bean
    public NewTopic stockReserveFailedTopic() {
        return TopicBuilder.name(KafkaTopics.STOCK_RESERVE_FAILED).partitions(3).replicas(1).build();
    }
}
