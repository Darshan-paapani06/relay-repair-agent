CREATE TABLE IF NOT EXISTS customers(id int PRIMARY KEY, name text NOT NULL, opted_out boolean DEFAULT false);
CREATE TABLE IF NOT EXISTS technicians(id int PRIMARY KEY, name text NOT NULL);
CREATE TABLE IF NOT EXISTS visits(id int PRIMARY KEY, customer_id int REFERENCES customers, visit_day date NOT NULL, status text NOT NULL);
CREATE TABLE IF NOT EXISTS waiting_list(position int PRIMARY KEY, visit_id int UNIQUE REFERENCES visits);
CREATE TABLE IF NOT EXISTS schedule(visit_day date, tech int REFERENCES technicians, hour int CHECK(hour IN (9,11,14,16)), visit_id int UNIQUE REFERENCES visits, PRIMARY KEY(visit_day,tech,hour));
CREATE TABLE IF NOT EXISTS responses(run_id uuid PRIMARY KEY, visit_id int REFERENCES visits, keypad text, outcome text, reason text, created_at timestamptz DEFAULT now(), payload jsonb, delivered boolean DEFAULT false);
