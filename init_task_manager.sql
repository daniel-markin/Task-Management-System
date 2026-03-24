CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TYPE task_status AS ENUM ('Created', 'Completed');

CREATE TABLE IF NOT EXISTS pipeline (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    difficulty   INTEGER NOT NULL,
    work_volume  INTEGER NOT NULL,
    num_workers  INTEGER NOT NULL,
    status       task_status NOT NULL,
    created_at   TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    completed_at TIMESTAMP WITH TIME ZONE NULL,
    user_id      UUID NOT NULL
);

CREATE TABLE IF NOT EXISTS design_patterns (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    difficulty   INTEGER NOT NULL,
    status       task_status NOT NULL,
    created_at   TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    completed_at TIMESTAMP WITH TIME ZONE NULL,
    user_id      UUID NOT NULL
);

CREATE TABLE IF NOT EXISTS solid_design_principles (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    difficulty   INTEGER NOT NULL,
    work_volume  INTEGER NOT NULL,
    status       task_status NOT NULL,
    created_at   TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    completed_at TIMESTAMP WITH TIME ZONE NULL,
    user_id      UUID NOT NULL
);