-- Sample data. Not real customers: all names and emails are made up.

INSERT INTO customers (full_name, email) VALUES
    ('Tendai Moyo',     'tendai.moyo@example.com'),      -- id 1
    ('Rudo Chikwanha',  'rudo.chikwanha@example.com'),   -- id 2
    ('Farai Ndlovu',    'farai.ndlovu@example.com'),     -- id 3
    ('Chipo Banda',     'chipo.banda@example.com');      -- id 4 (never sends a transfer)

INSERT INTO recipients (customer_id, full_name, account_number) VALUES
    (1, 'Grace Moyo',          'ACC-1001'),   -- id 1
    (1, 'Tafara Moyo',         'ACC-1002'),   -- id 2
    (2, 'Blessing Chikwanha',  'ACC-2001'),   -- id 3
    (3, 'Memory Ndlovu',       'ACC-3001');   -- id 4

-- fee = 3% of amount, minimum 2.00. total = amount + fee.
INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
    (1, 1,   50.00,  2.00,   52.00, 'PENDING',   now() - interval '3 hours'),
    (1, 1,  100.00,  3.00,  103.00, 'PAID',      now() - interval '2 days'),
    (1, 2,  200.00,  6.00,  206.00, 'PAID',      now() - interval '5 days'),
    (1, 2,   10.00,  2.00,   12.00, 'CANCELLED', now() - interval '10 days'),
    (2, 3,  500.00, 15.00,  515.00, 'PENDING',   now() - interval '2 days'),
    (2, 3, 1000.00, 30.00, 1030.00, 'PAID',      now() - interval '40 days'),
    (2, 3,   75.00,  2.25,   77.25, 'FAILED',    now() - interval '1 day'),
    (3, 4,  250.00,  7.50,  257.50, 'PENDING',   now() - interval '20 minutes'),
    (3, 4,   66.67,  2.00,   68.67, 'PAID',      now() - interval '35 days'),
    (3, 4,  150.00,  4.50,  154.50, 'PAID',      now() - interval '4 hours');