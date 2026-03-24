CREATE DATABASE IF NOT EXISTS logs;

CREATE TABLE IF NOT EXISTS logs.docker_logs (
    ts        DateTime64(3) DEFAULT now(),
    service   String,
    container String,
    level     String,
    host      String,
    message   String
) ENGINE = MergeTree()
ORDER BY (service, ts);
