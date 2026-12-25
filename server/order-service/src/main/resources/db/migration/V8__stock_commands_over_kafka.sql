-- Stock commands go over Kafka now. Rows still PENDING are sent to the new topic; published ones are only relabelled,
-- because the application reads old releases back and no longer knows the RABBITMQ channel.
UPDATE outbox_events SET channel = 'KAFKA', destination = 'stock.commands' WHERE channel = 'RABBITMQ';

ALTER TABLE outbox_events DROP CONSTRAINT outbox_events_channel_check;
ALTER TABLE outbox_events ADD CONSTRAINT outbox_events_channel_check CHECK (channel = 'KAFKA');
